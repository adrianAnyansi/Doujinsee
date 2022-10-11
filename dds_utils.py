from enum import Enum
from functools import reduce
import heapq
import itertools
from string import ascii_letters
from typing import Iterable, Tuple, List, Union, Dict, Any
import logging, time
from pathlib import Path
from random import randint
from heapq import *

utilLogger = logging.getLogger(__name__)

class ProgramSettings(object):
    "Throwing general settings here"
    # TODO: Move this to a config file
    ROOT_LOC = Path(r"C:\Users\Tobe\Videos\Doujinsee\test")

    ROOT_DB = "doujinsee.dds"
    DB_FOLDER = ".dd_db"
    LIBRARY_DB = "library.json"
    COMIC_FILE_DB = "comicFile"
    READABLE_DB = "readable"

    THUMBNAIL_FOLDER = r"thumbnails/"

    AUTO_IMPORT = True

    IMG_SAVE_FORMAT = 'png'

class Image_Framing(object):
    "Image page sizing"
    VERTICAL = 0.8
    SQUARE = 1.4
    HORIZONTAL = 2

class IconSettings(object):
    "Status"
    TINY_ICON_SZ = (48,48)
    TINY_ICON_W = TINY_ICON_SZ[0]
    TINY_ICON_H = TINY_ICON_SZ[0]

    SMALL_ICON_W = 144
    SMALL_ICON_H = 100
    SMALL_ICON_SZ = (SMALL_ICON_W, SMALL_ICON_H)

    MED_ICON_H = 284
    MED_ICON_W = MED_ICON_H * Image_Framing.VERTICAL
    MED_ICON_SZ = (MED_ICON_W, MED_ICON_H)

class ComicLanguageEnum(object):
    ENGLISH = 0
    JAPANESE = 1

class PageTypes(object):
    COVER = 0
    FILLER = 1
    STORY = 2
    SPREAD = 3
    BACK = 4

class File_Formats(object):
    UNKNOWN = None

    WEBP = 'webp'
    PNG = 'png'
    JPG = 'jpg'
    JPEG = 'jpeg'

    BMP = 'bmp' # Dont use this actually, its here for completeness
    SVG = 'svg' # Dont use this either, best used for icons

    IMAGE_SET = set([WEBP, PNG, JPG, JPEG])

    GIF = 'gif'
    MP4 = 'mp4'

    MOVIE_SET = set([GIF, MP4])

    ZIP = 'zip'
    RAR = 'rar'
    _7ZIP = '7z'

    ARCHIVE_SET = set([ZIP, RAR, _7ZIP])

def getFileExtension(file_name:str, throwError=True):
    period_pos = file_name.rfind('.')

    if period_pos == -1:
        if throwError:
            # TODO: Throw better error
            raise Exception(f"No file extension was found in {file_name}")
        return None
    else:
        return file_name[period_pos+1:].lower()

class Bracket_Type(object):
    SQUARE = '['
    SQUARE_CLOSE = ']'
    SQUARE_DOUBLE = '[]'
    ROUND = '('
    ROUND_CLOSE = ')'
    ROUND_DOUBLE = '()'
    ALL = [SQUARE, SQUARE_CLOSE, ROUND, ROUND_CLOSE] # NOTE: Break this
    CLOSING = [ROUND_CLOSE, SQUARE_CLOSE]

# See https://ehwiki.org/wiki/Renaming for details

def parseDoujinshiFileName(filename:str):
    "Takes comic filename and best-fit them into the e-hentai.org format"

    comic_details = {
        "title": "",
        "artist": "",
        "group": "",
        "location": "",
        "parody": ""
    }

    if len(filename) == 0:
        return comic_details

    track_pt = 0
    if filename[track_pt] == Bracket_Type.ROUND: # Location release (C91)
        bracket_pt = getTilNextBracket(filename, track_pt+1)
        comic_details["location"] = filename[track_pt+1:bracket_pt]
        track_pt = bracket_pt+1

    track_pt = skipSpaces(filename, track_pt)
    # Artist / Group name
    if filename[track_pt] == Bracket_Type.SQUARE: # Artist name
        bracket_pt = getTilNextBracket(filename, track_pt+1)
        
        if filename[bracket_pt] == Bracket_Type.ROUND:
            comic_details["group"] = filename[track_pt+1:bracket_pt]
            round_end_pt = getTilNextBracket(filename, bracket_pt+1)
            if filename[round_end_pt] == Bracket_Type.ROUND_CLOSE: # Group enclosed
                comic_details["artist"] = filename[bracket_pt+1:round_end_pt]
            else:
                utilLogger.warning(f"Group name was unclosed within after artist{filename}")
            
            track_pt = getTilNextBracket(filename, round_end_pt+1) # ] char
            if filename[track_pt] == Bracket_Type.SQUARE_CLOSE:
                track_pt += 1
            else:
                utilLogger.warning(f"[Group (Artist)] end square not found. {filename}")

        elif filename[bracket_pt] == Bracket_Type.SQUARE_CLOSE: # Just save artist name
            # NOTE: If text == Anthology, need to ignore text
            comic_details["artist"] = filename[track_pt+1:bracket_pt]
            track_pt = bracket_pt+1
        else:
            utilLogger.warning(f"Artist brackets unclosed {filename}")

    # Capture title (this includes spaces between artist -> title)
    bracket_pt = getTilNextBracket(filename, track_pt)
    if filename[bracket_pt] not in Bracket_Type.ALL: # If no other brackets, title until the period (if exists)
        period_pt = filename.rfind('.', track_pt)
        if period_pt == -1: period_pt = len(filename) # before last period or end of string
        comic_details["title"] = filename[track_pt:period_pt]
        return comic_details
    
    comic_details["title"] = filename[track_pt:bracket_pt]
    track_pt = bracket_pt
    # NOTE: Early out if at end?
    
    # NOTE: Ignore (complete), (uncensored)
    track_pt = skipSpaces(filename, track_pt)
    if filename[track_pt] == Bracket_Type.ROUND: # Parody name or Magazine name
        bracket_pt = getTilNextBracket(filename, track_pt+1)
        if filename[bracket_pt] == Bracket_Type.ROUND_CLOSE:
            comic_details["parody"] = filename[track_pt+1:bracket_pt]
            track_pt = bracket_pt+1
        else:
            utilLogger.warning(f"Parody/Comic name unclosed {filename}")

    # Mostly unimportant [] text for scanlation/ tags in here
    
    # NOTE: Capture the words Ch or part and flag as volumes?

    # Certain files break eng/jpn titles with -, but others dont. So ignore and add everything
    comic_details["title"] = comic_details["title"].replace("_", " ")
    for attr in ["title", "location", "artist", "group", "parody"]:
        comic_details[attr] = comic_details[attr].strip()

    comic_details["artistList"] = comic_details["artist"].split(",")
    comic_details["groupList"] = comic_details["group"].split(",")
    comic_details["parodyList"] = comic_details["parody"].split(",")
    # NOTE: collapse spaces

    # DEBUG so title's are not empty
    if comic_details["title"] == " ":
        comic_details["title"] = filename 

    return comic_details




