# NOTE: Need to explicitly set since I'm bundling the file
import logging
from os.path import join as path_join
from os import scandir
from typing import Tuple, List, Dict, Any
from zipfile import ZipFile
from pathlib import Path
from PyQt6.QtGui import QImage, QPixmap


from dds_utils import File_Formats, getFileExtension, getDataFile, pageFnBreakSort

import ext_lib.rarfile as rarfile
# from rarfile import RarFile
rarfile.UNRAR_TOOL = getDataFile("UnRAR.exe").absolute() # Relative to main app location

# def pageDigitTuple(page_filename:str):
#     """
#     This breaks a filename to a number tuple for comparison
#     """

#     pageDigitList:List[List[str]] = []
#     separate:bool = True

#     for lt in page_filename:
#         if lt.isdigit():
#             if separate:
#                 pageDigitList.append([])
#                 separate = False
#             pageDigitList[-1].append(lt)
#         else:
#             separate = True
    
#     for idx, wordList in enumerate(pageDigitList):
#         pageDigitList[idx] = int(''.join(wordList))
#     return pageDigitList


class ComicFile(object):
    """
    Abstract class to implementate file access
    """
    ABSTRACT = "ABSTRACT"

    ZIP_FILE = "ZIP"
    RAR_FILE = "RAR"
    FOLDER = "FOLDER"
    
    # QMovie
    GIF = "GIF"
    # Playing actual videos uses something different, might not do this
    MOVIE = "MOVIE"

    IMG = "IMG" # Individual image in the parent folder

    # FIXME: Remove prefetch unless Im able to load multiple pages at once.
    # Comic Reader and other modules can easily loop to load everything without hogging the main thread
    PREFETCH_DEFAULT = 1

    classLogger = logging.getLogger(__name__)

    # Static helper function
    def _getComicObject(filepath:Any, prefetch=PREFETCH_DEFAULT) -> "ComicFile":
        """
        Return the correct object based on type
        """
        if isinstance(filepath, str):
            filepath:Path = Path(filepath)
            # file_ext:str = '' if filepath.is_dir() else filepath.suffix
            # file_ext = getFileExtension(filepath, throwError=False)
        # elif isinstance(filepath, Path):
            # file_ext = filepath.suffix[1:] # suffix includes .
            # filepath = str(filepath)

        file_ext:str = '' if filepath.is_dir() else filepath.suffix.lower()[1:] # suffix includes .

        try:
            if filepath.is_dir():
                return ComicFolderFile(filepath, prefetch)
            elif file_ext == File_Formats.RAR:
                return ComicZipFile(filepath, prefetch, rar=True) # Using the unrar & rarfile
            elif file_ext == File_Formats.ZIP:
                return ComicZipFile(filepath, prefetch, rar=False) # zip file
            elif file_ext in File_Formats.IMAGE_SET:
                pass # TODO: Create class for this, individual image
            
            # elif file_ext == None or file_ext == '':
            #     return ComicFolderFile(filepath, prefetch)
            else:
                # Invalid file_type was passed
                ComicFile.classLogger.warning(f"An invalid filetype was passed {filepath}, ignoring")
                return None
        except Exception as e:
            ComicFile.classLogger.error(f"An unknown error occurred while parsing the file: {filepath}. {e}")
            return None
            # NOTE: Skip
            # raise e

        raise Exception(f"File_ext was {file_ext} but nothing was returned")
        # return None

    def BuildComicFile(comicFileJSON):
        "Build a comicFile from a JSON* object"
        cf:ComicFile = ComicFile._getComicObject(comicFileJSON["filepath"])
        # NOTE: I shouldn't keep the hash UNLESS the modifiedDate has not been changed
        return cf

    def __init__(self, filepath:Path, prefetch:int=0):
        super().__init__()
        self.type = ComicFile.ABSTRACT
        self.filepath:Path = filepath
        self.filename:Path = filepath.stem #filepath.split("\\")[-1]
        self.md5_hash = None 
        
        # Open file
        self.source = getattr(self, 'source', None)  # File or directory to reference from
        self.prefetch = prefetch # How many images to pre-fetch when asked for number N

        # NOTE: By definition, directory & page order must be alphabetically sorted.
        # Zip can provide arbitary order.
        #NOTE: If no images exist, return an empty file
        self.directoryList = self.getDirectoryList()
        self.pageCount = len(self.directoryList)

        self.loadedPages = [None] * self.pageCount # Ref to qimage file
        self.loadedIdxs = [] # Queue of loaded indexes

    def setPrefetch(self, prefetch):
        self.prefetch = prefetch

    def getDirectoryList(self) -> List[str]:
        """Return list of files in this directory 
        If not directory/zip, return the singular file in an array
        """
        raise NotImplementedError("Abstract class doesn't contain a file to source")

    def hasPage(self, page_idx) -> bool:
        """
        Return True if page is loaded in the cache
        """
        return self.loadedPages[page_idx] != None

    def getPage(self, page_idx:int, noPrefetch=True, cacheOnly=False) -> QImage:
        """
        Return page from cache or load first.
        If prefetch > 1, get other pages ahead of it 
        noPrefetch flag prevents look-ahead
        cacheOnly prevents load from file
        """

        if page_idx >= self.pageCount:
            raise IndexError("Page out of bounds")

        if not cacheOnly and not self.hasPage(page_idx):
            self.loadPageToCache(page_idx)
        
        # if not cacheOnly: # Removing prefetch logic
        #     for loadPageIdx in range(page_idx, min(self.pageCount, page_idx+1+self.prefetch)):
        #         if not self.loadedPages[loadPageIdx]:
        #             self.loadPageToCache(loadPageIdx)
        #         if noPrefetch:
        #             break
            
        return self.loadedPages[page_idx]

    def unloadPage(self, page_idx) -> None:
        "Free memory used by QImage"
        self.classLogger.debug(f"Unloaded qimg from cache {page_idx}")
        self.loadedPages[page_idx] = None

    def unloadAllPages(self) -> None:
        "Free memory by freeing all resources"
        self.classLogger.debug(f"Unload all {len(self.loadedPages)} from cache")
        for page_idx in range(len(self.loadedPages)):
            self.loadedPages[page_idx] = None

    def loadAllPages(self) -> QImage:
        "Load all content from the source at once into cache"
        raise NotImplementedError("Function not implemented")

    def loadPage(self, page_num:int) -> QImage:
        "Load page from source without any cache im. Implemented by subclass"
        raise NotImplementedError("Function not implemented")
        
    def loadPageToCache(self, page_idx:int) -> None:
        """
        Load the QImage representing an image at index {page_num} from cache or from file.
        Stores QImage in cache and trims cache
        Use getPage if you want the cache or do prefetch
        """
        self.loadedPages[page_idx] = self.loadPage(page_idx) # load single page

        if self.prefetch > 1:      # trim cache func
            self.loadedIdxs.append(page_idx)
            while len(self.loadedIdxs) > self.prefetch:
                self.loadedPages[self.loadedIdxs[0]] = None # Remove from cache
                page_idx = self.loadedIdxs.pop(0)
                self.classLogger.debug(f"Unloaded qimg from cache {page_idx}, limit {self.prefetch}")
        # NOTE: Maybe manage the image directly as that ref needs to be deleted?

    def generateMD5Hash(self) -> str:
        """
        Based on contents, return MD5 hash
        """
        raise NotImplementedError("Function not implemented")

    def toJSON(self) -> object:
        "Return json object to represent a comicFile"
        return {'filename':self.filename,
                'filepath': str(self.filepath),
                'md5_hash': self.md5_hash,
                'type': self.type}

    def __eq__(self, __o:"ComicFile") -> bool:
        if not isinstance(__o, ComicFile):
            return False
        return self.filepath == __o.filepath

    def __hash__(self):
        return hash(self.filepath) # File path is unique cause directory is unique

