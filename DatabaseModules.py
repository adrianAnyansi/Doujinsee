# Database Modules (data)

from os import listdir, scandir, getcwd, environ

# import sys
import logging
from os.path import join as path_join
from os.path import abspath
from typing import List, Tuple
from PyQt6.QtGui import QImage
from zipfile import ZipFile
# NOTE: Need to explicitly set since I'm bundling the file
import ext_lib.rarfile as rarfile
# from rarfile import RarFile
rarfile.UNRAR_TOOL = abspath(r"ext_lib\UnRAR.exe") # Relative to main app location

from dds_utils import File_Formats, getFileExtension

intl_logger = logging.getLogger(__name__)

def GetComicObject(filepath):
    "Alias"
    return ComicFile.GetComicObject(filepath)

class ComicFile(object):
    """
    Abstract class to implementate file access
    """
    ABSTRACT = "ABSTRACT"

    ZIP_FILE = "ZIP"
    RAR_FILE = "RAR"
    FOLDER = "FOLDER"
    
    # Both act like movies
    GIF = "GIF"
    MOVIE = "MOVIE"

    IMG = "IMG" # Individual image in the parent folder

    PREFETCH_DEFAULT = 3

    classLogger = logging.getLogger(__name__)

    # Static helper function
    def GetComicObject(filepath):
        """
        Return the correct object based on type
        """
        file_ext = getFileExtension(filepath, throwError=False)
        try:
            if file_ext == File_Formats.RAR:
                # Using the unrar exe with rarfile
                return ComicZipFile(filepath, rar=True)
            elif file_ext == File_Formats.ZIP:
                return ComicZipFile(filepath)
            elif file_ext in File_Formats.IMAGE_SET:
                pass # TODO: Create class for this
            elif file_ext == None:
                return ComicFolderFile(filepath)
            else:
                # Invalid file_type was passed
                ComicFile.classLogger.error(f"An invalid filetype was passed {filepath}, ignoring")
                return None
        except Exception as e:
            ComicFile.classLogger.error(f"An unknown error occurred while parsing the file: {filepath}. {e}")
            return None
            # NOTE: Skip
            # raise e

        raise Exception(f"File_ext was {file_ext} but nothing was returned")
        # return None

    def __init__(self, filepath, prefetch=PREFETCH_DEFAULT):
        super().__init__()
        self.type = ComicFile.ABSTRACT
        self.filepath = filepath
        self.filename = filepath.split("\\")[-1]
        
        # Open file
        # self.source = None # File or directory to reference from
        self.prefetch = prefetch # How many images to pre-fetch when asked for number N

        # NOTE: By definition, directory & page order must be alphabetically sorted.
        # Zip can provide arbitary order.
        #NOTE: If no images exist, return an empty file
        self.directoryList = self.getDirectoryList()
        self.pageCount = len(self.directoryList)

        # NOTE: Could use a sparse representation instead
        self.loadedPages = [None] * self.pageCount # Ref to qimage file
        self.loadedIdxs = [] # Queue of loaded indexes

    def getDirectoryList(self) -> List[str]:
        """Return list of files in this directory 
        If not directory/zip, return the singular file in an array
        """
        raise NotImplementedError("Abstract class doesn't contain a file to source")

    def getPage(self, page_num:int, noPrefetch=False, cacheOnly=False) -> QImage:
        """
        Return page from cache or load first. 
        If prefetch > 1, get other pages ahead of it 
        noPrefetch flag prevents look-ahead
        cacheOnly prevents load from file
        """

        if page_num >= self.pageCount:
            # NOTE: Formalize handling this error
            return QImage(1,2,QImage.Format.Format_ARGB32)

        if not cacheOnly:
            for loadPage in range(page_num, min(self.pageCount, page_num+self.prefetch)):
                if not self.loadedPages[loadPage]:
                    self.loadPageNum(loadPage)
                if noPrefetch:
                    break
            
        return self.loadedPages[page_num]

    def convertToQImage(img_bytes):
        """
        Helper function to change bytes to QImage
        Can be overloaded if bytes repr is unavailable
        """
        qimage = QImage()
        # NOTE: format is the data_packing format, not file extension
        qimage.loadFromData(img_bytes) 
        return qimage

    def loadPage(self, page_name:str) -> QImage:
        "Load page from source. Implemented by subclass"
        pass
        
    def loadPageNum(self, page_num:int) -> QImage:
        """
        Load the qImage representing an image at index {page_num} from cache or from file.
        Stores QImage in cache and trims cache
        Use getPage if you want the cache or do prefetch
        """
        self.loadedPages[page_num] = self.loadPage(page_num)

        if self.prefetch > 1:
            self.loadedIdxs.append(page_num)
            while len(self.loadedIdxs) > self.prefetch:
                self.loadedPages[self.loadedIdxs[0]] = None # Remove from cache
                self.loadedIdxs.pop(0)
        # NOTE: Maybe manage the image directly as that ref needs to be deleted?

class ComicZipFile(ComicFile):
    """
    This reads a zipfile and provides qimage objects to make images with
    Handles rar files using the rarfile library
    """
    
    def __init__(self, filepath, prefetch:int=ComicFile.PREFETCH_DEFAULT, rar=False):
        self.source = ZipFile(filepath, mode='r') if not rar else rarfile.RarFile(filepath, mode="r")
        super().__init__(filepath, prefetch)

        self.zipInfo = self.source.infolist() # NOTE: Might not need this
        self.type = ComicFile.ZIP_FILE if not rar else ComicFile.RAR_FILE

    def getDirectoryList(self) -> List[str]:
        """
        Returns list of image files with the archive
        NOTE: ZIP files do not require nesting as namelist is flattened
        """
        namelist = [file_name for file_name in self.source.namelist() 
            if getFileExtension(file_name, throwError=False) in File_Formats.IMAGE_SET]
        namelist.sort()
        return namelist

    def loadPage(self, page_num:int) -> QImage:
        "Loads and returns page as QImage from zip archive"
        # TODO: Return QImage(bytes + data format)
        img_file_ext = getFileExtension(self.directoryList[page_num])
        img_bytes = self.source.read(self.directoryList[page_num])
        return QImage.fromData(img_bytes, img_file_ext)

    def __del__(self):
        "Close Zip file just in case as a destructor"
        self.source.close()

class ComicFolderFile(ComicFile):
    """
    This reads a folder and provides qimage objects based on that
    """

    def __init__(self, folder, prefetch:int=ComicFile.PREFETCH_DEFAULT):
        self.source = folder
        super().__init__(folder, prefetch)

        self.type = ComicFile.FOLDER
        
    def getDirectoryList(self) -> List[str]:
        "Returns list of image files in the folder"

        def nested_scan(source):
            n_filelist = []
            for file_entry in scandir(source):
                file_ext = getFileExtension(file_entry.name, throwError=False)
                if file_ext == None:
                    n_filelist.extend([path_join(source,filename) for filename in nested_scan(path_join(source, file_entry.name))])
                elif file_ext in File_Formats.IMAGE_SET:
                    n_filelist.append(file_entry.name)
            return n_filelist
        
        file_list = nested_scan(self.source)
        # TODO: Test this nested logic (also might be unnecessary)
        file_list.sort() # alphabetical order
        return file_list

    def loadPage(self, page_num) -> QImage:
        "Loads and returns page as qimage from folder"
        img_file_ext = getFileExtension(self.directoryList[page_num])
        img_bytes = open(rf"{self.source}\{self.directoryList[page_num]}", mode="rb", buffering=0).read()
        return QImage.fromData(img_bytes, img_file_ext)