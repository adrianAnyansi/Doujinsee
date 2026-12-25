import logging
from enum import Enum
import stat
from typing import Tuple, List, Dict, Any
from pathlib import Path
from datetime import datetime
from send2trash import send2trash

from data.DBSchemaModule import DBClass, DBField, DBSchema
from data.Read7ZipModule import Read7ZipFile
from dds_utils import File_Formats, getFileExtension, getDataFile, pageFnBreakSort

from zipfile import ZipFile
import ext_lib.rarfile as rarfile
# from rarfile import RarFile
rarfile.UNRAR_TOOL = getDataFile("UnRAR.exe").absolute() # Relative to main app location

from PyQt6.QtGui import QImage, QPixmap, QMovie, QImageReader, QPainter
from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, Qt

class ComicFile(DBClass):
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

    classLogger = logging.getLogger(__name__)

    QIMAGE_WIDTH_LIMIT:int = 2000
    DOWNSCALE_QIMAGE:bool = True

    class UninitException(Exception):
        """
        Error thrown when a file-like is accessed without being opened*
        Or a property that requires opening is being accessed
        """
        # TODO: Fix OR use this

    # Static helper function
    @staticmethod
    def Create(filepath:str|Path, skipDirectoryList=True) -> "ComicFile":
        """
        Return the correct object based on type
        """
        if isinstance(filepath, str):
            filepath:Path = Path(filepath)

        file_ext:str = '' if filepath.is_dir() else filepath.suffix.lower()[1:] # suffix includes .

        try:
            if filepath.is_dir():
                return ComicFolderFile(filepath, skipDirectoryList)
            elif file_ext == File_Formats.RAR:
                return ComicZipFile(filepath, rar=True, skipDirectoryList=skipDirectoryList) # Using the unrar & rarfile
            elif file_ext == File_Formats.ZIP or file_ext == File_Formats.CBZ:
                return ComicZipFile(filepath, rar=False, skipDirectoryList=skipDirectoryList) # zip file
            elif file_ext in File_Formats.IMAGE_SET:
                pass # TODO: Create class for this, individual image
            
            # elif file_ext == None or file_ext == '':
            #     return ComicFolderFile(filepath, prefetch)
            else:
                # Invalid file_type was passed
                ComicFile.classLogger.warning(f"An invalid filetype was passed {filepath}, ignoring")
                return None
        except Exception as e:
            ComicFile.classLogger.warning(f"An unknown error occurred while parsing the file: {filepath}. {e}")
            return None

        raise Exception(f"File_ext was {file_ext} but nothing was returned")

    @staticmethod
    def Build(comicFileJSON:Dict, skipDirList=True) -> "ComicFile":
        "Build a comicFile from a JSON* object"
        # NOTE: Only what's used here should be
        cf:ComicFile = ComicFile.Create(comicFileJSON[ComicFile.JSONName.FILEPATH], skipDirectoryList=skipDirList)
        
        # TODO: Should only store the bytesize if the modifiedDate hasn't been changed
        if cf and comicFileJSON.get(ComicFile.JSONName.BYTE_SIZE):
            cf.setByteSize(int(comicFileJSON.get(ComicFile.JSONName.BYTE_SIZE)))
        
        return cf

    def __init__(self, filepath:Path, skipDirectoryList=False):
        "Should be init from a superclass"
        super().__init__()

        if not hasattr(self, 'type'): # NOTE: This should never be created by user*
            self.type = ComicFile.ABSTRACT
        
        self.filepath:Path = filepath
        self.filename:str = filepath.stem #filepath.split("\\")[-1]
        
        self.missing:bool = not filepath.exists() # file reference exists
        # self.animated:bool = False # comicFile contains an animated image
        
        self.byteSize:int = None # Size of the entire container
        self.lastModifiedDate = None # Date when container info was last read

        self.directoryList:List[str] = None # list of page filenames*
        self.pageCount:int = None   # Num of pages total (valid)
        
        self.loadedPages:List[QImage] = None # Ref to qimage file
        # self.loadedIdxs:List[int] = [] # Queue of loaded indexes

        if not skipDirectoryList: # Generate directory list if required
            self.calcDirectoryList()


    def calcDirectoryList(self, force=False) -> None:
        """
        Calc directory list and page count
        Will not run more than once unless the force param is used.
        """
        if force or not self.directoryList:
            # self.classLogger.info(f"Directory Load {self.filepath}")
            self.directoryList = self.getDirectoryList()
            self.pageCount = len(self.directoryList)
            self.lastModifiedDate = self.getModifiedDate()
            self.loadedPages = [None] * self.pageCount 

    def prepFileAccess(self) -> bool:
        """
        Prepare the underlying file-like for file access
        calc remaining folders and open resources
        Will return False if fileAccess is not possible
        """

        self.calcDirectoryList()
        return True

    def getDirectoryList(self) -> List[str]:
        """
        Return list of files in this directory
        Must be alphabetically sorted (not natural sort)
        If not directory/zip, return the singular file in an array
        """
        raise NotImplementedError("Abstract class doesn't contain a file to source")

    def calcByteSize(self) -> int:
        """
        Calculate the byte size for the source.
        To be implemented by the subclass
        """
        raise NotImplementedError("Abstract class doesn't have a file size")

    def setByteSize(self, byteSize:int):
        "Set the byte size"
        self.byteSize = byteSize

    def getByteSize(self):
        "Get byte size"
        if self.byteSize == None:
            self.byteSize = self.calcByteSize()
        return self.byteSize

    def getModifiedDate(self) -> datetime:
        "Get modified date of file-like object"
        if self.filepath.exists():
            return datetime.fromtimestamp(self.filepath.stat().st_mtime)
        else:
            return None

    def getCreationDate(self) -> datetime:
        "Get datetime of when the zip was created"
        # NOTE: On linux, use st_birthtime
        return datetime.fromtimestamp(self.filepath.stat().st_ctime)

    def hasPage(self, dir_idx) -> bool:
        """
        Return True if page is loaded in the cache
        """
        return self.loadedPages and (dir_idx < len(self.loadedPages)) and (self.loadedPages[dir_idx] != None)

    def getPage(self, dir_idx:int, cacheOnly=False) -> QImage:
        """
        Return page from cache or load first.
        If prefetch > 1, get other pages ahead of it 
        noPrefetch is DEPRECATED
        cacheOnly prevents load from file
        """
        
        if self.directoryList == None:
            self.prepFileAccess()

        if dir_idx >= self.pageCount:
            raise IndexError("Page out of bounds")

        if not cacheOnly and not self.hasPage(dir_idx):
            self.loadPageToCache(dir_idx)
            
        return self.loadedPages[dir_idx]
    
    @classmethod
    def createDummyPage(cls, dir_idx:int) -> QImage:
        "Return a dummy qImage with a page_idx on this"

        [w,h] = [300, 300]
        qpixmap = QPixmap(300, 300)
        qpixmap.fill(Qt.GlobalColor.magenta)

        painter = QPainter(qpixmap)
        painter.drawText(int(w/2), int(h/2), str(dir_idx)+'dummy')
        painter.end()

        return QImage(qpixmap)
        

    def unloadPage(self, dir_idx) -> None:
        "Free memory used by QImage"
        
        if dir_idx >= self.pageCount:
            raise IndexError("Page out of bounds")
            
        obj_ref =  self.loadedPages[dir_idx]
        self.loadedPages[dir_idx] = None
        del obj_ref
        self.classLogger.debug(f"Unloaded qimg from cache {dir_idx}")

    def unloadAllPages(self) -> None:
        "Free memory by freeing all resources"
        if self.loadedPages == None: # Volume can call this before a ComicFile is accessed
            return

        self.classLogger.debug(f"Unload all {len(self.loadedPages)} from cache")
        for dir_idx in range(len(self.loadedPages)):
            obj_ref = self.loadedPages[dir_idx]
            self.loadedPages[dir_idx] = None
            del obj_ref

    def loadAllPagesToCache(self) -> bool:
        "Load all content from the source at once into cache"
        raise NotImplementedError("Function not implemented")
    
    def loadPageBytes(self, dir_idx:int) -> bytes:
        "Load bytes of file from disk. Intended for OPDS"
        raise NotImplementedError("Function implemented by superclass")

    def loadPage(self, dir_idx:int) -> QImage:
        "Load page from source without any cache im. Implemented by subclass"
        # TODO: Use generic loadpageBytes with bypass for QGIF_Ref
        raise NotImplementedError("Function not implemented")
        
    def loadPageToCache(self, dir_idx:int) -> None:
        """
        Load the QImage representing an image at index {page_num} from cache or from file.
        Stores QImage in cache and trims cache
        Use getPage if you want the cache or do prefetch
        """
        self.loadedPages[dir_idx] = self.loadPage(dir_idx) # load single page

    @staticmethod
    def serializeQImage(qimg:QImage, out_format:File_Formats, quality:int=100) -> bytes:
        """Serialize a QImage to encoded bytes using a target image format."""
        encoded = QByteArray()
        buffer = QBuffer(encoded)
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        write_ok = qimg.save(buffer, str(out_format).upper(), quality=quality)
        buffer.close()
        buffer.deleteLater()

        if not write_ok:
            raise ValueError(f"Failed to encode image as {out_format}")
        return bytes(encoded)

    @staticmethod
    def convertImageBytes(img_bytes:bytes,
                          in_format:File_Formats,
                          out_format:File_Formats,
                          quality:int=100) -> bytes:
        """Convert raw image bytes to another image format using QImage."""
        return ComicFile._convertImageBytes(
            img_bytes,
            in_format,
            out_format,
            quality,
            preserve_alpha=False
        )

    @staticmethod
    def convertImageBytesPreservingAlpha(img_bytes:bytes,
                                         in_format:File_Formats,
                                         out_format:File_Formats,
                                         quality:int=100) -> bytes:
        """Convert image bytes while retaining any alpha channel."""
        return ComicFile._convertImageBytes(
            img_bytes,
            in_format,
            out_format,
            quality,
            preserve_alpha=True
        )

    @staticmethod
    def _convertImageBytes(img_bytes:bytes,
                           in_format:File_Formats,
                           out_format:File_Formats,
                           quality:int,
                           preserve_alpha:bool) -> bytes:
        qimg = ComicFile._createQImageFromReader(
            img_bytes,
            str(in_format),
            preserve_alpha
        )
        if qimg.isNull():
            raise ValueError(f"Failed to decode image bytes for conversion from {in_format}")
        return ComicFile.serializeQImage(qimg, out_format, quality=quality)

    def deleteFileOnDisk(self) -> None:
        """
        Delete file from disk
        Keep in mind the underlying file is being destroyed, further 
        """

        raise NotImplementedError()

    class JSONName(object):
        BYTE_SIZE = 'byteSize'
        FILEPATH = 'filepath'
        M_DATE = 'm_date'
        ANIMATED = 'animated'
        PAGE_COUNT = 'pageCount'


    def toJSON(self) -> object:
        "Return json object to represent a comicFile"

        return {
                ComicFile.JSONName.FILEPATH: self.absPath,
                ComicFile.JSONName.BYTE_SIZE: self.getByteSize(),
                ComicFile.JSONName.M_DATE : self.getModifiedDate(),
                # ComicFile.JSONName.ANIMATED : self.animated,
                # ComicFile.JSONName.PAGE_COUNT : self.pageCount
                # 'type': self.type
                }

    def __eq__(self, __o:"ComicFile") -> bool:
        if not isinstance(__o, ComicFile):
            return False
        return self.filepath == __o.filepath

    def __hash__(self):
        return hash(str(self.filepath.absolute())) # File path is unique cause directory is unique

    def __repr__(self) -> str:
        "Helpful debug string"
        return f"ComicFile({self.filepath})"

    @property
    def absPath(self) -> str:
        if self.filepath:
            return str(self.filepath.absolute())
        else:
            return None

    @staticmethod
    def createQImage(img_bytes:bytes, img_file_ext:str) -> QImage:
        "Deprecated, QImageReader loads faster and doesnt hang main thread"
        # qimg:QImage = QImage.fromData(img_bytes, img_file_ext)
        qimg:QImage = QImage.fromData(img_bytes, img_file_ext)
        if qimg.format() == QImage.Format.Format_Invalid: # This check exists cause people are dumb with file_formats
            ComicFile.classLogger.warning("Invalid image parsed")
            qimg = QImage.fromData(img_bytes)
        # TODO: Confirm this order is faster
        # qimg = qimg.convertToFormat(QImage.Format.Format_RGB32) # TODO: Confirm no page is invalid here by brute force
        
        if ComicFile.DOWNSCALE_QIMAGE and qimg and qimg.size().width() > ComicFile.QIMAGE_WIDTH_LIMIT:
            qimg = qimg.scaledToWidth(ComicFile.QIMAGE_WIDTH_LIMIT)
        qimg.convertTo(QImage.Format.Format_RGB32) # Convert in place
        return qimg

    @staticmethod
    def createQImageFromReader(img_bytes:bytes, img_file_ext:str) -> QImage:
        return ComicFile._createQImageFromReader(
            img_bytes,
            img_file_ext,
            preserve_alpha=False
        )

    @staticmethod
    def _createQImageFromReader(img_bytes:bytes,
                                img_file_ext:str,
                                preserve_alpha:bool) -> QImage:
        """
        Create QImage from QImageReader
        """
        imgReader:QImageReader = QImageReader()
        buffer:QBuffer = QBuffer()
        buffer.setData(img_bytes)
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        imgReader.setDevice(buffer)
        # imgReader.setFormat(bytes(img_file_ext, encoding='utf-8'))
        # NOTE: Cause some images have the wrong format, allowing ImageReader to determine it
        qimg:QImage = imgReader.read()

        if ComicFile.DOWNSCALE_QIMAGE and qimg and qimg.size().width() > ComicFile.QIMAGE_WIDTH_LIMIT:
            qimg = qimg.scaledToWidth(ComicFile.QIMAGE_WIDTH_LIMIT)
        if not preserve_alpha:
            qimg.convertTo(QImage.Format.Format_RGB32) # Convert in place

        buffer.deleteLater() # NOTE: Deleting
        del imgReader

        return qimg
    
    @staticmethod
    def createQImageFromReaderFN(img_filename:str) -> QImage:
        """
        Create QImage using filename
        """
        imgReader:QImageReader = QImageReader(img_filename)
        qimg:QImage = imgReader.read()

        del imgReader

        return qimg
    
    @staticmethod
    def createQMovieFromFile(filename:str):
        qmovie:QMovie = QMovie(filename)
        return qmovie

    @staticmethod
    def createQMovieFromGIFRef(gif_ref:"QGIF_Ref") -> QMovie:
        """
        Create a buffer, byteArray & QMovie from bytes
        """
        if gif_ref.gif_movie:
            return gif_ref.gif_movie
        elif gif_ref.absfilename:
            qmovie:QMovie = ComicFile.createQMovieFromFile(gif_ref.absfilename)
        elif gif_ref.file_bytes:
            gif_ref.gif_data = QByteArray(gif_ref.file_bytes) # QByteArray declared separately
            gif_ref.gif_buffer = QBuffer(gif_ref.gif_data) # Buffer declared separately (can use set bytes)
            gif_ref.gif_buffer.setOpenMode(QIODevice.OpenModeFlag.ReadOnly) # setOpenMode used not open
            
            qmovie:QMovie = QMovie(gif_ref.gif_buffer, bytes('gif', encoding='utf-8')) # This seems to work, but the bug is the lost of reference to background objects
            if qmovie.isValid() == False:
                ComicFile.classLogger.warning(f"Failed to make a valid QMovie from bytes")
                qmovie:QMovie = QMovie(gif_ref.gif_buffer)

        gif_ref.gif_movie = qmovie
        qmovie.setCacheMode(QMovie.CacheMode.CacheAll)
        return qmovie
    
    @staticmethod
    def getQImg(qImgLike, useFrameNum:int=0) -> QImage:
        if isinstance(qImgLike, QImgLike):
            qImgLike = qImgLike.imgLike
        
        if isinstance(qImgLike, QImage):
            return qImgLike
        elif isinstance(qImgLike, QGIF_Ref):
            if qImgLike.absfilename:
                return ComicFile.createQImageFromReaderFN(qImgLike.absfilename)
            else:
                return ComicFile.createQImageFromReader(qImgLike.file_bytes, 'GIF')
        elif isinstance(qImgLike, QMovie):
            print(f"currframenumber is {qImgLike.currentFrameNumber()}")
            if qImgLike.currentFrameNumber() != useFrameNum:
                qImgLike.jumpToFrame(useFrameNum)
            qimg:QImage = qImgLike.currentImage()
            return qimg

