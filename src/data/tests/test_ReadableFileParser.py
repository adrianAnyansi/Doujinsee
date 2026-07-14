# ComicFile tests

import sys
import os.path as os_path
sys.path.append(os_path.dirname(os_path.dirname(os_path.dirname(__file__))))

import unittest
from random import shuffle, choice, choices

from util.ReadableNameParser import ReadableFileParser
from dds_utils import File_Formats, joinAnySeq, pageSuffixSort


# Create fake Path & ComicFile for testing

class FakePath(object):
    def __init__(self, dir:bool):
        self.dirValue = dir

    def is_dir(self):
        return self.dirValue
    

class ReadableNameParserTest(unittest.TestCase):
    """
    Readable Name/File Testing and writing
    """

    def test_01_fileExtension(self):
        FILENAME = "blahblah.jpg"
        CAPITAL_FILENAME = "BLAGHBLAGH.JPG"
        DOT_FILENAME = "BLUE.BLUE.jpg"
        FOLDERNAME = r"BLONDBLOND\\"
        FILE_EXT = "jpg"

        self.assertEqual(File_Formats.getFileExtension(FILENAME), FILE_EXT)
        self.assertEqual(File_Formats.getFileExtension(CAPITAL_FILENAME), FILE_EXT)
        self.assertEqual(File_Formats.getFileExtension(DOT_FILENAME), FILE_EXT)
        self.assertEqual(File_Formats.getFileExtension(FOLDERNAME, throwError=False), None)

    def test_06_fileParser(self):
        "Test file parsing stuff"

        convention = "Convention"
        groups = ["Group" + chr(n) for n in range(65,75)]
        artists = ["Artist" + chr(n) for n in range(65,75)]
        title_frags = ["Title"+chr(n).upper() for n in range(65,75)]

        # Full Doujinshi name test
        # i.e (Convention) [GroupA (ArtistA)] Title Thing [English]
        filename =  f'({convention}) [{choice(groups)} ({choice(artists)})] {" ".join(choices(title_frags, k=2))}  [English]'
        comic_details = ReadableFileParser.parseDoujinshiFileName(filename)

        self.assertEqual(comic_details["location"], convention)
        self.assertIn(comic_details["artistList"][0], artists)
        self.assertIn(comic_details["groupList"][0], groups)
        self.assertTrue(
            set(comic_details["title"].split(' ')) < set(title_frags) )

        # No convention test
        # i.e [GroupA (ArtistA)] Title Thing [English]
        title = " ".join(choices(title_frags, k=4))
        parody = "Sonic The Hedgehog"
        filename2 = f'[{groups[2]} ({artists[0]} {artists[2]})] {title} ({parody}) [translated]'
        comic_details2 = ReadableFileParser.parseDoujinshiFileName(filename2)

        self.assertEqual(comic_details2["location"], None)
        self.assertEqual(comic_details2["artistList"][0], f"{artists[0]} {artists[2]}")
        self.assertEqual(comic_details2["groupList"][0], groups[2])
        self.assertEqual(comic_details2["title"], title)
        self.assertEqual(comic_details2["parody"], parody)

    def test_07_artistParse(self):

        artists = ["Artist" + chr(n) for n in range(65,75)]

        filename3 = f'[{artists[0]}] Comic Name Here'
        comic_details3 = ReadableFileParser.parseDoujinshiFileName(filename3)
        self.assertEqual(comic_details3['artist'], artists[0])
        self.assertEqual(comic_details3['artistList'], [artists[0]])
        self.assertEqual(comic_details3['title'], 'Comic Name Here')

        filename4 = f"[{artists[2]}]Word's Adjective"
        comic_details3 = ReadableFileParser.parseDoujinshiFileName(filename4)
        self.assertEqual(comic_details3['artist'], artists[2])
        self.assertEqual(comic_details3['artistList'], [artists[2]])
        self.assertEqual(comic_details3['title'], "Word's Adjective")

        shuffle(artists)
        filename4 = f"[{', '.join(artists)}] Title"
        comic_details3 = ReadableFileParser.parseDoujinshiFileName(filename4)
        self.assertSequenceEqual(comic_details3['artistList'], artists)
        self.assertEqual(comic_details3['title'], "Title")

        filename4 = f"[{','.join(artists)}] Title"
        comic_details3 = ReadableFileParser.parseDoujinshiFileName(filename4)
        self.assertSequenceEqual(comic_details3['artistList'], artists)


    def test_no_artist_group(self):
        filename4 = 'Comic Name Here'
        comic_details3 = ReadableFileParser.parseDoujinshiFileName(filename4)
        self.assertEqual(comic_details3['artist'], None)
        self.assertEqual(comic_details3['title'], 'Comic Name Here')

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

        # TODO: Split this test
        testBothStrBreak = ReadableFileParser.pageNameParser(s_d_str)
        
        self.assertEqual(ReadableFileParser.pageNameParser(testStr, keepExt=False), ['this is just text'])
        self.assertEqual(ReadableFileParser.pageNameParser(testDigitStr, keepExt=False), [1234353425])

        self.assertEqual(ReadableFileParser.pageNameParser(testStr, keepExt=True), ['this is just text.fmt'])
        self.assertEqual(ReadableFileParser.pageNameParser(testDigitStr, keepExt=True), [1234353425, '.nnn'])
        self.assertEqual(ReadableFileParser.pageNameParser(s_d_str, keepExt=True), (['ice_', 11, '.jpg']))
        self.assertEqual(ReadableFileParser.pageNameParser(d_s_str, keepExt=True), ([23, '_hhh.png']))
        self.assertEqual(ReadableFileParser.pageNameParser(u_d_str, keepExt=True), (['_', 256, '.png']))
        self.assertEqual(ReadableFileParser.pageNameParser(dsd_str, keepExt=True), (['nnn ', 44, '_ghost.paper']))
        self.assertEqual(ReadableFileParser.pageNameParser(testBothDiffStr, keepExt=True), ([1, '_ice_', 22, '_hey.jpg']))
        self.assertEqual(ReadableFileParser.pageNameParser(danger, keepExt=True), ([1, 'word_', 88, '_f_', 99, '.jpg']))
        
        def checkBreakLoss(in_str):
            self.assertEqual(joinAnySeq(ReadableFileParser.pageNameParser(in_str, keepExt=True)), in_str)

        for test_str in [s_d_str, testBothDiffStr, d_s_str, u_d_str, dsd_str, danger]:
            checkBreakLoss(test_str)

        # Test that numbers are in fact numbers
        self.assertEqual(testBothStrBreak[1], 11)
        self.assertEqual(ReadableFileParser.pageNameParser(d_s_str)[0], 23)
        self.assertEqual(ReadableFileParser.pageNameParser(u_d_str)[1], 256)
        
        # Simple order check
        page_3 = '3.jpg'
        page_22 = '22.jpg'
        self.assertTrue(page_3 > page_22)
        self.assertTrue(ReadableFileParser.pageNameParser(page_3) < ReadableFileParser.pageNameParser(page_22))


    @unittest.skip("Performance testing")
    def test_perf_sort(self):
        "Old code, review"

        testNumList = ['22.jpg', '3.jpg', '04.jpg', '001.jpg', '68.png']
        shuffle(testNumList)
        sortedTestList = ['001.jpg', '3.jpg', '04.jpg', '22.jpg', '68.png']

        for i in range(1):
            shuffle(testNumList)
            caseList = ReadableFileParser.pageFnBreakSort((testNumList), pageFnOnly=True)
            shuffle(testNumList)
            caseListB = pageSuffixSort((testNumList), retPageFn=True)
            self.assertEqual(caseList, sortedTestList)
            self.assertEqual(caseListB, sortedTestList)

        # case-sensitive check
        page_z = 'Z.jpg'
        page_a = 'a.jpg'
        self.assertTrue(page_a > page_z)
        self.assertTrue(ReadableFileParser.pageNameParser(page_a) 
                        < ReadableFileParser.pageNameParser(page_z))

        testLtList = [page_a, 'xc.jpg', 'ja.png', 'Weiu.jpg', page_z, 'Asd.png', 'fd.jpg']
        sortedTestLtList = [page_a, 'Asd.png', 'fd.jpg', 'ja.png', 'Weiu.jpg', 'xc.jpg', page_z]

        for i in range(1):
            shuffle(testLtList)
            caseList = ReadableFileParser.pageFnBreakSort((testLtList), pageFnOnly=True)
            shuffle(testLtList)
            caseListB = pageSuffixSort((testLtList), retPageFn=True)
            self.assertEqual(caseList, sortedTestLtList)
            self.assertEqual(caseListB, sortedTestLtList)


if __name__ == '__main__':
    unittest.main(module="tests")