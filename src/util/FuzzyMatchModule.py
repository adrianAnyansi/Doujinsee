# Fuzzy Match has its own class now

import heapq
import itertools
import logging
from functools import reduce
from typing import FrozenSet, Iterable, Set, Tuple, List, Union, Dict, Any, Callable
from line_profiler import profile
from dataclasses import dataclass

from util.UtilModule import BiMap

def fuzzyMatchRecursive(input_str:str, input_pt:int, query_str:str, query_pt:int,
    srcMatches, matches, nextMatch) -> int:
    """
    Implemented from ForrestTheWoods version
    Unused except for testing
    """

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

# FMlogger = logging.getLogger('FuzzyMatch')
class FuzzyMatch(object):

    logger = logging.getLogger('FuzzyMatch')

    SEPARATOR = set([' ', '-', '_', '|', ':']) # NOTE: Apparently theres an algo thats faster for this?
    
    MAX_COMB_CHECK = 1000

    class Scoring(object):
        LETTER_MATCH = 4            # default
        LETTER_UNMATCH = -1         # unmatched letter
        LEAD_LETTER_MATCH = 20       # first letter (all). 
        FIRST_LETTER_MATCH = 12      # first letter of word
        ADJACENCY_LETTER_MATCH = 8  # previous letter matched
        ADJ_LETTER_MATCH_RAMP = 2   # Stacking bonus multiple matches in a now

        WORD_MATCH = 22             # entire word match
        WORD_MATCH_MULTIPLIER = 5   # Word match * each letter in word

        SORT_PENALTY = -2            # Sort penalty is a multiplicative against 
        SKIP_LETTER = -2

        MAX_WORST_SCORE = -9999     # Placeholder for comparisons

        DEBUG_FLAG = False

    class Overlap(object):
        """
        Object represents overlap of a string.
        Built to handle in-place binary repr of overlap
        """

        SINGLE_BIT_MASK = 0b1

        def __init__(self, target_str:str=None, overlapBin:int=0, target_str_len:int=None) -> None:
            """
            Builds an overlap from using 
            target_str or target_str_len for length 
            overlapBin for the internal number object
            NOTE: OverlapBin is reversed, so index 0 is the left-most digit.
            """
            self.bin = overlapBin
            self.binLen = 0

            if target_str:
                self.binLen = len(target_str)
            elif target_str_len:
                self.binLen = target_str_len

        def setDigitFromLeft(self, idx:int, boolValue:bool=True) -> "FuzzyMatch.Overlap":
            "Set digit from left side"
            
            return self.setDigit(self.binLen+idx, boolValue)
        
        def setDigit(self, idx:int, boolValue:bool=True) -> "FuzzyMatch.Overlap":
            "Set digit from right side [default]"
            if boolValue:
                self.bin |= 1 << (self.binLen-idx-1) # Set value to 1
            else:
                self.bin &= ~(1 << (self.binLen-idx-1)) # Set value to 0
            return self
        
        def getBool(self, idx:int) -> bool:
            "Return bool value at binary number from "
            return (self.bin >> (self.binLen-1-idx) & FuzzyMatch.Overlap.SINGLE_BIT_MASK) == 1
        
        def setBinary(self, binary:int) -> "FuzzyMatch.Overlap":
            "Set binary by iterating to internal"
            self.bin = binary
            pass

        def setFromTuple(self, tuple:Iterable[bool]) -> "FuzzyMatch.Overlap":
            "Set binary from Tuple of booleans"

            for idx, b in enumerate(tuple):
                self.setDigit(idx, b)
            return self

        def copy(self):
            "Return copy of binary object"
            return FuzzyMatch.Overlap(None, self.bin, self.binLen)
        
        def __iter__(self):
            """
            Generator to iterate over values like an array
            """
            curr_idx = 0
            while (curr_idx < self.binLen):
                yield (self.bin >> (self.binLen-1-curr_idx) & FuzzyMatch.Overlap.SINGLE_BIT_MASK) == 1
                
                curr_idx += 1

        def __idx_iter__(self):
            """
            Generator only for indexes that are true
            """
            curr_idx = 0
            while (curr_idx < self.binLen):
                if (self.bin >> (self.binLen-1-curr_idx) & FuzzyMatch.Overlap.SINGLE_BIT_MASK) == 1:
                    yield curr_idx
                
                curr_idx += 1

        def __add__(overlapA:"FuzzyMatch.Overlap", overlapB:"FuzzyMatch.Overlap"):
            """
            Overload add/concat operator
            """
            if overlapA.binLen != overlapB.binLen:
                raise Exception("Trying to overlap binary numbers of differing length")

            return FuzzyMatch.Overlap(None, overlapA.bin | overlapB.bin,
                            target_str_len=overlapA.binLen)
        
        def mergeWOverlap(self, exd_overlap:"FuzzyMatch.Overlap") -> Tuple["FuzzyMatch.Overlap", bool]:
            """
            Merge binary and return if overlap exists
            Returns: mergedOverlap, noOverlap
            """
            mergedOverlap:FuzzyMatch.Overlap = self + exd_overlap
            resultOverlap:int = self.bin & exd_overlap.bin
            noOverlap:bool = resultOverlap == 0

            return (mergedOverlap, noOverlap)

    class Result(object):
        """
        The result of a fuzzyMatch, including score and matchList
        Target_str is needed for internal scoring
        """

        def __init__(self, target_str:str, ltMatchTuple:Iterable[bool]=None, binRepr:"FuzzyMatch.Overlap"=None) -> None:
            self.target_str:str = target_str

            self.ltMatchTuple:Iterable[bool] = ltMatchTuple
            self.binaryRepr:FuzzyMatch.Overlap = binRepr # binary representation of overlap
            
            self.sortPenalty:int = 0
            self.score:int = None
            # self.pctScore:int = None
            self.positiveScore:int = None
            self.scoreMethod = []

        @property
        def lt_iter(self):
            "Helper function, return an iterable of bools"
            return self.ltMatchTuple if self.ltMatchTuple else self.binaryRepr

        def calcScore(self, force=True) -> "FuzzyMatch.Result":
            "Return self"
            if force or self.score == None:
                self.score = FuzzyMatch.scoreSparseFuzzyString(self.target_str, self.binaryRepr.__idx_iter__())
                # self.score = FuzzyMatch.scoreFuzzyString(self.target_str, self.lt_iter)
            return self

        def calcPositiveScore(self) -> "FuzzyMatch.Result":
            "NOTE: Deprecated. Calculate positive score only and Return self"
            self.positiveScore = FuzzyMatch.scoreFuzzyString(self.target_str, self.lt_iter, positiveOnly=True)
            return self
        
        def getPctScore(self) -> "FuzzyMatch.Result":
            "Return self, calc score as percentage of max match vs worst match"
            self.calcScore()
            worstScore = FuzzyMatch.scoreFuzzyString(self.target_str, [0 for i in range(len(self.target_str))])
            bestScore = FuzzyMatch.scoreFuzzyString(self.target_str, [1 for i in range(len(self.target_str))])
            # self.pctScore = 
            return (self.score - worstScore) / (bestScore - worstScore)

        def objectCheck(self, __o:object):
            "NOTE: Only checks if object is a FuzzyMatch.Result object"
            if not isinstance(__o, FuzzyMatch.Result):
                raise TypeError(f" 'operator' is not supported between instances of '{type(self)}' and '{type(__o)}'")
            # if __o.target_str != self.target_str:
            #     raise TypeError(f"Target strings do not match, {__o.target_str} != {self.target_str}")

        def __eq__(self, __o: object) -> bool:
            if __o == None:
                return False

            if not isinstance(__o, FuzzyMatch.Result):
                raise TypeError(f" '==' is not supported between instances of '{type(self)}' and '{type(__o)}'")
            
            if (len(__o.lt_iter) == len(self.lt_iter)) and (__o.lt_iter == self.lt_iter):
                if (__o.score == None or self.score == None or __o.score == self.score) and \
                   (__o.positiveScore == None or self.positiveScore == None or __o.positiveScore == self.positiveScore):
                        return True
            return False
        
        def __ge__(self, __o:"FuzzyMatch.Result") -> bool:
            self.objectCheck(__o)
            return self.score > __o.score

        def __le__(self, __o:"FuzzyMatch.Result") -> bool:
            self.objectCheck(__o)
            return self.score < __o.score

        def __lt__(self, __o:"FuzzyMatch.Result") -> bool:
            self.objectCheck(__o)
            return self.score <= __o.score

        def __gt__(self, __o:"FuzzyMatch.Result") -> bool:
            self.objectCheck(__o)
            return self.score >= __o.score

        @staticmethod
        def FromTuple(tuplePair:Tuple[int, Tuple[bool]], target_str:str):

            n_fmr = FuzzyMatch.Result(target_str, ltMatchTuple=tuplePair[1])
            n_fmr.score = tuplePair[0]
            return n_fmr
        
        def __repr__(self):
            return f"Score: {self.score:4d}, sort pen: {self.sortPenalty:1.2f} matchStr: {FuzzyMatch.debugUpperLetter(self.target_str, self.lt_iter)}"

        # def __ne__(self, __o:"FuzzyMatch.FuzzyResult") -> bool:
        #     return not self.__eq__(__o)
            
    class Debug(object):
        def __init__(self) -> None:
            self.numChecked:int = 0
            self.cacheChecked:int = 0
            self.setChecked:int = 0
            self.partialChecked:int = 0
            self.inferAdd:int = 0

    @staticmethod
    def Eval(query_str:str, targetStrList:List[str], minScore:int=-9999, scoreAsPct=False) -> List["FuzzyMatch.Result"]:
        """
        Given a list of target strings, fuzzy match query to all targetStrings
        """

        wordList:List[str] = FuzzyMatch.createWordList(query_str)
        return [FuzzyMatch.EvalSingle(wordList, target_str, minScore, scoreAsPct)
                for target_str in targetStrList]
    
    @staticmethod
    def EvalSingle(query_str:Union[str,List[str]], target_str:str, minScore:int=-9999, scoreAsPct=False) -> "FuzzyMatch.Result":
        """
        Given a target strings, fuzzy match query
        """
        return FuzzyMatch.fuzzyMatchWordBin(query_str, target_str, minScore, scoreAsPct)
    
    # ==============================================================================
    # Fuzzy Matcher types
    # ================================================================================

    @staticmethod
    def fuzzyMatcher(ptrn_str:str, target_str:str) -> int:
        """
        This takes a ptrn_str, will return score based on how well target_str matches
        See Scoring for the scoring breakdown
        NOTE: Deprecated, simple version of matching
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

    @staticmethod
    def fuzzyMatchWordSet(query_str:str, target_str:str, minScore:int=-9999) -> Result:
        """
        Optimized version of fuzzyMatcher but changing things
        NOTE: Deprecated
        """

        # Create target by letterIdx & Query word list
        targetLetterLoc:Dict[str, List[int]] = FuzzyMatch.createLetterLocationRef(target_str)
        queryWordList:List[str] = FuzzyMatch.createWordList(query_str)

        # worstLtIdxSet = frozenset()
        worstMatchTuple:Tuple[bool] = (False,)*len(target_str)
        worstScore:int = FuzzyMatch.scoreFuzzyString(target_str, worstMatchTuple)

        allQueryWordResults:List[List[Tuple[int, Set[int]]]] = []
        for word in queryWordList:
            if word == '':
                continue
            checkedIdx = set()
            allWordResult:List[Tuple[int, Set[int]]] = []
            
            # TODO: Only on large words* break up
            for lt in word[0:1]: # NOTE: Incase I want to start from 2nd letter as expansion
                for lt_loc in targetLetterLoc.get(lt, []):
                    if lt_loc in checkedIdx:
                        continue
                    allWordResult.append(FuzzyMatch.rSubWordScoreRestrict(target_str, targetLetterLoc,
                        ltIdxSet=set([lt_loc]), 
                        anchor_idx=lt_loc, word=word, lt_idx=1, max_skip=3))
                    
                    checkedIdx.update(allWordResult[-1][1])
            
            if not allWordResult: # dont add empty lists
                continue 
            allWordResult.sort(key=lambda wr: wr[0], reverse=True) # After exploring all options, sort
            allQueryWordResults.append(allWordResult)

        # Do 0 & 1 cases
        if not allQueryWordResults:
            return FuzzyMatch.Result(target_str, worstMatchTuple).calcScore()
        elif len(allQueryWordResults) <= 1:
            matchTuple = FuzzyMatch.createMatchListFromLtSet(allQueryWordResults[0][0][1], len(target_str))
            return FuzzyMatch.Result(target_str, matchTuple).calcScore()

        # NOTE: Overlap+No overlap is too rare to do word bucket sorting
        overlapCache:Dict = {}
        debug = FuzzyMatch.Debug()
        # debug.totalComb = reduce(lambda x,y: x*y, [len(wordScore)+1 for wordScore in allQueryWordResults], 1)
                    
        # now start to compute overlaps
        for possibleScore, comb in FuzzyMatch.genNextLowestCombination(allQueryWordResults):

            if possibleScore + worstScore < minScore:
                break

            debug.numChecked += 1
            nComb:List[Set[int]] = [allQueryWordResults[word_idx][comb_idx][1] 
                for word_idx, comb_idx in enumerate(comb) if comb_idx != -1]
            combSet, combSafe = FuzzyMatch.linearMergeSets(nComb, overlapCache, debug)
        
            if combSafe:
                mergedTuple = FuzzyMatch.createMatchListFromLtSet(combSet, len(target_str))
                worstMatchTuple = mergedTuple
                break
                # return FuzzyMatch.FuzzyResult(target_str, mergedTuple).calcScore()
        
        # FMlogger.warning(f"For query: {query_str}->{target_str}? ({[len(wordScoreR) for wordScoreR in allQueryWordResults]})")
        # FMlogger.warning(f"Checks: num/total-cache[{debug.numChecked}/{debug.totalComb}-{debug.cacheChecked}] set[{debug.setChecked}] partial/infer [{debug.partialChecked}/{debug.inferAdd}]")
        return FuzzyMatch.Result(target_str, worstMatchTuple).calcScore()

    @staticmethod
    def fuzzyMatcherWordRestricted(query_str:str, target_str:str) -> Tuple[int, Tuple[bool]]:
        """
        This takes a query_str, will return score based on how well target_str matches
        See Scoring for the scoring breakdown
        NOTE: Deprecated, did much testing to figure out the fastest overlap check
                Lessons learned were moved into fuzzyMatchWordSet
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
        queryWordList:List[str] = [] # Slice each letter
        currWord:List[str] = []
        for idx, lt in enumerate(query_str):
            if lt in FuzzyMatch.SEPARATOR:
                if currWord:
                    queryWordList.append(currWord)
                    currWord = []
                continue
            lt = lt.lower()
            currWord.append(lt)
        if currWord:
            queryWordList.append(currWord)

        # Generate worst score for no matches
        worstMatchTuple:Tuple[bool] = (False,)*len(target_str)
        worstScore:int = FuzzyMatch.scoreFuzzyString(target_str, worstMatchTuple, positiveOnly=True)
        worstResult:Tuple[int, Tuple[bool]] = (worstScore, worstMatchTuple)

        allQueryWordResults:List[List[Tuple[int, Tuple[bool]]]] = []
        for wordArr in queryWordList: 
            # TODO: If wordArr matches previous, reuse the same data.
            # NOTE: If I cache each iteration, iteration can be fast tracked
            first_lt = wordArr[0]
            if first_lt in targetLetterLoc:
                fuzzyScoreResult:List[Tuple[int, Tuple[bool]]] = []
                # NOTE: Calc max score from first letter separately for each occurrance
                for firstlt_loc in targetLetterLoc[first_lt]:
                    fltMatchTuple:Tuple = tuple([idx==firstlt_loc for idx in range(len(target_str))])
                    
                    fuzzyScoreResult.append(
                        FuzzyMatch.rSubWordScore(target_str, targetLetterLoc, 
                        ltMatchTuple=fltMatchTuple, 
                        anchor_idx=firstlt_loc, word=wordArr, lt_idx=1)
                    )
                
                # TODO: After getting exploration from the first letter, do same for other letters if unexplored by first letter

                fuzzyScoreResult.sort(key=lambda wordScoreResult: wordScoreResult[0], reverse=True)
                # fuzzyScoreResult.append(worstResult)
                allQueryWordResults.append(fuzzyScoreResult)

        # TODO: Filter out words that do not overlap
        # Then loop the sets with letter overlap

        if not allQueryWordResults: # return worst score if empty
            return FuzzyMatch.Result(target_str, worstMatchTuple).calcScore()
        elif len(allQueryWordResults) <= 1: # If only one word, return best result
            return FuzzyMatch.Result(target_str, allQueryWordResults[0][0][1]).calcScore()
        
        # Using the generator of sorted combinations, iterate down until we find a result that doesn't overlap
        overlapCache:Dict = {} # Cache of all tested combinations
        # Combination cache by size, also I hate reverse range
        # setBySizeDict:Dict[int, Set[FrozenSet]] = {n:set() for n in range(len(allQueryWordResults), 2-1, -1)}
        highestResult = worstResult
        # TODO: Move these checks to debug flag?
        numChecked:int = 0
        cacheChecked:int = 0
        setChecked:int = 0
        partialChecked:int = 0
        inferAdd:int = 0
        # totalComb:int = reduce(lambda x,y: x*y, [len(wordScore)+1 for wordScore in allQueryWordResults], 1)
        
        def updateOverlapCacheNSizeSet(fzSet, tupleList, tupleResult):
            overlapCache[fzSet] = (tupleList, tupleResult)
            # setBySizeDict[len(fzSet)].add(fzSet)
            return (tupleList, tupleResult)

        def recursiveMerge(copyOfLtTupleSet:Set[Tuple]) -> Tuple[Tuple[bool], bool]:
            """
            Merge all values in order while updating cache of below
            Assuming all subsets are True, computing all subsets
            """
            nonlocal overlapCache, cacheChecked

            fzSet = frozenset(copyOfLtTupleSet)
            if overlapCache.get(fzSet, (None, None))[0]:
                cacheChecked += 1
                return overlapCache.get(fzSet)
            elif len(copyOfLtTupleSet) == 2:
                mergedList, overlapIdx = FuzzyMatch.mergeMatchTupleWOverlap(*list(fzSet))
                # overlapCache[fzSet] = (mergedList, overlapIdx < 0)
                updateOverlapCacheNSizeSet(fzSet, mergedList, overlapIdx < 0)
                return overlapCache[fzSet]
            else:
                lastTuple = copyOfLtTupleSet.pop()
                lowerMergedList, _ignoreBool = recursiveMerge(copyOfLtTupleSet)
                mergedList, overlapIdx = FuzzyMatch.mergeMatchTupleWOverlap(lowerMergedList, lastTuple)
                # overlapCache[fzSet] = (mergedList, overlapIdx < 0)
                updateOverlapCacheNSizeSet(fzSet, mergedList, overlapIdx < 0)
                return overlapCache[fzSet]

        # TODO: Need to review this after gutting the inferring part
        def linearMergeLists(allLtMatchLists:List[Tuple[bool]]):
            """
            Iterative/Breath merge to calculate overlap & merge value of all sets
            """
            nonlocal overlapCache
            nonlocal cacheChecked, setChecked, partialChecked, inferAdd

            if len(allLtMatchLists) <= 1:
                return allLtMatchLists[0], True

            keyFzSet:FrozenSet = frozenset(allLtMatchLists)
            if len(keyFzSet) < len(allLtMatchLists): # Perfect overlap check
                setChecked += 1
                return (None, False)
            
            if overlapCache.get(keyFzSet, None): # This comb verified previously
                cacheChecked += 1
                mergedList, bool_val = overlapCache[keyFzSet]
                if bool_val and not mergedList: # Eval if overlap is True
                    mergedList = FuzzyMatch.mergeMatchTuples(allLtMatchLists) # Sets cache
                return (mergedList, bool_val)

            
            largestCacheBool:bool = None    # Track of last computed set
            largestFzSet:Set = None
            largestMergedTuple:Tuple[bool] = None
            
            largestTrueFzSet:FrozenSet = None   # largest true set to update cache
            largestTrueTuple:Tuple[bool] = None

            # NOTE: Set iteration is far too much, too hard to tell when subsets exist
            # Even if I magic up a list of subsets, to find a False/Best-True-Fit in less than the N*M merges
            # is impossible. Also testing has shown that there is VERY little cache use from inferring subsets
            
            # If no value was found, generate one with first 2
            if largestCacheBool == None:
                largestMergedTuple, overlapIdx = FuzzyMatch.mergeMatchTupleWOverlap(allLtMatchLists[0], allLtMatchLists[1])
                largestCacheBool = overlapIdx < 0
                largestFzSet = frozenset([allLtMatchLists[0], allLtMatchLists[1]])
                if largestCacheBool == True:
                    largestTrueFzSet, largestTrueTuple = largestFzSet, largestMergedTuple
                # overlapCache[fzSet] = (trueFZSMergedTuple, largestCacheBool) # FALSE gets double-added :shrug:
                updateOverlapCacheNSizeSet(largestFzSet, largestMergedTuple, largestCacheBool)
            
            # Merge linearly until END or FALSE found
            if largestCacheBool == True:
                remainderSet = set(keyFzSet - largestFzSet)
                largestRegSet = set(largestFzSet) # turn back to set for editing
                if not largestMergedTuple:  # If mergedList DNE, calculate it now. bool should remain true
                    largestMergedTuple, largestCacheBool = recursiveMerge(set(largestFzSet))
                    # overlapCache[fzSet] = (trueFZSMergedTuple, largestCacheBool)
                    updateOverlapCacheNSizeSet(largestFzSet, largestMergedTuple, largestCacheBool)
                
                # NOTE: currLargest was either from cache or calculated from null and pre-added to cache
                # largestTrueFzSet, largestTrueTuple = frozenset(largestFzSet), trueFZSMergedTuple
                while largestCacheBool and remainderSet: # while TRUE and tuples remain
                    listToMerge = remainderSet.pop()
                    largestMergedTuple, overlapIdx = FuzzyMatch.mergeMatchTupleWOverlap(largestMergedTuple, listToMerge)
                    largestCacheBool = overlapIdx < 0
                    updateOverlapCacheNSizeSet(frozenset(largestRegSet|set([listToMerge])), largestMergedTuple, largestCacheBool)

                    if not largestCacheBool:  # if FALSE, find the overlap and quit loop
                        for ltMatchTuple in largestRegSet: # set doesn't include listToMerge yet
                            if ltMatchTuple[overlapIdx] == True:
                                largestFzSet = frozenset([ltMatchTuple, listToMerge])
                                break
                    else:
                        largestRegSet.add(listToMerge)
                        largestTrueFzSet, largestTrueTuple = frozenset(largestRegSet), largestMergedTuple
              
            # NOTE: The most necessary computed merge has been done. Save answers

            if largestTrueFzSet and largestTrueFzSet != keyFzSet: # TRUE set all subsets to true but dont compute
                # overlapCache[largestTrueFzSet] = (largestTrueTuple, True)
                updateOverlapCacheNSizeSet(largestTrueFzSet, largestTrueTuple, True)
                # for combSize in range(len(largestTrueFzSet), 2-1, -1):
                #     for trueComb in itertools.combinations(largestTrueFzSet, combSize):
                #         inferAdd += 1
                #         updateOverlapCacheNSizeSet(frozenset(trueComb), None, True)
            
            if not largestCacheBool: #FALSE, build upwards from smallest
                falseFzSet:FrozenSet = frozenset(largestFzSet)
                # overlapCache[falseFzSet] = (None, False)
                updateOverlapCacheNSizeSet(falseFzSet, None, False)

                # Generate every comb and add to cache
                # remainderSet = set(keyFzSet - falseFzSet)
                # for combSize in range(2, len(remainderSet)+1):
                #     for addComb in itertools.combinations(remainderSet, combSize):
                #         # overlapCache[falseFzSet|set(addComb)] = (None, False)
                #         inferAdd += 1
                #         updateOverlapCacheNSizeSet(falseFzSet|set(addComb), None, False)
                
            # Final response. If FALSE was a subset, return that. 
            # Otherwise return the largestTrue which should be the keyFzSet
            if not largestCacheBool:
                return (None, False)
            elif largestTrueFzSet == keyFzSet:
                return (largestMergedTuple, True)
            else:
                raise Exception("???")

        def testByAll2Comb(comb:List[int], combResult:List[Tuple[bool]]) -> Tuple[Tuple[bool], bool]:
            """
            Return if combination has no overlap with cache updates
            """
            nonlocal cacheChecked, overlapCache
            # Now generate all possible 2 index combinations
            
            
            if len(combResult) <= 1:
                return FuzzyMatch.mergeMatchTuples([cresult[1] for cresult in combResult]), True
            elif len(set(combResult)) < len(combResult):
                return None, False
            
            all2Comb = FuzzyMatch.gen2Combination(comb)
            combSafe = True
            for n2Comb in all2Comb:
                matchIdxs = [word_idx for word_idx, match_idx in enumerate(n2Comb) if match_idx != -1] # get non -1 idxs

                # overlapTest = overlapDict.get(n2Comb, None)
                overlapFzSet = frozenset([combResult[matchIdxs[0]][1],combResult[matchIdxs[1]][1]])
                overlapTest = overlapCache.get(overlapFzSet, None)
                if overlapTest == True:
                    combSafe = False
                    cacheChecked += 1
                    break # go to next fullComb if combSafe fails
                elif overlapTest == False:
                    cacheChecked += 1
                    continue
                else: # test combination
                    # NOTE: perfect overlap only works for identical word-matches
                    overlap = FuzzyMatch.testMatchListOverlap(
                        combResult[matchIdxs[0]][1],
                        combResult[matchIdxs[1]][1])

                    # overlapDict[n2Comb] = overlap
                    overlapCache[overlapFzSet] = overlap
                    combSafe = (combSafe and not overlap)

            mergedTuples = None
            if combSafe:
                mergedTuples = FuzzyMatch.mergeMatchTuples([cresult[1] for cresult in combResult])
            return mergedTuples, combSafe
            

        for possibleScore, comb in FuzzyMatch.genNextLowestCombination(allQueryWordResults):
            numChecked += 1 # TODO: If checked N combinations, exit

            # combResult:List[Tuple[int, Tuple[bool]]] = [allQueryWordResults[word_idx][comb_idx] for word_idx, comb_idx in enumerate(comb) if comb_idx != -1]
            # comb = [comb_idx for comb_idx in comb if comb_idx != -1]
            # combTuple, combSafe = testByAll2Comb(comb, combResult)

            nComb:List[Tuple[bool]] = [allQueryWordResults[word_idx][comb_idx][1] for word_idx, comb_idx in enumerate(comb) if comb_idx != -1]
            combTuple, combSafe = linearMergeLists(nComb)
            
            if combSafe:
                highestResult = (possibleScore, combTuple)
                break
        
        # utilLogger.warning(f"Did {numChecked}/{totalComb}?({[len(wordScoreR) for wordScoreR in allQueryWordResults]})")
        # utilLogger.warning(f"Checks: num-cache[{numChecked}-{cacheChecked}] set[{setChecked}] partial/infer [{partialChecked}/{inferAdd}]")
        return FuzzyMatch.Result(target_str, highestResult[1]).calcScore() # calc true score

    @staticmethod
    @profile
    def fuzzyMatchWordBin(query_str:Union[str, List[str]], target_str:str, minScore:int=-9999, scoreAsPct=False) -> Result:
        """
        Optimized Binary version of FuzzyMatcher. Uses score weighed binary numbers for overlap testing
        """

        WORD_MATCH_START = 2
        LT_MAX_SKIP = 3
        MAX_BACKLOOK = -2

        # Create target by letterIdx & Query word list
        targetLetterLoc:Dict[str, List[int]] = FuzzyMatch.createLetterLocationRef(target_str)
        if isinstance(query_str, str):
            queryWordList:List[str] = FuzzyMatch.createWordList(query_str)
        else:
            queryWordList:List[str] = query_str

        worstMatch:FuzzyMatch.Overlap = FuzzyMatch.Overlap(target_str=target_str)
        worstResult:FuzzyMatch.Result = FuzzyMatch.Result(target_str, binRepr=worstMatch).calcScore()

        allQueryWordResults:List[List[FuzzyMatch.Result]] = []
        for word in queryWordList:
            if word == '':  # TODO: Move this check to queryWordList
                continue
            # checkedIdx:set = set()
            allPossWordMatches:List[FuzzyMatch.Result] = []
            
            # NOTE: Maybe break up words > 5 lts
            for lt_idx, lt in enumerate(word[0:WORD_MATCH_START]):
                for lt_loc in targetLetterLoc.get(lt, []):
                    # if lt_loc in checkedIdx:    continue

                    rConst = FuzzyMatch.rSubWordConstants(target_str, word, lt_loc, MAX_BACKLOOK)
                    fn = FuzzyMatch.Overlap(target_str=rConst.target_str).setDigit(lt_loc, True)
                    scorePenalty = rConst.createSortPenalty()
                    currWordMatch:Tuple[int, FuzzyMatch.Overlap] = FuzzyMatch.rSubWordMatch_Bin(
                            targetLetterLoc, fn, lt_idx+1, rConst, scorePenalty, LT_MAX_SKIP
                    )
                    
                    # NOTE: By not getting the overlap, there is risk of overchecking the same area in a word search.
                    # However this is extremely rare, not to mention I do this with by not reusing the word in duplicates
                    # checkedIdx (add idx of fn if idx == True)
                    allPossWordMatches.append(currWordMatch)
            
            if allPossWordMatches: # add non-empty
                allPossWordMatches.sort(reverse=True)
                allQueryWordResults.append(allPossWordMatches)

        # Do 0 & 1 cases
        if not allQueryWordResults:
            return worstResult
            # return FuzzyMatch.Result(target_str, binRepr=worstMatch).calcScore()
        elif len(allQueryWordResults) <= 1:
            firstWordMatchResult = allQueryWordResults[0][0]
            return firstWordMatchResult

        # Perform N case overlap
        debug = FuzzyMatch.Debug()
        # worstScore:int = FuzzyMatch.scoreFuzzyString(target_str, worstMatch)

        for possibleScore, comb in FuzzyMatch.genNextLowestCombination(allQueryWordResults):
            if possibleScore + worstResult.score < minScore:
                break
            # Do combination stuff
            debug.numChecked += 1
            nComb:List[FuzzyMatch.Overlap] = [allQueryWordResults[word_idx][comb_idx].binaryRepr 
                for word_idx, comb_idx in enumerate(comb) if comb_idx != -1]
            
            mergedOverlap, combSafe = FuzzyMatch.linearMergeBin(nComb, debug)

            if combSafe:
                fzr = FuzzyMatch.Result(target_str, binRepr=mergedOverlap).calcScore()
                fzr.sortPenalty = sum([allQueryWordResults[word_idx][comb_idx].sortPenalty 
                                        for word_idx, comb_idx in enumerate(comb) if comb_idx != -1])
                return fzr
        
        return worstResult

    # =================================================================
    # Letter finding & matching
    # =================================================================

    @staticmethod
    def rSubWordScoreRestrict(target_str:str, queryLetterLoc:Dict[str, List[int]], ltIdxSet:Set[int], anchor_idx:int, word:List[str], lt_idx:int, max_skip:int) -> Tuple[int, Set[int]]:
        """
        Given that the first letter has been chosen, based on the anchor
        match a letter close to that location and continue til the end
        recursively determining the best score based on each branch

        Return set of lt indexes chosen
        NOTE: Current score finder
        """

        MAX_BACKLOOK = -2 # NOTE: Don't want to match too far backward

        if lt_idx >= len(word) or max_skip <= 0:
            ltMatchTuple = FuzzyMatch.createMatchListFromLtSet(ltIdxSet, len(target_str))
            return (FuzzyMatch.scoreFuzzyString(target_str, ltMatchTuple, positiveOnly=True), frozenset(ltIdxSet))

        next_lt:str = word[lt_idx]
        currResult:List[int, Set[int]] = None
        low_range:int  = max(-1*(lt_idx-1) + anchor_idx, MAX_BACKLOOK+anchor_idx)
        high_range:int =  lt_idx+1 + anchor_idx # NOTE: Clamping doesn't matter

        for n_lt_loc in queryLetterLoc.get(next_lt, []):
            
            if n_lt_loc >= low_range and n_lt_loc <= high_range:
                nQueryLtLoc:Dict[str, List[bool]] = queryLetterLoc.copy() # shallow copy
                nQueryLtLoc[next_lt] = [loc for loc in nQueryLtLoc[next_lt] if loc != n_lt_loc] # duplicate & remove el

                nltIdxSet = ltIdxSet.copy()
                nltIdxSet.add(n_lt_loc)
                rcResult:Tuple[int, Set[int]] = FuzzyMatch.rSubWordScoreRestrict(
                    target_str, nQueryLtLoc, nltIdxSet, anchor_idx, word, lt_idx+1, max_skip)
                
                # NOTE: I do not return equal values for performance reasons
                if not currResult or currResult[0] < rcResult[0]:
                    currResult = rcResult

            elif n_lt_loc > high_range: # Since this is linear, I can early out
                break
                
        # If no matches for that letter were found, skip letter
        if not currResult and max_skip > 0:
            return FuzzyMatch.rSubWordScoreRestrict(
                target_str, queryLetterLoc, ltIdxSet, anchor_idx, word, lt_idx+1, max_skip-1)
        else:
            return currResult

    @staticmethod
    def rSubWordScore(target_str:str, queryLetterLoc:Dict[str, List[int]], ltMatchTuple:Tuple[bool], anchor_idx:int, word:List[str], lt_idx:int) -> "FuzzyMatch.Result":
        """
        Given that the first letter has been chosen, based on the anchor
        match a letter close to that location and continue til the end
        recursively determining the best score based on each branch
        NOTE: Deprecated, similar but order version of rSubWordScoreRestrict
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
        
    @dataclass
    class SortPenalty(object):
        "Dataclass to store penalty object"
        last_idx:int
        penalty:int = 0

    class rSubWordConstants(object):
        "Helper class so function header doesn't have 15 variables to store per stack iteration"
        def __init__(self, target_str, word, anchor_idx, backlook=-2) -> None:
            self.MAX_BACKLOOK:int = backlook
            # self.MAX_SKIP = skip
            self.target_str:str = target_str
            self.word:str = word
            self.anchor_idx:int = anchor_idx

        def createSortPenalty(self):
            return FuzzyMatch.SortPenalty(last_idx=self.anchor_idx)
            # return {"penalty": 0, "last_idx":self.anchor_idx}

    @staticmethod
    @profile
    def rSubWordMatch_Bin(queryLtByLoc:Dict[str, List[int]], fn:"FuzzyMatch.Overlap", curr_idx:int, rConst:"FuzzyMatch.rSubWordConstants", scorePenalty:"FuzzyMatch.SortPenalty", max_skip:int=3) -> "FuzzyMatch.Result":
        """
        First letter has been chosen, recursively match letters in order within given bounds
        Recurse until no letters can be found then return highest score found

        """

        if curr_idx >= len(rConst.word) or max_skip <= 0:
            fzResult = FuzzyMatch.Result(rConst.target_str, binRepr=fn)
            fzResult.calcScore()
            fzResult.score += scorePenalty.penalty
            fzResult.sortPenalty = scorePenalty.penalty
            # fzResult.score += scorePenalty["penalty"]
            # fzResult.sortPenalty = scorePenalty["penalty"]
            return fzResult
            # return (FuzzyMatch.scoreFuzzyString(rConst.target_str, fn, positiveOnly=True) - scorePenalty["penalty"], fn)
        
        next_lt:str = rConst.word[curr_idx]
        low_bound:int = max(-1*(curr_idx-1)+rConst.anchor_idx, rConst.MAX_BACKLOOK+rConst.anchor_idx)
        high_bound:int = curr_idx+1 + rConst.anchor_idx # NOTE: Clamping doesn't matter, queryLtLoc is bounded

        maxResult:FuzzyMatch.Result = None

        for next_lt_loc in queryLtByLoc.get(next_lt, []):
            if next_lt_loc >= low_bound and next_lt_loc <= high_bound:
                # TODO: Use internal visited set instead of copying?
                nQueryLtByLoc:Dict[str, List[bool]] = queryLtByLoc.copy()
                nQueryLtByLoc[next_lt] = [loc for loc in nQueryLtByLoc[next_lt] if loc != next_lt_loc] # duplicate & remove el

                next_fn = fn.copy()
                next_fn.setDigit(next_lt_loc, True)
                next_scorePenalty = FuzzyMatch.SortPenalty(penalty=scorePenalty.penalty, last_idx=next_lt_loc)
                next_scorePenalty.penalty += (abs(scorePenalty.last_idx+1 - next_lt_loc) )*FuzzyMatch.Scoring.SORT_PENALTY # penalize when changing more than 1 index
                # next_scorePenalty = scorePenalty.copy() # shallow copy
                # next_scorePenalty["penalty"] += (abs(next_scorePenalty["last_idx"]+1 - next_lt_loc) )*FuzzyMatch.Scoring.SORT_PENALTY # penalize when changing more than 1 index
                # next_scorePenalty["last_idx"] = next_lt_loc
                currResult:FuzzyMatch.Result = FuzzyMatch.rSubWordMatch_Bin(
                    nQueryLtByLoc, next_fn, curr_idx+1, rConst, next_scorePenalty, max_skip
                )

                maxResult = currResult if maxResult == None else max(maxResult, currResult)
            elif next_lt_loc > high_bound: # Early quit
                break

        # If no matches for that letter were found, skip letter
        if not maxResult and max_skip > 0:
            scorePenalty.penalty += FuzzyMatch.Scoring.SKIP_LETTER
            # scorePenalty["penalty"] += FuzzyMatch.Scoring.SKIP_LETTER
            return FuzzyMatch.rSubWordMatch_Bin(queryLtByLoc, fn, curr_idx+1, rConst, scorePenalty, max_skip-1)
        else:
            return maxResult


    # =================================================================
    # Scoring
    # =================================================================

    @staticmethod
    def recursiveScoreString(target_str:str, ltMatchList:Tuple, ltCombList:List[Tuple[int, int]]) -> Tuple[int, Tuple[bool]]:
        """Score strings and return highest recursive value"
            NOTE: Deprecated, separated scoring and matching
        """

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
        
    @staticmethod
    def scorePartialFuzzyString(target_str:str, ltMatchList:Tuple, idx:int) -> int:
        """
        NOTE: DEPRECATED, use scoreFuzzyString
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

    @staticmethod
    def scoreFuzzyString(target_str:str, targetMatchTuple:Iterable[bool], positiveOnly=False):
        """
        NOTE: Current scoring
        Given a string and boolean tuple, score the match
        Positive only will remove the UNMATCHED_LETTER penalty
        """
        separatorFlag:bool = True # start of string
        lastLetterMatch:bool = False
        matchedSinceSeparator:bool = False
        # firstMatch = False

        score:int = 0
        
        for idx, q_bool in enumerate(targetMatchTuple):
            
            if target_str[idx] in FuzzyMatch.SEPARATOR: # skip separators
                if lastLetterMatch and matchedSinceSeparator:
                    score += FuzzyMatch.Scoring.WORD_MATCH
                
                lastLetterMatch = False
                matchedSinceSeparator = True
                separatorFlag = True

            elif q_bool == True: # match
                if separatorFlag: # separator means beginning of word
                    score += FuzzyMatch.Scoring.LEAD_LETTER_MATCH
                else:
                    score += FuzzyMatch.Scoring.LETTER_MATCH
                
                if lastLetterMatch:
                    score += FuzzyMatch.Scoring.ADJACENCY_LETTER_MATCH

                if idx == 0:
                    score += FuzzyMatch.Scoring.FIRST_LETTER_MATCH
                
                lastLetterMatch = True
                separatorFlag = False
            else: # no-match
                if not positiveOnly:
                    score += FuzzyMatch.Scoring.LETTER_UNMATCH
                lastLetterMatch = False
                matchedSinceSeparator = False
                separatorFlag = False

        # end of string, add word bonus
        if lastLetterMatch and matchedSinceSeparator and not separatorFlag:
            score += FuzzyMatch.Scoring.WORD_MATCH

        return score

    @staticmethod
    def scoreSparseFuzzyString(target_str:str, matchIdxBool:Iterable[int], positiveOnly=False) -> int:
        """
        Score match by skipping between matched letters
        Given a string and match Tuple, return the score
        NOTE: Testing shows this is faster when len(match) < len(target_str)
        """

        lastVisitedMatchIdx:int = None # keep track of last_match_idx for adj bonus
        adjMatchBonus:int = 0 # ramping bonus for multiple matching letter
        matchIdxNum:int = 0 # Keep track of number while iterator is consumed

        score:int = 0 # final returned score
        wordTrackSet:BiMap[int, int] = BiMap()
        scoreTracker = []

        for match_idx in matchIdxBool:
            matchIdxNum += 1
            # Check independent scoring first (individual letter)
            if match_idx == 0:
                score += FuzzyMatch.Scoring.FIRST_LETTER_MATCH + FuzzyMatch.Scoring.LETTER_MATCH
                if FuzzyMatch.Scoring.DEBUG_FLAG:
                    scoreTracker.append((FuzzyMatch.Scoring.FIRST_LETTER_MATCH + FuzzyMatch.Scoring.LETTER_MATCH, 
                                     "first lt match + letter match"))
                wordTrackSet.setKeyValue(match_idx, match_idx)
            elif target_str[match_idx-1] in FuzzyMatch.SEPARATOR:
                score += FuzzyMatch.Scoring.LETTER_MATCH * 2 # NOTE: Review this, too strong
                if FuzzyMatch.Scoring.DEBUG_FLAG:
                    scoreTracker.append((FuzzyMatch.Scoring.LETTER_MATCH * 2, "lt match * 2 for last"))
                wordTrackSet.setKeyValue(match_idx, match_idx)
                adjMatchBonus = 0 # reset adj bonus
            else:
                score += FuzzyMatch.Scoring.LETTER_MATCH
                if FuzzyMatch.Scoring.DEBUG_FLAG:
                    scoreTracker.append((FuzzyMatch.Scoring.LETTER_MATCH, "lt match"))

                if lastVisitedMatchIdx == match_idx-1:
                    adjMatchBonus += FuzzyMatch.Scoring.ADJ_LETTER_MATCH_RAMP
                    score += FuzzyMatch.Scoring.ADJACENCY_LETTER_MATCH + adjMatchBonus
                    if FuzzyMatch.Scoring.DEBUG_FLAG:
                        scoreTracker.append((FuzzyMatch.Scoring.ADJACENCY_LETTER_MATCH + adjMatchBonus, 
                                         f"adj lt match + bonus {adjMatchBonus}"))
                    # Get the mapping and update the ending matched words
                    startLtLoc = wordTrackSet.getFromValue(match_idx-1)
                    if startLtLoc is not None:
                        wordTrackSet.setKeyValue(startLtLoc, match_idx)
                else:
                    adjMatchBonus = 0 # reset adj bonus
            
            lastVisitedMatchIdx = match_idx

        # NOTE: While spaces can be double-checked, using caching is too expensive
        # Now iterate over every word (key) in biMap
        for startLtLoc in wordTrackSet.keys():
            endLtLoc = wordTrackSet.getFromKey(startLtLoc)
            # NOTE: Start key is only created during LEAD/FIRST letter match, so we know its valid
            # only end-cap needs to be checked
            endWordBound = endLtLoc+1 == len(target_str) or target_str[endLtLoc+1] in FuzzyMatch.SEPARATOR
            if endWordBound: # Word is valid, add reward
                score += (endLtLoc - startLtLoc + 1) * FuzzyMatch.Scoring.WORD_MATCH_MULTIPLIER
                if FuzzyMatch.Scoring.DEBUG_FLAG:
                    scoreTracker.append((FuzzyMatch.Scoring.WORD_MATCH_MULTIPLIER * (endLtLoc - startLtLoc + 1), 
                                         f"word match mult * len {(endLtLoc - startLtLoc + 1)}"))

        # positiveOnly
        if not positiveOnly:
            numUnMatched = len(target_str) - matchIdxNum
            score += FuzzyMatch.Scoring.LETTER_UNMATCH * numUnMatched
            if FuzzyMatch.Scoring.DEBUG_FLAG:
                scoreTracker.append((FuzzyMatch.Scoring.LETTER_UNMATCH * numUnMatched, 
                                     f"unmatched * len {numUnMatched}"))
        
        if FuzzyMatch.Scoring.DEBUG_FLAG:
            scoreTracker.append((score, f"total"))
            # match_list = [(idx in list(matchIdxBool)) for idx in range(len(target_str))]
            FuzzyMatch.logger.warning(f"ScoreTracker for {target_str} \n {scoreTracker.__repr__()}")
        return score


    # ====================================================================
    # Util stuff
    # ====================================================================

    LetterLocRef = Dict[str, List[int]]
    LETTER_REF:Dict[str, LetterLocRef] = {}
    
    @staticmethod
    def createLetterLocationRef(input_str:str) -> LetterLocRef:
        "From an input string, get the locations of all characters"
        if input_str in FuzzyMatch.LETTER_REF:
            return FuzzyMatch.LETTER_REF[input_str]
        
        ltLoc:FuzzyMatch.LetterLocRef = {}
        for idx, lt in enumerate(input_str):
            if lt in FuzzyMatch.SEPARATOR:
                continue
            lt = lt.lower()
            ltLoc.setdefault(lt, []).append(idx)

        # for lt in ltLoc:
        #     ltLoc[lt] = tuple(ltLoc[lt])
        FuzzyMatch.LETTER_REF[input_str] = ltLoc
        return ltLoc

    @staticmethod
    def createWordList(input_str:str) -> List[str]:
        "From input string, break up word into list of characters by separator"

        wordList:List[List[str]] = [[]] # Slice each letter

        for idx, lt in enumerate(input_str):
            if lt in FuzzyMatch.SEPARATOR:
                if wordList[-1] != [] and idx != len(input_str)-1: # dont append if prev is empty or idx is end of word
                    wordList.append([])
                continue
            wordList[-1].append(lt.lower())

        # NOTE: Turn this into a nested Tuple?
        return [''.join(word) for word in wordList]

    @staticmethod
    def createMatchListFromLtSet(ltSparseSet:Set[int], wordLen:int) -> List[bool]:
        "Creates a match tuple from a sparse set"
        ltMatchTuple = [False]*wordLen
        for idx in ltSparseSet:
            ltMatchTuple[idx] = True
        return ltMatchTuple
        
    @staticmethod
    def sortWordListIntoBuckets(queryWordList:List[str]):
        "NOTE: Deprecated"

        bucketLtToId:Dict[str, int] = {}
        bucketIdToWord:Dict[int, List[str]] = {}
        bucketId = 0

        def paintWord(word, paintId):
            for lt in word:
                bucketLtToId[lt] = paintId

        for word in queryWordList:
            bucketId += 1
            paintId = bucketId
            
            for lt in word:
                if lt not in bucketLtToId or paintId == bucketLtToId[lt]:
                    bucketLtToId[lt] = paintId
                else:
                    paintId = bucketLtToId[lt] # grab overlap paint id
                    for lt in word:
                        if bucketLtToId.get(lt, None) and paintId != bucketLtToId[lt]:
                            paintOverId = bucketLtToId[lt]
                            
                            for nWord in bucketIdToWord.get(paintOverId, []):
                                if nWord == word:
                                    continue
                                paintWord(nWord, paintId)
                                bucketIdToWord[lt].append(nWord)
                            bucketIdToWord.pop(paintOverId, None)
                        bucketLtToId[lt] = paintId
                    break
            bucketIdToWord.setdefault(paintId, []).append(word)

        return bucketIdToWord

    @staticmethod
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

    @staticmethod
    def debugUpperLetter(text:str, matchList:List[bool]):
        "Helper function to see what letters matched"
        return ''.join([text[idx].upper() if matchListBool else text[idx].lower() 
                        for idx, matchListBool in enumerate(matchList) ])
        

    # ==========================================================================================
    # Generate possible combinations of overlap (in order)
    # ==========================================================================================

    @staticmethod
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

    @staticmethod
    def gen2Combination(indexIterable:Tuple[int], nullValue=-1) -> List[Tuple]:
        """
        Creates all combinations of 2 
        NOTE: Deprecated, genNextLowest yields in order 
        """
        combs = []
        for idx in range(len(indexIterable)):
            for idx2 in range(idx+1, len(indexIterable)):
                nList:List[int] = [-1] * len(indexIterable)
                nList[idx] = indexIterable[idx]
                nList[idx2] = indexIterable[idx2]
                combs.append(tuple(nList))
        return combs

    @staticmethod
    def allCombinationWordResult(wordResult:List[List[Any]], includeNegative=True) -> List[Tuple[int]]:
        """
        Helper function generates all combinations of words by idx
        includeNegative adds a -1 to every combination which acts as an empty space
        NOTE: Deprecated, genNextLowest yields instead (and in order)
        """
        allComb = [[]]
        for wordScores in wordResult:
            newComb = []
            start_idx = -1 if includeNegative else 0
            for scoreResultIdx in range(start_idx, len(wordScores)):
                for arr in allComb:
                    newComb.append(arr[:]+[scoreResultIdx])
            allComb = newComb
        return allComb

    @staticmethod
    def genNextLowestCombination(allWordResults:List[Iterable[Tuple[int, Any]]]):
        """
        Generator that yields the next lowest combination by score, assuming scores are sorted
        from highest to lowest
        assuming each word contains at least 1 value, including the worstResult value
        """

        def getScore(obj:Any) -> int:
            "Helper func so I can handle both Tuple & FuzzyResult"
            if isinstance(obj, FuzzyMatch.Result):
                return obj.score # Fz.Result.score
            else:
                return obj[0] # Tuple[int, Fz.Tuple]

        combIdxHeap = [] # Sorted by next highest value
        seenComb:set = set() # Tuple of seen values to skip repeats
        currCombArr:List[int] = [0 for wordScore in allWordResults]
        currScore:int = sum([getScore(wordScoreResult[0]) for wordScoreResult in allWordResults])
        
        heapq.heappush(combIdxHeap, (-currScore, currScore, currCombArr))

        while combIdxHeap: # Yield value on heap
            negaScore, currScore, currCombArr = heapq.heappop(combIdxHeap)
            yield (currScore, currCombArr)

            # Add new values to heap
            for wordIdx, combidx in enumerate(currCombArr):
                wordResults = allWordResults[wordIdx]

                if combidx != -1 and combidx+1 <= len(wordResults):
                    n_combArr = currCombArr[:]
                    n_combArr[wordIdx] = combidx+1 if combidx+1 < len(wordResults) else -1
                    if tuple(n_combArr) in seenComb:
                        continue
                    
                    n_score:int = 0
                    for w_idx, combidx in enumerate(n_combArr):
                        n_score += getScore(allWordResults[w_idx][combidx]) if combidx != -1 else 0
                    heapq.heappush(combIdxHeap, (-n_score, n_score, n_combArr))
                    seenComb.add(tuple(n_combArr))
            
        # heap is empty, iteration complete

    # ==========================================================================================
    # Overlap testing
    # ==========================================================

    @staticmethod
    def testMatchListOverlap(ltMatchListA:List[bool], ltMatchListB:List[bool]) -> bool:
        "Test letter overlap, return true if overlap exists"

        if len(ltMatchListA) != len(ltMatchListB):
            raise IndexError("Match List are not of same length")

        for lt_idx in range(min(len(ltMatchListA), len(ltMatchListB))):
            if ltMatchListA[lt_idx] and ltMatchListB[lt_idx]:
                return True
        
        return False

    @staticmethod
    def testSparseSetOverlap(ltSetA:Set[int], ltSetB:Set[int]) -> bool:
        "Test letter idx overlap, return True if overlap exists"
        ltSets = (ltSetA, ltSetB) 
        smallSet, largeSet = ltSets[0], ltSets[1] if len(ltSets[0]) > len(ltSets[1]) else ltSets[1], ltSets[0]
        
        for setEl in smallSet:
            if setEl in largeSet:
                return True
        return False
    
    @staticmethod
    def testBinOverlap(ltBinA:int, ltBinB:int) -> bool:
        "Test binary overlap, return true if overlap exists"

        andProduct:int = (ltBinA & ltBinB)
        return andProduct != 0

    @staticmethod
    def convertMatchListToBinary(ltMatchList:Iterable[bool]) -> int:
        "Convert bools to int"

        num = 0
        convertBoolToInt = {True:1, False:0}
        for idx, b_val in enumerate(ltMatchList):
            num += convertBoolToInt[b_val] << len(ltMatchList) - idx
        return num

    # ==========================================================================================
    # Merging data
    # ==========================================================

    @staticmethod
    def mergeMatchTuples(tupleList:List[Tuple[bool]]) -> Tuple[bool]:

        # TODO: Check all lists are same size
        finalList:List[bool] = [False] * len(tupleList[0])
        for idx in range(len(tupleList[0])):
            bool_value = False
            for matchTuple in tupleList:
                bool_value |= matchTuple[idx]
            finalList[idx] = bool_value

        return tuple(finalList)

    @staticmethod
    def mergeMatchTupleWOverlap(ltMatchListA:Iterable[bool], ltMatchListB:Iterable[bool]) -> Tuple[Tuple[bool], int]:
        """
        This combines 2 lists, and if there's an overlap returns the idx it occurred at.
        If idx is -1, overlap did not occur.
        If idx > -1,  overlap occurred and mergedList is None
        """
        
        finalList:List[bool] = [False] * len(ltMatchListA)
        for idx in range(len(finalList)):
            if ltMatchListA[idx] and ltMatchListB[idx]: # overlap, quit
                return None, idx
            else:
                finalList[idx] = ltMatchListA[idx] or ltMatchListB[idx]
        
        return tuple(finalList), -1

    @staticmethod
    def mergeSetsWOverlap(ltSetA:FrozenSet[int], ltSetB:FrozenSet[int]) -> Tuple[FrozenSet[int], int]:
        """
        Combines 2 sets, returns an overlap if an idx position
        """

        finalSet:Set[int] = set(ltSetA)
        for setEl in ltSetB:
            if setEl in finalSet:
                return None, setEl
            finalSet.add(setEl)

        return finalSet, -1

    @staticmethod
    def linearMergeSets(allLtSets:List[FrozenSet[int]], falseCache:Dict[FrozenSet[int], Tuple[Set, bool]], debug:"FuzzyMatch.Debug"):
        """
        Iterative merge of multiple letter sets
        Returns the set
        """
        if len(allLtSets) <= 1:
            return allLtSets[0], True

        # Check for overall overlap set duplicate, if yes quit
        keyFzSet:FrozenSet = frozenset(allLtSets)
        if len(keyFzSet) < len(allLtSets):
            debug.setChecked += 1
            return (None, False)

        for falseFzSet in falseCache:
            if falseFzSet.issubset(keyFzSet):
                debug.partialChecked += 1
                return (None, False)

        
        # init value
        mergeIdx:int = 1
        overlapIdx:int
        lrgMergedSet:FrozenSet
        lrgKeyFzSet:FrozenSet = frozenset(allLtSets[:mergeIdx+1])
        lrgMergedSet, overlapIdx = FuzzyMatch.mergeSetsWOverlap(*allLtSets[:mergeIdx+1])
        lrgBool:bool = overlapIdx < 0
        
        mergeIdx += 1

        while lrgBool and mergeIdx < len(allLtSets): # continue loop until end or False
            lrgKeyFzSet = frozenset([lrgKeyFzSet, allLtSets[mergeIdx]])
            lrgMergedSet, overlapIdx = FuzzyMatch.mergeSetsWOverlap(lrgMergedSet, allLtSets[mergeIdx])
            lrgBool = overlapIdx < 0
            mergeIdx += 1
        
        if lrgBool == False: # Determine set and save
            overlapSetA = allLtSets[mergeIdx-1] # last one added
            for idx in range(0, mergeIdx-1):
                if overlapIdx in allLtSets[idx]:
                    falseCache[frozenset([overlapSetA, allLtSets[idx]])] = (None, False)

        return lrgMergedSet, lrgBool

    @staticmethod
    def linearMergeBin(allFzOverlapList:List["FuzzyMatch.Overlap"], debug) -> Tuple["FuzzyMatch.Overlap", bool]:
        """
        Merge binary overlaps into a single binary overlap.
        Does not attempt to find the overlap position.
        """

        if len(allFzOverlapList) == 1:
            return allFzOverlapList[0], True
        
        # NOTE: No point doing set/cache checks, arthimetic is very fast

        init_overlap:FuzzyMatch.Overlap = allFzOverlapList[0]
        for i in range(1, len(allFzOverlapList)):
            n_overlap = allFzOverlapList[i]
            init_overlap, noOverlapBool = init_overlap.mergeWOverlap(n_overlap)
            if not noOverlapBool:
                return (None, False)
            
        return (init_overlap, True)