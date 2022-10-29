# Database Modules (data)
from io import BufferedWriter
from operator import index
from os import listdir, scandir, getcwd, environ

# import sys
import logging, json
from pathlib import Path
from types import MethodType
from typing import Any, List, Tuple, Set, Dict, Iterable
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtCore import Qt
from datetime import datetime
from enum import Enum

from data.ComicFileSystem import ComicFile, GetComicObject
from dds_utils import IconSettings, ProgramSettings, genRandomStr, ComicLanguageEnum, parseDoujinshiFileName


# ==============================================================================================================
# NOTE:
# Currently Indexing, DB_Manager and ComicDetails, Readable are very tightly coupled.
# This is because ComicDetails uses DB_Manager to validate indexes and its impossible to separate that logic
# from DB_Manager "managing" Readables.
# TODO: By making two subclasses- one that implements retrieveTerms + fullIndexDict so IndexSet is removed from DB_Manager
#       2nd does BuildComic for ComicFile retrival or simply move that command away from Comic
# That should solve the issue here.
# ==============================================================================================================

class IndexTerm(object):
    """
    Helper class to save terms to be searched, but display a case-sensitive value.
    artists/groups/tags need different display & hashable strings
    """

    # TODO: Add a validated flag that's flipped when an index goes through retrievedIndexTerm

    class Flag(object):
        "Flags/namespaces for the index"
        GENERIC = "Z:"
        ARTIST = "A:"
        GROUP = "G:"
        TAG = "TG:"

    def __init__(self, string:str, flag:"IndexTerm.Flag") -> None:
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

    @property
    def displayStr(self) -> str:
        return f"「{self.true_str}」"

    # Static function
    def convertToDisplayStr(string:str):
        return f"「{string}」"

    # TODO: Move IndexColor class here 

class IndexSet(object):
    """
    Helper object to control the validating of indexes
    Can return a list of the indexes in a string format
    """

    def __init__(self, indexFlag:IndexTerm.Flag, indexList:List[IndexTerm]=[], strList:List[str]=[]):
        "Note indexList out prioritizes strList"
        
        self.indexFlag = indexFlag
        self.strList = strList
        if indexList:
            indexList = DB_Manager.retrieveIndexTerms(indexList, indexFlag)
        self.int_indexSet = set(indexList)

    def validateIndexes(self):
        "Given strList, place indexes in DB_Manager and build a valid indexSet"
        if self.int_indexSet:
            return
        else:
            indexList = DB_Manager.retrieveIndexTerms(self.strList, self.indexFlag)
            self.int_indexSet = set(indexList)

    def __str__(self):
        "Return str representation for JSON encoder"
        return str(self.int_indexSet)

    def __iter__(self):
        # TODO: Figure out how set iterator objects
        return self.int_indexSet.__iter__()

    def remove(self, indexTerm):
        "Remove index from set & strList"
        self.int_indexSet.remove(indexTerm)
        self.updateStrList()

    def add(self, indexTerm):
        "Add (validated) index to set "
        self.int_indexSet.add(indexTerm)
        self.updateStrList()

    def updateStrList(self):
        "Update str list"
        self.strList = ','.join([it.true_str for it in self.int_indexSet])

    def toJSON(self):
        return self.int_indexSet

# ====================================================================================

class ComicJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if getattr(obj, 'toJSON', None):
            return obj.toJSON()
        elif isinstance(obj, Readable.ComicDetails):
            return obj.__dict__
        elif isinstance(obj, MethodType):
            return obj()
        elif isinstance(obj, IndexTerm):
            return obj.true_str
        elif isinstance(obj, set):
            return list(obj)
        elif isinstance(obj, Comic.PageRange):
            return [obj.startIdx, obj.range]
        elif isinstance(obj, Path):
            return str(obj)
        elif isinstance(obj, QImage):
            return 'qimage'
        
        return json.JSONEncoder.default(self, obj)

