# Database Modules (data)
from os import listdir, scandir, getcwd, environ

# import sys
import logging
from os.path import join as path_join
from os.path import abspath
from typing import Any, List, Tuple, Set, Dict, Iterable
from PyQt6.QtGui import QImage, QPixmap
from zipfile import ZipFile
from datetime import datetime
# NOTE: Need to explicitly set since I'm bundling the file
import ext_lib.rarfile as rarfile
# from rarfile import RarFile
rarfile.UNRAR_TOOL = abspath(r"ext_lib\UnRAR.exe") # Relative to main app location

from dds_utils import File_Formats, getFileExtension, ComicLanguageEnum

intl_logger = logging.getLogger(__name__)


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

    # FIXME: Remove prefetch unless Im able to load multiple pages at once.
    # Comic Reader and other modules can easily loop to load everything without hogging the main thread
    PREFETCH_DEFAULT = 1

    classLogger = logging.getLogger(__name__)

    # Static helper function
    def _getComicObject(filepath, prefetch=PREFETCH_DEFAULT) -> "ComicFile":
        """
        Return the correct object based on type
        """
        file_ext = getFileExtension(filepath, throwError=False)
        try:
            if file_ext == File_Formats.RAR:
                return ComicZipFile(filepath, prefetch, rar=True) # Using the unrar & rarfile
            elif file_ext == File_Formats.ZIP:
                return ComicZipFile(filepath, prefetch, rar=False) # zip file
            elif file_ext in File_Formats.IMAGE_SET:
                pass # TODO: Create class for this, individual image
            elif file_ext == None:
                return ComicFolderFile(filepath, prefetch)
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

    def __init__(self, filepath, prefetch=0):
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

        # NOTE: Could use a sparse representation instead?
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



# NOTE: This gets baked into the function, use variable if you want to set prefetch
def GetComicObject(filepath, prefetch=ComicFile.PREFETCH_DEFAULT) -> ComicFile:
    "Alias for ComicFile._getComicObject"
    return ComicFile._getComicObject(filepath, prefetch)


class ComicZipFile(ComicFile):
    """
    This reads a zipfile and provides qimage objects to make images with
    Handles rar files using the rarfile library
    """
    
    # TODO: default variables get baked in function calls
    def __init__(self, filepath, prefetch:int, rar=False):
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
        # qpixmap = QPixmap()
        # qpixmap.loadFromData(img_bytes)
        # return qpixmap


# ==============================================================================================================

class IndexTermFlag(object):
        artistFlag = "A:"
        groupFlag = "G:"
        tagFlag = "TG:"

class IndexTerm(object):
    """
    Helper class to save terms to be searched, but display a case-sensitive value.
    artists/groups/tags need different display & hashable strings
    """

    def __init__(self, string, flag) -> None:
        self.true_str = string
        self.flag = flag
        self.hash_str = flag+string.lower()
        self.hash_val = hash(self.hash_str) # Using python's sipHash function

    def __str__(self) -> str:
        return self.true_str

    def __repr__(self) -> str:
        return f"IndexTerm({self.hash_str})"

    def __hash__(self) -> int:
        return self.hash_val 

    # Required for dict hash to work as intended
    def __eq__(self, other:"IndexTerm") -> bool:
        return self.hash_val == other.hash_val

