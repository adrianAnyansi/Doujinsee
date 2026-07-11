import unittest

from random import randint, random, shuffle
from random import choice as randchoice
import logging
from pathlib import Path
from typing import List, Tuple, Set
import json
from line_profiler import profile
from pprint import pprint

import sys
import os.path as os_path
sys.path.append(os_path.dirname(os_path.dirname(os_path.dirname(__file__))))

from dds_utils import genRandomStr
from util.FuzzyMatchModule import FuzzyMatch

unittestLogger = logging.getLogger(__name__)

class FuzzyUnitTest(unittest.TestCase):
    """
    Testing FuzzyMatch Code and implementation
    """

    def test_1_SeparatorPerformance(self):
        """
        Test performance of finding random letter in a iterable
        ## Result: Set is 10% faster in this case
        """

        setRepr = FuzzyMatch.SEPARATOR
        arrRepr = tuple(setRepr)

        for i in range(1_000_000):
            lt = randchoice(arrRepr)
            # boolVal = lt in arrRepr
            boolVal = lt in setRepr


    def test_2_WordBonus(self):
        """
        Ensure that matching big words matches score better than small little words
        """

        curr_word_len = 2
        test_len_end = 12

        def buildComb(maxWordLen, currArr:List[int]=[], arrComb:List[int]=[]):
            if maxWordLen == 0:
                arrComb.append(currArr)
                return arrComb
            
            for iter in reversed(range(1, maxWordLen+1)):
                if currArr and iter > currArr[-1]:
                    continue
                # print(f'iter : {iter} and currArr: {currArr}')
                duplArr = currArr.copy()
                duplArr.append(iter)
                buildComb(maxWordLen-iter, duplArr, arrComb)

        for word_len in range(curr_word_len, test_len_end):
            word_overlap:List[FuzzyMatch.Result] = []
            allCombin = []
            buildComb(word_len, [], allCombin)

            for combList in allCombin:
                out_list = []
                boolTuple = []
                binNum = 0
                for len in combList:
                    out_list.append('a'*len)
                    if boolTuple: boolTuple.append(False)
                    boolTuple
                    binNum = (binNum << (len+1)) + ((2**len)-1)

                # build overlap
                out_str = ' '.join(out_list)
                overlap = FuzzyMatch.Overlap(out_str, overlapBin=binNum)
                # list(overlap)
                word_overlap.append(FuzzyMatch.Result(out_str, binRepr=overlap))
                word_overlap[-1].calcScore()
                # word_overlap[-1].score = FuzzyMatch.scoreSparseFuzzyString(out_str, overlap.__idx_iter__())
                # print(f'Added tuple {word_overlap[-1][0]} {word_overlap[-1][1]:b}')

            word_overlap.sort(reverse=True)
            pprint(word_overlap)
            
    def test_3_OverlapTesting(self):
        """
        Test binary overlap and ensure that internals work correctly
        """

        # Test individual digit setter
        fz3 = FuzzyMatch.Overlap('a')
        self.assertListEqual(list(fz3), [False])
        fz3.setDigit(0, True)
        self.assertEqual(fz3.getBool(0), True)
        self.assertEqual(fz3.bin, 0b1)
        self.assertListEqual(list(fz3), [True])
        fz3.setDigit(0, False)
        self.assertListEqual(list(fz3), [False])

        
        # Test bigger setters
        fzN = FuzzyMatch.Overlap('012345')
        tupleBool = [True, False, True, True, False, True]
        binNum = 0b101101

        fzN.setFromTuple(tupleBool)
        self.assertListEqual(list(fzN), tupleBool)
        fzN.setBinary(0)
        self.assertEqual(list(fzN), [False]*6)
        fzN.setBinary(binNum)
        self.assertListEqual(list(fzN), tupleBool)
        self.assertEqual(fzN.bin, binNum)

        # Test copy constructor
        fzNCopy = fzN.copy()
        self.assertNotEqual(fzNCopy, fzN)
        self.assertEqual(list(fzNCopy), list(fzN))
        
        # Test other sets
        test_string = "blah whatever here's some text"
        
        fz = FuzzyMatch.Overlap(test_string)
        fz.setDigit(len(test_string)-1, True)
        self.assertEqual(fz.bin, 0b1)

        fz2 = FuzzyMatch.Overlap(test_string)
        fz2.setDigit(0, True)
        self.assertEqual(fz2.bin, 0b1 << (len(test_string)-1))

        # Test merge
        overlap_1 = FuzzyMatch.Overlap('aaaa', 0b0100)
        overlap_2 = FuzzyMatch.Overlap('aaaa', 0b1001)

        self.assertEqual((overlap_1 + overlap_2).bin, 0b1101)
        overlap_2.bin = 0b0101
        self.assertEqual((overlap_1 + overlap_2).bin, 0b0101)
        overlap_2.bin = 0b1101
        self.assertEqual((overlap_1 + overlap_2).bin, 0b1101)

        overlap_2.bin = 0b1101
        overMerge, noOverlapBool = overlap_1.mergeWOverlap(overlap_2)
        self.assertEqual((overMerge.bin, noOverlapBool), (0b1101, False))
        overlap_2.bin = 0b1000
        overMerge, noOverlapBool = overlap_1.mergeWOverlap(overlap_2)
        self.assertEqual((overMerge.bin, noOverlapBool), (0b1100, True))

    # @unittest.skip("Disable while testing other stuff")
    def test_12_1_fuzzyMatchOverlap(self):
        "Testing the fuzzy match performance"
        
        # NOTE: Binary testing
        # Binary version ended up being slower due to multiple number conversions
        # Also lining up binary and inverting/masking it gave me more trouble
        # If I rewrite the matchList to use binary it may be faster, it will certainly making copying easier
        # But its a lot of work and I don't need the perf right now
        
        booldict = [True, False]

        for i in range(100_000):
            # Funny enough, the listcompr does the most time by far
            wordLen = randint(0,40)
            testOverlapA = [random() > 0.5 for n in range(wordLen)]
            testOverlapB =  [random() > 0.5 for n in range(wordLen)]
            testBinA = FuzzyMatch.convertMatchListToBinary(testOverlapA)
            testBinB = FuzzyMatch.convertMatchListToBinary(testOverlapB)

            # NOTE: Binary is a x10 perf, but its not significant
            # However the gains for mergeTuples and generate 2 combinations will be huge
            boolTest = FuzzyMatch.testMatchListOverlap(testOverlapA, testOverlapB)
            binTest =  FuzzyMatch.testBinOverlap(testBinA, testBinB)
            self.assertEqual(boolTest, binTest)

            def toSparse(boolList):
                return set([idx for idx, val in enumerate(boolList) if val == True])
            testSparseA, testSparseB = toSparse(testOverlapA), toSparse(testOverlapB)

            def testSparse(setA:Set, setB:Set):
                for setEl in setA:
                    if setEl in setB:
                        return True
                return False

            sparseTest = testSparse(testSparseA, testSparseB)

            self.assertEqual(sparseTest, boolTest)

    @unittest.skip("Partial Score is deprecated")
    def test_12_2_fuzzyMatchPartialScore(self):

        # NOTE: Partial score has been deprecated for positive Score
        # Hard to make a positive score tester but *shrug*
        def rScoreProof(target_str:str, ltMatchList:List[bool]):
            nScore = FuzzyMatch.scoreFuzzyString(target_str, ltMatchList)
            for idx, b_val in enumerate(ltMatchList):
                if not b_val:
                    n_matchList = ltMatchList[:]
                    n_matchList[idx] = True
                    trueScore = rScoreProof(target_str, n_matchList)
                    partialScore = FuzzyMatch.scorePartialFuzzyString(target_str, ltMatchList, idx)
                    self.assertEqual(trueScore, nScore+partialScore)
            return nScore
        
        wordLen = 10
        randomStr = genRandomStr(wordLen)
        ltMatchList = [randchoice([True, False]) for n in range(wordLen)]
        rScoreProof(randomStr, ltMatchList)

    @unittest.skip("Generator is superior")
    def test_12_5_allCombGenerator(self):
        "Testing generator & 2 combination speeds"

        # NOTE: Performance testing on non-recursive creation
        # Didnt even need to test, it was obvious because every recurse re-iterated to find null values
        # Did not change typical case but helped a lot in worst case

        # for i in range(100):
        #     bigArr = [randint(1,10) for n in range(randint(5,15))]
        #     comb = set(FuzzyMatch.gen2Combination(bigArr))
        #     comb2 = set(FuzzyMatch.generate2CombinationsRecurse(bigArr))
        #     self.assertEqual(comb, comb2)

        booldict = [True, False]
        wordRange = range(3) # I like my tests to complete within the millenia

        # NOTE: Testing the all combination return
        totalCombResult = 0
        for i in range(100):
            wordResult:List[List[Tuple[int, Tuple[bool]]]] = []
            for w in wordRange:
                ltNum:int = randint(1,15)
                wordScoreResult:List[Tuple[int, Tuple[bool]]] = [ 
                    (randint(0, 50), [random() > 0.5 for n in range(ltNum)] ) 
                        for wordMatches in range(randint(1,10))]
                wordScoreResult.sort(key=lambda wordScore: wordScore[0], reverse=True)
                wordResult.append(wordScoreResult)
            
            # Once done, generate all combinations (but ordered)
            allComb = FuzzyMatch.allCombinationWordResult(wordResult, includeNegative=True)
            allCombSet = set([tuple(comb) for comb in allComb])

            allCombGen = list(FuzzyMatch.genNextLowestCombination(wordResult))
            allCombGenSet = set([tuple(combResult[1]) for combResult in allCombGen])

            self.assertSetEqual(allCombSet, allCombGenSet)

            for idx in range(len(allCombGen)): # Make sure score is ordered
                if idx == 0:
                    continue
                self.assertTrue(allCombGen[idx][0] <= allCombGen[idx-1][0])
            totalCombResult += len(allComb)*2
        print(f"Generated {totalCombResult} combinations for the generation test")

    def test_12_6_fuzzyUtils(self):
        "Test some extra fuzzy logic here"

        query = 'tropical mother & daughter'
        queryList = FuzzyMatch.createWordList(query)
        buckets = FuzzyMatch.sortWordListIntoBuckets(queryList)

        # TODO: Incomplete testing
        # self.assertSequenceEqual([])
        # print(buckets)
    
    @unittest.skip("Turning off FuzzyMatch for now")
    def test_13_fuzzyMatchPerformance(self):
        "Test actual fuzzy match instead of just utilities"

        testList = [
            "UUUUUUUUUU",
            "Shikabane Hime: Aka | Corpse Princess: Aka",
            "Attack on Titan: Crimson Bow and Arrow",
            "Code Geass - Colors"
            "Nichijou | My Ordinary Life - Hyadain no Kakakata Kataomoi",
            "Phi Brain Kami no Puzzle Book 13"
            "Naruto Shippuuden | Toumei Datta Sekai"
            "Jujutsu Kaisen - Kaikai Kitan",
            "Miss Kobayashi's Dragon Maid S | Ai no Supreme!",
            "Dr.STONE   Ohaiyo Sekai!   Good Morning World!",
            "Kimetsu no Yaiba: Kenshi Mura - Demon Slayer | Kizuna no Kiseki",
            "Ueki no Housoku - The Law of Ueki",
            "AYAYA 30 Hour Compilation",
            "Watashi no na wa “Kirayoshikage” nenrei 33-sai jitaku wa moriōchō hokutō-bu no bessō chitai ni ari.",
            "[Kohei Horikoshi] Boku no Hero Academia - Tankobon 4",
            "Boku no Hero Akademia The Movie Futari no Eiyu",
            "JoJo no Kimyou na Bouken Part 4: Diamond wa Kudakenai",
            "Nanatsu no Taizai: Imashime no Fukkatsu",
            "Saiki Kusuo no Ψ-nan: Kanketsu-hen",
            "Karakai Jouzu no Takagi-san 3",
            "Hunter x Hunter: Greed Island",
            "Deadman Wonderland: Akai Knife Tsukai",
            "Ansatsu Kyoushitsu: Deai no Jikan",
            "Konjiki no Gash Bell!!"
        ]
        
        testquery = 'demon slayer'
        testquery2 = 'watashi kira'
        testquery3 = 'na na na tsu'
        testquery3_5 = 'stone land'

        # EDGE CASES
        testquery4 = 'n n n n n n' # BAD OVERLAP CASE
        testquery5 = 'a b c d e f g h i j k l m n o p q r s t u v w x y z' # WORST NO OVERLAP CASE
        testquery6 = 'a b c d e f g h i j k l m n no o p q r s t u v w x y z' # WORST COMB test case*
        testquery7 = 'na ni nu ne no n'
        testquery8 = 'thisisaverylonginputstringthatwillsearchalot'
        
        # The impossible one
        testquery9 = 'a b c d e f g h i j k l m n o p q r s t u v w x y z a b c d e f g h i j k l m n o p q r s t u v w x y z' 


        # score, matchList = FuzzyMatch.fuzzyMatcherWordRestricted(testquery2, testList[0])
        # print(f"WScore: {score}, query: {testquery2}, matchStr: {FuzzyMatch.highlightLetter(testList[0], matchList)}")

        def testFuzzyMatch(query_str:str, targetList:List[str]):
            if wordFunc == 0:
                testWordAll:List[FuzzyMatch.Result] = [FuzzyMatch.fuzzyMatchWordSet(query_str, sent) for sent in targetList]
            elif wordFunc == 1:
                testWordAll:List[FuzzyMatch.Result] = [FuzzyMatch.fuzzyMatcherWordRestricted(query_str, sent) for sent in targetList]
            elif wordFunc == 2:
                testWordAll:List[FuzzyMatch.Result] = [FuzzyMatch.fuzzyMatchWordBin(query_str, sent) for sent in targetList]
            elif wordFunc == 3:
                testWordAll:List[FuzzyMatch.Result] = FuzzyMatch.Eval(query_str, targetList)
            
            testWordAll.sort(reverse=True, key=lambda fzr: fzr.score)
            for fuzzyResult in testWordAll:
                
                print(f"Score: {fuzzyResult.score:4.1f}, {fuzzyResult.sortPenalty:1.2f} query: {query_str}, matchStr: {FuzzyMatch.debugUpperLetter(fuzzyResult.target_str, fuzzyResult.lt_iter)}")
            print(f"")
        
        wordFunc = 2
        fuzzyMatchType = [
            'wordSet',
            'wordRestricted',
            'wordBin',
            'wordBin+Eval'
        ]
        print(f"Testing {fuzzyMatchType[wordFunc]} method")

        # Simple
        testFuzzyMatch(testquery, testList)
        testFuzzyMatch(testquery2, testList)
        testFuzzyMatch(testquery3, testList)
        testFuzzyMatch(testquery3_5, testList)
        
        # Note wordSet is much faster in overlap cases
        # testFuzzyMatch(testquery4, testList)    # Small overlap case
        # testFuzzyMatch(testquery5, testList)    # Large no overlap
        # # testFuzzyMatch(testquery6, testList)  # Large with 1 overlap

        # testFuzzyMatch(testquery7, testList)    # lots of overlap with simple* words

        testFuzzyMatch(testquery8, testList)    # very long string


        testFuzzyMatch('wes', ['sweaty', 'western'])


    # @unittest.skip("Performance")
    def test_13_5_fuzzyMatchRealPerf(self):
        "Test with db data"

        json_str = open(Path("./test/fuzzy_test_data.json"), mode='r', encoding='utf8').read()
        testList = json.loads(json_str) # around 1500 short words to search
        LIST_LIMIT = 2_000
        # testList = shuffleReturn(testList)[:LIST_LIMIT]
        # testList = testList[:LIST_LIMIT]
        
        print(f"testList is {len(testList)}")

        testquery = 'asa'

        query_str = testquery
        # testWordAll:List[FuzzyMatch.Result] = [FuzzyMatch.EvalSingle(query_str, target_str)
        #         for _idx, target_str in enumerate(testList)]
        # testWordAll.sort(key=lambda sResult: sResult.score, reverse=True)
            
        for i in range(10):
            testWordAll:List[FuzzyMatch.Result] = FuzzyMatch.Eval(query_str, testList)
            scoredResults = [(result, idx) for idx, result in enumerate(testWordAll)]
            scoredResults.sort(key=lambda sResult: sResult[0].score, reverse=True)
        testWordAll.sort(reverse=True, key=lambda fzr: fzr.score)

        for fuzzyResult in testWordAll[:100]:
            print(f"Score: {fuzzyResult.score:4.1f}, {fuzzyResult.sortPenalty:1.2f} query: {query_str}, matchStr: {FuzzyMatch.debugUpperLetter(fuzzyResult.target_str, fuzzyResult.lt_iter)}")
        # print(f"End Test")

    def createRandomOverlap(self, target_str:str) -> FuzzyMatch.Overlap:
        "Helper function for random func"
        
        binOverlap = FuzzyMatch.Overlap(target_str)

        for idx in range(len(target_str)):
            boolVal = (randint(0,1) == 1)
            if boolVal:
                binOverlap.setDigit(idx)
        
        return binOverlap

    @unittest.skip("Not testing")
    def test_14_iteratorTesting(self):
        "Test iterators for scoring"

        target_str = "I am a long fuzzy wuzzy string"

        binOverlap = FuzzyMatch.Overlap(target_str)
        binIndexList:List[int] = []
        binBoolList:List[bool] = []

        for idx in range(len(target_str)):
            boolVal = (randint(0,1) == 1)
            binBoolList.append(boolVal)
            if boolVal:
                binOverlap.setDigit(idx)
                binIndexList.append(idx)
        
        idxList = list(binOverlap.__idx_iter__())
        boolList = list(binOverlap.__iter__())

        print(f"Bool output is {binOverlap.bin:0b}")
        self.assertListEqual(idxList, binIndexList)
        self.assertListEqual(boolList, binBoolList)

        overlapFromBin = FuzzyMatch.Overlap(target_str, overlapBin=binOverlap.bin)
        self.assertEqual(overlapFromBin.bin, binOverlap.bin)
        self.assertListEqual(list(overlapFromBin.__iter__()), binBoolList)
        self.assertListEqual(list(overlapFromBin.__idx_iter__()), binIndexList)
        
    @profile
    @unittest.skip("Disable")
    def test_15_scoreQuick(self):
        """
        Performance testing the scoring mechanicism of FuzzyMatch

        NOTE: Testing shows scoreSparse is faster for smaller matches
        But probably gotta chart that for really perf checking
        """

        target_str = "Ok this title is super long and dumb, only a light novel would explain the plot in detail cause Japanese characters are short"
        target_str2 = "But the sequel is even longer, and like holy crap why did I do this, what is conveyed in these words that interested the catching eye"
        # target_str = "Short title hinting a theme"

        str_word = FuzzyMatch.createLetterLocationRef(target_str)

        
        # rnd_overlap = self.createRandomOverlap(target_str)
        # rnd_overlap = FuzzyMatch.Overlap(target_str, 0b01010101010110110)
        m_digit = str_word['t'][0]
        rnd_overlap = FuzzyMatch.Overlap(target_str)
        rnd_overlap.setDigit(m_digit)
        
        # query_str = "title"
        query_str = "r long and dumb, only a light novel would explain"
        
        rnd_result = FuzzyMatch.fuzzyMatchWordBin(query_str, target_str)
        best_overlap = rnd_result.lt_iter

        # rnd_result = FuzzyMatch.Result(target_str, rnd_overlap)

        SCORE_TYPE = 1

        for i in range(10_000):
            if SCORE_TYPE == 0:
                FuzzyMatch.scoreFuzzyString(target_str, best_overlap.__iter__())
                # rnd_result.calcScore()
            elif SCORE_TYPE == 1:
                rnd_result.score = FuzzyMatch.scoreSparseFuzzyString(target_str, best_overlap.__idx_iter__())

        # unittestLogger.info("hi")
        print(f"Score result was {rnd_result}")

    def test_16_unmatchScoring(self):
        """
        Ensure unmatched letter is working correctly
        """

        t1 = "gaping maw"
        t2 = "maw"

        test_str = "maw"

        scores = FuzzyMatch.Eval(test_str, [t1, t2])
        # maw should outscore because of unmatched letter difference
        self.assertGreater(scores[1], scores[0])
        
if __name__ == '__main__':
    unittest.main()