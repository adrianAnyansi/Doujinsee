from datetime import datetime, date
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

import sys
import os.path as os_path
sys.path.append(os_path.dirname(os_path.dirname(os_path.dirname(__file__))))
# from dds_utils import *
from util.SearchExpModule import SearchExp
from data.DatabaseModules import Comic

unittestLogger = logging.getLogger(__name__)

class SearchParserTest(unittest.TestCase):
    """
    Testing SearchExp equations and output
    """

    def yamlParseAssert(self, str_val:str, expected_val:SearchExp.PropTypeNSeq):
        "Helper function for testing"
        self.assertEqual(
            SearchExp.Parser.parseWithYAMLParser(str_val), expected_val)

    def test_01_1_yamlParserNumber(self):
        "Parse number correctly from string"

        self.assertEqual(SearchExp.Parser.parseWithYAMLParser('1'), 1)
        self.assertEqual(SearchExp.Parser.parseWithYAMLParser('    1'), 1)
        self.assertEqual(SearchExp.Parser.parseWithYAMLParser('    1      '), 1)
        self.assertEqual(SearchExp.Parser.parseWithYAMLParser('01'), 1)
        
        self.assertEqual(SearchExp.Parser.parseWithYAMLParser('100'), 100)
        self.assertEqual(SearchExp.Parser.parseWithYAMLParser('1_000'), 1000)

        self.assertEqual(SearchExp.Parser.parseWithYAMLParser('-5'), -5)

        self.assertEqual(SearchExp.Parser.parseWithYAMLParser('0.2'), 0.2)
        self.assertEqual(SearchExp.Parser.parseWithYAMLParser('.2'), 0.2)

        # Do not parse division symbol
        self.assertEqual(SearchExp.Parser.parseWithYAMLParser('1/4'), '1/4')
        
        # self.assertEqual(SearchExp.Parser.parseWithYAMLParser('0x5'), 5) # works but not needed

    def test_01_2_yamlParserBool(self):
        "Parse bool correctly from string"

        self.yamlParseAssert('true', True)
        self.yamlParseAssert('True', True)
        self.yamlParseAssert('TRUE', True)
        self.yamlParseAssert('  true   ', True)

        self.yamlParseAssert('false', False)
        self.yamlParseAssert('False', False)

        # No string 
        self.yamlParseAssert('truthy', 'truthy')

    def test_01_3_yamlParserString(self):
        "Parse string from string"
        
        self.yamlParseAssert('string', 'string')
        # test internal quotes
        self.yamlParseAssert('"true"', 'true')
        self.yamlParseAssert("'true'", 'true')
        
        # raw string does not work
        self.yamlParseAssert('r"true"', 'r"true"')

        # digits do not change string
        self.yamlParseAssert("abc123", 'abc123')
        self.yamlParseAssert("123doremi", '123doremi')

        # check spaces do not change type 
        self.yamlParseAssert("abc 123", 'abc 123')
        self.yamlParseAssert("123 doremi", '123 doremi')
        self.yamlParseAssert("true doremi", 'true doremi')
        self.yamlParseAssert("you and me", 'you and me')

        # unclosed quote will cause an exception
        # self.yamlParseAssert('"lead quote', '"lead quote')
        # self.yamlParseAssert('trail quote', 'trail quote"')
        
        self.yamlParseAssert('internal"quote', 'internal"quote')
        self.yamlParseAssert('quote " spaced', 'quote " spaced')

        # Folded scalars need a new line
        # self.yamlParseAssert('> this is a long comment', '> this is a long comment')

    def test_01_4_yamlParserDate(self):
        "Parse string from string"
        
        self.yamlParseAssert('2025-09-20', date(2025,9,20))

        # need to do a full timestamp
        self.yamlParseAssert('2025-09-20T12:00:00', datetime(2025,9,20,12))

        # No other options for relative, well I needed the object anyways

    def test_01_5_yamlParserCollection(self):
        "Parse string from string"
        
        self.yamlParseAssert('[1,2,3]', [1,2,3])
        self.yamlParseAssert('[1,a2,3]', [1,'a2',3])

        self.yamlParseAssert('[ab ba, data, 345dkl]', ['ab ba','data', '345dkl'])
        # Not possible with this 
        # self.yamlParseAssert('[one,two,,four,five]', ['one', 'two', "", "four", "five"])
        self.yamlParseAssert('[trailing,]', ['trailing'])

        self.yamlParseAssert('["blah"]', ['blah'])
        self.yamlParseAssert('[blah"]', ['blah"'])

        self.yamlParseAssert('"[blah]"', "[blah]")
        self.yamlParseAssert('"[blah"', "[blah")
        self.yamlParseAssert('["b]ah"]', ["b]ah"])
        self.yamlParseAssert('["[blah]"]', ["[blah]"])
        self.yamlParseAssert('"[[blah]]"', "[[blah]]")


    @unittest.skip("Relative date parser is not ready")
    def test_02_5_userValueParserRelativeDate(self):
        "Parse relative date from string"

        pass 
    
    @unittest.skip("Not currently working on this")
    def test_06_userValueParserNumber(self):
        """
        Testing user value evaluation for numbers
        """

        # number testing
        self.assertEqual(SearchExp.Parser.parseWUserParser('simple string'), 'simple string')
        self.assertEqual(SearchExp.Parser.parseWUserParser('543'), 543)
        self.assertEqual(SearchExp.Parser.parseWUserParser('   4   '), 4)
        self.assertEqual(SearchExp.Parser.parseWUserParser('12 34'), "12 34")
        self.assertEqual(SearchExp.Parser.parseWUserParser('-24'), -24) # minus sign not interpreted
        self.assertEqual(SearchExp.Parser.parseWUserParser('12.345'), 12.345)
        self.assertEqual(SearchExp.Parser.parseWUserParser('.345'), 0.345)

        # This could be a number (division), a date (Jan 4th) or a string.
        # Need a different parser for this logic
        # self.assertEqual(SearchExp.Parser.parseWUserParser('1/4'), 1/4) # division sign is ignored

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
        self.assertEqual(SearchExp.Parser.parseWUserParser('"234'), "234") # dbl quote is ignored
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
            start_mode=SearchExp.Parser.State.ParseMode.Prop_Obj
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.PropDotObjParser)
        self.assertEqual(state.currChain.searchExp.obj, 'obj')
        self.assertEqual(state.currChain.searchExp.prop, 'p')
        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.End)
        
        # check that value closes when running
        testStr = "valuevalue"
        state = SearchExp.Parser.State(
            parse_str=testStr,
            start_mode=SearchExp.Parser.State.ParseMode.Value
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)
        self.assertEqual(state.currChain.searchExp.value, testStr)
        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.End)

        testStr = "prop "
        state = SearchExp.Parser.State(
            parse_str=testStr,
            start_mode=SearchExp.Parser.State.ParseMode.Prop_Obj
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.PropDotObjParser)
        self.assertEqual(state.currChain.searchExp.prop, testStr.strip())
        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.End)

         # check that value closes in quotes
        testStr2 = '"valuevalue'
        state = SearchExp.Parser.State(
            parse_str=testStr2,
            start_mode=SearchExp.Parser.State.ParseMode.Value
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)
        self.assertEqual(state.currChain.searchExp.value, testStr2)
        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.End)

    def test_07_10_CompareParserTest(self):
        "Test compare parser processor"

        testStr = "<= abc"
        state = SearchExp.Parser.State(
            parse_str=testStr,
            buildTypeHint=True,
            start_mode=SearchExp.Parser.State.ParseMode.Comparison
        )

        self.assertEqual(testStr, state.parse_str)

        # first check on < is valid
        SearchExp.Parser.ComparisonParser.ProcessMode(state)
        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Comparison)
        # 2nd check on = is valid
        SearchExp.Parser.ComparisonParser.ProcessMode(state)
        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Comparison)
        # 3rd check on ' ' is invalid
        # ffwd to mode value since next valid is 'a'
        SearchExp.Parser.ComparisonParser.ProcessMode(state)
        self.assertNotEqual(state.mode, SearchExp.Parser.State.ParseMode.Comparison)
        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Value)
        self.assertEqual(state.peekLt, 'a')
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
            start_mode=SearchExp.Parser.State.ParseMode.Comparison
        )
        state.initChain(SearchExp.Chain.CreateSearchExp()) # create to verify compareOp isnt set

        # process until state change
        while(state.mode == SearchExp.Parser.State.ParseMode.Comparison):
            SearchExp.Parser.ComparisonParser.ProcessMode(state)

        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Logical)
        self.assertEqual(state.peekLt, '&')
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
            start_mode=SearchExp.Parser.State.ParseMode.Prop_Obj
        )

        self.assertEqual(testStr, state.parse_str)

        while(state.mode == SearchExp.Parser.State.ParseMode.Prop_Obj):
            SearchExp.Parser.PropDotObjParser.ProcessMode(state)

        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Comparison)
        self.assertEqual(state.currChain.searchExp.obj, 'obj')
        self.assertEqual(state.currChain.searchExp.prop, 'prop')

        # 2 test without obj but with period
        state = SearchExp.Parser.State(
            parse_str=".prop  & "
        )
        
        while(state.mode == SearchExp.Parser.State.ParseMode.Prop_Obj):
            SearchExp.Parser.PropDotObjParser.ProcessMode(state)

        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Logical)
        self.assertEqual(state.currChain.searchExp.obj, None)
        self.assertEqual(state.currChain.searchExp.prop, 'prop')

        # 3 test without obj, only prop
        state = SearchExp.Parser.State(
            parse_str="prop3  abcd "
        )
        
        self.iterateTilStateChanges(state, SearchExp.Parser.PropDotObjParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Value)
        self.assertEqual(state.currChain.searchExp.obj, None)
        self.assertEqual(state.currChain.searchExp.prop, 'prop3')

        state = SearchExp.Parser.State(
            parse_str="obj.  < "
        )
        
        self.iterateTilStateChanges(state, SearchExp.Parser.PropDotObjParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Comparison)
        self.assertEqual(state.currChain.searchExp.obj, 'obj')
        self.assertEqual(state.currChain.searchExp.prop, None)

    def test_07_30_ValueParserTest(self):
        "Test Value parser processor"

        testStr = "textValue     <  "
        state = SearchExp.Parser.State(
            parse_str=testStr,
            buildTypeHint=True,
            start_mode=SearchExp.Parser.State.ParseMode.Value
        )

        self.assertEqual(testStr, state.parse_str)
        
        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Comparison)
        self.assertEqual(state.currChain.searchExp.value, 'textValue')

        # 2 test text but has a logic op in the middle
        state = SearchExp.Parser.State(
            parse_str="longtext&continuedafter",
            buildTypeHint=True,
            start_mode=SearchExp.Parser.State.ParseMode.Value
        )
        
        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Logical)
        self.assertEqual(state.currChain.searchExp.value, "longtext")

    def test_07_31_ValueGroupParserTest(self):
        "Test Value grouping stuff parser processor"

        # 1 test string with spaces but no quotes
        test_str1 = 'string but no spaces'
        state = SearchExp.Parser.State(
            parse_str=test_str1,
            start_mode=SearchExp.Parser.State.ParseMode.Value
        )
        
        # No quotes, so expect only string
        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)
        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Prop_Obj)
        self.assertEqual(state.currChain.searchExp.value, 'string')

        # 2 test with single quote
        state = SearchExp.Parser.State(
            parse_str="'string with spaces'",
            start_mode=SearchExp.Parser.State.ParseMode.Value
        )
        
        # No quotes, so expect only string
        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)
        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.End)
        self.assertEqual(state.currChain.searchExp.value, "'string with spaces'")

        # 3 test with double quotes and escaped characters
        test_str2 = '"longtext&escaped%by<quotes  l "'
        state = SearchExp.Parser.State(
            parse_str=test_str2,
            start_mode=SearchExp.Parser.State.ParseMode.Value
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.End)
        self.assertEqual(state.currChain.searchExp.value, test_str2)
        
        # 3 test that brackets work
        test_str3 = '[one, two, three]  &'
        state = SearchExp.Parser.State(
            parse_str=test_str3,
            start_mode=SearchExp.Parser.State.ParseMode.Value
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Logical)
        self.assertEqual(state.currChain.searchExp.value, test_str3[:-3])

        # 4 test that brackets nested in quotes work
        test_str4 = '["uhoh&", "i have spaces and a [" ]  &'
        state = SearchExp.Parser.State(
            parse_str=test_str4,
            start_mode=SearchExp.Parser.State.ParseMode.Value
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Logical)
        self.assertEqual(state.currChain.searchExp.value, test_str4[:-3])

        # 5 test that quotes are ignored when not at beginning of element
        # TODO: Not current handled by parser
        # test_str5 = '[text has a " in the middle, element two ]  &'
        # state = SearchExp.Parser.State(
        #     parse_str=test_str5,
        #     start_mode=SearchExp.Parser.State.ParseMode.Value
        # )

        # self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)

        # self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Logical)
        # self.assertEqual(state.currChain.searchExp.value, test_str4[:-3])

        # 6 test that end bracket in quotes are ignored
        test_str6 = '["ignore [", "rng element" ]  &'
        state = SearchExp.Parser.State(
            parse_str=test_str6,
            start_mode=SearchExp.Parser.State.ParseMode.Value
        )

        self.iterateTilStateChanges(state, SearchExp.Parser.ValueParser)

        self.assertEqual(state.mode, SearchExp.Parser.State.ParseMode.Logical)
        self.assertEqual(state.currChain.searchExp.value, test_str6[:-3])
    

    # ------------ Updated SearchExp Parser ------------------

    def test_8_01_searchExpSingleValidParser(self):
        "Test parsing a single SearchExp into a multiple Chain"

        searchExpStr = "prop < 3 "
        [chain, typeHints] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)

        self.assertTrue(chain.isSearchExp)
        self.assertEqual(chain.searchExp.value, '3')
        self.assertTrue(chain.searchExp.valid)
        self.assertTrue(chain.isChainValid())

        # Check incomplete parser
        searchExpStr = "prop <>       b "
        [chain, _typeHints] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)
        
        self.assertTrue(chain.isSearchExp)
        self.assertEqual(chain.searchExp.valid, True)

        # Check obj parser too
        searchExpStr = "obj.prop = 777,777,77"
        [chain, _typeHints] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)
        
        self.assertTrue(chain.isSearchExp)
        self.assertEqual(chain.searchExp.obj, 'obj')
        self.assertIsNotNone(chain.searchExp.prop, 'prop')
        self.assertIsNotNone(chain.searchExp.compareOp, '=')
        self.assertIsNotNone(chain.searchExp.value, '777,777,77')
        self.assertEqual(chain.searchExp.valid, True)

    def test_8_02_searchExpSingleInValidParser(self):
        "Test parsing a single SearchExp but invalid only"

        searchExpStr = "prop <     "
        [chain, typeHints] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)

        self.assertTrue(chain.isSearchExp)
        self.assertEqual(chain[0].searchExp.obj, None)
        self.assertEqual(chain[0].searchExp.prop, 'prop')
        self.assertEqual(chain[0].searchExp.compareOp, '<')
        self.assertEqual(chain[0].searchExp.value, None)
        self.assertEqual(chain.searchExp.valid, False)
        self.assertEqual(chain.isChainValid(), False)

        searchExpStr = "<> [1,2]"
        [chain, typeHints] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)

        self.assertTrue(chain.isSearchExp)
        self.assertEqual(chain[0].searchExp.obj, None)
        self.assertEqual(chain[0].searchExp.compareOp, '<>')
        self.assertEqual(chain[0].searchExp.value, '[1,2]')
        self.assertEqual(chain.searchExp.valid, False)
        self.assertEqual(chain.isChainValid(), False)

    def test_9_01_searchExpMultipleParser(self):
        "Test multiple SearchExp.Chain parsing"

        searchExpStr = ".prop <    value & "
        [chain, typeHints] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)

        self.assertTrue(chain.isSearchExp)
        self.assertEqual(chain.isChainValid(), True)
        self.assertEqual(chain[0].searchExp.obj, None)
        self.assertEqual(chain[0].searchExp.prop, 'prop')
        self.assertEqual(chain[0].searchExp.compareOp, '<')
        self.assertEqual(chain[0].searchExp.value, 'value')
        self.assertEqual(chain[1].logicOp, SearchExp.Term.LogicOp.And)

        # Test multiple chains together
        searchExpStr = 'prop # [1,2,3,4] | obj2.amt < 23'
        [chain, typeHints] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)

        # self.assertEqual(chain.isChainValid(), True)

        self.assertEqual(chain[0].searchExp.obj, None)
        self.assertEqual(chain[0].searchExp.prop, 'prop')
        self.assertEqual(chain[0].searchExp.compareOp, SearchExp.Term.CmpOp.Has)
        self.assertEqual(chain[0].searchExp.value, '[1,2,3,4]')

        self.assertEqual(chain[1].logicOp, SearchExp.Term.LogicOp.Or)

        self.assertEqual(chain[2].searchExp.obj, 'obj2')
        self.assertEqual(chain[2].searchExp.prop, 'amt')
        self.assertEqual(chain[2].searchExp.compareOp, SearchExp.Term.CmpOp.LessThan)
        self.assertEqual(chain[2].searchExp.value, '23')

    def test_9_02_searchExpMultipleNoLgcParser(self):

        # Test multiple chains together
        [prop1, cp1, val1] = ['prop', SearchExp.Term.CmpOp.Has, str([5,5,5])]
        [prop2, cp2, val2] = ['bop', SearchExp.Term.CmpOp.RangeLRE, str([2,3])]

        searchExpStr = f'{prop1} {cp1} {val1} {prop2}{cp2}{val2}'
        [chain, typeHints] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)

        self.assertEqual(chain.isChainValid(), True)

        self.assertEqual(chain[0].searchExp.prop, prop1)
        self.assertEqual(chain[0].searchExp.compareOp, cp1)
        self.assertEqual(chain[0].searchExp.value, val1)

        self.assertEqual(chain[1].searchExp.prop, prop2)
        self.assertEqual(chain[1].searchExp.compareOp, cp2)
        self.assertEqual(chain[1].searchExp.value, val2)

        # Test double logic operator
        lgOp = SearchExp.Term.LogicOp.And
        searchExpStr = f'{prop1}{cp1}{val1} {lgOp} {lgOp} {prop2}{cp2}{val2}'
        [chain, _] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)

        self.assertEqual(chain.isChainValid(), True)

        self.assertEqual(chain[0].searchExp.prop, prop1)
        self.assertEqual(chain[0].searchExp.compareOp, cp1)
        self.assertEqual(chain[0].searchExp.value, val1)

        self.assertEqual(chain[1].logicOp, lgOp)
        self.assertEqual(chain[2].logicOp, lgOp)

        self.assertEqual(chain[3].searchExp.prop, prop2)
        self.assertEqual(chain[3].searchExp.compareOp, cp2)
        self.assertEqual(chain[3].searchExp.value, val2)

    def test_10_01_searchChainValidateTest(self):
        "Test searchExp validation"

        searchExpStr = "prop = search"
        [searchChain, _] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)
        validChain = SearchExp.Evaluator.ValidateChain(searchChain, getPartial=False)
        self.assertEqual(validChain, searchChain)

        # invalid chain, logical in middle
        searchExpStr = "prop & & search"
        [searchChain, _] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)
        validChain = SearchExp.Evaluator.ValidateChain(searchChain, getPartial=False)
        self.assertEqual(validChain, None)

        # invalid chain, ends with logical
        searchExpStr = "prop < search &"
        [searchChain, _] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)
        validChain = SearchExp.Evaluator.ValidateChain(searchChain, getPartial=False)
        self.assertEqual(validChain, None)

    def test_10_02_searchChainMultiValidateTest(self):
        "Test searchExp multi chain validation"

        # valid multiple chain
        searchExpStr = "prop = search | doc.bah # [1,2,3] & lop = 2"
        [searchChain, typeHint] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)
        validChain = SearchExp.Evaluator.ValidateChain(searchChain, getPartial=False)
        self.assertEqual(validChain, searchChain)

        # invalid multiple chain
        searchExpStr = "prop = search | doc.bah #* [1,2,3] & lop = 2"
        [searchChain, typeHint] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)
        validChain = SearchExp.Evaluator.ValidateChain(searchChain, getPartial=False)
        print(f"first chain {searchChain[0]}")
        self.assertEqual(validChain, None)

    def test_10_03_partialChainValidateTest(self):
        "Test searchExp validation"

        searchExpStr = "prop = search prop2 < 5"
        [searchChain, _] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)
        partialChain = SearchExp.Evaluator.ValidateChain(searchChain, getPartial=True)
        partialExpStr = "prop = search | prop2 < 5"
        [expectedChain, _] = SearchExp.Parser.ParseSearchExpStr(partialExpStr)
        self.assertEqual(str(partialChain), str(expectedChain))

        # invalid chain, ends with logical
        searchExpStr = "prop < search &"
        [searchChain, _] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)
        partialChain = SearchExp.Evaluator.ValidateChain(searchChain, getPartial=True)
        partialExpStr = "prop < search"
        [expectedChain, _] = SearchExp.Parser.ParseSearchExpStr(partialExpStr)
        self.assertEqual(str(partialChain), str(expectedChain))

        # invalid chain, starts with logical
        searchExpStr = "& prop < search"
        [searchChain, _] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)
        partialChain = SearchExp.Evaluator.ValidateChain(searchChain, getPartial=True)
        partialExpStr = "prop < search"
        [expectedChain, _] = SearchExp.Parser.ParseSearchExpStr(partialExpStr)
        self.assertEqual(str(partialChain), str(expectedChain))

        # invalid chain, first searchExp is incomplete
        searchExpStr = "prop <  & prop2 <> [5,5]"
        [searchChain, _] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)
        partialChain = SearchExp.Evaluator.ValidateChain(searchChain, getPartial=True)
        partialExpStr = "prop2 <> [5,5]"
        [expectedChain, _] = SearchExp.Parser.ParseSearchExpStr(partialExpStr)
        self.assertEqual(str(partialChain), str(expectedChain))

        # invalid chain, 2nd searchExp is incomplete
        searchExpStr = "prop < 5 & prop2 <>"
        [searchChain, _] = SearchExp.Parser.ParseSearchExpStr(searchExpStr)
        partialChain = SearchExp.Evaluator.ValidateChain(searchChain, getPartial=True)
        partialExpStr = "prop < 5"
        [expectedChain, _] = SearchExp.Parser.ParseSearchExpStr(partialExpStr)
        self.assertEqual(str(partialChain), str(expectedChain))

    ##############################################################################
    #              Testing on Readables
    ##############################################################################

    def test_11_1_searchExpMatcher(self):
        """
        Compare Readables to search expression
        This also doubles to test pulling compare values from readable
        As well as testing the SearchExp.Eval logic
        """

        searchString = 'comic.artists = []'
        searchExpChain, _ = SearchExp.Parse(searchString)
        searchExp1 = searchExpChain.searchExp

        comic_details_test = {
            'title': 'Test Title',
            'artistList': ['talent artist 1', 'fantastic artists', 'underrated artist'],
            'tagList': ['many', 'unique', 'objects', 'here']
        }

        readable = Comic('test_id', comic_details=comic_details_test)
        readable.pageMapping = list(range(20))

        # Empty comparison should be true
        self.assertEqual(readable.matchSearchChain(None), True)

        # Test sequence comparisons here
        self.assertEqual(readable.matchSearchChain(searchExpChain), False)

        searchExp1.prop = 'groups'
        self.assertEqual(readable.matchSearchChain(searchExpChain), True)
        
        searchExp1.prop = 'artists'
        searchExp1.compareOp = SearchExp.Term.CmpOp.Has
        searchExp1.value = 'talent artist 1'
        searchExp1.calcValue = None
        self.assertEqual(readable.matchSearchChain(searchExpChain), True)

        searchExp1.compareOp = SearchExp.Term.CmpOp.Equals
        searchExp1.value = 'talent artist 1'
        searchExp1.calcValue = None
        self.assertEqual(readable.matchSearchChain(searchExpChain), False)

        searchExp1.compareOp = SearchExp.Term.CmpOp.NotHas
        searchExp1.value = 'talent artist 1'
        searchExp1.calcValue = None
        self.assertEqual(readable.matchSearchChain(searchExpChain), False)

        searchExp1.compareOp = SearchExp.Term.CmpOp.Has
        searchExp1.value = 'bad artist'
        searchExp1.calcValue = None
        self.assertEqual(readable.matchSearchChain(searchExpChain), False)

        searchExp1.prop = 'tg'
        searchExp1.compareOp = SearchExp.Term.CmpOp.Has
        searchExp1.value = 'unique'
        searchExp1.calcValue = None
        self.assertEqual(readable.matchSearchChain(searchExpChain), True)
        
        searchExp1.value = 'blah'
        searchExp1.calcValue = None
        self.assertEqual(readable.matchSearchChain(searchExpChain), False)

    def test_11_2_searchExpParseMatcher(self):
        """
        Compare Readables to string expression
        This also doubles to test pulling compare values from readable
        As well as testing the SearchExp.Eval logic
        """ 

        comic_details_test = {
            'title': 'Test Title',
            'artistList': ['talent artist 1', 'fantastic artists', 'underrated artist'],
            'tagList': ['many', 'unique', 'objects', 'here']
        }

        readable = Comic('test_id', comic_details=comic_details_test)
        readable.pageMapping = list(range(20))

        # Test truncated syntax
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('t=m')), False)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('t="Test Title"')), True)

        # Test list comparison
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('a #  "bad artist" ')), False)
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
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('tags # [here, unique] | .tags # Marcargo | a # 343')), True)

        # Testing number comparisons
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount=20')), True)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount<50')), True)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount<=20')), True)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount>=40')), False)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount>30')), False)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount~21')), True)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount~24')), False)
        self.assertEqual(readable.matchSearchChain(SearchExp.ParseText('pageCount~20.1')), True)

    def test_11_3_searchExpEvalTest(self):
        "Directly test logic collapse"

        self.assertEqual(SearchExp.Eval([True], SearchExp.ParseText("prop = True")), True)
        self.assertEqual(SearchExp.Eval([True], SearchExp.ParseText("prop = False")), False)

        self.assertEqual(SearchExp.Eval([True, True], 
                         SearchExp.ParseText("prop = True & prop = True")), True)
        # shortcut OR, 2nd is not evaluated
        self.assertEqual(SearchExp.Eval([True, False], 
                         SearchExp.ParseText("prop = True | prop ## False")), True)
        # shortcut AND, 2nd is not evaluated
        self.assertEqual(SearchExp.Eval([False, True], 
                         SearchExp.ParseText("prop = True & prop ## True")), False)
        
        # AND all
        self.assertEqual(SearchExp.Eval([True, True, True], 
                         SearchExp.ParseText("prop = True & prop = True & prop = True")), True)
        # shortcut AND, 2nd & 3rd are ignored
        self.assertEqual(SearchExp.Eval([False, True, True], 
                         SearchExp.ParseText("prop = True & prop = True & prop ## True")), False)
        # shortcut AND, skipping 2 but check OR 3
        self.assertEqual(SearchExp.Eval([False, True, True], 
                         SearchExp.ParseText("prop = True & prop ## True | prop = True")), True)
        
        # OR all
        self.assertEqual(SearchExp.Eval([True, True, True], 
                         SearchExp.ParseText("prop = False | prop = False | prop = True")), True)
        # shortcut OR, 2nd & 3rd are ignored
        self.assertEqual(SearchExp.Eval([True, True, True], 
                         SearchExp.ParseText("prop = True | prop ## False | prop ## True")), True)
        # shortcut OR, skip 2 but check AND 3
        self.assertEqual(SearchExp.Eval([True, True, False], 
                         SearchExp.ParseText("prop = True | prop ## False & prop = True")), False)

    @unittest.skip("You guessed it, more performance. Also object caching means its irrelevant")
    def test_07_2_ParserPerformance(self):
        "Testing performance of searchExp"

        searchExp:SearchExp = SearchExp('t:hello')
        propValue = 'hello'
        
        for i in range(100_000):
            SearchExp.Evaluator.EvalSearchExp(propValue, searchExp.compareOp, searchExp.value, skipYAMLParse=True)


    @unittest.skip("Perf testing")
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