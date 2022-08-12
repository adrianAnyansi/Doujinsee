import unittest
from dds_utils import *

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

if __name__ == '__main__':
    unittest.main()