ComicFile.SCHEMA = DBSchema[ComicFile](
    db_class = ComicFile,
    fields = [
        DBField("filepath",
                export = lambda value_path: str(value_path.absolute()),
                import_= lambda self, value_str: Path(value_str),
                required=True),
        DBField("byteSize",
                # import_ = lambda self,value_int: self.setByteSize(value_int)
                ),
        DBField("lastModifiedDate",
                import_ = DBField.DefaultDateImport,
                export= DBField.DefaultDateExport)
    ],
    init_fn = lambda json: ComicFile.Create(json["filepath"], True)
)

class QGIF_Ref(object):
    """
    Class containing GIF ref/data so to load a QMovie in MainThread
    QMovie's essentially exist as raw_data until the main thread needs it
    """

    def __init__(self, trueFilename:str, absfilename:str=None, file_bytes:bytes=None) -> None:
        
        self.absfilename:str = absfilename
        self.file_bytes:bytes = file_bytes
        self.filename:str = trueFilename

        self.gif_buffer:QBuffer = None  # Keep buffer for the bytes
        self.gif_data:QByteArray = None
        self.gif_movie:QMovie = None

    def getQMovie(self) -> QMovie:
        return ComicFile.createQMovieFromGIFRef(self)
    
    def sizeInBytes(self) -> int:
        if self.file_bytes:
            return len(self.file_bytes)
        elif self.absfilename:
            filepath = Path(self.absfilename)
            return filepath.stat().st_size
        
    def __del__(self):
        "Delete buffer & etc safely"
        if self.gif_movie:
            self.gif_movie.deleteLater()
        if self.gif_buffer:
            self.gif_buffer.deleteLater()
        if self.gif_data:
            del self.gif_data
        
