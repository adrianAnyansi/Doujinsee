import unittest
from dds_utils import *
from UIModules import *
from DatabaseModules import *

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

        obj = 'lol'
        prop = 'maker'
        compr = '>'
        value = '22'
        logc = '&'

        searchString = f"{prop} {compr} {value}"
        searchOutput:List[SearchExp] = parseSearchString(searchString)

        self.assertEqual(searchOutput[0].prop, prop)
        self.assertEqual(searchOutput[0].compareOp, compr)
        self.assertEqual(searchOutput[0].value, value)

        query2 = {'prop':'name', 'compareOp':'~', 'value':'beauty'}
        searchString2 = f"{obj}.{prop}{compr}{value}{logc}{query2['prop']}{query2['compareOp']}{query2['value']}"
        searchOutput2:List[SearchExp] = parseSearchString(searchString2)

        self.assertEqual(searchOutput2[0].prop, prop)
        self.assertEqual(searchOutput2[0].compareOp, compr)
        self.assertEqual(searchOutput2[0].value, value)

        self.assertEqual(searchOutput2[1], logc)

        for attr in query2:
            self.assertEqual(getattr(searchOutput2[2], attr), query2[attr])

        

class FakeComicFile(ComicFile):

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
    unittest.main()