class Readable(object):
    "Superclass for Comic / Volume"

    class PageRange(object):
        "Small class to represent page ranges for Comics"

        def __init__(self, range, start_idx=0):
            self.startIdx = start_idx
            self.range = range

        def toJSON(self):
            return [self.range, self.startIdx]

    class ComicDetails(object):
        """
        Details object for a Comic
        Indexes are automatically retrieved on generation, so 
        NOTE: not thread-safe as indexes do not validate in order
        """

        INDEX_MAPPING = {
            'artists': IndexTerm.Flag.ARTIST,
            'groups': IndexTerm.Flag.GROUP,
            'tags': IndexTerm.Flag.TAG
        }

        class Prop(object):
            "Enum for linking attribute name for other programs"
            TITLE =     'title'
            ARTISTS =   'artists'
            GROUPS =    'groups'
            TAGS =      'tags'

        PROP_FLAG_MAP = {
            Prop.ARTISTS: IndexTerm.Flag.ARTIST,
            Prop.GROUPS: IndexTerm.Flag.GROUP,
            Prop.TAGS: IndexTerm.Flag.TAG,
        }
        FLAG_PROP_MAP = {
            IndexTerm.Flag.ARTIST: Prop.ARTISTS,
            IndexTerm.Flag.GROUP:Prop.GROUPS,
            IndexTerm.Flag.TAG: Prop.TAGS ,
        }

        @property
        def indexList(self):
            "Return current valid index list"
            return [self.artists, self.groups, self.tags]

        def getProp(self, stringName):
            "Helper func to get property (hopefully by ref)"
            return getattr(self, stringName)

        def __init__(self, title, artistList=[], groupList=[], tagList=[], characters=[], parodySet=[],
            language=ComicLanguageEnum.ENGLISH, createDate=None, jpnTitle="", **kwargs) -> None:
            """
            Create a detail object. Note that all indexTerms must be defined or empty iterables
            """
            
            self.title:str = title
            self.jpnTitle:str = jpnTitle

            # indexed terms
            # TODO: Should make a class called IndexSet that handles validating and string formats
            self.artists:IndexSet = IndexSet(IndexTerm.Flag.ARTIST, strList=artistList)
            self.groups:IndexSet = IndexSet(IndexTerm.Flag.GROUP, strList=groupList)
            self.tags:IndexSet = IndexSet(IndexTerm.Flag.TAG, strList=tagList)
            
            # self.artists:Set[IndexTerm] = DB_Manager.retrieveIndexTerms(artistList, IndexTerm.Flag.artistFlag)
            # self.groups:Set[IndexTerm] = DB_Manager.retrieveIndexTerms(groupList, IndexTerm.Flag.groupFlag)
            # self.tags:Set[IndexTerm] = DB_Manager.retrieveIndexTerms(tagList, IndexTerm.Flag.tagFlag)
            
            # Ignore these indexes for now
            self.characters:IndexSet = characters 
            self.parodies:IndexSet = parodySet
            self.translators:IndexSet = None

            self.language:ComicLanguageEnum = language

            self.createDate:datetime = createDate
            
            # self.indexValidFlag = False # check that indexes have been updated correctly

        def BuildComicDetails(comic_detail_dict:Dict):
            "Build comic details object based on JSON dictionary"

            comicDetails = Readable.ComicDetails('')

            for key in comic_detail_dict:
                setattr(comicDetails, key, comic_detail_dict[key])

            # set all the indexes 
            # TODO: Make this more programmatic in matching index to flag
            comicDetails.artists = IndexSet(IndexTerm.Flag.ARTIST, strList=comicDetails.artists)
            comicDetails.groups = IndexSet(IndexTerm.Flag.GROUP, strList=comicDetails.groups)
            comicDetails.tags = IndexSet(IndexTerm.Flag.TAG, strList=comicDetails.tags)
            
            return comicDetails

        # TODO: Move index validation away from this function into DB_Manager
        # def validateIndexes(self):
        #     """
        #     Validate all current indexes against the Index database, replacing Indexes already stored in the DB
        #     """

        #     self.artists = DB_Manager.retrieveIndexTerms(self.artists, IndexTerm.Flag.ARTIST)
        #     self.groups = DB_Manager.retrieveIndexTerms(self.groups, IndexTerm.Flag.GROUP)
        #     self.tags = DB_Manager.retrieveIndexTerms(self.tags, IndexTerm.Flag.TAG)
        #     self.indexValidFlag = True

            # TODO: Validate/set all index terms in their own function

    def __init__(self, id):
        self.id:str = id
        self.isVolume:bool = self.id.startswith('v_') # NOTE: Make these props so you cant set these*
        self.isComic:bool = not self.isVolume

        self.comicFileList:Tuple[ComicFile] = tuple()
        self.pageMapping:List[int] = None # Mapping of page to comicFile index
        self.pageCount:int = None # Number of pages
        self.details:Comic.ComicDetails = None

    def toJSON(self):
        json_obj = {
            "id": self.id,
            "isVolume": self.isVolume,
            "isComic": self.isComic,
            "pageMapping": self.pageMapping,
            "details": self.details.__dict__
        }

        return json_obj

    def mapToComicFileAndFileIdx(self, page_idx:int) -> Tuple[ComicFile, int]:
        """
        Return the right comicFile and page_idx based on the page & volume mapping
        """
        raise NotImplementedError("Abstract ComicReadable doesn't implement")

    def mapToPageCFIdx(self, page_idx:int) -> int:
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
        for comicFile in self.comicFileList:
            comicFile.unloadAllPages()
        