class QImgLike(object):
    "An interface that represents a visual image(s); static, GIF or movie"

    class Type(Enum):
        QIMAGE = QImage
        GIF_REF = QGIF_Ref

    def __init__(self, qImgLike:object, type:Type) -> None:
        self.type:QImgLike.Type = type
        self.imgLike:object = qImgLike

    def getQImg(self) -> QImage:
        "Return QImg from this object"
        return ComicFile.getQImg(self.imgLike)

class QImageNotFoundError(Exception):
    """
    Attempted to retrieve a QImage but QImage does not exist or was unable to be created.
    This will only be returned when function CAN handle not recieving a valid QImage.
    NOTE: an invalid QImage is a 1x1 black pixel which is not good for my use-case
    """
    def __init__(self, *args: object) -> None:
        super().__init__(*args)

class ComicZipFile(ComicFile):
    """
    This reads a zipfile and provides qimage objects to make images with
    Handles rar files using the rarfile library
    """
    
    def __init__(self, filepath:Path, rar=False, skipDirectoryList=False):
        "Build a comicFile using zip/archive as the source"

        self.type = ComicFile.ZIP_FILE if not rar else ComicFile.RAR_FILE
        self.zip:ZipFile = None
        self.filepath:Path = filepath

        self.pageObjectRef = None # Save necessary object refs along with cache

        if not skipDirectoryList: # Open zip if directoryList needs to be read
            self.openZip()

        super().__init__(filepath, skipDirectoryList)

    def openZip(self) -> None:
        "Ensure zip is open before doing certain operations"
        if self.zip == None:
            if self.isRAR:
                self.zip = rarfile.RarFile(self.filepath, mode="r")
            # elif self.is7Z:
            #   self.zip:Read7ZipFile = Read7ZipFile(filepath)
            else:
                self.zip = ZipFile(self.filepath, mode='r')

    def closeZip(self):
        "Close/Free zip file"
        if self.zip:
            self.zip.close()
            self.zip = None

    @property
    def isRAR(self):
        return self.type == ComicFile.RAR_FILE

    def prepFileAccess(self) -> bool:
        """
        Prepare zip file for file access
        """
        super().prepFileAccess()
        self.openZip() # NOTE: Its possible to calcDir (by opening zip), close zip then need a reopen

    def getDirectoryList(self) -> List[str]:
        """
        Returns list of image files with the archive
        NOTE: ZIP files do not require nesting as namelist is flattened
        """
        self.openZip()
        namelist = []
        for file_name in self.zip.namelist():
            file_ext:str = getFileExtension(file_name, throwError=False)
            if file_ext in File_Formats.IMAGE_LIKE_SET:
                namelist.append(file_name)
                # if file_ext in File_Formats.MOVIE_SET:
                #     self.animated = True
        # NOTE: Namelist is not sorted, do not rely on it
        namelist.sort()
        return namelist

    def calcDirectoryList(self, force=False) -> None:
        super().calcDirectoryList(force)
        self.pageObjectRef = [None] * self.pageCount

    def calcByteSize(self) -> int:
        "Return the size of the zip file on disk"
        self.lastModifiedDate = self.getModifiedDate()
        return self.filepath.stat().st_size

    def loadPage(self, dir_idx:int) -> QImage:
        "Loads and returns page as QImage from zip archive"
        self.openZip()
        self.classLogger.debug(f"Loading {dir_idx} from {self.type} file")
        img_file_ext = getFileExtension(self.directoryList[dir_idx])
        
        try:
            img_bytes = self.zip.read(self.directoryList[dir_idx])
        except NotImplementedError as nie: # Error is thrown with deflate64 decompression
            self.classLogger.info(f"Unsupported compress_type: {self.zip.infolist()[dir_idx].compress_type}. Fallback to 7z decompressor")
            img_bytes = Read7ZipFile(self.filepath).read(self.directoryList[dir_idx])

        if img_file_ext.lower() == File_Formats.GIF: # So Qt is very precise here, otherwise a crash occurs
            return QGIF_Ref(trueFilename=self.directoryList[dir_idx], file_bytes=img_bytes)
        else:
            return ComicFile.createQImageFromReader(img_bytes, img_file_ext)

    # TODO: Overload zip so the qmovie & obj refs will be deleted

    def loadPageBytes(self, dir_idx):
        self.openZip()
        self.classLogger.debug(f"Loading {dir_idx} [bytes] from {self.type} file")
        return self.zip.read(self.directoryList[dir_idx])

    def __del__(self):
        "Close Zip file just in case as a destructor"
        self.closeZip()

    def deleteFileOnDisk(self) -> None:
        "Delete file from disk"
        if self.zip != None:
            self.zip.close()
            del self.zip
        self.zip = None
        self.filepath.chmod(stat.S_IWRITE) # On Windows, remove read-only flag
        send2trash(self.filepath)
        # self.filepath.unlink()