class DB_Manager(object):
    """
    The global management object for the system.
    Most variables are class variables to prevent duplication 
    Contains the list for ComicFiles, Comics, Volumes, Shelves & etc
    Tracks comic_id/volume_ids

    Has a serializer for saving database information
    """

    save_version:int = 0

    # TODO: Add lock for comic_id/volume_id
    comic_seed:int = 1
    volume_seed:int = 1

    comicFileSet:Set[ComicFile] = set() # All comic-files
    comicObjList:List["Comic"] = [] # All comics
    # volumeObjList:List["Volume"] = [] # All volumes
    # shelfObjList:List["Shelf"] = [] # All shelf objects

    # IndexTerm sets
    artistSet: Set[str] = set()
    groupSet: Set[str] = set()
    artistGroupSet: Set[str] = set() # Might do union if its not slow
    titleSet: Set[str] = set()
    tagSet: Set[str] = set()

    # Indexing by book
    bookByArtist: Dict[IndexTerm, Set] = {}
    bookByGroup: Dict[IndexTerm, Set] = {}
    bookByTitle: Dict[IndexTerm, Set] = {}
    bookByTag: Dict[IndexTerm, Set] = {}

    # Super list of all index terms
    fullIndexDict: Dict[IndexTerm,IndexTerm] = {}

    # mapping set to booking
    artistIndexGrouping = (artistSet, bookByArtist)
    groupIndexGrouping = (groupSet, bookByGroup)
    tagIndexGrouping = (tagSet, bookByTag)

    def __init__(self):
        "Solely here to throw warning if you dare to init"
        raise Exception()

    def setDatabase() -> None:
        """
        Only use for setting database
        """
        # TODO: Implement
        pass

    def writeDatabase():
        "Write database to file"
        pass

    def getComicId():
        "TODO: Not thread-safe"
        comic_id = DB_Manager.comic_seed
        DB_Manager.comic_seed += 1
        return f"c_{comic_id}"

    def getVolumeId(): # TODO: Not thread-safe
        vol_id = DB_Manager.volume_seed
        DB_Manager.volume_seed += 1
        return f"v_{vol_id}"

    def addIndexToFullList(indexTerm):
        "Note may not use this when addIndexTerm does this"
        DB_Manager.fullIndexDict[indexTerm] = indexTerm

    def addComic(comic:"Comic"):
        "Add comic to Library* Set, then update all search indexes"
        DB_Manager.comicObjList.append(comic) # Add to total library set
        
        DB_Manager.addComicToIndex(comic) # Update indexes

    def getIndexGroup(flag) -> Tuple[Set[IndexTerm], Dict[IndexTerm, Set]]:
        "Helper function to retrieve indexGrouping by indexFlag"
        if flag == IndexTermFlag.artistFlag:
            return DB_Manager.artistIndexGrouping
        elif flag == IndexTermFlag.groupFlag:
            return DB_Manager.groupIndexGrouping
        elif flag == IndexTermFlag.tagFlag:
            return DB_Manager.tagIndexGrouping
        else:
            raise Exception("Invalid flag")

    def addIndexTerm(indexTerm:IndexTerm):
        """
        Add new index term to fullIndexDict and appropriate indexSet
        Note index should be validated with retrieveIndexTerm before added
        """
        DB_Manager.getIndexGroup(indexTerm.flag)[0].add(indexTerm)
        DB_Manager.fullIndexDict[indexTerm] = indexTerm

    def retrieveIndexTerm(string:str, flag:IndexTermFlag):
        """
        Given an string, either retrieve the index from the list
        Return if exists else return
        """
        indexTerm = IndexTerm(string, flag=flag)

        if indexTerm in DB_Manager.fullIndexDict:
            return DB_Manager.fullIndexDict[indexTerm]
        else: 
            # DB_Manager.addIndexTerm(indexTerm)
            return indexTerm # return indexTerm as is

    def retrieveIndexTerms(string_iter:Iterable, flag:IndexTermFlag):
        "Create multiple index terms at once"
        return [DB_Manager.retrieveIndexTerm(string, flag) for string in string_iter]

    def addComicToIndex(comic:"Comic"):
        """
        Go through every index, add to fullList and relevant indexSet
        """

        c_details = comic.details
        indexes = [c_details.artists, c_details.groups, c_details.tags]

        # compare artist to index and add
        for indexList in indexes:
            for ind_index in indexList:
                DB_Manager.addIndexTerm(ind_index) # add to index list
                indexRef = DB_Manager.getIndexGroup(ind_index.flag)[1] 
                indexRef.setdefault(ind_index, set()).add(comic) # add to index ref
        
        # NOTE: Resolve duplicate titles
        DB_Manager.bookByTitle[c_details.title] = comic

    def removeComicFromIndex(comic:"Comic"):
        """
        Remove comic from all indexes. Keep list of indexes to clean up after
        """
        pass
            

    def addComicToShelf(new_comic):
        "Add comic manually to shelf"
        raise NotImplementedError()



