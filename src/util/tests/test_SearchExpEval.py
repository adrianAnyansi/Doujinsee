import unittest

from random import randint, random, shuffle, choice
# from random import choice as randchoice
import logging
from string import ascii_letters
import json

import sys
import os.path as os_path
sys.path.append(os_path.dirname(os_path.dirname(os_path.dirname(__file__))))

# from dds_utils import *
from data.DatabaseModules import ComicJSONEncoder
from ui.SearchFilterModule import SearchFilter
from util.SearchExpModule import SearchExp

unittestLogger = logging.getLogger(__name__)

class SearchComparison(unittest.TestCase):
    """
    Testing SearchExp comparisons after evaluation
    """
    # Test all the comparisons between value types

    def test_01_EqualsEquations(self):
        "Test simple equals comparisons"

        SearchExp.CmpObj.ValueType.STRING.getPyTypes()

        def compareEquals(val1, val2):
            return SearchExp.Evaluator.EqualsComparisonHandler(
                    SearchExp.CmpObj(val1), SearchExp.CmpObj(val2))

        str1 = 'strA'
        str2 = 'strB'
        str3 = 'stra' # case-insensitive comparison

        # op = SearchExp.Term.Operator.Equals
        self.assertEqual(compareEquals(str1, str2), False)
        self.assertEqual(compareEquals(str1, str3), True)
        self.assertEqual(compareEquals(str3, str1), True)
        self.assertEqual(compareEquals(str3, str2), False)

        num1 = 5.0
        float2 = 5
        float3 = 12.46
        num4 = 1246

        self.assertTrue(compareEquals(num1, float2))
        self.assertTrue(compareEquals(float2, num1))
        self.assertFalse(compareEquals(float3, float2))
        self.assertFalse(compareEquals(float2, float3))
        self.assertFalse(compareEquals(float3, num4))
        float3 *= 100
        self.assertTrue(compareEquals(float3, num4))
        # self.assertFuzzyFalse(SearchExp.EqualsComparisonHandler(num1, num4))

        # string <-> number comparisons
        # self.assertTrue(compareEquals("strlen", 6))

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

        # None comparisons
        self.assertFalse(compareEquals(1, None))
        self.assertFalse(compareEquals(None, 1))
        self.assertTrue(compareEquals(None, None))

    def test_02_approxEquations(self):
        "Perform approx equations"

        def approxEquals(val1, val2):
            return SearchExp.Evaluator.ApproxComparisonHandler(
                    SearchExp.CmpObj(val1), SearchExp.CmpObj(val2))
        
        num1 = 10
        num2 = 11
        num3 = 99

        # between 10% of num2
        self.assertTrue(approxEquals(num1, num2))
        self.assertFalse(approxEquals(num1, num3))
        
        # pass len check, pass letter check
        strA = 'Soaring'
        strB = 'Boring'
        self.assertTrue(approxEquals(strA, strB))

        # pass len check, fail letter comparison check
        strA = 'chicken'
        strB = 'picker'
        self.assertFalse(approxEquals(strA, strB))

        self.assertFalse(approxEquals(None, strA))
        self.assertFalse(approxEquals(strB, None))
        # TODO: Finish seq & number code

    def test_03_hasEquations(self):
        "Test sequence contains operations"

        def setContains(val1, val2):
            return SearchExp.Evaluator.HasComparisonHandler(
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

        # str # None or [] # None should always be False
        self.assertFalse(setContains(None, strA))
        self.assertFalse(setContains(strB, None))
        self.assertFalse(setContains("None", None))
        # None # None is undefined cause its invalid
        with self.assertRaises(SearchExp.Evaluator.InvalidValueException):
            self.assertFalse(setContains(None, None))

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

        stringList = ['1','2','3']
        
        # No auto conversion for sequences
        self.assertFalse(setContains(stringList, 1))
        self.assertTrue(setContains(stringList[0], 1))

        # Expect error as has shouldn't be used for sequence comparison
        with self.assertRaises(Exception):
            setContains(num4, num3)

        # NOTE: Not-Has is just the negation of this bool

    def test_04_numericComp(self):
        "Number compare func checks"

        def numCompare(val1, val2, numOp):
            return SearchExp.Evaluator.NumericComparisonHandler(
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

    def test_05_rangeComp(self):
        "Test range comparison operators"

        def rangeCompare(val1, val2, numOp):
            return SearchExp.Evaluator.RangeComparisonHandler(
                SearchExp.CmpObj(val1), SearchExp.CmpObj(val2), numOp)

        [num1, num2, num3] = [10, 20, 30]

        self.assertEqual(num1 < num2 < num3, 
            rangeCompare(num2, [num1, num3], SearchExp.Term.CmpOp.Range) )
        self.assertEqual(num2 <= num2 < num3, 
            rangeCompare(num2, [num2, num3], SearchExp.Term.CmpOp.RangeLE) )
        self.assertEqual(num2 <= num1 < num3, 
            rangeCompare(num1, [num2, num3], SearchExp.Term.CmpOp.RangeLE) )
        
        self.assertEqual(num2 < num3 <= num3, 
            rangeCompare(num3, [num2, num3], SearchExp.Term.CmpOp.RangeRE) )
        self.assertEqual(num2 <= num3 <= num3, 
            rangeCompare(num3, [num2, num3], SearchExp.Term.CmpOp.RangeLRE) )
        
    def test_06_SearchExpJSONOutput(self):
        "Test dumping SearchExp to JSON and re-encoding it"

        se_chain = SearchExp.ParseText(".prop = 44")
        se = se_chain[0].searchExp
        json_obj = se.toJSON()
        se1 = SearchExp.fromJSON(json_obj)

        self.assertEqual(se.obj, se1.obj)
        self.assertEqual(se.prop, se1.prop)
        self.assertEqual(se.compareOp, se1.compareOp)
        self.assertEqual(se.value, se1.value)

        # Parse string
        se_chain2 = SearchExp.ParseText("bob.prop = 'stringer'")
        seC2 = se_chain2[0].searchExp
        json_obj = seC2.toJSON()
        json_str = json.dumps(json_obj)
        json_reconstr = json.loads(json_str)
        se2 = SearchExp.fromJSON(json_reconstr)

        self.assertEqual(seC2.obj, se2.obj)
        self.assertEqual(seC2.prop, se2.prop)
        self.assertEqual(seC2.compareOp, se2.compareOp)
        self.assertEqual(seC2.value, se2.value)

    def test_07_SearchExpChainJSONOutput(self):
        "Test dumping SearchExp.Chain to JSON and recalculating"

        se_chain = SearchExp.ParseText(".prop = 44 | readable.prop2 <> [43, 67]")
        se_chain_json_obj = se_chain.toJSON()

        # self.assertEqual(se_chain_json_obj[3], None)
        self.assertEqual(se_chain_json_obj[0]['type'], SearchExp.Chain.Type.SEARCH_EXP)
        self.assertEqual(se_chain_json_obj[1]['type'], SearchExp.Chain.Type.LOGICAL_OP)
        self.assertEqual(se_chain_json_obj[1]['obj'], SearchExp.Term.LogicOp.Or)
        self.assertEqual(se_chain_json_obj[2]['type'], SearchExp.Chain.Type.SEARCH_EXP)

        json_str = json.dumps(se_chain_json_obj, cls=ComicJSONEncoder)
        json_reconstr = json.loads(json_str)
        se2_chain = SearchExp.Chain.fromJSON(json_reconstr)

        # SearchExp check
        self.assertEqual(se2_chain[0].type, SearchExp.Chain.Type.SEARCH_EXP)
        self.assertEqual(se2_chain[0].searchExp.obj, None)
        self.assertEqual(se2_chain[0].searchExp.prop, 'prop')
        self.assertEqual(se2_chain[0].searchExp.compareOp, SearchExp.Term.CmpOp.Equals)
        self.assertEqual(se2_chain[0].searchExp.value, '44')
        self.assertEqual(se2_chain[0].searchExp, se_chain[0].searchExp)
        # LogicOp check
        self.assertEqual(se2_chain[1].type, SearchExp.Chain.Type.LOGICAL_OP)
        self.assertEqual(se2_chain[1].obj, SearchExp.Term.LogicOp.Or)
        # SearchExp check 2
        self.assertEqual(se2_chain[2].type, SearchExp.Chain.Type.SEARCH_EXP)
        self.assertEqual(se2_chain[2].searchExp.obj, 'readable')
        self.assertEqual(se2_chain[2].searchExp.prop, 'prop2')
        self.assertEqual(se2_chain[2].searchExp.compareOp, SearchExp.Term.CmpOp.Range)
        self.assertEqual(se2_chain[2].searchExp.value, '[43, 67]')
        self.assertEqual(se2_chain[2].searchExp, se_chain[2].searchExp)

    def test_08_SearchExpChainMerge(self):
        "Check merging SearchExps"

        se1 = SearchExp("bop1 < 2")
        se2 = SearchExp.ParseText('bop2 # 3')[0].searchExp

        seChain = SearchExp.Chain.MergeAll([se1, se2])

        self.assertEqual(seChain[0].obj, se1)
        self.assertEqual(seChain[1].obj, SearchExp.Term.LogicOp.And)
        self.assertEqual(seChain[2].obj, se2)

        se3Chain = SearchExp.ParseText(".prop = 4 & .prop2 = 5")
        se2Chain = SearchExp.Chain.MergeAll([se3Chain, se1])

        self.assertEqual(se2Chain[0].searchExp.value, '4')
        self.assertEqual(se2Chain[1].obj, SearchExp.Term.LogicOp.And)
        self.assertEqual(se2Chain[2].searchExp.value, '5')
        self.assertEqual(se2Chain[3].obj, SearchExp.Term.LogicOp.And)
        self.assertEqual(se2Chain[4].searchExp.value, '2')


        se4Empty = None
        mseChain = SearchExp.Chain.MergeAll([se4Empty, se1])
        self.assertEqual(mseChain[0].searchExp, se1)

    def test_10_parseSE(self):
        """
        Tests ensuring the correct operators are picked for comparisons
        """

        def evalCompare(val1, val2, cmpOp):
            return SearchExp.Evaluator.TestValueCompare(val1, val2, cmpOp)

        self.assertTrue(evalCompare(5, 5, '='))
        self.assertTrue(evalCompare(5, 3, '>'))
        self.assertTrue(evalCompare(5, 3, '!='))
        self.assertFalse(evalCompare(5, 9, '>'))
        self.assertTrue(evalCompare(5, 9, '<'))
        self.assertTrue(evalCompare(5, 5, '<='))

        self.assertTrue(evalCompare('str', 'STR', '='))
        self.assertTrue(evalCompare('madness', 'mad', '#'))
        self.assertTrue(evalCompare('madness', '4', '>'))

    
    def test_debug_test(self):
        searchF = SearchFilter(
            name="untagged",
            searchChain=SearchExp.ParseText("tg = [] | tg # untagged"),
            color="lightgreen"
        )
        print(json.dumps(searchF.toJSON(), cls=ComicJSONEncoder))

        searchF = SearchFilter(
            name="transf",
            searchChain=SearchExp.ParseText("tg # [transformation]"),
            color="purple"
        )