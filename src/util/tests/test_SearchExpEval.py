import unittest

from random import randint, random, shuffle, choice
# from random import choice as randchoice
import logging
from string import ascii_letters

# from dds_utils import *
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

        val1 = 'strA'
        val2 = 'strB'
        val3 = 'stra' # case-insensitive comparison

        # op = SearchExp.Term.Operator.Equals
        self.assertEqual(compareEquals(val1, val2), False)
        self.assertEqual(compareEquals(val1, val3), True)
        self.assertEqual(compareEquals(val3, val1), True)
        self.assertEqual(compareEquals(val3, val2), False)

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