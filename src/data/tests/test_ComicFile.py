from datetime import datetime
from io import BytesIO
import sys
import os.path as os_path
from typing import List
from pathlib import Path
from zipfile import ZipFile

sys.path.append(os_path.dirname(os_path.dirname(os_path.dirname(__file__))))

from data.DBSchemaModule import DBClass
from data.ComicFileSystem import ComicFile, ComicFolderFile, ComicZipFile, QImgLike
import unittest
from random import random, shuffle, choice, choices, randint
from PyQt6.QtGui import QImage, QPixmap, QMovie

import tempfile

class FakeComicFile(ComicFile):
    "Was writing a class that would generate a fake comicfile but I cant test GUI components with this class"
    # dirList = [f'{n:0=2}.png' for n in range(20)]
    # imgList = []

    def __init__(self, filepath, type, pages=20):
        super().__init__(filepath, skipDirectoryList=True)

        self.type = type
        self.pageCount = pages
        # self.dirList = []

        self.byteSize = randint(100, 100_000)

    def getDirectoryList(self) -> List[str]:
        return self.directoryList

    def loadPage(self, page_name: str) -> QImgLike:
        # NOTE: Pre compute imgs
        qimg = QImage(10, 10, QImage.Format.Format_RGB32)
        # Make some hash from page_name to img for checking
        return QImgLike(qimg)

    def calcByteSize(self) -> int:
        return 20
    
    
class ComicFileTest(unittest.TestCase):
    """
    ComicFile testing here
    """

    def setUp(self):
        self._zipBytes = BytesIO()
        self.zipFile = ZipFile(self._zipBytes, mode="a")
        return super().setUp()
    

    def test_createCF(self):
        "Test creation goes to correct disk"
        cf = ComicFile.Create("folder.rar")
        self.assertIsInstance(cf, ComicZipFile)
        self.assertEqual(cf.type, ComicFile.RAR_FILE)
        self.assertEqual(cf, ComicFile.Create("folder.rar"))

        cf = ComicFile.Create("folder.zip")
        self.assertEqual(cf.type, ComicFile.ZIP_FILE)

        tmpdir = tempfile.gettempdir()
        cf = ComicFile.Create(tmpdir)
        self.assertEqual(cf.type, ComicFile.FOLDER)

        self.assertRaises(Exception, ComicFile.Create("unknown.tar") )

    def test_to_json_dict(self):
        "Serialize a comic file through the schema"
        comic_file = FakeComicFile(Path("example.cbz"), ComicFile.ZIP_FILE, pages=12)
        comic_file.byteSize = 12345

        self.assertTrue(issubclass(ComicFile, DBClass))
        json_dict = ComicFile.SCHEMA.to_json_dict(comic_file)
        # print(json_dict)

        self.assertEqual(json_dict[ComicFile.JSONName.FILEPATH], 
                         str(comic_file.filepath.absolute()))
        self.assertEqual(json_dict[ComicFile.JSONName.BYTE_SIZE], 12345)

        json_dict2 = ComicFile.schema_dump(comic_file)
        self.assertDictEqual(json_dict, json_dict2)

    def test_from_json_dict(self):
        "Deserialize a comicFile from the schema"

        path = Path("example.cbz")
        byteSize = 54321

        json_dict = {
            "filepath": str(path),
            "byteSize": byteSize
        }

        json_comicFile:ComicFile = ComicFile.SCHEMA.from_json_dict(
            json_dict
        )

        self.assertIsInstance(json_comicFile, ComicFile)
        self.assertIsInstance(json_comicFile, ComicZipFile)
        self.assertEqual(json_comicFile.filepath, path)

        dt_now = datetime.now()
        json_dict["modifiedDate"] = str(dt_now)

        json_comicFile:ComicFile = ComicFile.SCHEMA.from_json_dict(
            json_dict
        )

        self.assertIsInstance(json_comicFile, ComicFile)
        self.assertIsInstance(json_comicFile, ComicZipFile)
        self.assertEqual(json_comicFile.filepath, path)
        self.assertEqual(json_comicFile.byteSize, byteSize)
        self.assertEqual(json_comicFile.modifiedDate, dt_now)
    

    ## TODO: Setup ZIP in memory and run tests
    # TODO: Setup Folder in tempfile and run tests