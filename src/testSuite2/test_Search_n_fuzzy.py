import unittest
# NOTE: Import the program path so the relative directories don't change
# Learned this trick from Github PyQt projects
import sys
import os.path as os_path
sys.path.append(os_path.dirname(os_path.dirname(__file__)))

from random import randint, random, shuffle
# from random import choice as randchoice

# from dds_utils import *
# from ui.ShelfModule import *
# from data.ComicFileSystem import *
# from data.DatabaseModules import *
from util.SearchExpModule import *
# from data.Read7ZipModule import *
# from data.TorrentFileModule import *

unittestLogger = logging.getLogger(__name__)

class SearchNFuzzyTest(unittest.TestCase):
    """
    Testing SearchExp and Fuzzy Match in here
    """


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
        self.assertFalse(SearchExp.EqualsComparisonHandler(num1, num4))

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

        list1 = [1,2,3]
        list2 = [1,2,3,4,5]
        list3 = [6,2,3,4]
        num1 = 3
        num2 = 4

        self.assertTrue(setContains(list2, list1))
        self.assertFalse(setContains(list1, list2))
        self.assertFalse(setContains(list2, list3))

        self.assertTrue(setContains(list2, num1))
        self.assertTrue(setContains(list3, num1))
        self.assertTrue(setContains(list1, num1))
        self.assertTrue(setContains(num1, list1))

        self.assertTrue(setContains(list2, num2))
        self.assertTrue(setContains(list3, num2))
        self.assertFalse(setContains(list1, num2))
        self.assertFalse(setContains(num2, list1))
        self.assertTrue(setContains(num2, list2))

    def test_04_numericComp(self):
        "Number stuff"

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

    def test_05_parseSE(self):
        """
        Tests evaluating SearchExpressions
        """

        self.assertTrue(SearchExp.TestValueCompare(5, 5, '='))
        self.assertTrue(SearchExp.TestValueCompare(5, 3, '>'))
        self.assertTrue(SearchExp.TestValueCompare(5, 3, '!='))
        self.assertFalse(SearchExp.TestValueCompare(5, 9, '>'))

        self.assertTrue(SearchExp.TestValueCompare('str', 'STR', '='))
        self.assertTrue(SearchExp.TestValueCompare('madness', 'mad', '#'))
        self.assertTrue(SearchExp.TestValueCompare('madness', '4', '>'))

if __name__ == '__main__':
    unittest.main()