# NOTE: This gets baked into the function, use variable if you want to set prefetch
def GetComicObject(filepath:Path, prefetch=ComicFile.PREFETCH_DEFAULT) -> ComicFile:
    "Alias for ComicFile._getComicObject"
    return ComicFile._getComicObject(filepath, prefetch)


class ComicZipFile(ComicFile):
    """
    This reads a zipfile and provides qimage objects to make images with
    Handles rar files using the rarfile library
    """
    
    def __init__(self, filepath:Path, prefetch:int, rar=False):
        # Source is set first because directory list & etc rely on it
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

    def loadPage(self, page_idx:int) -> QImage:
        "Loads and returns page as QImage from zip archive"
        self.classLogger.debug(f"Load {page_idx} from {self.type} file")
        img_file_ext = getFileExtension(self.directoryList[page_idx])
        img_bytes = self.source.read(self.directoryList[page_idx])
        qimg:QImage = QImage.fromData(img_bytes, img_file_ext)
        if qimg.format() == QImage.Format.Format_Invalid: # This check exists cause people are dumb with file_formats
            self.classLogger.warning("Invalid image parsed")
            qimg = QImage.fromData(img_bytes)
        return qimg.convertToFormat(QImage.Format.Format_RGB32) # TODO: Confirm no page is invalid here by brute force
        # qpixmap = QPixmap()
        # qpixmap.loadFromData(img_bytes)
        # return qpixmap

    def __del__(self):
        "Close Zip file just in case as a destructor"
        if getattr(self, 'source') and self.source:
            self.source.close()