class ComicFolderFile(ComicFile):
    """
    This reads a folder and provides qimage objects based on that
    """

    def __init__(self, folder:Path, skipDirectoryList=False):
        self.folder = folder
        self.type = ComicFile.FOLDER

        super().__init__(folder, skipDirectoryList)

        
    def getDirectoryList(self) -> List[str]:
        "Returns list of image files in the folder"
        
        def nested_path_scan(path:Path): # TODO: Put this into a test case somehow
            n_filelist:List[Path] = []
            for file_iter in path.iterdir():
                if file_iter.is_dir():
                    n_filelist.extend(nested_path_scan(file_iter))
                elif file_iter.suffix.lower()[1:] in File_Formats.IMAGE_LIKE_SET:
                    n_filelist.append(file_iter.relative_to(self.folder))
                    # self.classLogger.info(f"File_ext is {file_iter.suffix.lower()[1:]}")
                    # if file_iter.suffix.lower()[1:] in File_Formats.MOVIE_SET:
                        # self.animated = True
                    #     self.classLogger.info(f"Setting true {file_iter.suffix.lower()[1:]}")
                # TODO: If archive, pull data into here
            return n_filelist

        nested_file_list = nested_path_scan(Path(self.folder))
        file_list:List[str] = [str(path) for path in nested_file_list]
        file_list.sort() # alphabetical order
        return file_list

    def calcByteSize(self) -> int:
        "Return the sum of all files within the folder"
        
        def sumDir(filepath:Path):
            dir_size:int = 0
            for file in filepath.iterdir():
                if file.is_dir():
                    dir_size += sumDir(file)
                else:
                    dir_size += file.stat().st_size
            return dir_size

        return sumDir(self.filepath)
    
    def loadPageBytes(self, dir_idx) -> bytes:
        self.classLogger.debug(f"Loading page {dir_idx} from folder")
        img_bytes:bytes = open(str(self.folder / self.directoryList[dir_idx]), mode="rb", buffering=0).read()
        return img_bytes

    def loadPage(self, dir_idx:int) -> QImage:
        "Loads and returns page as qimage from folder"
        self.classLogger.debug(f"Loading page {dir_idx} from folder")
        img_file_ext:str = getFileExtension(self.directoryList[dir_idx])

        if img_file_ext.lower() == File_Formats.GIF:
            return QGIF_Ref(trueFilename=self.directoryList[dir_idx], absfilename=str(self.filepath / self.directoryList[dir_idx]))
        else:
            # NOTE: No buffer, reading the entire file as a 
            img_bytes:bytes = open(str(self.folder / self.directoryList[dir_idx]), mode="rb", buffering=0).read()
            return ComicFile.createQImageFromReader(img_bytes, img_file_ext)
            # return ComicFile.createQImage(img_bytes, img_file_ext)

    def loadAllPagesToCache(self) -> bool:
        "Loads all pages through the loadPage function from disk"

        self.classLogger.debug(f"Loading all {self.pageCount} pages from folder")
        for dir_idx in range(len(self.loadedPages)):
            if self.loadedPages[dir_idx] != None:
                self.loadPageToCache(dir_idx)
        return True

    def deleteFileOnDisk(self) -> None:
        "Unlink zip and delete file"

        # TODO: Remove zips
        def nested_dir_delete(folder:Path):
            for item in folder.iterdir():
                item.chmod(stat.S_IWRITE) # On Windows, remove read-only flag
                if item.is_dir():
                    nested_dir_delete(item)
                else:
                    item.unlink() # delete item
            item.rmdir() # Remove folder
        
        send2trash(self.folder) # Use send2trash for the folder
        # nested_dir_delete(self.folder) # Must unlink all pages before removing folder
        # self.folder = None