# ================================================================================

class ComicReadable(object):
    "Superclass for Comic / Volume"

    class PageRange(object):
        "Small class to represent page ranges for Comics"

        def __init__(self, range, start_idx=0):
            self.startIdx = start_idx
            self.range = range

    class ComicDetails(object):
        """
        Details object for a Comic
        Indexes are automatically retrieved on generation, so 
        NOTE: not thread-safe as indexes do not validate in order
        """

        @property
        def indexList(self):
            "Return current valid index list"
            return [self.artists, self.groups, self.tags]

        def __init__(self, title, artistList=[], groupList=[], tagList=[], characters=[], parodySet=[],
            language=ComicLanguageEnum.ENGLISH, createDate=None, jpnTitle="", **kwargs) -> None:
            """
            Create a detail object. Note that all indexTerms must be defined or empty iterables
            """
            
            self.title:str = title
            self.jpnTitle:str = jpnTitle

            # indexed terms
            self.artists:Set[IndexTerm] = DB_Manager.retrieveIndexTerms(artistList, IndexTermFlag.artistFlag)
            self.groups:Set[IndexTerm] = DB_Manager.retrieveIndexTerms(groupList, IndexTermFlag.groupFlag)
            self.tags:Set[IndexTerm] = DB_Manager.retrieveIndexTerms(tagList, IndexTermFlag.tagFlag)
            
            # Ignore these indexes for now
            self.characters:Set[IndexTerm] = characters 
            self.parodies:Set[IndexTerm] = parodySet

            self.language:ComicLanguageEnum = language

            self.createDate:datetime = createDate
            
            self.indexValidFlag = False # check that indexes have been updated correctly

        def validateIndexes(self):
            """
            Validate all current indexes against the Index database, replacing Indexes already stored in the DB
            """

            self.artists = DB_Manager.retrieveIndexTerms(self.artists, IndexTermFlag.artistFlag)
            self.groups = DB_Manager.retrieveIndexTerms(self.groups, IndexTermFlag.groupFlag)
            self.tags = DB_Manager.retrieveIndexTerms(self.tags, IndexTermFlag.tagFlag)
            self.indexValidFlag = True

            # TODO: Validate/set all index terms in their own function

    def __init__(self, id):
        self.id:str = id
        self.isVolume:bool = self.id.startswith('v_') # NOTE: Make these props so you cant set these*
        self.isComic:bool = not self.isVolume

        self.comicFileList:Tuple[ComicFile] = tuple()
        self.pageMapping:List[int] = None # Mapping of page to comicFile index
        self.pageCount:int = None # Number of pages
        self.details:Comic.ComicDetails = None

    def mapToComicFileAndFileIdx(self, page_idx:int) -> Tuple[ComicFile, int]:
        """
        Return the right comicFile and page_idx based on the page & volume mapping
        """
        raise NotImplementedError("Abstract ComicReadable doesn't implement")

    def mapToFileIdx(self, page_idx:int) -> int:
        """
        Return the mapping of the page_idx to the page_idx on disk/comicFile
        """
        raise NotImplementedError("Abstract ComicReadable doesn't implement page mapping")

    def getAllComicFiles(self) -> Tuple[ComicFile]:
        "Return the list of comicFiles* in order"
        return self.comicFileList

    def getPage(self, page_idx:int, cacheOnly=True) -> QImage:
        """
        Return page based on comic page reference/volume page reference
        Raise error if page not loaded without flag
        """
        raise NotImplementedError("Abstract Comic Readable doesn't implement pages")

    def loadPageToCache(self, page_idx:int):
        "Load page based on page mapping, but return nothing"
        raise NotImplementedError("Abstract ComicReadable doesn't implement pages")

    def hasPage(self, page_idx:int) -> bool:
        "Check page exists within apprioriate comicFile cache"
        comicFile, page_idx = self.mapToComicFileAndFileIdx(page_idx)
        return comicFile.hasPage(page_idx)

    # NOTE: If multiple comics have a CF open, they shouldn't overstep when unloading a resource
    def unloadPage(self, page_idx:int) -> None:
        "Unload page from ComicFile to free memory"
        comicFile, page_idx = self.mapToComicFileAndFileIdx(page_idx)
        comicFile.unloadPage(page_idx)

    def unloadAllPages(self) -> None:
        "Unload all pages from all ComicFiles"
        pass