def getTilNextBracket(string:str, start_pointer:int):
    """
    Advance pointer until a bracket/end of string is reached
    Return bracket_pt (or end of string)
    """
    last_idx = len(string) - 1
    while start_pointer < last_idx and string[start_pointer] not in Bracket_Type.ALL:
        start_pointer += 1
    
    return start_pointer

def skipSpaces(string:str, start_pointer:int):
    "Continue advancing pointer until non-space character or last index"
    SPACE = ' '
    last_idx = len(string) - 1
    while start_pointer < last_idx and string[start_pointer] == SPACE:
        start_pointer += 1
    return start_pointer
        

class SearchExp(object):
    """
    Object to contain a search expression. Does not have to be complete/valid.
    Search Term is an enum of keywords/values
    """

    # Illegal WIN filename chars, < > : " / \ | ? *

    class Term(object):
        "Enum like class"

        def __init__(self, term:"SearchExp.Term", leftExp=None):
            self.term = term
            self.leftExp:SearchExp = leftExp
            self.rightExp:SearchExp = None

        @property
        def valid(self):
            return self.leftExp and self.leftExp.valid and self.rightExp and self.rightExp.valid

        class SearchObject(object):
            "Case-insentive"
            Comic = 'comic'
            Volume = 'volume'
            Shelf = 'shelf'

        class Operator(object):
            Equals = '='
            Approx = '~'
            GreaterThan = '>'
            GreaterEquals = '>='
            LessThan = '<'
            LessEquals = '<='
            
            And = '&'
            Or = '^'

            EqualsShortcut = ':'
            ApproxShortcut = '~'
            NotEquals = '!='
            
            COMPARISON = set([Equals, Approx, GreaterEquals, GreaterThan, LessEquals, LessThan])
            LOGICAL = set([And, Or])
            ALL = set.union(COMPARISON, LOGICAL)

    
        DoubleQuote = '"'
        Period = '.'
        Space = ' '
    
    def __init__(self) -> None:
        "Init props and valid value"
        self.obj = None
        self.prop = None
        self.compareOp = None
        self.value = None


    @property
    def valid(self):
        return (self.prop and self.compareOp and self.value)

    # Class object    
    attrStrings = ['obj', 'prop', 'compareOp', 'value']

    @property
    def attrOrder(self):
        return [self.obj, self.prop, self.compareOp, self.value]

    def __repr__(self) -> str:
        if self.obj:
            fullProp = f"{self.obj}.{self.prop}"
        else:
            fullProp = f".{self.prop}"
        return f"{fullProp} {self.compareOp} {self.value}"

# See implementation notes for full details

