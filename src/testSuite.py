import unittest, re, yaml
from dds_utils import *
from ui.ShelfModule import *
from data.ComicFileSystem import *
from data.DatabaseModules import *
from util.FuzzyMatchModule import *
from data.Read7ZipModule import *
from data.TorrentFileModule import *
from random import randint, random, shuffle
from random import choice as randchoice

ascii_chars = [chr(i) for i in range(65,94)]


unittestLogger = logging.getLogger(__name__)


def shuffleReturn(seq) -> List:
    shuffle(seq)
    return seq

class UtilsMethodTest(unittest.TestCase):
    """
    Test stuff so I have piece of mind
    """
    
    class FakePath(object):
        def __init__(self, dir:bool):
            self.dirValue = dir

        def is_dir(self):
            return self.dirValue

    @unittest.skip('Using Path lib instead')
    def test_01_fileExtension(self):
        FILENAME = "blahblah.py"
        CAPITAL_FILENAME = "BLAGHBLAGH.PY"
        DOT_FILENAME = "BLUE.BLUE.py"
        FOLDERNAME = r"BLONDBLOND\\"
        FILE_EXT = "py"

        self.assertEqual(getFileExtension(FILENAME), FILE_EXT)
        self.assertEqual(getFileExtension(CAPITAL_FILENAME), FILE_EXT)
        self.assertEqual(getFileExtension(DOT_FILENAME), FILE_EXT)
        self.assertEqual(getFileExtension(FOLDERNAME, throwError=False), None)

    def test_02_LinkedListCreation(self):
        "Test Linked List Creation"
        startList = [1,2,3,4,5,6,7,8,9]
        node = CreateLinkedList(startList)
        nodeCircle = CreateLinkedList(startList, circular=True)
        
        # Manual creation of the node list is just reimplementing createLinkedList
        
        for nodeValue in startList:
            self.assertEqual(node.val, nodeValue)
            self.assertEqual(nodeCircle.val, nodeValue)
            node = node.next
            nodeCircle = nodeCircle.next
        
        self.assertEqual(nodeCircle.val, startList[0], msg="Circular nodelist")

    def test_03_LinkedListGetItem(self):
        "Test Linked List GetItem"
        startList = [1,2,3,4,5,6,7,8,9]
        node = CreateLinkedList(startList)
        nodeCircle = CreateLinkedList(startList, circular=True)

        for idx in range(len(startList)):
            self.assertEqual(node[idx].val, startList[idx])
            self.assertEqual(nodeCircle[idx].val, startList[idx])

        # Test reverse getitem
        for idx in range(len(startList)):
            self.assertEqual(node[-idx].val, startList[-idx])
            self.assertEqual(nodeCircle[-idx].val, startList[-idx])

        # Backwards iteration for circular list over the length of the list
        self.assertEqual(nodeCircle[-len(startList)].val, startList[0])
        self.assertEqual(nodeCircle[-len(startList)-1].val, startList[0-1])

        for idx in range(-len(startList)*2, len(startList)):
            normVal = negativeIndex(idx, len(startList))
            self.assertEqual(nodeCircle[idx].val, startList[normVal])

    def test_04_LinkedListIteration(self):
        "Test Linked List Iterators"

        startList = [1,2,3,4,5,6,7,8,9]
        node = CreateLinkedList(startList)
        nodeCircle = CreateLinkedList(startList, circular=True)

        nodeList = [n.val for n in node]
        nodeCircleList = [n.val for n in nodeCircle]

        self.assertListEqual(startList, nodeList)
        self.assertListEqual(startList, nodeCircleList)

        # Test len for linked lists
        self.assertEqual(len(startList), len(nodeList))
        self.assertEqual(len(startList), len(nodeCircleList))

        # Now test the infinite iterator part
        nodeIter = LLNodeIterator(node, loop=True)
        nodeCircleIter = LLNodeIterator(nodeCircle, loop=True)

        # nodeIterList = [next(nodeIter) for i in range(len(startList)*2)]
        self.assertRaises(StopIteration, lambda: [next(nodeIter) for i in range(len(startList)*2)])
        nodeCircleIterList = [next(nodeCircleIter) for i in range(len(startList)*2)]

        # The linear list should stop early, but the infinte one continues.
        # self.assertEqual(len(nodeIterList), len(startList))
        self.assertEqual(len(nodeCircleIterList), len(startList)*2)


    # NOTE: There's no easy way to unit-test Qt so leaving this for later
    # Most likely I'd want to split the Qt functions somewhat for python

    # Also the Database Module requires RAR/ZIP files to check against, which is not useful

    def test_05_ComicReader(self):
        "Test Comic Reader Stuff"

        fakeCF = FakeComicFile(Path('testFilePath'), File_Formats.ZIP)
        # ComicFile
        pass

    def test_06_fileParser(self):
        "Test file parsing stuff"

        # from dds_utils import parseDoujinshiFileName
        # test_dir = 'example_comics/'

        filename =  '(C69) [Takanashi Yamato (Bakamoto)] Nagareboshi wo Negai  [English]'
        comic_details = parseDoujinshiFileName(filename)

        self.assertEqual(comic_details["location"], "C69")
        self.assertEqual(comic_details["artistList"][0], "Bakamoto")
        self.assertEqual(comic_details["groupList"][0], "Takanashi Yamato")
        self.assertEqual(comic_details["title"], "Nagareboshi wo Negai")

        filename2 = '[darkprophet (True Chaos Project)] Watashi wa Motto H ga Shitai (Sonic the Hedgehog) [desudesu]'
        comic_details2 = parseDoujinshiFileName(filename2)

        self.assertEqual(comic_details2["location"], None)
        self.assertEqual(comic_details2["artistList"][0], "True Chaos Project")
        self.assertEqual(comic_details2["groupList"][0], "darkprophet")
        self.assertEqual(comic_details2["title"], "Watashi wa Motto H ga Shitai")
        self.assertEqual(comic_details2["parody"], "Sonic the Hedgehog")

        filename3 = '[artist] Comic Name Here'
        filepathObj = UtilsMethodTest.FakePath(True)
        comic_details3 = parseDoujinshiFileName(filename3, filepathObj)
        self.assertEqual(comic_details3['artist'], 'artist')
        self.assertEqual(comic_details3['artistList'], ['artist'])
        self.assertEqual(comic_details3['title'], 'Comic Name Here')

        filename4 = 'Comic Name Here'
        # filepathObj = UtilsMethodTest.FakePath()
        comic_details3 = parseDoujinshiFileName(filename4, filepathObj)
        self.assertEqual(comic_details3['artist'], None)
        # self.assertEqual(comic_details3['artistList'], [])
        self.assertEqual(comic_details3['title'], 'Comic Name Here')

        filename4 = "[Artist3DZ]Word's Adjective"
        zipPathObj = UtilsMethodTest.FakePath(False)
        comic_details3 = parseDoujinshiFileName(filename4, zipPathObj)
        self.assertEqual(comic_details3['artist'], "Artist3DZ")
        self.assertEqual(comic_details3['artistList'], ["Artist3DZ"])
        self.assertEqual(comic_details3['title'], "Word's Adjective")


    # ------------------------------------------------------------------------

                            
    def test_10_randomStringTest(self):
        "Validating some utils stuff"

        for strlen in range(0,100):
            str1 = genRandomStr(strlen)
            self.assertIsInstance(str1, str)
            self.assertEqual(len(str1), strlen)
            
    @unittest.skip("file stuff messes with timing")
    def test_11_databaseWriter(self):
        "Using files in TestComic to test DB_Manager ingest"

        # read_obj:List[ComicReadable] = []
        # cf_obj:List[ComicFile] = []
        path = Path(r"test")
        test_db = path.joinpath('test.dds')
        # cf = path.iterdir()[0]
        DB_Manager.clearDatabase()

        for comicpath in path.iterdir():
            cf = ComicFile.Create(comicpath)
            if not DB_Manager.isComicFileValid(cf, logging.getLogger('_'), filepath=comicpath):
                continue
            DB_Manager.addComicFile(cf)
            n_comic = Comic(f'c_{randint(1,100)}', cf, comic_details=parseDoujinshiFileName(cf.filename))
            DB_Manager.addComic(n_comic)
        
        self.assertTrue(DB_Manager.writeRootDatabase(test_db))

        # from copy import deepcopy
        cf_dict = {key:DB_Manager.comicFileDict[key] for key in DB_Manager.comicFileDict}
        # comic_list = deepcopy(DB_Manager.comicObjList)

        DB_Manager.clearDatabase()
        DB_Manager.loadRootDatabase(test_db)

        for cf_key in cf_dict:
            self.assertIn(cf_key, DB_Manager.comicFileDict)
        
        # HOW TO DO COMIC COMPARISONS AAAAAA
        
    @unittest.skip("Disable while testing other stuff")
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
    
    # @unittest.skip("Turning off FuzzyMatch for now")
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


    def test_13_5_fuzzyMatchRealPerf(self):
        "Test with db data"

        testList = [] # insert 1500 words here
        
        print(f"testList is {len(testList)}")

        testquery = 'hello'

        query_str = testquery
        # testWordAll:List[FuzzyMatch.Result] = [FuzzyMatch.EvalSingle(query_str, target_str)
        #         for _idx, target_str in enumerate(testList)]
        # testWordAll.sort(key=lambda sResult: sResult.score, reverse=True)
            
        for i in range(100):
            testWordAll:List[FuzzyMatch.Result] = FuzzyMatch.Eval(query_str, testList)
            scoredResults = [(result, idx) for idx, result in enumerate(testWordAll)]
            scoredResults.sort(key=lambda sResult: sResult[0].score, reverse=True)
        # testWordAll.sort(reverse=True, key=lambda fzr: fzr[0].score)

        for fuzzyResult in testWordAll[:100]:
            print(f"Score: {fuzzyResult.score:4.1f}, {fuzzyResult.sortPenalty:1.2f} query: {query_str}, matchStr: {FuzzyMatch.debugUpperLetter(fuzzyResult.target_str, fuzzyResult.lt_iter)}")
        print(f"End Test")

    def test_14_YAML_Parser(self):
        """Test to ensure yaml parser additions do not break things"""

        from data.AppSettings import YamlCfgDumper, YamlCfgLoader

        # Path check
        path_str:str = './randomString/' 
        p1:Path = Path(path_str)
        yamlPathStr:str = yaml.dump(p1, Dumper=YamlCfgDumper).strip()
        reform_p1:Path = yaml.load(yamlPathStr, Loader=YamlCfgLoader)
        self.assertEqual(p1, reform_p1)
        self.assertTrue(yamlPathStr.startswith(YamlCfgDumper.PATH_REPR))
        # self.assertEqual(yamlPathStr, f"!Path '{str(p1)}'")

        # Set check
        set_list:List[str] = 'uh oh back to the lab again'.split()
        set_obj:Set = set(set_list)
        yamlSetStr:str = yaml.dump(set_obj, Dumper=YamlCfgDumper)
        reform_set:Set = yaml.load(yamlSetStr, Loader=YamlCfgLoader)
        
        self.assertTrue(yamlSetStr.startswith(YamlCfgDumper.SET_REPR))
        for objstr in set_obj:
            self.assertTrue(objstr in yamlSetStr)

        self.assertEqual(set_obj, reform_set)


    def test_15_parseNaturalSort(self):
        "Natural sort stuff here aya great"

        testStr = 'this is just text.fmt'
        testDigitStr = '1234353425.nnn'
        s_d_str = 'ice_11.jpg'
        d_s_str = '23_hhh.png'
        u_d_str = '_256.png'
        dsd_str = 'nnn 44_ghost.paper'
        testBothDiffStr = '1_ice_22_hey.jpg'
        danger = '1word_88_f_99.jpg'

        testBothStrBreak = pageNameParser(s_d_str)

        def stripSuffix(in_str:str):
            return in_str[:in_str.rindex('.')]
        
        self.assertEqual(pageNameParser(testStr, keepExt=False), ['this is just text'])
        self.assertEqual(pageNameParser(testDigitStr, keepExt=False), [1234353425])

        self.assertEqual(pageNameParser(testStr, keepExt=True), ['this is just text.fmt'])
        self.assertEqual(pageNameParser(testDigitStr, keepExt=True), [1234353425, '.nnn'])
        self.assertEqual(pageNameParser(s_d_str, keepExt=True), (['ice_', 11, '.jpg']))
        self.assertEqual(pageNameParser(d_s_str, keepExt=True), ([23, '_hhh.png']))
        self.assertEqual(pageNameParser(u_d_str, keepExt=True), (['_', 256, '.png']))
        self.assertEqual(pageNameParser(dsd_str, keepExt=True), (['nnn ', 44, '_ghost.paper']))
        self.assertEqual(pageNameParser(testBothDiffStr, keepExt=True), ([1, '_ice_', 22, '_hey.jpg']))
        self.assertEqual(pageNameParser(danger, keepExt=True), ([1, 'word_', 88, '_f_', 99, '.jpg']))
        
        def checkBreakLoss(in_str):
            self.assertEqual(joinAnySeq(pageNameParser(in_str, keepExt=True)), in_str)

        for test_str in [s_d_str, testBothDiffStr, d_s_str, u_d_str, dsd_str, danger]:
            checkBreakLoss(test_str)

        # Test that numbers are in fact numbers
        self.assertEqual(testBothStrBreak[1], 11)
        self.assertEqual(pageNameParser(d_s_str)[0], 23)
        self.assertEqual(pageNameParser(u_d_str)[1], 256)
        
        # Simple order check
        page_3 = '3.jpg'
        page_22 = '22.jpg'
        self.assertTrue(page_3 > page_22)
        self.assertTrue(pageNameParser(page_3) < pageNameParser(page_22))

        testNumList = [page_22, page_3, '04.jpg', '001.jpg', '68.png']
        sortedTestList = ['001.jpg', page_3, '04.jpg', page_22, '68.png']

        for i in range(1):
            caseList = pageFnBreakSort(shuffleReturn(testNumList), pageFnOnly=True)
            caseListB = pageSuffixSort(shuffleReturn(testNumList), retPageFn=True)
            self.assertEqual(caseList, sortedTestList)
            self.assertEqual(caseListB, sortedTestList)

        # case-sensitive check
        page_z = 'Z.jpg'
        page_a = 'a.jpg'
        self.assertTrue(page_a > page_z)
        self.assertTrue(pageNameParser(page_a) < pageNameParser(page_z))

        testLtList = [page_a, 'xc.jpg', 'ja.png', 'Weiu.jpg', page_z, 'Asd.png', 'fd.jpg']
        sortedTestLtList = [page_a, 'Asd.png', 'fd.jpg', 'ja.png', 'Weiu.jpg', 'xc.jpg', page_z]

        for i in range(1):
            caseList = pageFnBreakSort(shuffleReturn(testLtList), pageFnOnly=True)
            caseListB = pageSuffixSort(shuffleReturn(testLtList), retPageFn=True)
            self.assertEqual(caseList, sortedTestLtList)
            self.assertEqual(caseListB, sortedTestLtList)


    @unittest.skip("More performance testing")
    def test_15_1_RoundUpFunctions(self):
        "More Natural Sort"
        # Begin testing parserRoundUp

        manualTestPageList = [f'{num}.png' for num in range(25)]
        manualTestPageList += [f'a_{num}.png' for num in range(16)]
        manualTestPageList += [f'credits.png', 'afterwords.png']
    
        dupl = shuffleReturn(manualTestPageList.copy())
        brokeManualPages = pageFnBreakSort(dupl, pageFnOnly=True)

        self.assertEqual(brokeManualPages[0], manualTestPageList[0])
        self.assertTrue(brokeManualPages[26] == manualTestPageList[26])

        
        from timeit import timeit
        pageList = [f'yager_{num}.png' for num in range(100)]
        pageList += [f'0yager_{num}.png' for num in range(25)]
        pageList += [f'f0yager_{num}.png' for num in range(25)]
        pageList += ['credits.jpg', 'hello.jpg', 'hello1.png', 'hello.png', 'blah.tmp']
        
        testcases = [
                    'yager_{num}.png', 'mko_54_er345_4_{num}.355', 'a7a79s7f676we0w7rt6_{num}.sdf',
                    'reallylongwordhereomgIcanbelievethisfitinthewordspace{num}.jpg',
                    'sdf{num}7f8f0{num}.psod', '{num}sd7d7f8s9g7f6sd.png', '{num}{num}{num}3{num}{num}.png',
                    '{num}{num}{num}{num}{num}w.png', 
                    '{0}{num}.png', "{0} {1} words {num}.jpg", "{num}{0}.pap", 
                    "[{0}, {1}, {2}, {3}]{num}.jpg"
                    "deception{0}.disgrace.{num}.{0}.test",
                    pageList]

        numCases = 10_000
        numPages = 30
        
        # suffixTest = pageSuffixSort(['yager_83.png', '0yager_11.png', 'f0yager_7.png', 'f0yager_23.png', 'yager_29.png'])
        # suffixSort = timeit(lambda: pageSuffixSort(shuffleReturn(pageList)), number=numCases)
        
        print(f"Running {numCases} per testcase with {numPages} pages")
        testcaseResults = []

        
        def pointlessIteration(seq:List[str]):
            retVal = []
            check = None
            for seq_obj in seq:
                rar = []
                for seq_obj_obj in seq_obj:
                    rar.append(seq_obj_obj)
                retVal.append(rar)
            return retVal

        for idx, testcase in enumerate(testcases):
            if isinstance(testcase, str):
                core = [n for n in set(testcase.format(*[randint(0,9) for i in range(5)], num=num) for num in range(numPages))]
            else:
                core = testcase
            
            flatTime = timeit(lambda: pointlessIteration(shuffleReturn(core)).sort(), number=numCases)
            breakSortTime = timeit(lambda: pageFnBreakSort(shuffleReturn(core), keepSuffix=True), number=numCases)
            suffixSortTime = timeit(lambda: pageSuffixSort(shuffleReturn(core)), number=numCases)
            
            testcaseResults.append({'case':testcase, 'flat':flatTime, 'break':breakSortTime, 'suffix':suffixSortTime})
            print(f"Finished testcase {idx} {testcase}")

            # t2 = pageFnBreakSort(shuffleReturn(core), pageFnOnly=True)
            # t3 = pageSuffixSort(shuffleReturn(core), retPageFn=True)
            # self.assertSequenceEqual(t2,  t3)


        # Printing results
        print(f"End testcases results")
        funcPad = lambda x, y=10: f"{x:{y}}"
        padTime = lambda x: f"{x:3.3}ms"

        line1 = [test['case'] for test in testcaseResults]
        print(' | '.join([' '*6]+[funcPad(f'testcase{idx}') for idx in range(len(line1))] ))
        
        # print(f"{'TestCase':^70} | {'FlatSort':^10} | {'breakSort':^10} | {'suffixSort':^10}")
        flatResults = [funcPad(padTime(test['flat'])) for test in testcaseResults]
        
        print(' | '.join([funcPad('flat', 6)]+flatResults))
        print(' | '.join([funcPad('break',6)]+[funcPad(padTime(test['break'])) for test in testcaseResults]))
        print(' | '.join([funcPad('suffix',6)]+[funcPad(padTime(test['suffix'])) for test in testcaseResults]))
            
            # FIXME: natural sort has a bug where 01.jpg and 1.jpg resorts to regular sort which sucks
            # shuffle(core)
            # t2 = list(zip(pageParserRoundup(core), range(len(core)), core))
            # t2.sort(key=lambda tpl: tpl[0])
            # t2R = [tpl[2] for tpl in t2]

            # shuffle(core)
            # nt = pageSuffixSort(shuffleReturn(core))

            # self.assertSequenceEqual(nt,  t2R)

    @unittest.skipIf(not Path(r"test\Beyond Rubies").exists(), "Test File does not exist")
    def test_16_ComicFileTesting(self):
        "Test comicFile testing by building some from test directory"

        # TODO: Replace files for testing
        folderPath = Path(r"test\Beyond Rubies")
        cf = ComicFolderFile(folderPath, 0)
        
        self.assertEqual(cf.getByteSize(), 23732826)
        self.assertEqual(cf.filepath, folderPath)
        self.assertEqual(len(cf.directoryList), 38)

        zipPath = Path(r"test\[InCase] The Invitation (Ongoing - Chapter 2).zip")
        cfz = ComicZipFile(zipPath, 0)

        self.assertEqual(cfz.getByteSize(), 93403732)
        self.assertEqual(cfz.filepath, zipPath)
        self.assertEqual(len(cfz.directoryList), 63)

    @unittest.skip("Testing Read7Zip")
    def test_17_ZipFileTest(self):
        "Testing 7z.exe transition"

        testPaths = [
            # TODO: Replace when test_comics is finalized
        ]

        for zipFilePath in testPaths:
            if zipFilePath.suffix in ['.zip', '.cbz']:
                zipFile = ZipFile(zipFilePath, mode='r')
            else:
                zipFile = rarfile.RarFile(zipFilePath, mode='r')
            zip7File = Read7ZipFile(zipFilePath)

            namelist = zipFile.namelist()
            namelist.sort()
            namelist2 = zip7File.namelist(posixPaths=True)
            namelist2.sort()
            
            # self.assertSequenceEqual(namelist, namelist2)

            filename = namelist[-1]
            self.assertEqual(zipFile.read(filename), zip7File.read(filename))

    @unittest.skip("Wrong directory")
    def test_18_QMovieFromBytes(self):
        "Test that makes QMovie testing easier"

        # file_bytes:bytes = open(Path(r'test_comics\gif test folder\_p126cYH.gif'), mode='rb').read()
        file_bytes:bytes = ZipFile(Path(r"test_comics\gif test archive.zip")).read("gif test folder/HakasePopcorn.gif")

        qByteArr:QByteArray = QByteArray(file_bytes)
        self.assertEqual(qByteArr.data(), file_bytes)

        buffer:QBuffer = QBuffer(qByteArr)
        nBuffer:QBuffer = QBuffer()
        nBuffer.setData(file_bytes)
        self.assertEqual(buffer.data(), nBuffer.data())

        buffer.setOpenMode(QIODevice.OpenModeFlag.ReadOnly)
        # qmovie = QMovie(buffer) # Need a QGuiApp to build this
        # self.assertTrue(qmovie.frameCount() > -1)

    @unittest.skip("Wrong directory")
    def test_19_TorrentFileInfo(self):
        "Test information read from Torrent File"

        # TODO: Replace with different torrent
        filepath = Path(r"D:\HGST\Licenses\(C77) [HI-PER PINCH] 0±0 (Love Plus) [English].zip.torrent")
        t = TorrentFileInfo(filepath)
        t.calcValues()

    
    def test_20_pageRangeShifting(self):
        "Very complex function to allow for quick-loading to # page with comicReader"
        d_prefetch = 5
        def genPageRange(page_idx, max=100_000, prefetch=d_prefetch):
            if page_idx-prefetch//2 < 0:
                return range(0, prefetch)
            elif page_idx+prefetch//2 > max+1:
                return range(max-prefetch, max+1)
            return range(page_idx-prefetch//2, page_idx+prefetch//2+1)

        for i in range(100_000):
            prefetchN = randint(3, 9)
            oldPageRange = list(genPageRange(randint(1,99), prefetch=prefetchN))
            pageRange = list(genPageRange(randint(1,99), prefetch=prefetchN))

            c_page_idx = randchoice(oldPageRange)
            page_idx = randchoice(pageRange)

            overLapTest:Set[int] = set(oldPageRange) & set(pageRange)
            # n_offset:int = pageRange.index(page_idx)

            if overLapTest:
                c_idx = oldPageRange.index(c_page_idx)
                if page_idx in overLapTest:
                    # Page was already loaded, set that to current
                    to_idx = oldPageRange.index(page_idx)
                    offset = to_idx - c_idx
                    roundTrip = (c_idx + offset + len(oldPageRange)) % len(oldPageRange)
                    self.assertEqual(oldPageRange[roundTrip], page_idx)
                else:
                    ref_page_idx:int = overLapTest.pop()
                    old_ref_idx:int = oldPageRange.index(ref_page_idx)
                    n_ref_page_idx:int = pageRange.index(ref_page_idx)
                    want_page_idx:int = pageRange.index(page_idx)

                    n_offset = (want_page_idx - n_ref_page_idx)
                    ref_offset = old_ref_idx - c_idx
                    offset = ref_offset + n_offset

                    bigPageRange = list(genPageRange(ref_page_idx, prefetch=d_prefetch*4))
                    nc_idx = bigPageRange.index(c_page_idx)
                    roundTrip = (nc_idx + offset)

                    self.assertEqual(bigPageRange[roundTrip], page_idx)
                    # self.assertNotEqual(oldPageRange[roundTrip], page_idx)
                    # # Assert difference between ref->roundTrip is the same as pageRange
                    # self.assertEqual(roundTrip, 
                    #     (want_page_idx - ref_page_idx + len(pageRange)) % len(pageRange))
            

    def test_21_indexTermParsing(self):
        "Test parsing for indexterms"

        iterm = "indexTerm"

        termList1 = "indexTerm"
        self.assertEqual(termList1, IndexTerm.splitTerms(termList1)[0])

        self.assertNotIn(termList1, IndexTerm.splitTerms(termList1, False))

        termList2 = IndexTerm.toDisplayStr(termList1)
        self.assertListEqual([iterm], IndexTerm.splitTerms(termList2))
        self.assertIn(termList1, IndexTerm.splitTerms(termList2, False))

        iterm2 = 'dummy'
        termList3 = IndexTerm.toDisplayStr(termList1) + iterm2
        self.assertListEqual([iterm, iterm2], IndexTerm.splitTerms(termList3))
        self.assertListEqual([iterm], IndexTerm.splitTerms(termList3, False))

        # TODO: Test case with incomplete brackets and such

        termListing = [IndexTerm.toDisplayStr(iterm+f"{n}") for n in range(20)]
        shuffle(termListing)
        termList3 = ''.join(termListing)
        ansITerm = IndexTerm.splitTerms(termList3)
        for n in range(20):
            self.assertEqual(termListing[n], IndexTerm.toDisplayStr(ansITerm[n]))

class FakeComicFile(ComicFile):
    "Was writing a class that would generate a fake comicfile but I cant test GUI components with this class"
    dirList = [f'{n:0=2}.png' for n in range(20)]
    imgList = []

    def __init__(self, filepath, type, prefetch=False):
        super().__init__(filepath, prefetch)

        self.type = type

    def getDirectoryList(self) -> List[str]:
        return self.dirList

    def loadPage(self, page_name: str) -> QImage:
        # NOTE: Pre compute imgs
        qimg = QImage(10, 10, QImage.Format.Format_RGB32)
        # Make some hash from page_name to img for checking
        return qimg

    def calcByteSize(self) -> int:
        return 20

if __name__ == '__main__':
    unittest.main(module="testSuite")