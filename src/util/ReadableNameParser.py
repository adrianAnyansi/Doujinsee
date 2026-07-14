from enum import StrEnum, nonmember
from pathlib import Path
import logging
from typing import Any, Dict, List

class ReadableFileParser(object):
    """
    Helps to parse folder/zip names and sort page names
    """

    logger = logging.getLogger("ComicParser")

    class Bracket_Type(StrEnum):
        SQUARE = '['
        SQUARE_CLOSE = ']'
        SQUARE_DOUBLE = '[]'
        ROUND = '('
        ROUND_CLOSE = ')'
        ROUND_DOUBLE = '()'
        
        ALL = nonmember([SQUARE, SQUARE_CLOSE, ROUND, ROUND_CLOSE]) # NOTE: Break this
        CLOSING = nonmember([ROUND_CLOSE, SQUARE_CLOSE])

    def parseDoujinshiFilenameRegex(filepath:Path):
        """
        Parse doujinshi filename with regex as best fit
        If you look at what AI returned, you see why its incomprehensible
        and probably wrong, regardless I don't think regex is best
        """

        comic_details = {
            "title": "",
            "jpn_title": None,
            "artist": None,
            "group": None,
            "location": None,
            "parody": None
        }

        regex = r"^\s*(?:((?P<convention>[^)]+))\s*)?(?:[(?P<circles>[^[]()]+(?:\s*,\s*[^[](),]+))(?:\s((?P<artists>[^)]+(?:\s*,\s*[^)]+))))?]\s)?(?P<title>.+?)(?:\s*((?P<parodies>[^)]+)))?(?:\s*[(?P<language>[^]]+)])?(?:\s*[(?P<translators>[^]]+)])?(?:\s*[(?P<special>[^]]+)])?\s*$"

    @classmethod
    def parseDoujinshiFileName(cls, filename:str, filepath:Path=None):
        "Takes comic filename and best-fit them into the e-hentai.org format"

        def skipSpaces(string:str, start_pt:int):
            "Continue advancing pointer until non-space character or last index"
            SPACE = ' '
            while start_pt < len(string) and string[start_pt] == SPACE:
                start_pt += 1
            return start_pt
        
        def getTilNextBracket(string:str, start_pt:int):
            """
            Advance pointer until a bracket/end of string is reached
            Return bracket_pt (or end of string)
            """
            while start_pt < (len(string)-1) \
                and string[start_pt] not in cls.Bracket_Type.ALL:
                start_pt += 1
            
            return start_pt

        comic_details:Dict[str, str] = {
            "title": "",
            "jpn_title": None,
            "artist": None,
            "group": None,
            "location": None,
            "parody": None
        }

        if len(filename) == 0:
            return comic_details

        track_pt = 0
        if filename[track_pt] == cls.Bracket_Type.ROUND: # Location release (C91)
            bracket_pt = getTilNextBracket(filename, track_pt+1)
            comic_details["location"] = filename[track_pt+1:bracket_pt]
            track_pt = bracket_pt+1

        track_pt = skipSpaces(filename, track_pt)
        # Artist / Group name
        if filename[track_pt] == cls.Bracket_Type.SQUARE: # Artist name
            bracket_pt = getTilNextBracket(filename, track_pt+1)
            
            if filename[bracket_pt] == cls.Bracket_Type.ROUND:
                comic_details["group"] = filename[track_pt+1:bracket_pt]
                round_end_pt = getTilNextBracket(filename, bracket_pt+1)
                if filename[round_end_pt] == cls.Bracket_Type.ROUND_CLOSE: # Group enclosed
                    comic_details["artist"] = filename[bracket_pt+1:round_end_pt]
                else:
                    cls.logger.warning(f"Group name was unclosed within after artist {filename}")
                
                track_pt = getTilNextBracket(filename, round_end_pt+1) # ] char
                if filename[track_pt] == cls.Bracket_Type.SQUARE_CLOSE:
                    track_pt += 1
                else:
                    cls.logger.warning(f"[Group (Artist)] end square not found. {filename}")

            elif filename[bracket_pt] == cls.Bracket_Type.SQUARE_CLOSE: # Just save artist name
                # NOTE: If text == Anthology, need to ignore text
                comic_details["artist"] = filename[track_pt+1:bracket_pt]
                track_pt = bracket_pt+1
            else:
                cls.logger.warning(f"Artist brackets unclosed {filename}")

        # Capture title (this includes spaces between artist -> title)
        bracket_pt = getTilNextBracket(filename, track_pt)
        # TODO: Should check if folder, not period check
        if filename[bracket_pt] not in cls.Bracket_Type.ALL: # If no other brackets, title until the period (if exists)
            
            period_pt = len(filename)
            # FIXME: Verify filename is always from Path.name and therefore the suffix is removed by default
            # if filepath and filepath.is_dir():
            #     period_pt = len(filename)
            # else:
            #     period_pt = filename.rfind('.', track_pt) # last period
            #     if period_pt == -1:
            #         period_pt = len(filename)
            comic_details["title"] = filename[track_pt:period_pt]
            # return comic_details
        else:
            comic_details["title"] = filename[track_pt:bracket_pt]
            track_pt = bracket_pt
        
            # NOTE: Ignore (complete), (uncensored)
            # Try and find parody names and other stuff at end*
            track_pt = skipSpaces(filename, track_pt)
            if filename[track_pt] == cls.Bracket_Type.ROUND: # Parody name or Magazine name
                bracket_pt = getTilNextBracket(filename, track_pt+1)
                if filename[bracket_pt] == cls.Bracket_Type.ROUND_CLOSE:
                    comic_details["parody"] = filename[track_pt+1:bracket_pt]
                    track_pt = bracket_pt+1
                else:
                    cls.logger.warning(f"Parody/Comic name unclosed {filename}")

        # Mostly unimportant [] text for scanlation/ tags in here
        # TODO: Send these as tags to be consumed
        
        # NOTE: Capture the words Ch or part and flag as volumes?

        # Clean-up captured values, and then return

        # Certain files break eng/jpn titles with -, but others dont. So ignore and add everything
        comic_details["title"] = comic_details["title"].replace("_", " ").strip()

        # Sometimes artist is in () brackets
        if comic_details['location'] and not comic_details['artist']:
            comic_details["artist"] = comic_details['location']
            comic_details['location'] = None
        
        for attr in ["title", "location"]: # "artist", "group", "parody"
            if comic_details[attr]:
                comic_details[attr] = comic_details[attr].strip()

        for attr in ["artist", "group", "parody"]:
            if comic_details[attr]:
                comic_details[attr+"List"] = [detl.strip() for detl in comic_details[attr].split(',') if detl]

        # DEBUG so title's are not empty
        if comic_details["title"] == " " or not comic_details["title"]:
            comic_details["title"] = filename 

        # TODO: Maybe return Detail object directly
        return comic_details
    

    def pageFnBreakSort(pageFns:List[str], idxesOnly=False, pageFnOnly=False, keepSuffix=True) -> List[List[Any]]:
        """
        Given a list of pages with similar names, 
            parse all of them and provide a sorted list of broken pages + original indexes
        If idxesOnly == True, return only originalIndexes sorted for pageMapping
        else return the sorted (broken
        """

        idxToData = {int:[], str:[]}

        for idx, pageFn in enumerate(pageFns):
            pageList:List[str|int] = ReadableFileParser.pageNameParser(pageFn, keepExt=keepSuffix)
            idxToData[int if isinstance(pageList[0], int) else str].append( (pageList, idx) )

        # Sort string start & int start separately
        idxToData[int].sort()
        idxToData[str].sort()
        retVal = idxToData[int] + idxToData[str]

        if idxesOnly:
            return [tup[1] for tup in retVal]
        if pageFnOnly:
            return [pageFns[tup[1]] for tup in retVal]
        
    SUFFIX_PERCENT = .3
    VALID_UNICODE_DIGITS = set(
        r'0 1 2 3 4 5 6 7 8 9'.split(' ') +
        r'０１２３４５６７８９'.split(' ') +
        r'𝟢 𝟣 𝟤 𝟥 𝟦 𝟧 𝟨 𝟩 𝟪 𝟫'.split(' ') # Math Sans-serif digits
        # [r"߀"] + # Nko Digit Zero
        # [r"০"] + # Bengali Digit Zero
        # [r"੦"] + # Gurmukhi Digit Zero
        # [r"૦"] + # Gujarati Digit Zero
        # [r"୦"] + # Oriya Digit Zero
        # [r"௦"] + # Tamil Digit Zero
        # [r"߀"] + # Nko Digit Zero
        # Will evalulate other unicode digits when necessary
        )
    VALID_UNICODE_ZEROES = set(r'0 ０ 𝟢'.split(' '))

    def isDigitUnicode(char:str):
        return char in ReadableFileParser.VALID_UNICODE_DIGITS
        
    def pageNameParser(page_filename:str, keepExt=False, leadZeroBias=False
                       ) -> List[str|int]:
        """
        Assumptions: format is name.ext and all parts exist.
        Returns a tuple with strs/ints
        Note keepExt has no performance benefit as backwards iteration is used by default
        """

        if not page_filename:
            return page_filename

        pageFnStrList:List[str|int] = []
        digitMode:bool = None
        lastPeriodLoc:int = -1
        leadingZeros:int = 0 # TODO: zero bias
        lastFlipIdx:int = 0

        for lt_idx in range(len(page_filename)):
            lt:str = page_filename[lt_idx]
            if lt == '.':
                lastPeriodLoc = lt_idx
            
            LTIsDigit = ReadableFileParser.isDigitUnicode(lt)
            if digitMode == None or (digitMode and not LTIsDigit) or (digitMode==False and LTIsDigit):
                if digitMode != None:
                    substr = page_filename[lastFlipIdx:lt_idx]
                    pageFnStrList.append(int(substr) if digitMode else substr.lower())
                    lastFlipIdx = lt_idx
                digitMode = LTIsDigit

        # Add final
        finalIdx = len(page_filename)
        if not keepExt and lastPeriodLoc >= 0 and lastPeriodLoc >= lastFlipIdx:
            finalIdx = lastPeriodLoc
        if lastFlipIdx != finalIdx: # Only possible when period is used
            substr = page_filename[lastFlipIdx:finalIdx]
            pageFnStrList.append(int(substr) if digitMode else substr.lower())

        return pageFnStrList