class Comic(ComicReadable):
    """
    This represents a single comic to be read.
    It is linked to a ComicFile object and has a list of pages to view.
    """
    
    # ========================== COMIC =====================================================

    def __init__(self, comic_id, comicFile:ComicFile=None, pageRange:ComicReadable.PageRange=None, comic_details={}):
        """
        Create Comic object with id
        This is a default to create Comic with simple details and comicFile link
        To reload a comic from database, use BuildComic static function 
        """

        super().__init__(comic_id)

        # Comic & volume link
        self.comic_id:str = comic_id # unique id 
        self.volumeLink:List["Volume"] = [] # Links to volumes
        
        # Reference to physical page
        self.comicFile:ComicFile = comicFile
        self.comicFileList:Tuple[ComicFile] = tuple([comicFile])
        self.pageRange:ComicReadable.PageRange = pageRange
        if not pageRange:
            self.pageRange = ComicReadable.PageRange(self.comicFile.pageCount)
        
        # Set default values for reading
        self.coverPageIdx:int = self.pageRange.startIdx
        self.pageMapping:List[int] = [p_idx for p_idx in range(self.pageRange.startIdx, 
                self.pageRange.startIdx+self.comicFile.pageCount)] # generate default
        self.hiddenPages = []
        self.pageCount:int = self.comicFile.pageCount
        self.skipCover:bool = False

        self.readHistory:List[datetime] = []
        self.downloadDate:datetime = None # TODO: Implement this; self.comicFile.source.modifiedDate

        # Generate details
        if not comic_details:
            comic_details = {
                "title": self.comicFile.filename
            }
        self.details = ComicReadable.ComicDetails(**comic_details)

    def mapToFileIdx(self, page_idx: int) -> int:
        "Map page_idx of overall Comic to internal ComicFile"
        if page_idx >= len(self.pageMapping): raise IndexError("Page out of bounds")
        return self.pageMapping[page_idx]

    def mapToComicFileAndFileIdx(self, page_idx: int) -> Tuple[ComicFile, int]:
        "Fixed comicFile so return that"
        return (self.comicFile, self.pageMapping[page_idx])

    def getPage(self, page_idx, cacheOnly=True) -> QImage:
        "Return QImage/QMovie depending on Comic mapping to comicFile"
        n_page_idx = self.mapToFileIdx(page_idx)
        return self.comicFile.getPage(n_page_idx, noPrefetch=True, cacheOnly=cacheOnly)

    def loadPageToCache(self, page_idx):
        "Load QImage/QMoive without returning value"
        n_page_idx = self.mapToFileIdx(page_idx)
        return self.comicFile.loadPageToCache(n_page_idx, noPrefetch=True)

    def BuildComic(comic_id, comicFile:ComicFile, pageRange:ComicReadable.PageRange, comic_details:Dict):
        """
        Build a Comic object from a written database. All values are expected to exist.
        """

        new_comic = Comic()
        new_comic.__init__(comic_id, comic_details.get('title'))

        new_comic.comic_id:str = comic_id
        new_comic.volumeLink:List["Volume"] = volumeLink
        # FIXME: Implement the rest of this

    def __repr__(self) -> str:
        "Not intended to recreate the Comic object, only print for debug"

        return f"Comic({self.comic_id}:{self.details.title})"