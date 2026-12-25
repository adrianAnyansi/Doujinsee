import os.path as os_path
import sys
import tempfile
import unittest
from datetime import datetime
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch
from zipfile import ZipFile

from PyQt6.QtCore import QByteArray, QBuffer, QIODevice
from PyQt6.QtGui import QColor, QImage, QImageReader

sys.path.append(os_path.dirname(os_path.dirname(os_path.dirname(__file__))))

from util.OPDSServer import OPDSServer
from data.ComicFileSystem import ComicFile, ComicFolderFile, ComicZipFile
from data.DatabaseModules import DB_Manager
from data.OPDSLibrary import OPDSLibrary
from data.ReadableModule import Comic
from dds_utils import File_Formats


class OPDSServerRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = OPDSServer(library=[])
        cls.client = cls.server.app.test_client()

    def test_about_route(self):
        response = self.client.get('/about')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, 'text/plain')
        self.assertEqual(response.get_data(as_text=True), 'Doujinsee OPDS Server')

    # TODO: Rewrite basically all of these tests

    def test_opds_root_route_returns_atom_feed(self):
        response = self.client.get('/opds')
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/atom+xml', response.content_type)
        body = response.get_data(as_text=True)
        self.assertIn('<feed', body)
        self.assertIn('Doujinsee Library', body)

    def test_cover_route_returns_not_found_for_missing_file(self):
        response = self.client.get('/opds/cover/missing.png')
        self.assertEqual(response.status_code, 404)

    def test_stream_route_reads_page_query_param(self):
        with patch.object(
            OPDSLibrary,
            'GETOPDSPageFile',
            return_value=(BytesIO(b'img'), File_Formats.WEBP)
        ) as mocked_get_page:
            response = self.client.get('/opds/stream/test-readable?page=3')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, 'image/webp')
        mocked_get_page.assert_called_once_with(
            'test-readable',
            3,
            convert_to_webp=True
        )

    def test_get_opds_page_file_preserves_original_format_by_default(self):
        comic_file = Mock()
        comic_file.directoryList = ['page.png']
        comic_file.loadPageBytes.return_value = b'png'
        readable = Mock()
        readable.mapToComicFileAndFileIdx.return_value = (comic_file, 0)

        with patch.object(DB_Manager, 'readableById', {'test-readable': readable}), \
             patch.object(ComicFile, 'convertImageBytes') as convert:
            page_bytes, file_ext = OPDSLibrary.GETOPDSPageFile('test-readable', 0)

        self.assertEqual(page_bytes.read(), b'png')
        self.assertEqual(file_ext, File_Formats.PNG)
        convert.assert_not_called()

    def test_get_opds_page_file_converts_to_webp_when_requested(self):
        image = QImage(2, 2, QImage.Format.Format_ARGB32)
        image.fill(0x00000000)
        image.setPixelColor(1, 1, QColor(255, 0, 0, 255))
        png_bytes = ComicFile.serializeQImage(image, File_Formats.PNG)
        comic_file = Mock()
        comic_file.directoryList = ['page.png']
        comic_file.loadPageBytes.return_value = png_bytes
        readable = Mock()
        readable.mapToComicFileAndFileIdx.return_value = (comic_file, 0)

        with patch.object(DB_Manager, 'readableById', {'test-readable': readable}):
            page_bytes, file_ext = OPDSLibrary.GETOPDSPageFile(
                'test-readable',
                0,
                convert_to_webp=True
            )

        webp_image = QImage.fromData(page_bytes.read(), 'webp')
        self.assertEqual(file_ext, File_Formats.WEBP)
        self.assertFalse(webp_image.isNull())
        self.assertEqual(webp_image.pixelColor(0, 0).alpha(), 0)

    def test_stream_preserves_animated_gif_bytes_and_mimetype(self):
        gif_bytes = bytes.fromhex(
            '47494638396101000100800000000000ffffff'
            '21f904000a0000002c0000000001000100000202440100'
            '21f90400140000002c00000000010001000002024c01003b'
        )
        comic_file = Mock()
        comic_file.directoryList = ['page.GIF']
        comic_file.loadPageBytes.return_value = gif_bytes
        readable = Mock()
        readable.mapToComicFileAndFileIdx.return_value = (comic_file, 0)

        with patch.object(DB_Manager, 'readableById', {'test-readable': readable}), \
             patch.object(ComicFile, 'convertImageBytesPreservingAlpha') as convert:
            response = self.client.get('/opds/stream/test-readable?page=0')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, 'image/gif')
        self.assertEqual(response.data, gif_bytes)
        convert.assert_not_called()
        data = QByteArray(response.data)
        buffer = QBuffer(data)
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        self.assertEqual(QImageReader(buffer, b'gif').imageCount(), 2)

    def test_stream_link_advertises_first_page_format(self):
        comic_file = Mock()
        readable = Mock(spec=Comic)
        readable.id = 'test-readable'
        readable.details = Mock(title='Title', artists=[], tags=[])
        readable.downloadDate = datetime(2026, 1, 1)
        readable.coverImageFileName = None
        readable.pageCount = 1
        readable.mapToComicFileAndFileIdx.return_value = (comic_file, 0)

        for filename, expected_type in [('page.gif', 'image/gif'), ('page.png', 'image/webp')]:
            with self.subTest(filename=filename):
                comic_file.directoryList = [filename]
                entry = OPDSLibrary.GetOPDSEntry(readable, root_hash=1)
                stream_link = next(
                    link for link in entry.findall('link')
                    if link.get('rel') == 'http://vaemendis.net/opds-pse/stream'
                )
                self.assertEqual(stream_link.get('type'), expected_type)

    def test_stream_loads_directory_for_each_mapped_comic_file(self):
        image = QImage(2, 2, QImage.Format.Format_ARGB32)
        image.fill(QColor('red'))
        png_bytes = ComicFile.serializeQImage(image, File_Formats.PNG)

        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir) / 'chapter'
            folder.mkdir()
            (folder / 'page.png').write_bytes(png_bytes)
            archive = Path(temp_dir) / 'chapter.cbz'
            with ZipFile(archive, 'w') as zip_file:
                zip_file.writestr('page.png', png_bytes)

            folder_file = ComicFolderFile(folder, skipDirectoryList=True)
            archive_file = ComicZipFile(archive, skipDirectoryList=True)
            readable = Mock()
            readable.mapToComicFileAndFileIdx.side_effect = [
                (folder_file, 0),
                (archive_file, 0),
            ]

            try:
                with patch.object(DB_Manager, 'readableById', {'test-readable': readable}):
                    for page in (0, 1):
                        with self.subTest(page=page):
                            response = self.client.get(f'/opds/stream/test-readable?page={page}')
                            self.assertEqual(response.status_code, 200)
                            self.assertEqual(response.mimetype, 'image/webp')
                            self.assertFalse(QImage.fromData(response.data, 'webp').isNull())
            finally:
                archive_file.closeZip()

    def test_search_route_without_query_returns_opensearch_description(self):
        response = self.client.get('/opds/search')

        self.assertEqual(response.status_code, 200)
        self.assertIn('application/opensearchdescription+xml', response.content_type)
        body = response.get_data(as_text=True)
        self.assertIn('<OpenSearchDescription', body)

    def test_search_results_include_search_link_to_opensearch_description(self):
        response = self.client.get('/opds/search?q=naruto')

        self.assertEqual(response.status_code, 200)
        self.assertIn('application/atom+xml', response.content_type)
        body = response.get_data(as_text=True)
        self.assertIn('rel="search"', body)
        self.assertIn('type="application/opensearchdescription+xml"', body)
        self.assertIn('href="/opds/search"', body)

    def test_search_results_use_opds_profile_kind_types(self):
        response = self.client.get('/opds/search?q=naruto')

        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn('rel="self"', body)
        self.assertIn('href="/opds/search?q=naruto&amp;page=1"', body)
        self.assertIn('type="application/atom+xml;profile=opds-catalog;kind=acquisition"', body)
        self.assertIn('rel="start"', body)
        self.assertIn('href="/opds"', body)
        self.assertIn('type="application/atom+xml;profile=opds-catalog;kind=navigation"', body)

    def test_unknown_route_returns_not_found(self):
        response = self.client.get('/missing')
        self.assertEqual(response.status_code, 404)


if __name__ == '__main__':
    unittest.main()