def parseSearchString(search_string:str) -> Tuple[Tuple[SearchExp], List[List[Union[int,int]]]]:
    """
    Search String parser, returns a Tuple of SearchExpressions
    Also returns a type-hint so the string can be styled
    """
    # Oh look, another parser
    # TODO: Brackets, Double Quotes, edge cases are not supported
    # Search string returns best match and will ignore failures

    if len(search_string) == 0:
        return [], []

    class ReadMode(Enum):
        # Unknown = 1
        Comparison = 2
        Prop = 3
        Value = 4
        Logical = 5
        Pre_Prop = 6
        Pre_Value = 7
    
    readMode = ReadMode.Pre_Prop # start looking for a prop
    EOL = '\v' #vertical tab is EOL
    search_string += EOL

    track_pt = 0 # Start of word pointer
    lt_pt = skipSpaces(search_string, 0) # End word pointer; Skip leading spaces
    deferLetterMovement = False # switch to new readMode without advancing lt pointer

    string_len = len(search_string)
    spaceOffset = 0 # keep track of trailing spaces

    retVal:List[SearchExp] = [] # NOTE: SearchExp include Op
    typeHint:List[Tuple[int,int]] = [] # NOTE: Only parsed values

    def changeMode(rm:ReadMode):
        nonlocal readMode, deferLetterMovement, spaceOffset, track_pt, lt_pt
        readMode = rm
        deferLetterMovement = True
        # spaceOffset = 0
        track_pt = lt_pt

    while (lt_pt < string_len):
        s_lt = search_string[lt_pt] if lt_pt < string_len else EOL
        # NOTE: Python treats 0 as falsy
        # lastLetterBuffer = 1 if lt_pt == (string_len-1) else 0
        
        str_end = lt_pt  - spaceOffset
        op_end = lt_pt
        # op= lt_pt or lt_pt+buffer (lt is always excluded)
        # non-char= lt_pt-space or lt_pt-space+buffer

        if readMode in [ReadMode.Pre_Prop, ReadMode.Pre_Value]: # Looking for prop or value
            
            if s_lt in SearchExp.Term.Operator.COMPARISON:
                if len(retVal) > 1 and isinstance(retVal[-2], SearchExp.Term):
                    retVal[-2].rightExp = retVal[-1]
                retVal.append(SearchExp())
                changeMode(ReadMode.Comparison)
            
            elif s_lt in SearchExp.Term.Operator.LOGICAL:
                changeMode(ReadMode.Logical)

            elif s_lt != SearchExp.Term.Space: # word found
                nextStringReadMode = ReadMode.Prop if readMode == ReadMode.Pre_Prop else ReadMode.Value
                if readMode == ReadMode.Pre_Prop:
                    if len(retVal) > 1 and isinstance(retVal[-2], SearchExp.Term):
                        retVal[-2].rightExp = retVal[-1]
                    retVal.append(SearchExp())
                changeMode(nextStringReadMode)


        elif readMode == ReadMode.Prop: # Object+Property
            if s_lt == SearchExp.Term.Period: # Get obj
                # TODO: Use searchObj enum
                if lt_pt-track_pt > 0: # only add if object str > 0
                    retVal[-1].obj = search_string[track_pt:str_end] # exclude period
                    typeHint.append([track_pt, str_end])
                track_pt = skipSpaces(search_string, lt_pt+1) # no defer flag and skip period char

            elif s_lt==EOL or s_lt in SearchExp.Term.Operator.COMPARISON:
                retVal[-1].prop = search_string[track_pt:str_end]
                typeHint.append([track_pt, str_end])
                changeMode(ReadMode.Comparison)
        
        elif readMode == ReadMode.Comparison: # Comparison operator
            if s_lt==EOL or s_lt not in SearchExp.Term.Operator.COMPARISON:
                searchComp = search_string[track_pt:op_end] # TODO: Use Enum or class?
                retVal[-1].compareOp = searchComp
                typeHint.append([track_pt, op_end])
                lt_pt = skipSpaces(search_string, lt_pt)
                changeMode(ReadMode.Pre_Value)

        elif readMode == ReadMode.Value: # Value 
            if s_lt==EOL or s_lt in SearchExp.Term.Operator.LOGICAL:
                retVal[-1].value = search_string[track_pt:str_end]
                typeHint.append([track_pt, str_end])
                changeMode(ReadMode.Logical)

        elif readMode == ReadMode.Logical: # Logical operator
            if s_lt==EOL or s_lt not in SearchExp.Term.Operator.LOGICAL:
                searchOp = search_string[track_pt:op_end]
                
                leftVal = retVal[-1] if len(retVal) > 0 and isinstance(retVal[-1], SearchExp) else None
                retVal.append(SearchExp.Term(searchOp, leftVal))
                typeHint.append([track_pt, op_end])

                lt_pt = skipSpaces(search_string, lt_pt)
                changeMode(ReadMode.Pre_Prop)

        if s_lt == SearchExp.Term.Space:
            spaceOffset += 1
        else:
            spaceOffset = 0

        if s_lt==EOL:
            break # defer logic will cause infinite loop otherwise
                
        if deferLetterMovement:
            deferLetterMovement = False
        else:
            lt_pt += 1 # Advance

    return retVal, typeHint



def fuzzyMatchRecursive(input_str:str, input_pt:int, query_str:str, query_pt:int,
    srcMatches, matches, nextMatch) -> int:
    "Implemented from ForrestTheWoods version"

    score = 0
    if query_pt >= len(query_str) or input_pt >= len(input_str):
        return [False, score]
    
    recursiveMatch = False
    bestRecursiveMatches = []
    bestRecursiveScore = 0
    firstMatch = True

    while (query_pt < len(query_str) and input_pt < len(input_str)):
        if (query_str[query_pt].lower() == input_str[input_pt].lower()):
            if (firstMatch and srcMatches):
                matches = [*srcMatches]
                firstMatch = False
            
            recursiveMatches = []
            matched, rescursiveScore = fuzzyMatchRecursive(input_str, input_pt+1, query_str, query_pt,
                matches, recursiveMatches, nextMatch)

            if matched:
                if recursiveMatch or rescursiveScore > bestRecursiveScore:
                    bestRecursiveMatches = [*recursiveMatches]
                    bestRecursiveScore = rescursiveScore
                recursiveMatch = True
        
            nextMatch += 1
            matches[nextMatch] = input_pt
            query_pt += 1
        input_pt += 1
        
    
    # Parser time
    matched = query_pt == len(query_str)

    if matched:
        score = 100

        penalty = min(-5 * matches[0], -15)
        score += penalty

        unmatched = len(query_str) - nextMatch
        score += unmatched * 5





