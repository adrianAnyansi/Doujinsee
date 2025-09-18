import unittest
# NOTE: Import the program path so the relative directories don't change
# Learned this trick from Github PyQt projects
# import sys
# import os.path as os_path
# sys.path.append(os_path.dirname(os_path.dirname(__file__)))

from random import randint, random, shuffle, choice
# from random import choice as randchoice
import logging
from string import ascii_letters

# from dds_utils import *
from util.SearchExpModule import SearchExp
from data.DatabaseModules import Comic

unittestLogger = logging.getLogger(__name__)

class SearchNTest(unittest.TestCase):
    """
    Testing SearchExp equations and output
    """
    
    # Test all the comparisons between value types

    def test_01_EqualsEquations(self):
        "Test simple equals comparisons"

        def compareEquals(val1, val2):
            return SearchExp.EqualsComparisonHandler(
                    SearchExp.CmpObj(val1), SearchExp.CmpObj(val2))

        val1 = SearchExp.CmpObj('strA')
        val2 = SearchExp.CmpObj('strB')
        val3 = SearchExp.CmpObj('stra') # case-insensitive comparison

        # op = SearchExp.Term.Operator.Equals
        self.assertEqual(SearchExp.EqualsComparisonHandler(val1, val2), False)
        self.assertEqual(SearchExp.EqualsComparisonHandler(val1, val3), True)
        self.assertEqual(SearchExp.EqualsComparisonHandler(val3, val1), True)
        self.assertEqual(SearchExp.EqualsComparisonHandler(val3, val2), False)

        num1 = SearchExp.CmpObj(5.0)
        float2 = SearchExp.CmpObj(5)
        float3 = SearchExp.CmpObj(12.46)
        num4 = SearchExp.CmpObj(1246)

        self.assertTrue(SearchExp.EqualsComparisonHandler(num1, float2))
        self.assertTrue(SearchExp.EqualsComparisonHandler(float2, num1))
        self.assertFalse(SearchExp.EqualsComparisonHandler(float3, float2))
        self.assertFalse(SearchExp.EqualsComparisonHandler(float2, float3))
        self.assertFalse(SearchExp.EqualsComparisonHandler(float3, num4))
        float3.val *= 100
        self.assertTrue(SearchExp.EqualsComparisonHandler(float3, num4))
        # self.assertFuzzyFalse(SearchExp.EqualsComparisonHandler(num1, num4))

        # TODO: Date comparisons

        list1 = ['strA', 'strB', 'strC']
        list2 = ['strA', 'strB', 'strC']
        list3 = ['strA', 'strK', 'strC']

        shuffle(list1)
        shuffle(list2)
        shuffle(list3)

        self.assertTrue(compareEquals(list1, list2))
        self.assertTrue(compareEquals(list2, list1))
        self.assertFalse(compareEquals(list1, list3))
        self.assertFalse(compareEquals(list3, list2))
        self.assertFalse(compareEquals(list2, list3))
        self.assertFalse(compareEquals(list3, list1))

        # Do inter-type comparisons

        self.assertFalse(compareEquals('1', 1))
        self.assertFalse(compareEquals('0.99', 0.99))
        self.assertFalse(compareEquals('1', ['1']))

    def test_02_approxEquations(self):
        "Perform approx equations"

        def approxEquals(val1, val2):
            return SearchExp.ApproxComparisonHandler(
                    SearchExp.CmpObj(val1), SearchExp.CmpObj(val2))
        
            # TODO: Finish string comp after consideration

            # TODO: Finish seq & number code

    def test_03_hasEquations(self):
        "Test sequence contains operations"

        def setContains(val1, val2):
            return SearchExp.SequenceComparisonHandler(
                SearchExp.CmpObj(val1), SearchExp.CmpObj(val2)
            )

        strA = 'string'
        strB = 'thisisaSTRINGYstring'
        strC = 'thisisaSPRINGYthing'

        self.assertTrue(setContains(strB, strA))
        self.assertFalse(setContains(strA, strB))
        self.assertFalse(setContains(strB, strC))
        self.assertFalse(setContains(strC, strB))
        self.assertFalse(setContains(strA, strC))
        self.assertFalse(setContains(strC, strA))

        list1_3 = [1,2,3]
        list1_5 = [1,2,3,4,5]
        list2_6_no5 = [6,2,3,4]
        num3 = 3
        num4 = 4

        # list contains list2 as subset
        self.assertTrue(setContains(list1_5, list1_3))
        self.assertFalse(setContains(list1_3, list1_5))
        self.assertFalse(setContains(list1_5, list2_6_no5))

        # list contains number
        self.assertTrue(setContains(list1_5, num3))
        self.assertTrue(setContains(list2_6_no5, num3))
        self.assertTrue(setContains(list1_3, num3))
        self.assertFalse(setContains(list1_3, num4))
        self.assertTrue(setContains(list1_5, num4))
        self.assertTrue(setContains(list2_6_no5, num4))

        # if num # [...], reverse to check [...] contains num
        self.assertTrue(setContains(num3, list1_3))
        self.assertFalse(setContains(num4, list1_3))
        self.assertTrue(setContains(num4, list1_5))

        # NOTE: Not-Has is just the negation of this bool

    def test_04_numericComp(self):
        "Number compare func checks"

        def numCompare(val1, val2, numOp):
            return SearchExp.NumericComparisonHandler(
                SearchExp.CmpObj(val1), SearchExp.CmpObj(val2), numOp)

        num1 = 10
        num2 = 20

        self.assertEqual(num1 < num2, numCompare(num1, num2, '<') )
        self.assertEqual(num1 <= num2, numCompare(num1, num2, '<=') )
        self.assertEqual(num1 > num2, numCompare(num1, num2, '>') )
        self.assertEqual(num1 >= num2, numCompare(num1, num2, '>=') )

        num2 = 10
        self.assertEqual(num1 < num2, numCompare(num1, num2, '<') )
        self.assertEqual(num1 <= num2, numCompare(num1, num2, '<=') )
        self.assertEqual(num1 > num2, numCompare(num1, num2, '>') )
        self.assertEqual(num1 >= num2, numCompare(num1, num2, '>=') )

        # TODO: Check length comparisons and fail other comprs

    def test_05_parseSE(self):
        """
        Tests ensuring the correct operators are picked
        """

        self.assertTrue(SearchExp.TestValueCompare(5, 5, '='))
        self.assertTrue(SearchExp.TestValueCompare(5, 3, '>'))
        self.assertTrue(SearchExp.TestValueCompare(5, 3, '!='))
        self.assertFalse(SearchExp.TestValueCompare(5, 9, '>'))
        self.assertTrue(SearchExp.TestValueCompare(5, 9, '<'))
        self.assertTrue(SearchExp.TestValueCompare(5, 5, '<='))

        self.assertTrue(SearchExp.TestValueCompare('str', 'STR', '='))
        self.assertTrue(SearchExp.TestValueCompare('madness', 'mad', '#'))
        self.assertTrue(SearchExp.TestValueCompare('madness', '4', '>'))

    # @unittest.skip("Not currently working on this")
    def test_06_userValueParserNumber(self):
        """
        Testing user value evaluation for numbers
        """

        # number testing
        self.assertEqual(SearchExp.Parser.parseWUserParser('simple string'), 'simple string')
        self.assertEqual(SearchExp.Parser.parseWUserParser('543'), 543)
        self.assertEqual(SearchExp.Parser.parseWUserParser('   4   '), 4)
        self.assertEqual(SearchExp.Parser.parseWUserParser('12 34'), "12 34")
        # self.assertEqual(SearchExp.Parser.parseWUserParser('-24'), -24) # minus sign not interpreted
        self.assertEqual(SearchExp.Parser.parseWUserParser('12.345'), 12.345)
        self.assertEqual(SearchExp.Parser.parseWUserParser('.345'), 0.345)
        self.assertEqual(SearchExp.Parser.parseWUserParser('1/4'), 1/4) # division sign is ignored

    def test_06_1_userValueParserString(self):
        """
        Testing user value evaluation for words
        """
        self.assertEqual(SearchExp.Parser.parseWUserParser('string'), "string")
        self.assertEqual(SearchExp.Parser.parseWUserParser('string  '), "string")
        self.assertEqual(SearchExp.Parser.parseWUserParser('   string'), "string")
        self.assertEqual(SearchExp.Parser.parseWUserParser('    string   '), "string")
        self.assertEqual(SearchExp.Parser.parseWUserParser('space word'), "space word")

        self.assertEqual(SearchExp.Parser.parseWUserParser('"234"'), "234")
        self.assertEqual(SearchExp.Parser.parseWUserParser('"234'), "\"234") # dbl quote is ignored
        self.assertEqual(SearchExp.Parser.parseWUserParser('234"'), "234\"")

    def test_06_2_userValueParserCollection(self):
        """
        Testing user value evaluation for collections
        """
        self.assertEqual(SearchExp.Parser.parseWUserParser('[543]'), [543])
        self.assertEqual(SearchExp.Parser.parseWUserParser('[5,4,3]'), [5,4,3])
        # self.assertEqual(SearchExp.Parser.parseWUserParser('[ 5 , 4 , 3 ]'), [5,4,3]) # error, 4,3 become strings
        self.assertEqual(SearchExp.Parser.parseWUserParser('[5,0.4,3]'), [5, 0.4, 3])

        self.assertEqual(SearchExp.Parser.parseWUserParser('[blah,fun,danger]'), ["blah","fun","danger"])
        self.assertEqual(SearchExp.Parser.parseWUserParser('["blah","fun","danger"]'), ["blah","fun","danger"])
        self.assertEqual(SearchExp.Parser.parseWUserParser('["lalalu","","fun bun"]'), ["lalalu","","fun bun"])
        self.assertEqual(SearchExp.Parser.parseWUserParser('["trailing",]'), ["trailing"])

        self.assertEqual(SearchExp.Parser.parseWUserParser('"[blah]"'), "[blah]")
        self.assertEqual(SearchExp.Parser.parseWUserParser('"[blah"'), "[blah")
        self.assertEqual(SearchExp.Parser.parseWUserParser('["[blah]"]'), ["[blah]"])
        self.assertEqual(SearchExp.Parser.parseWUserParser('"[[blah]]"'), "[[blah]]")
        self.assertEqual(SearchExp.Parser.parseWUserParser('"[["blah"]]"'), "[[blah]]")
        

    @unittest.skip("Performance check")
    def test_06_5_userValueParserPerf(self):
        """
        Performance test of float/num/seq parser
        """
        # About a x10 increase in parse speed
        use_yaml = False
        parse_func = (SearchExp.parseWithYAMLParser 
                      if use_yaml else SearchExp.parseWUserParser)
                      
        for i in range(10_000):
            parse_func("0.444")
            parse_func("7685")
            parse_func("string")
            parse_func("[1,2,3]")
            parse_func('["blah","fun","danger"]')


    def iterateTilStateChanges(self, state:SearchExp.Parser.State, 
                               processor:SearchExp.Parser.AbstractParser):
        "Helper function to iterate until state changed"
        curr_state = state.mode
        while(state.mode == curr_state):
            processor.ProcessMode(state)

    # ------------- Parser Processor testing --------------------------
    def test_07_00_DefaultParseTest(self):
        "Test some default parser processor logic"

        # fastfoward check to the first letter
        testStr = "   trim"
        state = SearchExp.Parser.State(
            parse_str=testStr
        )
        state.ffwdSpaces()
        self.assertEqual(state.peekLt, testStr[3])

        # empty string check
        emptyStr = ""
        state = SearchExp.Parser.SetInitState(emptyStr)
        self.assertEqual(state.mode, SearchExp.Parser.StateMode.End)

        # non-empty string check
        nonemptyStr = "  obj"
        state = SearchExp.Parser.SetInitState(nonemptyStr)
        self.assertEqual(state.mode, SearchExp.Parser.StateMode.Prop_Obj)

    def test_07_01_EndStateValueCheck(self):
        "Check that processor completes when the End of String is reached"
        
        # check that prop gets picked when hitting EOL
        endTestStr = "obj.p"
        state = SearchExp.Parser.State(
            parse_str=endTestStr,
            start_mode=SearchExp.Parser.State.Mode.Prop_Obj
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.PropDotObjParser)
        self.assertEqual(state.currChain.searchExp.obj, 'obj')
        self.assertEqual(state.currChain.searchExp.prop, 'p')
        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.End)
        
        # check that value closes when running
        testStr = "valuevalue"
        state = SearchExp.Parser.State(
            parse_str=testStr,
            start_mode=SearchExp.Parser.State.Mode.Value
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)
        self.assertEqual(state.currChain.searchExp.value, testStr)
        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.End)

         # check that value closes when running
        testStr2 = '"valuevalue'
        state = SearchExp.Parser.State(
            parse_str=testStr2,
            start_mode=SearchExp.Parser.State.Mode.Value
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)
        self.assertEqual(state.currChain.searchExp.value, testStr2)
        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.End)

    def test_07_10_CompareParserTest(self):
        "Test compare parser processor"

        testStr = "<= abc"
        state = SearchExp.Parser.State(
            parse_str=testStr,
            buildTypeHint=True,
            start_mode=SearchExp.Parser.State.Mode.Comparison
        )

        self.assertEqual(testStr, state.parse_str)

        # first check on < is valid
        SearchExp.Parser.ComparisonParser.ProcessMode(state)
        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.Comparison)
        # 2nd check on = is valid
        SearchExp.Parser.ComparisonParser.ProcessMode(state)
        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.Comparison)
        # 3rd check on ' ' is invalid
        # ffwd to mode value since next valid is 'a'
        SearchExp.Parser.ComparisonParser.ProcessMode(state)
        self.assertNotEqual(state.mode, SearchExp.Parser.State.Mode.Comparison)
        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.Value)
        self.assertEqual(state.currLt, 'a')
        # check typehint and object
        self.assertEqual(state.currChain.searchExp.compareOp, SearchExp.Term.CmpOp.LessEquals)
        self.assertEqual(state.typeHintTyped[0].type, 
                         SearchExp.Parser.TypeHintType.Cmp)
        self.assertEqual(state.typeHintTyped[0].span, (0,2))
        [st,ed] = state.typeHintTyped[0].span
        self.assertEqual(state.parse_str[st:ed], '<=')

        # test with invalid operator and state transition
        testStr = "<<&"
        state = SearchExp.Parser.State(
            parse_str=testStr,
            buildTypeHint=True,
            start_mode=SearchExp.Parser.State.Mode.Comparison
        )
        state.initChain(SearchExp.Chain.CreateSearchExp()) # create to verify compareOp isnt set

        # process until state change
        while(state.mode == SearchExp.Parser.State.Mode.Comparison):
            SearchExp.Parser.ComparisonParser.ProcessMode(state)

        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.Logical)
        self.assertEqual(state.currLt, '&')
        self.assertEqual(state.currChain.searchExp.compareOp, None)
        self.assertEqual(state.typeHintTyped[0].type, 
                         SearchExp.Parser.TypeHintType.Err)
        self.assertEqual(state.typeHintTyped[0].span, (0,2))
        self.assertEqual(state.parse_str[slice(*state.typeHintTyped[0].span)], '<<')

    def test_07_20_PropParserTest(self):
        "Test Prop_obj parser processor"

        testStr = "obj.prop     <  "
        state = SearchExp.Parser.State(
            parse_str=testStr,
            buildTypeHint=True,
            start_mode=SearchExp.Parser.State.Mode.Prop_Obj
        )

        self.assertEqual(testStr, state.parse_str)

        while(state.mode == SearchExp.Parser.State.Mode.Prop_Obj):
            SearchExp.Parser.PropDotObjParser.ProcessMode(state)

        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.Comparison)
        self.assertEqual(state.currChain.searchExp.obj, 'obj')
        self.assertEqual(state.currChain.searchExp.prop, 'prop')

        # 2 test without obj but with period
        state = SearchExp.Parser.State(
            parse_str=".prop  & "
        )
        
        while(state.mode == SearchExp.Parser.State.Mode.Prop_Obj):
            SearchExp.Parser.PropDotObjParser.ProcessMode(state)

        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.Logical)
        self.assertEqual(state.currChain.searchExp.obj, None)
        self.assertEqual(state.currChain.searchExp.prop, 'prop')

        # 3 test without obj, only prop
        state = SearchExp.Parser.State(
            parse_str="prop3  abcd "
        )
        
        self.iterateTilStateChanges(state, SearchExp.Parser.PropDotObjParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.Value)
        self.assertEqual(state.currChain.searchExp.obj, None)
        self.assertEqual(state.currChain.searchExp.prop, 'prop3')

        state = SearchExp.Parser.State(
            parse_str="obj.  < "
        )
        
        self.iterateTilStateChanges(state, SearchExp.Parser.PropDotObjParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.Comparison)
        self.assertEqual(state.currChain.searchExp.obj, 'obj')
        self.assertEqual(state.currChain.searchExp.prop, None)

    def test_07_30_ValueParserTest(self):
        "Test Value parser processor"

        testStr = "textValue     <  "
        state = SearchExp.Parser.State(
            parse_str=testStr,
            buildTypeHint=True,
            start_mode=SearchExp.Parser.State.Mode.Value
        )

        self.assertEqual(testStr, state.parse_str)
        
        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.Comparison)
        self.assertEqual(state.currChain.searchExp.value, 'textValue')

        # 2 test text but has a logic op in the middle
        state = SearchExp.Parser.State(
            parse_str="longtext&continuedafter",
            buildTypeHint=True,
            start_mode=SearchExp.Parser.State.Mode.Value
        )
        
        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.Logical)
        self.assertEqual(state.currChain.searchExp.value, "longtext")

    def test_07_31_ValueGroupParserTest(self):
        "Test Value grouping stuff parser processor"

        # 2 test without obj, only prop
        test_str2 = '"longtext&escaped%by<quotes  l "'
        state = SearchExp.Parser.State(
            parse_str=test_str2,
            start_mode=SearchExp.Parser.State.Mode.Value
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.End)
        self.assertEqual(state.currChain.searchExp.value, test_str2)
        
        # 3 test that brackets work
        test_str3 = '[one, two, three]  &'
        state = SearchExp.Parser.State(
            parse_str=test_str3,
            start_mode=SearchExp.Parser.State.Mode.Value
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.Logical)
        self.assertEqual(state.currChain.searchExp.value, test_str3[:-3])

        # test that brackets nested in quotes work
        test_str4 = '["uhoh&", "i have spaces and a [" ]  &'
        state = SearchExp.Parser.State(
            parse_str=test_str4,
            start_mode=SearchExp.Parser.State.Mode.Value
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.Mode.Logical)
        self.assertEqual(state.currChain.searchExp.value, test_str4[:-3])
    
    

    # ------------- SearchExp Parser -----------------
    @unittest.skip("Deprecated searchExp Parser")
    def test_07_searchParser(self):
        "Test search parser"

        test_dict = {
            "obj" : 'lol',
            "prop" : 'maker',
            "compareOp" : '>',
            "value" : '23',
            "logc" : SearchExp.Term.LogicOp.And
        }
        obj = test_dict['obj']
        prop = test_dict['prop']
        compr = test_dict['compareOp']
        value = test_dict['value']
        logc = test_dict['logc']

        # 1. Regular order test
        searchString = f"{prop} {compr} {value}"
        searchChain, _ = SearchExp.Parse(searchString, includeTypeHint=False)

        for attr in ['compareOp', 'prop', 'value']:
            self.assertEqual(getattr(searchChain.searchExp, attr), test_dict[attr])

        # 2. No spaces
        searchString = f"{prop}{compr}{value}   "
        searchChain, typeHint = SearchExp.Parse(searchString)

        for attr in ['compareOp', 'prop', 'value']:
            self.assertEqual(getattr(searchChain.searchExp, attr), test_dict[attr])

        # Case-insentivity test
        rSpcs = lambda: ' '*randint(0,5)
        for n in range(100):
            searchString = f"{' '*randint(0,5)}{obj}{' '*randint(0,5)}.{' '*randint(0,5)}{prop}{' '*randint(0,5)}{compr}{' '*randint(0,5)}{value}{' '*randint(0,5)}"
            searchChain, _ = SearchExp.Parse(searchString)

            for attr in ['compareOp', 'prop', 'value']:
                self.assertEqual(getattr(searchChain.searchExp, attr), test_dict[attr])

        query2 = {'prop':'name', 'compareOp':'~', 'value':'beauty'}
        searchString2 = f"{obj}.{prop}{compr}{value}{logc}{query2['prop']}{query2['compareOp']}{query2['value']}"
        searchChain2, _ = SearchExp.Parse(searchString2)

        for attr in ['prop', 'obj', 'compareOp', 'value']:
            self.assertEqual(getattr(searchChain2[2].searchExp, attr), query2.get(attr))

        self.assertEqual(searchChain2[1].logicOp, logc)

        for attr in query2:
            self.assertEqual(getattr(searchChain2[2].searchExp, attr), query2[attr])

    def test_07_1_searchExpMatcher(self):
        "Compare Readables to search expression"

        searchString = 'comic.artists = []'

        searchExpList, _ = SearchExp.Parse(searchString)
        searchExp1 = searchExpList.searchExp

        self.assertEqual(searchExp1.obj, 'comic')
        self.assertEqual(searchExp1.prop, 'artists')
        self.assertEqual(searchExp1.compareOp, SearchExp.Term.CmpOp.Equals)
        self.assertEqual(searchExp1.value, '[]')

        comic_details_test = {
            'title': 'Test Title',
            'artistList': ['talent artist 1', 'fantastic artists', 'underrated artist'],
            'tagList': ['many', 'unique', 'objects', 'here']
        }

        readable = Comic('test_id', comic_details=comic_details_test)
        # readable.pageCount = 20
        readable.pageMapping = list(range(20))

        # Test sequence comparisons here
        self.assertEqual(readable.matchSearchChain(searchExpList), False)

        searchExp1.prop = 'groups'
        self.assertEqual(readable.matchSearchChain(searchExpList), True)
        
        searchExp1.prop = 'artists'
        searchExp1.compareOp = SearchExp.Term.CmpOp.Has
        searchExp1.value = 'talent artist 1'
        searchExp1.calcValue = None
        self.assertEqual(readable.matchSearchChain(searchExpList), True)

        searchExp1.compareOp = SearchExp.Term.CmpOp.Equals
        searchExp1.value = 'talent artist 1'
        searchExp1.calcValue = None
        self.assertEqual(readable.matchSearchChain(searchExpList), False)

        searchExp1.compareOp = SearchExp.Term.CmpOp.NotHas
        searchExp1.value = 'talent artist 1'
        searchExp1.calcValue = None
        self.assertEqual(readable.matchSearchChain(searchExpList), False)

        searchExp1.compareOp = SearchExp.Term.CmpOp.Has
        searchExp1.value = 'bad artist'
        searchExp1.calcValue = None
        self.assertEqual(readable.matchSearchChain(searchExpList), False)

        searchExp1.prop = 'tg'
        searchExp1.compareOp = SearchExp.Term.CmpOp.Has
        searchExp1.value = 'unique'
        searchExp1.calcValue = None
        self.assertEqual(readable.matchSearchChain(searchExpList), True)
        
        searchExp1.value = 'blah'
        searchExp1.calcValue = None
        self.assertEqual(readable.matchSearchChain(searchExpList), False)

        # Test truncated syntax
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('t=m')), False)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('t=Test Title')), True)

        # Test list comparison
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('a #  bad artist ')), False)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags # here')), True)

        # Test list length numeric comparison
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('.title > 4')), True)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags = 4')), True)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags > 2 ')), True)

        # Test seq compare
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('title # title')), True)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags # unique')), True)

        # Test list compare 2 lists
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags = [here, blah]')), False)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags # [here, unique]')), True)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags # [here, unique, objects, many]')), True)

        # Test logical & and | comparisons
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags # [here, unique] & .tags # there')), False)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags # [here, unique] & .tags # many')), True)

        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags # [here, unique] & .tags # there')), False)

        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags # [here, Pokemon] | .tags # Pikachu')), False)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags # [here, unique] | .tags # Marcargo')), True)

        # Testing number comparisons
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount=20')), True)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount<50')), True)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount<=20')), True)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount>=40')), False)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount>30')), False)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount~21')), True)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount~24')), False)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount~20.1')), True)

    @unittest.skip("You guessed it, more performance. Also object caching means its irrelevant")
    def test_07_2_ParserPerformance(self):
        "Testing performance of searchExp"

        searchExp:SearchExp = SearchExp('t:hello')
        propValue = 'hello'
        
        for i in range(100_000):
            SearchExp.EvalSearchExp(propValue, searchExp.compareOp, searchExp.value, skipYAMLParse=True)


    def test_08_ParserIncomplete(self):
        "Testing bad search parser strings"

        # Testing all the edge cases in the manual
        list_comp = list(SearchExp.Term.CmpOp.ALL)
        list_log = list(SearchExp.Term.LogicOp.ALL)

        test_dicts = [{
            'obj':   ''.join(ascii_letters[randint(0, len(ascii_letters)-1)] for i in range(7)),
            'prop':  ''.join(ascii_letters[randint(0, len(ascii_letters)-1)] for i in range(5)),
            'value': ''.join(ascii_letters[randint(0, len(ascii_letters)-1)] for i in range(3)),
            'compareOp': list_comp[randint(0,len(list_comp)-1)]
        } for i in range(20)]

        # One letter prop name
        propName = ascii_letters[2]
        searchChain, typeHint = SearchExp.Parse(f'{propName}')
        self.assertEqual(searchChain[0].searchExp.prop, propName)

        # Only comparison
        compareOp = test_dicts[2]["compareOp"]
        searchChain, typeHint = SearchExp.Parse(f'{compareOp}')
        self.assertEqual(searchChain[0].searchExp.compareOp, compareOp)

        compareOp = '<'
        searchChain, typeHint = SearchExp.Parse(f'{compareOp}')
        self.assertEqual(searchChain[0].searchExp.compareOp, compareOp)

        # Only logical
        logc = list_log[randint(0,1)]
        searchChain, typeHint = SearchExp.Parse(f'{logc}')
        self.assertEqual(searchChain[1].logicOp, logc)

        # Incomplete prop comparison op
        for test_dict in test_dicts:
            searchChain, typeHint = SearchExp.Parse(f'{test_dict["prop"]} {test_dict["compareOp"]}')
            self.assertEqual(searchChain[0].searchExp.prop, test_dict["prop"])
            self.assertEqual(searchChain[0].searchExp.compareOp, test_dict["compareOp"])

        # Incomplete prop compare value operator
        for test_dict in test_dicts:
            logc = list_log[randint(0,1)]
            [searchChain, typeHint] = SearchExp.Parse(f'{test_dict["obj"]}   .  {test_dict["prop"]} {test_dict["compareOp"]} {test_dict["value"]} {logc}')
            self.assertEqual(searchChain[0].searchExp.prop, test_dict["prop"])
            self.assertEqual(searchChain[0].searchExp.obj, test_dict["obj"])
            self.assertEqual(searchChain[0].searchExp.compareOp, test_dict["compareOp"])
            self.assertEqual(searchChain[0].searchExp.value, test_dict["value"])
            self.assertEqual(searchChain[1].logicOp, logc)

        for i in range(10):
            logc1 = list_log[randint(0,1)]
            logc2 = list_log[randint(0,1)]
            so, th = SearchExp.Parse(f'{logc1} {logc2}')
            self.assertEqual(so[0].logicOp, logc1)
            self.assertEqual(so[1].logicOp, logc2)



    def test_09_typeHintTesting(self):
        "Validating type hint stuff"

        list_comp = list(SearchExp.Term.CmpOp.ALL)
        list_log = list(SearchExp.Term.LogicOp.ALL)

        test_dicts = [{
            'obj':   ''.join(ascii_letters[randint(0, len(ascii_letters)-1)] for i in range(7)),
            'prop':  ''.join(ascii_letters[randint(0, len(ascii_letters)-1)] for i in range(5)),
            'value': ''.join(ascii_letters[randint(0, len(ascii_letters)-1)] for i in range(3)),
            'compareOp': list_comp[randint(0,len(list_comp)-1)]
        } for i in range(20)]

        for n in range(100):
            test_dict = test_dicts[randint(0,19)]
            searchString = f"{' '*randint(0,5)}{test_dict['obj']}{' '*randint(0,5)}.{' '*randint(0,5)}{test_dict['prop']}{' '*randint(0,5)}{test_dict['compareOp']}{' '*randint(0,5)}{test_dict['value']}{' '*randint(0,5)}"
            searchChain, typeHintArr = SearchExp.Parse(searchString, includeTypeHint=True)

            typeObjs = [test_dict['obj'], test_dict['prop'], test_dict['compareOp'], test_dict['value']]
            hint_pt = 0
            for typeHint in typeHintArr:
                self.assertEqual(searchString[typeHint[0]:typeHint[1]], typeObjs[hint_pt])
                hint_pt += 1

            hint_pt = 0
            currChain = searchChain
            while currChain:
                if currChain.isSearchExp:
                    for attr in SearchExp.attrStrings:
                        if getattr(currChain.searchExp, attr, None):
                            typeHint = typeHintArr[hint_pt]
                            self.assertEqual(getattr(currChain.searchExp, attr), searchString[typeHint[0]:typeHint[1]])
                            hint_pt += 1
                elif not currChain.isSearchExp:
                    typeHint = typeHintArr[hint_pt]
                    self.assertEqual(currChain.logicOp, searchString[typeHint[0]:typeHint[1]])
                    hint_pt += 1
                
                currChain = currChain.next


            # for searchTerm in searchChain:
            #     if isinstance(searchTerm, SearchExp):
            #         for attr in SearchExp.attrStrings:
            #             if getattr(searchTerm, attr, None):
            #                 typeHint = typeHintArr[hint_pt]
            #                 self.assertEqual(getattr(searchTerm, attr), searchString[typeHint[0]:typeHint[1]])
            #                 hint_pt += 1
            #     elif isinstance(searchTerm, SearchExp.Term):
            #         typeHint = typeHintArr[hint_pt]
            #         self.assertEqual(searchTerm.term, searchString[typeHint[0]:typeHint[1]])
            #         hint_pt += 1


    def test_extra1_set_string_perf(self):
        "Check how fast list to set conversion is to searching"

        ex_list = "the quick brown fox leaped over the red fence".split()
        exempt_list = "the quick orange mink leaped into a purple burrow".split()

        test_set = True
        pre_set = set(ex_list)
        # if set is cached, perf is about equal
        # if set is not cached, perf is about x1.7

        for i in range(1_000_000):
            test_word = choice(exempt_list)
            if test_set:
                test_word = test_word in pre_set
            else:
                test_result = test_word in ex_list
            


if __name__ == '__main__':
    unittest.main()