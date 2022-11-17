import unittest, re, yaml
from dds_utils import *
from ui.UIModules import *
from data.DatabaseModules import *
from util.FuzzyMatchModule import *
from random import randint, random, shuffle
from random import choice as randchoice

ascii_chars = [chr(i) for i in range(65,94)]


unittestLogger = logging.getLogger(__name__)

class UtilsMethodTest(unittest.TestCase):
    """
    Test stuff so I have piece of mind
    """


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

        # TODO: Fix this 
        for idx in range(-len(startList), len(startList)):
            normVal = negativeModulo(idx, len(startList))
            self.assertEqual(nodeCircle[-idx].val, startList[normVal])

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

        fakeCF = FakeComicFile('testFilePath', File_Formats.ZIP)
        ComicFile
        pass

    def test_06_fileParser(self):
        "Test file parsing stuff"

        from dds_utils import parseDoujinshiFileName
        # test_dir = 'example_comics/'

        filename =  '(C69) [Takemure Sesshu (Chotto Dake Aru Yo.)] POSTGIRL San Wa Furumukanai  [English].zip'
        comic_details = parseDoujinshiFileName(filename)

        self.assertEqual(comic_details["location"], "C69")
        self.assertEqual(comic_details["artist"], "Chotto Dake Aru Yo.")
        self.assertEqual(comic_details["group"], "Takemure Sesshu")
        self.assertEqual(comic_details["title"], "POSTGIRL San Wa Furumukanai")

        filename2 = '[waterwheel (Shirota Dai)] Watashi wa Motto H ga Shitai (Boku wa Tomodachi ga Sukunai) [desudesu].rar'
        comic_details2 = parseDoujinshiFileName(filename2)

        self.assertEqual(comic_details2["location"], "")
        self.assertEqual(comic_details2["artist"], "Shirota Dai")
        self.assertEqual(comic_details2["group"], "waterwheel")
        self.assertEqual(comic_details2["title"], "Watashi wa Motto H ga Shitai")
        self.assertEqual(comic_details2["parody"], "Boku wa Tomodachi ga Sukunai")

    def test_07_searchParser(self):
        "Test search parser"

        # from dds_utils import parseSearchString
        test_dict = {
            "obj" : 'lol',
            "prop" : 'maker',
            "compareOp" : '>',
            "value" : '23',
            "logc" : '&'
        }
        obj = test_dict['obj']
        prop = test_dict['prop']
        compr = test_dict['compareOp']
        value = test_dict['value']
        logc = test_dict['logc']

        searchString = f"{prop} {compr} {value}"
        searchOutput, typeHint = parseSearchString(searchString)

        for attr in ['compareOp', 'prop', 'value']:
            self.assertEqual(getattr(searchOutput[0], attr), test_dict[attr])

        searchString = f"{prop}{compr}{value}   "
        searchOutput, typeHint = parseSearchString(searchString)

        for attr in ['compareOp', 'prop', 'value']:
            self.assertEqual(getattr(searchOutput[0], attr), test_dict[attr])

        # Case-insentivity test
        for n in range(100):
            searchString = f"{' '*randint(0,5)}{obj}{' '*randint(0,5)}.{' '*randint(0,5)}{prop}{' '*randint(0,5)}{compr}{' '*randint(0,5)}{value}{' '*randint(0,5)}"
            searchOutput, typeHint = parseSearchString(searchString)

            for attr in ['compareOp', 'prop', 'value']:
                self.assertEqual(getattr(searchOutput[0], attr), test_dict[attr])

        query2 = {'prop':'name', 'compareOp':'~', 'value':'beauty'}
        searchString2 = f"{obj}.{prop}{compr}{value}{logc}{query2['prop']}{query2['compareOp']}{query2['value']}"
        searchOutput2, typeHint = parseSearchString(searchString2)

        for attr in ['prop', 'obj', 'compareOp', 'value']:
            self.assertEqual(getattr(searchOutput2[2], attr), query2.get(attr))

        self.assertEqual(searchOutput2[1].term, logc)

        for attr in query2:
            self.assertEqual(getattr(searchOutput2[2], attr), query2[attr])

    def test_08_ParserIncomplete(self):
        "Testing bad search parser strings"

        # Testing all the edge cases in the manual
        list_comp = list(SearchExp.Term.Operator.COMPARISON)
        list_log = list(SearchExp.Term.Operator.LOGICAL)

        test_dicts = [{
            'obj':   ''.join(ascii_chars[randint(0, len(ascii_chars)-1)] for i in range(7)),
            'prop':  ''.join(ascii_chars[randint(0, len(ascii_chars)-1)] for i in range(5)),
            'value': ''.join(ascii_chars[randint(0, len(ascii_chars)-1)] for i in range(3)),
            'compareOp': list_comp[randint(0,len(list_comp)-1)]
        } for i in range(20)]

        # One letter prop name
        propName = ascii_chars[2]
        searchOutput, typeHint = parseSearchString(f'{propName}')
        self.assertEqual(searchOutput[0].prop, propName)

        # Only comparison
        compareOp = test_dicts[2]["compareOp"]
        searchOutput, typeHint = parseSearchString(f'{compareOp}')
        self.assertEqual(searchOutput[0].compareOp, compareOp)

        compareOp = '<'
        searchOutput, typeHint = parseSearchString(f'{compareOp}')
        self.assertEqual(searchOutput[0].compareOp, compareOp)

        # Only logical
        logc = list_log[randint(0,1)]
        searchOutput, typeHint = parseSearchString(f'{logc}')
        self.assertEqual(searchOutput[0].term, logc)

        # Incomplete prop comparison op
        for test_dict in test_dicts:
            searchOutput, typeHint = parseSearchString(f'{test_dict["prop"]} {test_dict["compareOp"]}')
            self.assertEqual(searchOutput[0].prop, test_dict["prop"])
            self.assertEqual(searchOutput[0].compareOp, test_dict["compareOp"])

        # Incomplete prop compare value operator
        for test_dict in test_dicts:
            logc = list_log[randint(0,1)]
            [searchOutput, typeHint] = parseSearchString(f'{test_dict["obj"]}   .  {test_dict["prop"]} {test_dict["compareOp"]} {test_dict["value"]} {logc}')
            self.assertEqual(searchOutput[0].prop, test_dict["prop"])
            self.assertEqual(searchOutput[0].obj, test_dict["obj"])
            self.assertEqual(searchOutput[0].compareOp, test_dict["compareOp"])
            self.assertEqual(searchOutput[0].value, test_dict["value"])
            self.assertEqual(searchOutput[1].term, logc)

        for i in range(10):
            logc1 = list_log[randint(0,1)]
            logc2 = list_log[randint(0,1)]
            so, th = parseSearchString(f'{logc1} {logc2}')
            self.assertEqual(so[0].term, logc1)
            self.assertEqual(so[1].term, logc2)

    def test_09_typeHintTesting(self):
        "Validating type hint stuff"

        list_comp = list(SearchExp.Term.Operator.COMPARISON)
        list_log = list(SearchExp.Term.Operator.LOGICAL)

        test_dicts = [{
            'obj':   ''.join(ascii_chars[randint(0, len(ascii_chars)-1)] for i in range(7)),
            'prop':  ''.join(ascii_chars[randint(0, len(ascii_chars)-1)] for i in range(5)),
            'value': ''.join(ascii_chars[randint(0, len(ascii_chars)-1)] for i in range(3)),
            'compareOp': list_comp[randint(0,len(list_comp)-1)]
        } for i in range(20)]

        for n in range(100):
            test_dict = test_dicts[randint(0,19)]
            searchString = f"{' '*randint(0,5)}{test_dict['obj']}{' '*randint(0,5)}.{' '*randint(0,5)}{test_dict['prop']}{' '*randint(0,5)}{test_dict['compareOp']}{' '*randint(0,5)}{test_dict['value']}{' '*randint(0,5)}"
            searchOutput, typeHintArr = parseSearchString(searchString)

            typeObjs = [test_dict['obj'], test_dict['prop'], test_dict['compareOp'], test_dict['value']]
            hint_pt = 0
            for typeHint in typeHintArr:
                self.assertEqual(searchString[typeHint[0]:typeHint[1]], typeObjs[hint_pt])
                hint_pt += 1

            hint_pt = 0
            for searchTerm in searchOutput:
                if isinstance(searchTerm, SearchExp):
                    for attr in SearchExp.attrStrings:
                        if getattr(searchTerm, attr, None):
                            typeHint = typeHintArr[hint_pt]
                            self.assertEqual(getattr(searchTerm, attr), searchString[typeHint[0]:typeHint[1]])
                            hint_pt += 1
                elif isinstance(searchTerm, SearchExp.Term):
                    typeHint = typeHintArr[hint_pt]
                    self.assertEqual(searchTerm.term, searchString[typeHint[0]:typeHint[1]])
                    hint_pt += 1
                            
    def test_10_randomStringTest(self):
        "Validating some utils stuff"

        for strlen in range(0,100):
            str1 = genRandomStr(strlen)
            self.assertIsInstance(str1, str)
            self.assertEqual(len(str1), strlen)
            
    @unittest.skip("file stuff messes with timing")
    def test_11_databaseWriter(self):
        "Using files in TestComic"

        # read_obj:List[ComicReadable] = []
        # cf_obj:List[ComicFile] = []
        path = Path(r"C:\Users\Tobe\Videos\Doujinsee\test")
        test_db = path.joinpath('test.dds')
        # cf = path.iterdir()[0]
        DB_Manager.clearDatabase()

        for comicpath in path.iterdir():
            cf = GetComicObject(comicpath)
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

    @unittest.skip("Generator takes ages to run")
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

        print(buckets)
    
    @unittest.skip("Turning off FuzzyMatch for now")
    def test_13_fuzzyMatchPerformance(self):
        "Test actual fuzzy match instead of just utilities"

        testList = [
            "UUUU",
            "Beyond Rubies",
            "Black Community Service",
            "Sarah's No Nut November",
            "The Invitation",
            "The Invitation ch.2",
            "Medical Drunkard",
            "A Certain Brewery's Secret Service",
            "Answer Checking",
            "Onegai! Baito-kun   Please! Part-timer-kun",
            "Hinako Ikusei Nisshi2 ~Hinako no Kako to Genzai~ Hinako Rearing Log 2 - Hinako's Past and Present",
            "Sorede Ii noka  Tenryuu-chan.   Are You Fine With That, Tenryuu-chan",
            "Bisko-san no Hakkou Nyuukyo-duke. - Kankourei 5 -   Bismarck's Fermented Pickle Docking - KanColle 5",
            "Nightmare Buster",
            "A School Committee For Indiscipline Chapter 1",
            "Patchouli Defeated - After",
            "Captured Cattle",
            "Kami-sama ni Negaigoto  God, Please grant my Wish!",
            "Fureaenakereba Shinu Shikanee!! If I Can't Touch You, I'll Just Die!!",
            "Mesuniku Seitai Kikan Hassei Kiroku",
            "Omoitattara Chichijitsu",
            "Lina's No Nut November"
        ]
        testquery = 'drunk nurse'
        testquery2 = 'no nut november'
        testquery3 = 'no no no yes'
        

        # EDGE CASES
        testquery4 = 'n n n n n n' # BAD OVERLAP CASE
        testquery5 = 'a b c d e f g h i j k l m n o p q r s t u v w x y z' # WORST NO OVERLAP CASE
        testquery6 = 'a b c d e f g h i j k l m n no o p q r s t u v w x y z' # WORST COMB test case*
        testquery7 = 'na ni nu ne no n'
        testquery8 = 'thisisaverylonginputstringthatwillsearchalot'
        
        # The impossible one
        # testquery9 = 'a b c d e f g h i j k l m n o p q r s t u v w x y z a b c d e f g h i j k l m n o p q r s t u v w x y z' 


        # score, matchList = FuzzyMatch.fuzzyMatcherWordRestricted(testquery2, testList[0])
        # print(f"WScore: {score}, query: {testquery2}, matchStr: {FuzzyMatch.highlightLetter(testList[0], matchList)}")

        def testFuzzyMatch(query_str:str, targetList:List[str]):
            if wordComb:
                testWordAll:Tuple[int, List, str] = [FuzzyMatch.fuzzyMatchWordSet(query_str, sent) for sent in targetList]
            else:
                testWordAll:Tuple[int, List, str] = [FuzzyMatch.fuzzyMatcherWordRestricted(query_str, sent) for sent in targetList]
            for fuzzyResult in testWordAll:
                print(f"Score: {fuzzyResult.score}, query: {query_str}, matchStr: {FuzzyMatch.debugUpperLetter(fuzzyResult.target_str, fuzzyResult.ltMatchTuple)}")
        
        wordComb = True
        print(f"Testing {'wordSet' if wordComb else 'wordRestricted'} method")

        testFuzzyMatch(testquery, testList)
        testFuzzyMatch(testquery2, testList)
        testFuzzyMatch(testquery3, testList)
        
        # testFuzzyMatch(testquery4, testList)

        # testFuzzyMatch(testquery5, testList)
        # testFuzzyMatch(testquery6, testList)

        testFuzzyMatch(testquery7, testList)

        # testFuzzyMatch(testquery8, testList)

        # testFuzzyMatch('Elec', ['ewe', 'Evolution of Electricity'])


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

        def checkBreakLoss(in_str):
            self.assertEqual(''.join([str(p) for p in pageNameParser(in_str)]), stripSuffix(in_str))
        
        self.assertEqual(pageNameParser(testStr), ['this is just text'])
        self.assertEqual(pageNameParser(testDigitStr), [1234353425])
        self.assertEqual(pageNameParser(s_d_str), (['ice_', 11]))
        self.assertEqual(pageNameParser(d_s_str), ([23, '_hhh']))
        self.assertEqual(pageNameParser(u_d_str), (['_', 256]))
        self.assertEqual(pageNameParser(dsd_str), (['nnn ', 44, '_ghost']))
        self.assertEqual(pageNameParser(testBothDiffStr), ([1, '_ice_', 22, '_hey']))
        self.assertEqual(pageNameParser(danger), ([1, 'word_', 88, '_f_', 99]))
        # checkBreakLoss(testDigitStr)
        checkBreakLoss(s_d_str)
        checkBreakLoss(testBothDiffStr)
        checkBreakLoss(d_s_str)
        checkBreakLoss(u_d_str)
        checkBreakLoss(dsd_str)
        checkBreakLoss(danger)


        # Test that numbers are in fact numbers
        self.assertEqual(testBothStrBreak[1], 11)
        self.assertEqual(pageNameParser(d_s_str)[0], 23)
        self.assertEqual(pageNameParser(u_d_str)[1], 256)
        
        page_3 = '3.jpg'
        page_22 = '22.jpg'
        self.assertTrue(page_3 > page_22)
        self.assertTrue(pageNameParser(page_3) < pageNameParser(page_22))

        # Begin testing parserRoundUp

        pageList = [f'yager_{num}.png' for num in range(100)]
        pageList += [f'0yager_{num}.png' for num in range(25)]
        pageList += [f'f0yager_{num}.png' for num in range(25)]
        pageList += ['credits.jpg', 'hello.jpg', 'hello1.png', 'hello.png', 'blah.tmp']

        # pageParserRoundup(shuffleReturn(pageList)).sort() # These should be balanced
        
        from timeit import timeit
        testcases = [
                    'yager_{num}.png', 'mko_54_er345_4_{num}.355', 'a7a79s7f676we0w7rt6_{num}.sdf',
                    'reallylongwordhereomgIcanbelievethisfitinthewordspace{num}.jpg',
                    'sdf{num}7f8f0{num}.psod', '{num}sd7d7f8s9g7f6sd.png', '{num}{num}{num}3{num}{num}.png',
                    '{num}{num}{num}{num}{num}w.png', 
                    '{0}{num}.png', "{0} {1} words {num}.jpg", "{num}{0}.pap", 
                    "[{0}, {1}, {2}, {3}]{num}.jpg"
                    "deception{0}.disgrace.{num}.{0}.test",
                    pageList]

        def shuffleReturn(seq) -> List:
            shuffle(seq)
            return seq

        def parseStrIntArr(seq):
            return [''.join([str(el) for el in pagefn]) for pagefn in seq]

        # def parseBreakStr(seq, pad):
        #     return [''.join([el if isinstance(el, str) else f"{'0'*pad}{el}"])]

        # NOTE: listCompare is only about 1ns slower
        # stringCompare = timeit(lambda: 'string1A'>'string0B', number=100_000)
        # listCompare = timeit(lambda: ['string', 1, 'A']>['string', 0, 'B'], number=100_000)
        # listCompareB = timeit(lambda: ['string', '1', 'A']>['string', '0', 'B'], number=100_000)
        # print(f"Timing {stringCompare:.3} {listCompare:.3} {listCompareB:.3}")

        numCases = 100
        
        # suffixTest = pageFnNaturalSort(['yager_83.png', '0yager_11.png', 'f0yager_7.png', 'f0yager_23.png', 'yager_29.png'])
        # suffixSort = timeit(lambda: pageFnNaturalSort(shuffleReturn(pageList)), number=numCases)
        
        for testcase in testcases:
            if isinstance(testcase, str):
                core = [n for n in set(testcase.format(*[randint(0,9) for i in range(5)], num=num) for num in range(130))]
            else:
                core = testcase
            
            flatTime = timeit(lambda: shuffleReturn(core).sort(), number=numCases)
            noRemoveTime = timeit(lambda: pageParserRoundup(shuffleReturn(core)).sort(), number=numCases)
            suffixSort = timeit(lambda: pageFnNaturalSort(shuffleReturn(core)), number=numCases)
            
            print(f"For case {'[..'+str(len(testcase))+']' if isinstance(testcase, list) else testcase} flatSort: {flatTime:.3}ms | suffixSort: {suffixSort:.3}ms | balanceSort: {noRemoveTime:.3}ms")

            
            # FIXME: natural sort has a bug where 01.jpg and 1.jpg resorts to regular sort which sucks
            # shuffle(core)
            # t2 = list(zip(pageParserRoundup(core), range(len(core)), core))
            # t2.sort(key=lambda tpl: tpl[0])
            # t2R = [tpl[2] for tpl in t2]

            # shuffle(core)
            # nt = pageFnNaturalSort(shuffleReturn(core))

            # self.assertSequenceEqual(nt,  t2R)
        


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

if __name__ == '__main__':
    unittest.main(module="testSuite")