class FuzzyMatch(object):

    SEPARATOR = set([' ', '-', '_', '|']) # NOTE: Apparently theres an algo thats faster for this?
    
    MAX_COMB_CHECK = 1000

    class Scoring():
        LETTER_MATCH = 3            # default
        LEAD_LETTER_MATCH = 6       # first letter of word
        FIRST_LETTER_MATCH = 5      # first letter (all). 
        LETTER_UNMATCH = -1         # unmatched letter
        ADJACENCY_LETTER_MATCH = 4  # previous letter matched
        WORD_MATCH = 10             # entire word match

        MAX_WORST_SCORE = -9999     # Placeholder for comparisons

    class FuzzyResult(object):
        """
        The result of a fuzzyMatch, including score and matchList
        Currently including target_str. You should already have access during scoring so it seems redundant
        """

        def __init__(self, target_str:str, ltMatchTuple:Tuple[bool]) -> None:
            self.target_str = target_str
            self.ltMatchTuple = ltMatchTuple
            self.score = None
            self.positiveScore = None

        def calcScore(self) -> "FuzzyMatch.FuzzyResult":
            "Return self"
            self.score = FuzzyMatch.scoreFuzzyString(self.target_str, self.ltMatchTuple)
            return self

        def calcPositiveScore(self) -> "FuzzyMatch.FuzzyResult":
            "Calculate positive score only and Return self"
            self.positiveScore = FuzzyMatch.scoreFuzzyString(self.target_str, self.ltMatchTuple, positiveOnly=True)
            return self

        def comprCheck(self, __o:object):
            if not isinstance(__o, FuzzyMatch.FuzzyResult):
                raise TypeError(f" '>' is not supported between instances of '{type(self)}' and '{type(__o)}'")
            # if __o.target_str != self.target_str:
            #     raise TypeError(f"Target strings do not match, {__o.target_str} != {self.target_str}")

        def __eq__(self, __o: object) -> bool:
            if not isinstance(__o, FuzzyMatch.FuzzyResult):
                raise TypeError(f" '>' is not supported between instances of '{type(self)}' and '{type(__o)}'")
            
            # if __o.target_str == self.target_str and __o.ltMatchTuple == self.ltMatchTuple:
            if __o.ltMatchTuple == self.ltMatchTuple:
                if __o.score == None or self.score == None or __o.score == self.score and \
                   __o.positiveScore == None or self.positiveScore == None or __o.positiveScore == self.positiveScore:
                        return True
            return False
        
        def __ge__(self, __o:"FuzzyMatch.FuzzyResult") -> bool:
            self.comprCheck(__o)
            return self.score > __o.score

        def __le__(self, __o:"FuzzyMatch.FuzzyResult") -> bool:
            self.comprCheck(__o)
            return self.score < __o.score

        def __lt__(self, __o:"FuzzyMatch.FuzzyResult") -> bool:
            self.comprCheck(__o)
            return self.score <= __o.score

        def __gt__(self, __o:"FuzzyMatch.FuzzyResult") -> bool:
            self.comprCheck(__o)
            return self.score >= __o.score

        def FromTuple(tuplePair:Tuple[int, Tuple[bool]], target_str:str):

            n_fmr = FuzzyMatch.FuzzyResult(target_str, ltMatchTuple=tuplePair[1])
            n_fmr.score = tuplePair[0]
            return n_fmr

        # def __ne__(self, __o:"FuzzyMatch.FuzzyResult") -> bool:
        #     return not self.__eq__(__o)
            

    def fuzzyMatcher(ptrn_str:str, target_str:str) -> int:
        """
        This takes a ptrn_str, will return score based on how well target_str matches
        See Scoring for the scoring breakdown
        """
        
        queryLetterFreq:Dict[str, int] = {}
        queryLetterLoc:Dict[str, List] = {}
        inputLetterFreq:Dict[str, int] = {}

        for lt in ptrn_str:
            if lt in FuzzyMatch.SEPARATOR:
                continue
            lt = lt.lower()
            inputLetterFreq.setdefault(lt, 0)
            inputLetterFreq[lt] += 1

        for idx, lt in enumerate(target_str):
            if lt in FuzzyMatch.SEPARATOR:
                continue
            lt = lt.lower()
            queryLetterFreq.setdefault(lt, 0)
            queryLetterFreq[lt] += 1
            queryLetterLoc.setdefault(lt, [])
            queryLetterLoc[lt].append(idx)

        # Build base number
        baseScore = 0
        ltMatchList:List[int] = [False,] * len(target_str)
        compLtComb:List = []
        for lt in inputLetterFreq:
            if lt in queryLetterFreq: # Letter must be in query
                if inputLetterFreq[lt] >= queryLetterFreq[lt]:
                    # input string covers all occurances, add to baseScore
                    for idx in queryLetterLoc[lt]:
                        ltMatchList[idx] = True
                else:   # Consider all possibilities
                    compLtComb.append((queryLetterLoc[lt], inputLetterFreq[lt]))
                    # tuple pick (N from locs [...])
        
        # have to do every possibility via recursion
        print(f"max recursion is {compLtComb}")
        # finalScore, finalMatch = FuzzyMatch.scoreFuzzyString(target_str=target_str, targetList=ltMatchList)
        finalScore, finalMatch = FuzzyMatch.recursiveScoreString(target_str=target_str,
            ltMatchList=ltMatchList, ltCombList=compLtComb)

        return (finalScore, finalMatch)

    def createLetterLocationRef(input_str:str) -> Dict[str, List]:
        "From an input string, get the locations of all characters"
        ltLoc:Dict[str, List] = {}
        for idx, lt in enumerate(input_str):
            if lt in FuzzyMatch.SEPARATOR:
                continue
            lt = lt.lower()
            ltLoc.setdefault(lt, [])
            ltLoc[lt].append(idx)

        return ltLoc

    def createWordList(input_str:str) -> List[List[str]]:
        "From input string, break up word into list of characters by separator"

        wordList:List[List[str]] = [[]] # Slice each letter

        for idx, lt in enumerate(input_str):
            if lt in FuzzyMatch.SEPARATOR:
                if wordList[-1] != [] and idx != len(input_str)-1: # dont append if prev is empty or idx is end of word
                    wordList.append([])
                continue
            wordList[-1].append(lt.lower())

        # NOTE: Turn this into a nested Tuple?
        return wordList

    def fuzzyMatcherWordRestricted(query_str:str, target_str:str) -> Tuple[int, Tuple[bool]]:
        """
        This takes a query_str, will return score based on how well target_str matches
        See Scoring for the scoring breakdown
        """
        
        # Break target str into letter loc map
        targetLetterLoc:Dict[str, List] = {}
        for idx, lt in enumerate(target_str):
            if lt in FuzzyMatch.SEPARATOR:
                continue
            lt = lt.lower()
            targetLetterLoc.setdefault(lt, [])
            targetLetterLoc[lt].append(idx)

        # Break query str into separate words
        wordList:List[str] = [] # Slice each letter
        currWord:List[str] = []
        for idx, lt in enumerate(query_str):
            if lt in FuzzyMatch.SEPARATOR:
                if currWord:
                    wordList.append(currWord)
                    currWord = []
                continue
            lt = lt.lower()
            currWord.append(lt)
        if currWord:
            wordList.append(currWord)

        # Start with worst score for no matches
        # TODO: Should be a fast way to get worstScore
        worstMatchTuple:Tuple[bool] = (False,)*len(target_str)
        worstScore:int = FuzzyMatch.scoreFuzzyString(target_str, worstMatchTuple, positiveOnly=True)
        worstResult:Tuple[int, Tuple[bool]] = (worstScore, worstMatchTuple)

        wordResult:List[List[Tuple[int, Tuple[bool]]]] = []
        for wordArr in wordList: 
            first_lt = wordArr[0]
            if first_lt in targetLetterLoc:
                fuzzyScoreResult:List[Tuple[int, Tuple[bool]]] = []
                # NOTE: Calc max score from first letter separately for each
                # TODO: thinking about doing the same thing but for last letter?
                for firstlt_loc in targetLetterLoc[first_lt]:
                    fltMatchTuple:Tuple = tuple([idx==firstlt_loc for idx in range(len(target_str))])
                    
                    fuzzyScoreResult.append(
                        FuzzyMatch.rSubWordScore(target_str, targetLetterLoc, 
                        ltMatchTuple=fltMatchTuple, 
                        anchor_idx=firstlt_loc, word=wordArr, lt_idx=1)
                    )

                # NOTE: Sort using a heap? Probably not worth perf
                fuzzyScoreResult.sort(key=lambda wordScoreResult: wordScoreResult[0], reverse=True)
                fuzzyScoreResult.append(worstResult)
                wordResult.append(fuzzyScoreResult)

        if not wordResult: # return worst score if empty
            return FuzzyMatch.FuzzyResult(target_str, worstMatchTuple).calcScore()
        elif len(wordResult) <= 1: # If only one word, return best result
            return FuzzyMatch.FuzzyResult(target_str, wordResult[0][0][1]).calcScore()
        
        # Using the generator of sorted combinations, iterate down until we find a result that doesn't overlap
        overlapDict = {}
        highestResult = worstResult
        numChecked:int = 0
        totalComb = reduce(lambda x,y: x*y, [len(wordScore) for wordScore in wordResult], 1)

        # TODO: Could be a better binary algorithm for determining combination overlaps
        
        for possibleScore, comb in FuzzyMatch.genNextLowestCombination(wordResult):
            numChecked += 1 # TODO: If checked N combinations, exit
            combResult:List[Tuple[int, Tuple[bool]]] = [wordResult[word_idx][comb_idx] for word_idx, comb_idx in enumerate(comb)]

            # Now generate all possible 2 index combinations
            # NOTE: Surely there's a better way to build this 2 combination
            all2Comb = FuzzyMatch.gen2Combination(comb)
            combSafe = True
            for n2Comb in all2Comb:
                matchIdxs = [word_idx for word_idx, match_idx in enumerate(n2Comb) if match_idx != -1] # get non -1 idxs

                overlapTest = overlapDict.get(n2Comb, None)
                if overlapTest == True:
                    combSafe = False
                    break # go to next fullComb if combSafe fails
                elif overlapTest == False:
                    continue
                else: # test combination
                    # NOTE: perfect overlap only works for identical word-matches
                    
                    overlap = FuzzyMatch.testMatchListOverlap(
                        combResult[matchIdxs[0]][1],
                        combResult[matchIdxs[1]][1])

                    overlapDict[n2Comb] = overlap
                    combSafe = (combSafe and not overlap)
            
            if combSafe: # If every 2comb was successful, return value
                # TODO: Build mergeTuple from start instead of here
                mergedTuples = FuzzyMatch.mergeMatchTuples([cresult[1] for cresult in combResult])
                highestResult = (possibleScore, mergedTuples)
                break # can quit as soon as best score is met
        
        utilLogger.debug(f"Did {numChecked}/{totalComb} checks before exiting")
        return FuzzyMatch.FuzzyResult(target_str, highestResult[1]).calcScore() # calc true score
    
    def allCombinationWordResult(wordResult:List[List[Any]]) -> List[Tuple[int]]:
        "Helper function moved out of the main function, generates all combinations of words"
        allComb = [[]]
        for wordScores in wordResult:
            newComb = []
            for scoreResultIdx in range(len(wordScores)):
                for arr in allComb:
                    newComb.append(arr[:]+[scoreResultIdx])
            allComb = newComb
        return allComb

    def rSubWordScore(target_str:str, queryLetterLoc:Dict[str, List[int]], ltMatchTuple:Tuple[bool], anchor_idx:int, word:List[str], lt_idx:int) -> "FuzzyMatch.FuzzyResult":
        """
        Given that the first letter has been chosen, based on the anchor
        match a letter close to that location and continue til the end
        recursively determining the best score based on each branch
        """

        MAX_BACKLOOK = -3

        if lt_idx >= len(word):
            # TODO: Make algo that searches only anchor+word range for scoring
            return (FuzzyMatch.scoreFuzzyString(target_str, ltMatchTuple, positiveOnly=True), ltMatchTuple)

        next_lt = word[lt_idx]
        retResult:Tuple[int, Tuple[bool]] = None
        low_range  = max(-1*lt_idx + anchor_idx, MAX_BACKLOOK+anchor_idx) # NOTE: Don't want to match too far backward
        high_range =  lt_idx+1 + anchor_idx # NOTE: Clamping doesn't matter

        for n_lt_loc in queryLetterLoc.get(next_lt, []):
            
            if n_lt_loc >= low_range and n_lt_loc <= high_range:
                nQueryLtLoc:Dict[str, List[bool]] = queryLetterLoc.copy() # shallow copy
                nQueryLtLoc[next_lt] = [loc for loc in nQueryLtLoc[next_lt] if loc != n_lt_loc] # duplicate & remove el

                nltMatchList = list(ltMatchTuple)
                nltMatchList[n_lt_loc] = True
                rcResult:Tuple[int, Tuple[bool]] = FuzzyMatch.rSubWordScore(
                    target_str, nQueryLtLoc, tuple(nltMatchList), anchor_idx, word, lt_idx+1)
                
                # TODO: It slightly does matter to return equal values, but risk is near zero due to locality limits
                # NOTE: I do not return equal values for performance reasons
                if not retResult or retResult[0] < rcResult[0]:
                    retResult = rcResult

            elif n_lt_loc > high_range: # Since this is linear, I can early out
                break
                
        if not retResult: # If the matches were not in range, list is empty
            # Or if no letters existed
            # Otherwise matched chars will always score better than unmatched
            return FuzzyMatch.rSubWordScore(
                target_str, queryLetterLoc, ltMatchTuple, anchor_idx, word, lt_idx+1)
        else:
            return retResult

    def recursiveScoreString(target_str:str, ltMatchList:Tuple, ltCombList:List[Tuple[int, int]]) -> Tuple[int, Tuple[bool]]:
        "Score strings and return highest recursive value"

        if not ltCombList: # empty
            return (FuzzyMatch.scoreFuzzyString(target_str, ltMatchList), ltMatchList)
        
        for matchLtComb in ltCombList:
            allLtComb = itertools.combinations(matchLtComb[0], matchLtComb[1]) # generate all combinations
            combResult = [] # score reference
            for lt_comb in allLtComb:
                nMatchList = ltMatchList[:] # TODO: clone list better? Separate from baseList?
                for lt_idx in lt_comb:
                    nMatchList[lt_idx] = True
                nCombList = ltCombList[1:] # pop off used combination
                combResult.append(FuzzyMatch.recursiveScoreString(target_str, nMatchList, nCombList))
                # Returns Tuple(score, matchList)

            # NOTE: I do not return duplicates, they dont matter
            maxRef = combResult[0] # Determine the max result
            for idx in range(1, len(combResult)):
                if combResult[idx][0] > maxRef[0]:
                    maxRef = combResult[idx]

            return maxRef # Returns Tuple(score, matchList)

    def scorePartialFuzzyString(target_str:str, ltMatchList:Tuple, idx:int) -> int:
        """
        NOTE: DEPRECATED, use positive score instead
        Given a single index, discover the score differential if it is made true
        """
        
        if target_str[idx] in FuzzyMatch.SEPARATOR:
            return 0

        score = 0
        score -= FuzzyMatch.Scoring.LETTER_UNMATCH
        # Determine single char score
        if idx == 0:
            score += FuzzyMatch.Scoring.FIRST_LETTER_MATCH

        separatorBefore = idx == 0 or target_str[idx-1] in FuzzyMatch.SEPARATOR
        if separatorBefore:
            score += FuzzyMatch.Scoring.LEAD_LETTER_MATCH
        else:
            score += FuzzyMatch.Scoring.LETTER_MATCH
        
        if idx > 0 and ltMatchList[idx-1]:
            score += FuzzyMatch.Scoring.ADJACENCY_LETTER_MATCH


        # Search both ways til separator
        b_idx = idx-1
        while b_idx >= 0:
            if target_str[b_idx] in FuzzyMatch.SEPARATOR:
                break
            if not ltMatchList[b_idx]: # found unmatched letter before separator
                return score
            b_idx -= 1

        a_idx = idx+1
        while a_idx < len(target_str):
            if target_str[a_idx] in FuzzyMatch.SEPARATOR:
                break
            if not ltMatchList[a_idx]:
                return score
            a_idx += 1

        score += FuzzyMatch.Scoring.WORD_MATCH
        return score

    def scoreFuzzyString(target_str:str, targetMatchTuple:Tuple[bool], positiveOnly=False):
        """
        Given a string and boolean tuple, score the match
        Positive only will remove the UNMATCHED_LETTER penalty
        """
        separator = True # start of string
        lastLetterMatch = False
        matchedSinceSeparator = False
        firstMatch = False

        score = 0
        
        for idx, q_bool in enumerate(targetMatchTuple):
            
            if target_str[idx] in FuzzyMatch.SEPARATOR: # skip separators
                if lastLetterMatch and matchedSinceSeparator:
                    score += FuzzyMatch.Scoring.WORD_MATCH
                
                lastLetterMatch = False
                matchedSinceSeparator = True
                separator = True

            elif q_bool == True: # match
                if separator: # separator means beginning of word
                    score += FuzzyMatch.Scoring.LEAD_LETTER_MATCH
                else:
                    score += FuzzyMatch.Scoring.LETTER_MATCH
                
                if lastLetterMatch:
                    score += FuzzyMatch.Scoring.ADJACENCY_LETTER_MATCH

                if idx == 0:
                    score += FuzzyMatch.Scoring.FIRST_LETTER_MATCH
                
                lastLetterMatch = True
                separator = False
            else: # no-match
                if not positiveOnly:
                    score += FuzzyMatch.Scoring.LETTER_UNMATCH
                lastLetterMatch = False
                matchedSinceSeparator = False
                separator = False

        # end of string, add word bonus
        if lastLetterMatch and matchedSinceSeparator and not separator:
            score += FuzzyMatch.Scoring.WORD_MATCH

        return score

    def wordGeneration(word:str, depth=1):
        """
        Some Levenshtein distance things I was testing
        Generate all word variations that are depthNumber off the word
        flags
        Missing: remove N letters
        Addition: add N letters
        """

        retDict = {i:set() for i in range(depth+1)}
        retDict[0] = set([word])

        for d_i in range(1, depth+1):
            iterWords = retDict[d_i-1]
            retDict[d_i] = set()
            for word in iterWords:
                lt_list = list(word)
                for idx in range(len(lt_list)):
                    org_lt = lt_list[idx]
                    lt_list[idx] = chr(ord(org_lt) - 1)
                    retDict[d_i].add(''.join(lt_list))
                    lt_list[idx] = chr(ord(org_lt) + 1)
                    retDict[d_i].add(''.join(lt_list))
                    lt_list[idx] = ''
                    retDict[d_i].add(''.join(lt_list))
                    lt_list[idx] = org_lt

        return retDict

    def debugUpperLetter(text:str, matchList:List[bool]):
        "Helper function to see what letters matched"
        return ''.join([text[idx].upper() if matchList[idx] else text[idx].lower() 
            for idx in range(len(text))])
        
    def generate2CombinationsRecurse(indexIterable:Tuple[int], nullValue=-1, level=0) -> List[Tuple]:
        """
        NOTE: DEPRECATED, use gen2Combination
        Generate all possible 2-index combinations replacing other indexes with the nullValue
        """

        if len(indexIterable) - level <= 2:
            return [tuple(indexIterable)]
        
        combs = []
        for idx in range(len(indexIterable)):
            if indexIterable[idx] != nullValue:
                nlist = indexIterable[:]
                nlist[idx] = nullValue
                combs.extend(FuzzyMatch.generate2CombinationsRecurse(nlist, nullValue, level+1))
        return combs

    def gen2Combination(indexIterable:Tuple[int], nullValue=-1) -> List[Tuple]:

        combs = []
        for idx in range(len(indexIterable)):
            for idx2 in range(idx+1, len(indexIterable)):
                nList:List[int] = [-1] * len(indexIterable)
                nList[idx] = indexIterable[idx]
                nList[idx2] = indexIterable[idx2]
                combs.append(tuple(nList))
        return combs

    def testMatchListOverlap(ltMatchListA:List[bool], ltMatchListB:List[bool]) -> bool:
        "Test letter overlap, return true if overlap exists"

        if len(ltMatchListA) != len(ltMatchListB):
            raise IndexError("Match List are not of same length")

        for lt_idx in range(min(len(ltMatchListA), len(ltMatchListB))):
            if ltMatchListA[lt_idx] and ltMatchListB[lt_idx]:
                return True
        
        return False
    
    def testBinOverlap(ltBinA:int, ltBinB:int) -> bool:
        "Test binary overlap, return true if overlap exists"

        andProduct = (ltBinA & ltBinB)
        return andProduct != 0

    def convertMatchListToBinary(ltMatchList:Iterable[bool]) -> int:
        "Convert bools to int"

        num = 0
        convertBoolToInt = {True:1, False:0}
        for idx, b_val in enumerate(ltMatchList):
            num += convertBoolToInt[b_val] << len(ltMatchList) - idx
        return num

    def mergeMatchTuples(tupleList:List[Tuple[bool]]):

        # TODO: Check all lists are same size
        finalList = [False] * len(tupleList[0])
        for idx in range(len(tupleList[0])):
            bool_value = False
            for matchTuple in tupleList:
                bool_value |= matchTuple[idx]
            finalList[idx] = bool_value

        return tuple(finalList)

    def genNextLowestCombination(allWordResults:List[Iterable[Tuple[int, Any]]]):
        """
        Generator that yields the next lowest combination by score, assuming scores are sorted
        from highest to lowest
        assuming each word contains at least 1 value, including the worstResult value
        """

        combIdxHeap = [] # Sorted by next highest value
        seenComb = set() # Tuple of seen values to skip repeats
        currCombArr:List[int] = [0 for wordScore in allWordResults]
        currScore:int = sum([wordScoreResult[0][0] for wordScoreResult in allWordResults])
        
        heapq.heappush(combIdxHeap, (-currScore, currScore, currCombArr))

        while True:
            # If larger value is on heap, yield that and set variable to that
            if combIdxHeap:
                negaScore, currScore, currCombArr = heapq.heappop(combIdxHeap)
                yield (currScore, currCombArr)

                # Add new values to heap
                for wordIdx, combidx in enumerate(currCombArr):
                    wordResults = allWordResults[wordIdx]

                    if combidx+1 < len(wordResults):
                        n_combArr = [combidx for combidx in currCombArr]
                        n_combArr[wordIdx] += 1
                        if tuple(n_combArr) in seenComb:
                            continue
                        
                        n_score = 0 
                        for w_idx, combidx in enumerate(n_combArr):
                            n_score += allWordResults[w_idx][combidx][0]
                        heapq.heappush(combIdxHeap, (-n_score, n_score, n_combArr))
                        seenComb.add(tuple(n_combArr))
            else:   # heap is empty, iteration complete
                return 

            
            


