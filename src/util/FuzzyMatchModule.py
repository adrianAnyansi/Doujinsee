# Fuzzy Match has its own class now

import heapq
import itertools
import logging
from functools import reduce
from typing import FrozenSet, Iterable, Set, Tuple, List, Union, Dict, Any, Callable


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



FMlogger = logging.getLogger('FuzzyMatch')
class FuzzyMatch(object):

    SEPARATOR = set([' ', '-', '_', '|']) # NOTE: Apparently theres an algo thats faster for this?
    
    MAX_COMB_CHECK = 1000

    class Scoring(object):
        LETTER_MATCH = 4            # default
        LEAD_LETTER_MATCH = 8       # first letter of word
        FIRST_LETTER_MATCH = 6      # first letter (all). 
        LETTER_UNMATCH = -1         # unmatched letter
        ADJACENCY_LETTER_MATCH = 7  # previous letter matched
        WORD_MATCH = 12             # entire word match

        MAX_WORST_SCORE = -9999     # Placeholder for comparisons

    class FuzzyResult(object):
        """
        The result of a fuzzyMatch, including score and matchList
        Currently including target_str. You should already have access during scoring so it seems redundant
        """

        def __init__(self, target_str:str, ltMatchTuple:Tuple[bool]) -> None:
            self.target_str = target_str
            self.ltMatchTuple = ltMatchTuple
            self.binaryRepr = None # binary representation of overlap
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
            
    class Debug(object):
        def __init__(self) -> None:
            self.numChecked:int = 0
            self.cacheChecked:int = 0
            self.setChecked:int = 0
            self.partialChecked:int = 0
            self.inferAdd:int = 0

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

    def fuzzyMatchWordSet(query_str:str, target_str:str, minScore:int=-9999) -> FuzzyResult:
        """
        Optimized version of fuzzyMatcher but changing things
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
            for lt in [word[0]]:
            # lt = word[0]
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
            return FuzzyMatch.FuzzyResult(target_str, worstMatchTuple).calcScore()
        elif len(allQueryWordResults) <= 1:
            matchTuple = FuzzyMatch.createMatchListFromLtSet(allQueryWordResults[0][0][1], len(target_str))
            return FuzzyMatch.FuzzyResult(target_str, matchTuple).calcScore()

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
        return FuzzyMatch.FuzzyResult(target_str, worstMatchTuple).calcScore()

    def fuzzyMatcherWordRestricted(query_str:str, target_str:str) -> Tuple[int, Tuple[bool]]:
        """
        This takes a query_str, will return score based on how well target_str matches
        See Scoring for the scoring breakdown
        NOTE: Deprecated, did much testing to figure out the fastest overlap check
                Lessons learned were moved into fuzzyMatch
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
            return FuzzyMatch.FuzzyResult(target_str, worstMatchTuple).calcScore()
        elif len(allQueryWordResults) <= 1: # If only one word, return best result
            return FuzzyMatch.FuzzyResult(target_str, allQueryWordResults[0][0][1]).calcScore()
        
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
        return FuzzyMatch.FuzzyResult(target_str, highestResult[1]).calcScore() # calc true score


    # =================================================================
    # Letter finding
    # =================================================================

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
        if not currResult: 
            return FuzzyMatch.rSubWordScoreRestrict(
                target_str, queryLetterLoc, ltIdxSet, anchor_idx, word, lt_idx+1, max_skip-1)
        else:
            return currResult

    def rSubWordScore(target_str:str, queryLetterLoc:Dict[str, List[int]], ltMatchTuple:Tuple[bool], anchor_idx:int, word:List[str], lt_idx:int) -> "FuzzyMatch.FuzzyResult":
        """
        Given that the first letter has been chosen, based on the anchor
        match a letter close to that location and continue til the end
        recursively determining the best score based on each branch
        NOTE: Deprecated, similar but order version of rSubWordScore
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

    # =================================================================
    # Scoring
    # =================================================================

    def recursiveScoreString(target_str:str, ltMatchList:Tuple, ltCombList:List[Tuple[int, int]]) -> Tuple[int, Tuple[bool]]:
        """Score strings and return highest recursive value"
            NOTE: Deprecated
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

    # ====================================================================
    # Util stuff
    # ====================================================================

    
    def createLetterLocationRef(input_str:str) -> Dict[str, List[int]]:
        "From an input string, get the locations of all characters"
        ltLoc:Dict[str, List[int]] = {}
        for idx, lt in enumerate(input_str):
            if lt in FuzzyMatch.SEPARATOR:
                continue
            lt = lt.lower()
            ltLoc.setdefault(lt, [])
            ltLoc[lt].append(idx)

        return ltLoc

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

    def createMatchListFromLtSet(ltSparseSet:Set[int], wordLen:int) -> List[bool]:
        "Creates a match tuple from a sparse set"
        ltMatchTuple = [False]*wordLen
        for idx in ltSparseSet:
            ltMatchTuple[idx] = True
        return ltMatchTuple
        
    def sortWordListIntoBuckets(queryWordList:List[str]):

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
        

    # ==========================================================================================
    # Generate possible combinations of overlap (in order)
    # ==========================================================================================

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

    def allCombinationWordResult(wordResult:List[List[Any]], includeNegative=True) -> List[Tuple[int]]:
        """
        Helper function generates all combinations of words by idx
        includeNegative adds a -1 to every combination which acts as an empty space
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
            if combIdxHeap: # Yield value on heap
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
                        
                        n_score = 0
                        for w_idx, combidx in enumerate(n_combArr):
                            n_score += allWordResults[w_idx][combidx][0] if combidx != -1 else 0
                        heapq.heappush(combIdxHeap, (-n_score, n_score, n_combArr))
                        seenComb.add(tuple(n_combArr))
            else:   # heap is empty, iteration complete
                return 

    # ==========================================================================================
    # Overlap testing
    # ==========================================================

    def testMatchListOverlap(ltMatchListA:List[bool], ltMatchListB:List[bool]) -> bool:
        "Test letter overlap, return true if overlap exists"

        if len(ltMatchListA) != len(ltMatchListB):
            raise IndexError("Match List are not of same length")

        for lt_idx in range(min(len(ltMatchListA), len(ltMatchListB))):
            if ltMatchListA[lt_idx] and ltMatchListB[lt_idx]:
                return True
        
        return False

    def testSparseSetOverlap(ltSetA:Set[int], ltSetB:Set[int]) -> bool:
        "Test letter idx overlap, return True if overlap exists"
        ltSets = (ltSetA, ltSetB) 
        smallSet, largeSet = ltSets[0], ltSets[1] if len(ltSets[0]) > len(ltSets[1]) else ltSets[1], ltSets[0]
        
        for setEl in smallSet:
            if setEl in largeSet:
                return True
        return False
    
    def testBinOverlap(ltBinA:int, ltBinB:int) -> bool:
        "Test binary overlap, return true if overlap exists"

        andProduct:int = (ltBinA & ltBinB)
        return andProduct != 0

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

    def mergeMatchTuples(tupleList:List[Tuple[bool]]) -> Tuple[bool]:

        # TODO: Check all lists are same size
        finalList:List[bool] = [False] * len(tupleList[0])
        for idx in range(len(tupleList[0])):
            bool_value = False
            for matchTuple in tupleList:
                bool_value |= matchTuple[idx]
            finalList[idx] = bool_value

        return tuple(finalList)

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


    def linearMergeSets(allLtSets:List[FrozenSet[int]], falseCache:Dict[FrozenSet[int], Tuple[Set, bool]], debug:"FuzzyMatch.Debug"):
        """
        Iterative merge of multiple letter sets
        Returns the set
        """
        if len(allLtSets) <= 1:
            return allLtSets[0], True

        keyFzSet:FrozenSet = frozenset(allLtSets)
        if len(keyFzSet) < len(allLtSets):
            debug.setChecked += 1
            return (None, False)

        for falseFzSet in falseCache:
            if falseFzSet.issubset(keyFzSet): # NOTE: Manual check is faster*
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

        
    
            