# ========================== COMIC =====================================================

# NOTE: Tried to separate readables from DB_Manager but linking between the indexing & DB
#       is impossible to separate
#       I would need to 

class Comic(Readable):
    """
    This represents a single comic to be read.
    It is linked to a ComicFile object and has a list of pages to view.
    """

    def __init__(self, comic_id:str, comicFile:ComicFile=None, pageRange:Readable.PageRange=None, comic_details={}):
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
        self.pageRange:Readable.PageRange = pageRange
        if not pageRange and self.comicFile:
            self.pageRange = Readable.PageRange(self.comicFile.pageCount)

        self.hiddenPages = []
        self.pageMapping:List[int] = []
        self.pageCount:int = 0

        if self.comicFile:
            self.pageMapping:List[int] = [p_idx for p_idx in range(self.pageRange.startIdx, 
                    self.pageRange.startIdx+self.comicFile.pageCount)] # generate default
            self.pageCount:int = self.comicFile.pageCount

        # Set cover pages & etc
        self.skipCover:bool = False
        self.coverPageTrueIdx:int = None
        if self.pageRange:
            self.coverPageTrueIdx = self.pageRange.startIdx
        self.coverImage:QImage = None
        self.coverImageFileName:str = None

        self.readHistory:List[datetime] = []
        self.downloadDate:datetime = None # TODO: Implement this; self.comicFile.source.modifiedDate

        # Generate details
        if not comic_details:
            comic_details = {
                "title": self.comicFile.filename
            }
        self.details = Readable.ComicDetails(**comic_details)

    def mapToPageCFIdx(self, page_idx: int) -> int:
        "Map page_idx of overall Comic to internal ComicFile"
        if page_idx >= len(self.pageMapping): raise IndexError("Page out of bounds")
        return self.pageMapping[page_idx]

    def mapToComicFileAndFileIdx(self, page_idx: int) -> Tuple[ComicFile, int]:
        "Fixed comicFile so return that"
        if page_idx >= len(self.pageMapping): raise IndexError("Page out of bounds")
        return (self.comicFile, self.pageMapping[page_idx])

    def getPage(self, page_idx:int, cacheOnly=True) -> QImage:
        "Return QImage/QMovie depending on Comic mapping to comicFile"
        n_page_idx = self.mapToPageCFIdx(page_idx)
        return self.comicFile.getPage(n_page_idx, noPrefetch=True, cacheOnly=cacheOnly)

    def loadPageToCache(self, page_idx:int) -> None:
        "Load QImage/QMoive without returning value"
        n_page_idx = self.mapToPageCFIdx(page_idx)
        return self.comicFile.loadPageToCache(n_page_idx, noPrefetch=True)

    def BuildComic(comic_id:str, DB:"DB_Manager", comicJSON:Dict) -> "Comic":
        """
        Build a Comic object from a written database (dict). Core values are expected to exist
        ComicFile is expected to be already imported.
        """

        cf:ComicFile = DB.retrieveComicFile(comicJSON["comicFile"])

        if not cf:
            return None

        new_comic = Comic(comic_id, comicFile=cf)
        # TODO: if pageRange changes, it will be overriden by set values
        # new_comic.id = comic_dict['id']
        # new_comic.comic_id = comic_dict['comic_id']
        new_comic.isVolume = comicJSON['isVolume']
        new_comic.isComic = comicJSON['isComic']

        new_comic.coverPageTrueIdx = comicJSON['coverPageTrueIdx']
        new_comic.coverImageFileName = comicJSON['coverImageFileName']
        # TODO: Submit coverImage to loadImageQueue?
        
        new_comic.skipCover = comicJSON.get('skipCover')
        new_comic.readHistory = comicJSON['readHistory']
        new_comic.downloadDate = comicJSON['downloadDate']

        new_comic.pageRange = Readable.PageRange(*comicJSON['pageRange'])
        new_comic.pageMapping = comicJSON['pageMapping']
        # new_comic.pageCount = comicJSON.get('pageCount')
        new_comic.pageCount = len(new_comic.pageMapping) # pageCount is not saved
        new_comic.hiddenPages = comicJSON.get('hiddenPages')

        # TODO: Clean up links here
        # new_comic.comicFileList = 
        new_comic.volumeLink = comicJSON.get('volumeLink')
        new_comic.details = Readable.ComicDetails.BuildComicDetails(comicJSON["details"])

        # Doing some cleanup

        return new_comic


    def __repr__(self) -> str:
        "Not intended to recreate the Comic object, only print for debug"
        return f"Comic({self.comic_id}:{self.details.title})"

    def generateCoverThumbnail(self, page_idx:int=None) -> QImage:
        """
        Generates a thumbnail image, writes it to file, updates variable and returns
        If the coverImg exists or filename exists, load that and return
        """

        if (self.coverImage):
            return self.coverImage
        
        if (self.coverImageFileName):
            self.coverImage = QImage(self.coverImageFileName).convertToFormat(QImage.Format.Format_RGB32)
            return self.coverImage
        
        logging.getLogger("Comic").info("Generating new thumbnail")
        # Generate image and set variables
        # NOTE: Cover page should be defineable outside the comic file, by filename string or smth
        coverImgFull:QImage = self.comicFile.getPage(self.coverPageTrueIdx)
        coverImg:QImage = coverImgFull.scaledToWidth(IconSettings.MED_ICON_W, mode=Qt.TransformationMode.SmoothTransformation)
        
        thumbnail_loc = ProgramSettings.ROOT_LOC.joinpath(ProgramSettings.THUMBNAIL_FOLDER)
        if not thumbnail_loc.exists():
            thumbnail_loc.mkdir(exist_ok=False)
        
        attempts = 0
        while attempts < 100: # NOTE: Need lock for getting this random-str
            self.coverImageFileName = thumbnail_loc.joinpath(f"{genRandomStr(10)}.{ProgramSettings.IMG_SAVE_FORMAT}")
            if not self.coverImageFileName.exists():
                break
        if not (attempts < 100):
            raise Exception("Couldnt generate unqiue thumbnail name")
        
        self.coverImage = coverImg
        coverImg.save(str(self.coverImageFileName), ProgramSettings.IMG_SAVE_FORMAT, quality=100)

    def toJSON(self) -> object:
        "Return JSON representation of identifying info"

        superJson = super().toJSON()

        json_obj = {
            'id': self.id,
            'comic_id': self.comic_id,
            'pageMapping': self.pageMapping,
            'pageRange': self.pageRange,
            'details': self.details,
            'comicFile': self.comicFile.filepath,
            'coverPageTrueIdx': self.coverPageTrueIdx,
            'coverImageFileName': self.coverImageFileName,
            'hiddenPages': self.hiddenPages,
            'readHistory': self.readHistory,
            'downloadDate': self.downloadDate
        }

        return json_obj | superJson