class AppTiming(object):
    def __init__(self):
        "Do nothing"
        self.timers = {}

    def startWatch(self, watchName):
        "Save value of stopwatch at this time"
        if self.timers.get(watchName):
            raise KeyError(f"Watch {watchName} is already used")
        self.timers[watchName] = time.perf_counter()

    def readWatch(self, watchName):
        "Read value of stopwatch to current time"
        val = self.timers.get(watchName)
        return time.perf_counter() - val

    def readWatchMs(self, watchName):
        "Read value of stopwatch to current in milliseconds"
        return self.readWatch(watchName) * 1000

    def readWatchMsStr(self, watchName):
        return f"{watchName}:{self.readWatchMs(watchName):.3f}ms"

    def stopWatch(self, watchName):
        "Stop and clear stopWatch"
        val = self.readWatch(watchName)
        self.clearWatch(watchName)
        return val

    def stopWatchMs(self, watchName):
        return self.stopWatch(watchName) * 1000

    def stopWatchMsStr(self, watchName):
        return f"{watchName}:{self.stopWatchMs(watchName):.3f}ms"

    def clearWatch(self, watchName):
        del self.timers[watchName]

def CreateLinkedList(iterable:Iterable, circular=False) -> "LLNode":
    return LLNode.CreateLinkedList(iterable, circular)