class ComicFolderFile(ComicFile):
    """
    This reads a folder and provides qimage objects based on that
    """

    def __init__(self, folder, prefetch:int):
        self.source = folder
        super().__init__(folder, prefetch)

        self.type = ComicFile.FOLDER
        
    def getDirectoryList(self) -> List[str]:
        "Returns list of image files in the folder"

        # def nested_scan(source):
        #     n_filelist = []
        #     for file_entry in scandir(source):
        #         file_ext = getFileExtension(file_entry.name, throwError=False)
        #         if file_ext == None:
        #             n_filelist.extend([path_join(source, filename) for filename in nested_scan(path_join(source, file_entry.name))])
        #         elif file_ext in File_Formats.IMAGE_SET:
        #             n_filelist.append(file_entry.name)
        #     return n_filelist
        
        def nested_path_scan(path:Path): # TODO: Put this into a test case somehow
            n_filelist:List[Path] = []
            for file_iter in path.iterdir():
                if file_iter.is_dir():
                    n_filelist.extend(nested_path_scan(file_iter))
                elif file_iter.suffix.lower()[1:] in File_Formats.IMAGE_SET:
                    n_filelist.append(file_iter.relative_to(self.source))
            return n_filelist

        nested_file_list = nested_path_scan(Path(self.source))
        file_list:List[str] = [str(path) for path in nested_file_list]
        file_list.sort() # alphabetical order
        return file_list

    def loadPage(self, page_idx) -> QImage:
        "Loads and returns page as qimage from folder"
        self.classLogger.debug(f"Load page {page_idx} from folder")
        img_file_ext = getFileExtension(self.directoryList[page_idx])
        img_bytes = open(rf"{self.source}\{self.directoryList[page_idx]}", mode="rb", buffering=0).read()
        qimg:QImage = QImage.fromData(img_bytes, img_file_ext)
        if qimg.format() == QImage.Format.Format_Invalid: # This check exists cause people are dumb with file_formats
            self.classLogger.warning("Invalid image parsed")
            qimg = QImage.fromData(img_bytes)
        return qimg.convertToFormat(QImage.Format.Format_RGB32)