class Volume(Readable):
    """
    Represents a bunch of readable comics together
    """

    # TO BE IMPLEMENTED, I JUST WANT TO LOSE THE WARNING

    pass



class DB_Manager(object):
    """
    The global management object for the Doujinsee Database system.
    Most variables are class variables to prevent duplication 
    Contains the list for ComicFiles, Comics, Volumes, Shelves & etc
    Tracks comic_id/volume_ids

    Has a serializer for saving database information
    """

    cls_logger = logging.getLogger("DBManager")

    save_version:int = 0

    root_location:Path = Path(r"C:\Users\Tobe\Videos\Doujinsee\test")
    root_db_filename:Path = root_location.joinpath(ProgramSettings.ROOT_DB)
    monitoredFolders:Set[Path] = set()

    # TODO: Add lock for comic_id/volume_id
    comic_seed:int = 1
    volume_seed:int = 1

    # NOTE: List of objects/files in no order
    comicFileSet:Set[ComicFile] = set() # All comic-files
    comicFileDict:Dict[str, ComicFile] = {} # ComicFile to path
    comicObjList:List["Comic"] = [] # All comics
    # volumeObjList:List["Volume"] = [] # All volumes
    # shelfObjList:List["Shelf"] = [] # All shelf objects

    # NOTE: Index sets for each attr
    artistMasterIndexSet: Set[str] = set()
    groupMasterIndexSet: Set[str] = set()
    tagMasterIndexSet: Set[str] = set()

    # Indexing by book
    bookByArtist: Dict[IndexTerm, Set] = {}
    bookByGroup: Dict[IndexTerm, Set] = {}
    bookByTitle: Dict[IndexTerm, Set] = {}
    bookByTag: Dict[IndexTerm, Set] = {}

    # Super list of all index terms
    # I need an O(1) retrieval without using Set since the true_str can be different
    fullIndexDict: Dict[IndexTerm,IndexTerm] = {}

    # artistIndexGrouping = (artistMasterIndexSet, bookByArtist)
    # groupIndexGrouping = (groupMasterIndexSet, bookByGroup)
    # tagIndexGrouping = (tagMasterIndexSet, bookByTag)

    class IndexBook(object):
        "Keeps reference of multiple related propNames & ref together"
        def __init__(self, indexSet:Set[IndexTerm], indexToReadable:Dict[IndexTerm, Set], 
                indexPropName:str, indexFlag:IndexTerm.Flag) -> None:
            self.indexMasterSet = indexSet
            self.indexAppendix = indexToReadable
            self.indexPropName = indexPropName
            self.indexFlag = indexFlag
    
    tagIndexBook = IndexBook(tagMasterIndexSet, bookByTag, Readable.ComicDetails.Prop.TAGS, 
        IndexTerm.Flag.TAG)
    artistIndexBook = IndexBook(artistMasterIndexSet, bookByArtist, Readable.ComicDetails.Prop.ARTISTS, 
        IndexTerm.Flag.ARTIST)
    groupIndexBook = IndexBook(groupMasterIndexSet, bookByGroup, Readable.ComicDetails.Prop.GROUPS, 
        IndexTerm.Flag.GROUP)
    
    indexBookByFlag = {
        IndexTerm.Flag.ARTIST: artistIndexBook,
        IndexTerm.Flag.GROUP: groupIndexBook,
        IndexTerm.Flag.TAG: tagIndexBook,
    }
    indexBookByProp = {
        Readable.ComicDetails.Prop.ARTISTS: artistIndexBook,
        Readable.ComicDetails.Prop.GROUPS: groupIndexBook,
        Readable.ComicDetails.Prop.TAGS: tagIndexBook,
    }

    

    def __init__(self):
        "Solely here to throw warning if you dare init"
        raise Exception()

    def clearDatabase():
        "Only use for testing. Removes all data from database as if new"
        DB_Manager.save_version:int = 0

        DB_Manager.root_location:Path = Path(r"C:\Users\Tobe\Videos\Doujinsee\test")
        DB_Manager.root_db_filename = DB_Manager.root_location.joinpath(ProgramSettings.ROOT_DB)

        DB_Manager.monitoredFolders:Set[Path] = set()

        # TODO: Add lock for comic_id/volume_id
        DB_Manager.comic_seed:int = 1
        DB_Manager.volume_seed:int = 1

        # NOTE: List of objects/files in no order
        DB_Manager.comicFileSet:Set[ComicFile] = set() # All comic-files
        DB_Manager.comicFileDict:Dict[str, ComicFile] = {} # ComicFile to path
        DB_Manager.comicObjList:List["Comic"] = [] # All comics
        # volumeObjList:List["Volume"] = [] # All volumes
        # shelfObjList:List["Shelf"] = [] # All shelf objects

        # NOTE: Index Sets (for indexes in/not-use)
        DB_Manager.artistMasterIndexSet: Set[str] = set()
        DB_Manager.groupMasterIndexSet: Set[str] = set()
        DB_Manager.tagMasterIndexSet: Set[str] = set()

        # Indexing by book
        DB_Manager.bookByArtist: Dict[IndexTerm, Set] = {}
        DB_Manager.bookByGroup: Dict[IndexTerm, Set] = {}
        DB_Manager.bookByTitle: Dict[IndexTerm, Set] = {}
        DB_Manager.bookByTag: Dict[IndexTerm, Set] = {}

        # Super list of all index terms
        DB_Manager.fullIndexDict: Dict[IndexTerm,IndexTerm] = {}
        DB_Manager.cls_logger.warning("Internal database was cleared.")


    def loadRootDatabase(db_save_filename=None) -> Dict:
        """
        Load root database from file
        This will overwrite all current values so only use on startup
        Returns a dict verifying if file was found & doc was loaded
        """
        if not db_save_filename:
            db_save_filename = DB_Manager.root_db_filename

        logger = logging.getLogger('DBManager:RootDBLoad')
            
        # TODO: Formalize errors, do try-catch, throw fileNotFound error?
        loadedDB = {'load':False, 'file':False}
        highestComicId = 0 # NOTE: Still track used ids and update DB
        highestVolumeId = 0
        try:
            with open(db_save_filename, mode='r', encoding='utf8') as root_db_file: # read-only
                loadedDB['file'] = True
                json_text = root_db_file.read()
                json_obj = json.loads(json_text)

                # Load ComicFiles
                for cf_json in json_obj[ProgramSettings.COMIC_FILE_DB]:
                    cf = ComicFile.BuildComicFile(cf_json)
                    DB_Manager.addComicFile(cf)
                
                # Load Readables
                for c_json in json_obj[ProgramSettings.READABLE_DB]:
                    # DB_Manager.getComicId() NOTE: Comic id is trusted here
                    c_comic = Comic.BuildComic(c_json['comic_id'], DB_Manager, c_json)
                    highestComicId = max(highestComicId, int(c_json['comic_id'][2:]))
                    DB_Manager.addComic(c_comic)

                # FIXME: Implement everything else

                loadedDB['load'] = True
                DB_Manager.comic_seed = highestComicId+1
        except FileNotFoundError as fne:
            logger.warning(f"Root database. File not found {fne}")
        except Exception as e:
            logger.warning(f"Generic exception {DB_Manager.root_db_filename} as {e}")

        return loadedDB

    def writeRootDatabase(db_save_filename=None) -> bool:
        """
        Write database to file. 
        Create a valid JSON UTF8 string and write to file.
        """
        logger = logging.getLogger('DBManager:RootDBWrite')
        if not db_save_filename:
            db_save_filename = DB_Manager.root_db_filename
        logger.debug(f"Writing down the root database to {db_save_filename}")

        namespace = genRandomStr(26)

        root_obj = {ProgramSettings.COMIC_FILE_DB:[],
                    ProgramSettings.READABLE_DB: [],
                    "namespace":namespace,
                    "authority":"MAIN"}
        # Write all comicFiles
        comicRef:List = root_obj[ProgramSettings.COMIC_FILE_DB]
        for comicFile in DB_Manager.comicFileSet:
            comicRef.append(comicFile)
        
        # TODO: Write all readables
        readableRef:List = root_obj[ProgramSettings.READABLE_DB]
        for comic in DB_Manager.comicObjList:
            readableRef.append(comic)

        # TODO: Write program settings

        # TODO: Write to temp file before overwriting

        # TODO: Make the write individual folder stuff

        try:
            json_str = json.dumps(root_obj, ensure_ascii=False, cls=ComicJSONEncoder)
            root_db_file:BufferedWriter = open(db_save_filename, mode='w', encoding='utf8')
            root_db_file.write(json_str)
            root_db_file.close()
        except Exception as e:
            logger.warning(f"Error occurred writing root db {e}")    
            return False

        logger.debug(f"Finished the root db to {db_save_filename}")
        return True
        

    def getComicId():
        "TODO: Not thread-safe"
        comic_id = DB_Manager.comic_seed
        DB_Manager.comic_seed += 1
        return f"c_{comic_id}"

    def getVolumeId(): # TODO: Not thread-safe
        vol_id = DB_Manager.volume_seed
        DB_Manager.volume_seed += 1
        return f"v_{vol_id}"

    # def addIndexToFullList(indexTerm):
    #     "Note may not use this when addIndexTerm does this"
    #     DB_Manager.fullIndexDict[indexTerm] = indexTerm

    def addComicFile(comicFile:ComicFile) -> bool:
        "ComicFiles should be unique to the file on disk"
        if comicFile not in DB_Manager.comicFileSet:
            DB_Manager.comicFileSet.add(comicFile)
            DB_Manager.comicFileDict[comicFile.filepath] = comicFile
            return True
        return False

    def addComic(comic:"Comic"):
        "Add comic to Library* Set, then update all search indexes."
        DB_Manager.comicObjList.append(comic) # Add to total library set
        DB_Manager.addComicToIndex(comic) # Update indexes

    def retrieveComicFile(filepath:str) -> ComicFile:
        "Retrieve a comicFile from the set, return None if DNE"
        return DB_Manager.comicFileDict.get(filepath, None)

    # def getIndexGroup(flag) -> Tuple[Set[IndexTerm], Dict[IndexTerm, Set]]:
    #     "Helper function to retrieve indexGrouping by indexFlag"
    #     if flag == IndexTerm.Flag.ARTIST:
    #         return DB_Manager.artistIndexGrouping
    #     elif flag == IndexTerm.Flag.GROUP:
    #         return DB_Manager.groupIndexGrouping
    #     elif flag == IndexTerm.Flag.TAG:
    #         return DB_Manager.tagIndexGrouping
    #     else:
    #         raise Exception("Invalid flag")

    def addIndexTerm(indexTerm:IndexTerm):
        """
        Add new index term to fullIndexDict and appropriate indexSet
        Note index should be validated with retrieveIndexTerm before added
        """
        # DB_Manager.getIndexGroup(indexTerm.flag)[0].add(indexTerm)
        DB_Manager.indexBookByFlag[indexTerm.flag].indexMasterSet.add(indexTerm)
        DB_Manager.fullIndexDict[indexTerm] = indexTerm

    def retrieveIndexTerm(string:str, flag:IndexTerm.Flag) -> IndexTerm:
        """
        Given an string, ensure the returned index is the correct one from the DB
        Return DB index if exists, otherwise return index as is
        """
        indexTerm = IndexTerm(string, flag=flag)

        if indexTerm in DB_Manager.fullIndexDict:
            return DB_Manager.fullIndexDict[indexTerm]
        else: 
            # DB_Manager.addIndexTerm(indexTerm)
            return indexTerm # return indexTerm as is

    def retrieveIndexTerms(string_iter:Iterable, flag:IndexTerm.Flag) -> List[IndexTerm]:
        "Create multiple index terms at once"
        return [DB_Manager.retrieveIndexTerm(str(string), flag) for string in string_iter]

    def addComicToIndex(comic:"Comic"):
        """
        Go through every index, add to fullList and relevant indexSet
        NOTE: Every index on a readable is assumed valid. Do not create indexes without validation
        """

        c_details = comic.details
        indexes = c_details.indexList

        # compare artist to index and add
        for indexList in indexes:
            indexList.validateIndexes()
            for ind_index in indexList:
                DB_Manager.addIndexTerm(ind_index) # add to index list
                # indexRef = DB_Manager.getIndexGroup(ind_index.flag)[1]
                indexRef = DB_Manager.indexBookByFlag[ind_index.flag].indexAppendix
                indexRef.setdefault(ind_index, set()).add(comic) # add to index ref
        
        # NOTE: Resolve duplicate titles
        # DB_Manager.bookByTitle[c_details.title] = comic
        DB_Manager.updateReadableTitle(comic, None, c_details.title)

    def removeComicFromIndex(comic:"Comic"):
        """
        Remove comic from all indexes. Keep list of indexes to clean up after
        """
        pass

    def modifyReadableProperty(readable:"Readable", propName:str, new_prop:Any=None):
        "Helper function when the prop already exists in DB"

        # TODO: If new_prop is indexterm, do the diff
        return DB_Manager.updateReadableProperty(readable, propName, getattr(readable.details, propName), new_prop)


    def updateReadableProperty(readable:"Readable", propName:str, remove_prop:Any=None, add_prop:Any=None):
        """
        Non-index changes to comicDetails.
        """
        if isinstance(remove_prop, List) and isinstance(remove_prop[0], IndexTerm):
            raise ValueError("IndexTerm used in non-index term function")

        if propName == Readable.ComicDetails.Prop.TITLE:
            DB_Manager.updateReadableTitle(readable, remove_prop, add_prop)
        elif propName in [Readable.ComicDetails.Prop.ARTISTS,
            Readable.ComicDetails.Prop.TAGS, Readable.ComicDetails.Prop.GROUPS]:
            DB_Manager.updateReadableWIndex(readable, remove_prop, add_prop)
                
    def updateReadableTitle(readable:"Readable", remove_prop:str=None, add_prop:str=None):
        "Update the readable detail title. NOTE: either remove/add can be omitted"

        if remove_prop and readable.details.title in DB_Manager.bookByTitle:
            del DB_Manager.bookByTitle[readable.details.title]
        if add_prop:
            readable.details.title = add_prop
            DB_Manager.bookByTitle[readable.details.title] = readable
        
    def updateReadableWIndex(readable:Readable, remove_indexSet:Set[IndexTerm]=set(), add_indexSet:Set[IndexTerm]=set()):
        "Update readable indexes & groups. NOTE: Either can be None"

        check_indexTerm = next(iter(remove_indexSet or add_indexSet)) # gen iterator for first value
        indexBook:DB_Manager.IndexBook = DB_Manager.indexBookByFlag[check_indexTerm.flag]
        dtlIndexSet:IndexSet = getattr(readable.details, Readable.ComicDetails.FLAG_PROP_MAP.get(check_indexTerm.flag))
        
        if remove_indexSet:
            for indexTerm in remove_indexSet:
                # NOTE: Dont remove from master set
                # indexBook.indexMasterSet.remove(indexTerm)
                indexBook.indexAppendix[indexTerm].remove(readable) # throw an exception here
                dtlIndexSet.remove(indexTerm)

        if add_indexSet:
            add_val_indexTermList:List[IndexTerm] = DB_Manager.retrieveIndexTerms(add_indexSet, check_indexTerm.flag) # validate first
            for indexTerm in add_val_indexTermList:
                DB_Manager.addIndexTerm(indexTerm)
                indexRef = DB_Manager.indexBookByFlag[indexTerm.flag].indexAppendix
                indexRef.setdefault(indexTerm, set()).add(readable) # add to index ref
                dtlIndexSet.add(indexTerm)
        

    def addComicToShelf(new_comic):
        "Add comic manually to shelf"
        raise NotImplementedError()

    def ingestDirectoryDatabase(dir_path:Path, logger:logging.Logger=None) -> Set[ComicFile]:
        """
        Given an directory path, find the database file and ingest CF & Readable data
        Then return the CF set of the ingested set for ingested the rest of the directory
        """
        retSet = set()
        if dir_path.exists() and dir_path.is_dir():
            logger = logger or logging.getLogger("DB_Manager:IngestDir")
            db_dir = dir_path.joinpath(ProgramSettings.DB_FOLDER)

            if not db_dir.exists():
                logger.info(f"DB directory {db_dir} does not exist")
                return retSet
            
            logger.info(f"Importing DB directory at {db_dir}")

            # Generate CFs and add to DB
            comicDBPath = db_dir.joinpath(ProgramSettings.LIBRARY_DB)
            if not comicDBPath.exists():
                logger.info(f"File {comicDBPath} does not exist")
                return retSet
            
            comicJson = json.loads(comicDBPath)
            comicFileJson = comicJson[ProgramSettings.COMIC_FILE_DB]
            readableJson = comicJson[ProgramSettings.READABLE_DB]

            for comicFileDict in comicFileJson: 
                # comicFileDBInfo = ComicFile.BuildComicFile(**comicFileDict)
                comicFile = ComicFile.BuildComicFile(comicFileDict)
                # If not comicFile or not pageCount, do error checking or smth
                # comicFile.md5_hash = comicFileDBInfo.md5_hash
                DB_Manager.comicFileSet.add(comicFile)
                retSet.add(comicFile)

            logger.info(f"Added {len(comicFileJson)} ComicFiles to the DB_Manager")

            for readableDict in readableJson:
                pass
                # readable = ComicReadable.createFromJson(readableDict)
                # if comic/volume, add with correct stuff
                # TODO: Finish this
                # add to DB

            logger.info(f"Added {len(readableJson)} Readables to the DB_Manager")

        return retSet

    def ingestDirectoryItems(dir_path:Path, ignoreCFSet:Set[ComicFile], logger:logging.Logger=None) -> None:
        """
        Ingest all files in the directory. If auto-import, create Comics and import those
        Assumed to be run after the directory db has been read
        """
        comicFileSet = set()
        logger = logger or logging.getLogger('DBManager:DirFile')
        logger.debug(f"Ingesting directory {dir_path} for comicFiles, ignoring db {len(ignoreCFSet)}")

        for comicFilePath in dir_path.iterdir():
            comicFile:ComicFile = GetComicObject(comicFilePath)
            if not DB_Manager.isComicFileValid(comicFile, logger, filepath=comicFilePath):
                continue
            # if not comicFile or comicFile.pageCount == 0:
            #     logger.debug(f"File {comicFilePath} was unparsable or no valid pages")
            #     continue
            if comicFile in ignoreCFSet:
                logger.debug(f"File is in ignore set {comicFilePath}")
                continue
            addedCF = DB_Manager.addComicFile(comicFile)
            if addedCF:
                comicFileSet.add(comicFile)
        
        logger.debug(f"All {len(comicFileSet)} comicFiles from {dir_path} loaded")

        # FIXME: If auto-import, create dummy comics
        logger = logging.getLogger("DBManager:DirReader")
        logger.debug(f"Generating Comics from {len(comicFileSet)} comicFiles")

        comicList = []
        for comicFile in comicFileSet:
            comic_details = parseDoujinshiFileName(comicFile.filename)
            comic = Comic(DB_Manager.getComicId(), comicFile, comic_details=comic_details)
            DB_Manager.addComic(comic)
            comic.generateCoverThumbnail() # Generate thumbnail on creation
            comicList.append(comic)

        logger.debug(f"Created {len(comicList)} comics and generated thumbnail images")
        
    
    def isComicFileValid(comicFile:ComicFile, logger:logging.Logger, filepath:str) -> bool:
        "Helper func to return if comicFile is valid to be displayed*"

        if comicFile == None:
            logger.debug(f"Filename {filepath} was unparsable")
            return False
        elif comicFile.pageCount == 0:
            logger.debug(f"Filename {comicFile.filepath} has no valid pages")
            return False
        return True