class LLNode(object):
    """
    Single Linked List (Node). 
    """

    def CreateLinkedList(iterable:Iterable, circular:bool=False) -> "LLNode":
        head = None
        lastNode = None

        for val in reversed(iterable):
            head = LLNode(val, head)
            if not lastNode:
                lastNode = head
        
        if circular:
            lastNode.next = head
        
        return head

    def __init__(self, value, next:"LLNode"=None):
        self.val = value
        self.next:LLNode = next
    
    def transverseN(self, steps:int) -> "LLNode":
        "Take N steps from current node. Negative numbers return self"
        nodeIter = LLNodeIterator(self, True)
        node = next(nodeIter)
        for i in range(steps):
            node = next(nodeIter)
        return node

    def transReverseN(self, steps:int) -> "LLNode":
        """
        Get N nodes from end. 
        0 is the looping/None node 
        -1 is the previous Node...

        steps > 0 is undefined behaviour
        """

        queue = [node for node in LLNodeIterator(self)]
        return queue[steps]

    def __getitem__(self, num:int) -> "LLNode":
        if num < 0:
            return self.transReverseN(num)
        else:
            return self.transverseN(num)

    # TODO: Prevent set/del item from working

    def __len__(self):
        "Get linked list length"

        utilLogger.debug("LLNode len called") # logging this as multiple calls can cause slow downs

        return len([node for node in self])

    def __bool__(self):
        """
        Only return True if the value is non null
        Needed to implement so len isnt constantly called
        """
        return self.val is not None

    def __str__(self) -> str:
        """
        Informal repr of model
        """

        nodeIter:Iterable = iter(self)
        valList:List[LLNode] = [node.val for node in nodeIter]

        if valList[-1].next:
            # circular list
            valList.append(f"{valList[-1].next.val}*")

        return "->".join([str(val) for val in valList])

    def __repr__(self) -> str:
        """
        NOTE: Do not return what this links to
        """

        return f"{[node.val for node in self]}"

    def __iter__(self) -> "LLNodeIterator":
        return LLNodeIterator(self)

class LLNodeIterator(Iterable):
    "Separate iterator class for Linked List"

    def __init__(self, node:LLNode, loop=False):
        "Take LLNode and create iterator"
        self.currNode = node
        self.loop = loop
        self.visited = set()

    def __iter__(self):
        return self

    def __next__(self):
        if self.currNode:
            if not self.loop:
                if self.currNode not in self.visited:
                    self.visited.add(self.currNode)
                else:
                    raise StopIteration(self.currNode)
            checkedNode = self.currNode
            self.currNode = self.currNode.next
            return checkedNode
        else:
            raise StopIteration()
            
def fuzz(maxSecs=2):
    """
    I watched the multi-threading Python video
    """
    time.sleep(randint(1, maxSecs*1000)/1000)

def genRandomStr(stringlen=1):
    "Generate random ascii string length"
    return ''.join([ ascii_letters[randint(0,len(ascii_letters)-1)] for x in range(stringlen) ])

def genAllCombinations(iter:Iterable[Any]) -> List[Any]:
    """Given an iterable, return all possible combinations of the contents. 
    Individual elements are treated as single element lists"""

    # TODO: Finish this later probably
    finalList:List[Any] = []
    for elem in iter:
        if isinstance(elem, Iterable):
            finalList.extend()

        
