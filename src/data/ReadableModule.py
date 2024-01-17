#Readable Module

from PyQt6.QtGui import QImage, QMovie
from PyQt6.QtCore import Qt, pyqtSignal, QObject
from datetime import datetime
from typing import Dict, Set, List, Tuple, Any, Sequence
import logging
from pathlib import Path

from data.ComicFileSystem import ComicFile
from data.IndexModule import IndexSet, IndexTerm
from data.AppSettings import AppSettings
from dds_utils import genRandomStr, IconSettings, ComicLanguageEnum, \
                        pageFnBreakSort, getFirstTrue
import yaml
from util.SearchExpModule import SearchExp
from threading import Lock

class Readable(object):
    "Superclass for Comic / Volume"

    # class PageRange(object):
    #     "Small class to represent page ranges for Comics"

    #     def __init__(self, range, start_idx=0):
    #         self.startIdx = start_idx
    #         self.range = range

    #     def toJSON(self):
    #         return [self.range, self.startIdx]

    class Details(object):
        """
        Details object for a Comic
        Indexes are automatically retrieved on generation, so 
        NOTE: not thread-safe as indexes do not validate in order
        """


        class Prop(object):
            "Enum for linking attribute name for other programs"
            TITLE =     'title'
            JPN_TITLE = 'jpnTitle'
            ARTISTS =   'artists'
            GROUPS =    'groups'
            TAGS =      'tags'

            L_INDEXES = [ARTISTS, GROUPS, TAGS]
            

        PROP_FLAG_MAP = {
            Prop.ARTISTS: IndexTerm.Flag.ARTIST,
            Prop.GROUPS: IndexTerm.Flag.GROUP,
            Prop.TAGS: IndexTerm.Flag.TAG,
        }
        FLAG_PROP_MAP = {
            IndexTerm.Flag.ARTIST: Prop.ARTISTS,
            IndexTerm.Flag.GROUP: Prop.GROUPS,
            IndexTerm.Flag.TAG: Prop.TAGS ,
        }

        @property
        def indexList(self):
            "Return current valid index list"
            return [self.artists, self.groups, self.tags]

        def getProp(self, stringName):
            "Helper func to get property (hopefully by ref)"
            return getattr(self, stringName)

        def __init__(self, title, artistList=[], groupList=[], tagList=[], characters=[], parodyList=[],
            language=ComicLanguageEnum.ENGLISH, createDate=None, jpnTitle="", **kwargs) -> None:
            """
            Create a detail object. Note that all indexTerms must be defined or empty iterables
            """
            
            self.title:str = title
            self.jpnTitle:str = jpnTitle

            # indexed terms
            self.artists:IndexSet = IndexSet(IndexTerm.Flag.ARTIST, strList=artistList)
            self.groups:IndexSet = IndexSet(IndexTerm.Flag.GROUP, strList=groupList)
            self.tags:IndexSet = IndexSet(IndexTerm.Flag.TAG, strList=tagList)
            
            # Ignore these indexes for now
            self.characters:IndexSet = characters 
            self.parodies:IndexSet = parodyList
            self.translators:IndexSet = None

            self.language:ComicLanguageEnum = language

            self.createDate:datetime = createDate



        def Build(comic_detail_dict:Dict):
            "Build comic details object based on JSON dictionary"

            comicDetails = Readable.Details('')

            for key in comic_detail_dict:
                setattr(comicDetails, key, comic_detail_dict[key])

            # set all the indexes 
            # TODO: Make this more programmatic in matching index to flag
            comicDetails.artists = IndexSet(IndexTerm.Flag.ARTIST, strList=comicDetails.artists)
            comicDetails.groups = IndexSet(IndexTerm.Flag.GROUP, strList=comicDetails.groups)
            comicDetails.tags = IndexSet(IndexTerm.Flag.TAG, strList=comicDetails.tags)
            
            return comicDetails

    class ID_Type(object):  # TODO: Using a string is not too efficient; I could concat a 64-bit int with the last digit representing the type
        VOLUME = 'v_'
        COMIC = 'c_'
        VIRTUAL_COMIC = 'x_'
    
    class Signals(QObject):
        "Instance to emit signals"
        detailChangedSgl = pyqtSignal()
        madeNewCoverImgSgl = pyqtSignal(QImage)
        deletedDiskSgl = pyqtSignal()

    def __init__(self, id):
        self.id:str = id
        # self.isVolume:bool = self.id.startswith() # NOTE: Make these props so you cant set these*
        # self.isComic:bool =  self.id.startswith('c_')
        # self.isComic:bool =  self.id.startswith('vc_')
        
        # self.unsearchable:bool = False

        self.pageMapping:List[int] = None # Mapping of page to comicFile index
        # self.pageCount:int = None # Number of pages

        self.rating:int = -1

        # self.coverImage:QImage = None
        # self.coverImageLock = Lock()
        self.coverImageFileName:Path = None
        # NOTE: Keep the pixmap probably

        self.readHistory:List[datetime] = []

        self.details:Readable.Details = None
        self._antenna:Readable.Signals = Readable.Signals()

    @property
    def pageCount(self) -> int:
        "Calculate automatically from data"
        raise NotImplementedError("No pages in abstract class")
    
    # FIXME: This needs to be re-computed with pageMapping
    # Actually its needs to be computed on None AND on CF change
    # Will probably do some thinking on when this should be redone
    @property
    def hasAnimated(self):
        "Check if pageMapping includes an animated file"
        return False
        # return getFirstTrue(lambda cf: cf.animated, self.getAllComicFiles())

    @property
    def isVirtual(self):
        "True if this has a certain id and is not in the DB_Manager"
        return self.id.startswith(Readable.ID_Type.VIRTUAL_COMIC)

    @property
    def isComic(self):
        "True if id starts with c_"
        return self.id.startswith(Readable.ID_Type.COMIC)

    @property
    def isVolume(self):
        "True if readable id starts with v_"
        return self.id.startswith(Readable.ID_Type.VOLUME)

    @property
    def isNotInDB(self):
        "Not in DB therefore has a no number"
        # IMPORTANT: This does not check the DB and should be clarified
        return self.id.endswith("_")

    def getIdNum(self) -> int:
        "Return only the number from the id"
        return int(self.id[2:])

    class JSONName(object):
        ID = 'id'
        COVER_IMG_FILENAME = 'coverImageFileName'
        READ_HISTORY = 'readHistory'
        DETAILS = 'details'
        RATING = 'rating'
        PAGE_MAPPING = 'pageMapping'

    def toJSON(self):
        json_obj = {
            Readable.JSONName.ID: self.id,
            # Readable.JSONName.PAGE_MAPPING: self.pageMapping,
            Readable.JSONName.COVER_IMG_FILENAME: self.coverImageFileName,
            Readable.JSONName.READ_HISTORY: self.readHistory,
            Readable.JSONName.DETAILS: self.details.__dict__
        }

        return json_obj

    @property
    def searchExpValues(self):
        "List of valid attributes that can be searched"

        return ['isVolume', 'isComic', 'pageCount', Readable.JSONName.READ_HISTORY,
                'rating']

    COMPUTED_PROPERTIES = ['isVolume', 'isComic', 'pageCount', 'readHistory', 'rating']

    def mapToComicFileAndFileIdx(self, page_idx:int) -> Tuple[ComicFile, int]:
        """
        Return the right comicFile and page_idx based on the page & volume mapping
        """
        raise NotImplementedError("Abstract ComicReadable doesn't implement")

    def mapToChapter(self, page_idx:int) -> "Comic":
        "Return the Comic/Chapter the page is being read from"
        raise NotImplementedError("Abstract ComicReadable doesn't implement")

    # def mapToPageComicFileIdx(self, page_idx:int) -> int:
    #     """
    #     Return the mapping of the page_idx to the page_idx on disk/comicFile
    #     """
    #     raise NotImplementedError("Abstract ComicReadable doesn't implement page mapping")

    def getAbsoluteFileList(self) -> List[str]:
        """
        Return all the file names of all ComicFiles for this Readable
        Used mostly of pageEditor nonsense
        """
        cfs = self.getAllComicFiles()
        finalDirectoryList:List[str] = []
        for cf in cfs:
            cf.calcDirectoryList()
            finalDirectoryList.extend(pageFnBreakSort(cf.directoryList, pageFnOnly=True))
        
        return finalDirectoryList

    def getAllComicFiles(self) -> Tuple[ComicFile]:
        "Return the list of comicFiles* in order"
        raise NotImplementedError("Abstract Readable doesn't have comicFiles")

    def getPage(self, page_idx:int, cacheOnly=True) -> QImage:
        """
        Return page based on comic page mapping/volume page mapping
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
        for comicFile in self.getAllComicFiles():
            if comicFile: # NOTE: It's possible to have an empty virtual comic
                comicFile.unloadAllPages()

    @property
    def orphaned(self):
        "Helper function to know if the pages on disk do not exist"
        raise NotImplementedError("Abstract")
        
        
    SHORTHAND_PROPS:Dict[str,str] = {
        'a':'artists',
        't':'title',
        'tg':'tags',
        'pg':'pageCount'
    }

    COMIC_BASIC_ATTR_MAP = None
    READABLE_DETAILS_ATTR_MAP = None

    def getPropValue(self, attrName:str) -> Any:
        """
        Return propValue from this readable if attribute exists
        This is primarily used by Search to transform user-strings into values from the Readable object
        NOTE: Case-insensitive
        """

        # TODO: Change this into an object that contains the type within the value

        # Translate shortcut names to attributes
        if attrName in Readable.SHORTHAND_PROPS:
            attrName = Readable.SHORTHAND_PROPS[attrName]

        attrName = attrName.lower()

        # NOTE: Since Comic & Volume have different properties, I can't cache the values as easily as expected
        # I've cached into the class to hopefully make this faster.
        # TODO: Handle Volume differently?
        if Readable.COMIC_BASIC_ATTR_MAP == None:
            attrLowerDict = {attr.lower():attr for attr in self.__dict__}
            Readable.COMIC_BASIC_ATTR_MAP = attrLowerDict
            for attrN in self.COMPUTED_PROPERTIES: # TODO: Just search the attrN
                attrLowerDict[attrN.lower()] = attrN

        attrLowerDict = Readable.COMIC_BASIC_ATTR_MAP
        
        if attrName in attrLowerDict:
            return getattr(self, attrLowerDict[attrName], None)
        
        if Readable.READABLE_DETAILS_ATTR_MAP == None:
            Readable.READABLE_DETAILS_ATTR_MAP = {attr.lower():attr for attr in self.details.__dict__}
        detailsLowerDict = Readable.READABLE_DETAILS_ATTR_MAP
        if attrName in detailsLowerDict:
            propValue = self.details.__dict__.get(detailsLowerDict[attrName], None)
            if isinstance(propValue, IndexSet):
                propValue = propValue.strList
            return propValue

        return None

    def matchSearchChain(self, searchChain:SearchExp.Chain) -> bool:
        "Helper: Compare a detail/property of a Readable to a SearchExp"

        propValues:List[Any] = []
        oneNonNone:bool = False
        
        chain = searchChain
        while chain:
            val:Any = self.getPropValue(chain.searchExp.prop) if chain.isSearchExp() else None
            propValues.append(val)
            oneNonNone |= (val != None)
            chain = chain.next
        
        if not oneNonNone:
            return False

        return SearchExp.Eval(propValues, searchChain, True)

    def genCoverThumbnail(self, page_idx:int, img_filename:str, readableOpen:bool=None):
        "Creates a cover image, to be generated by the super class"
        raise NotImplementedError("Abstract class has no need for cover images")


# ========================== COMIC =====================================================


class Comic(Readable):
    """
    This represents a single comic to be read.
    It is linked to a ComicFile object and has a list of pages to view.
    """

    DEFAULT_PAGE_COVER_IDX:int = 0

    def __init__(self, comic_id:str, comicFile:ComicFile=None, comic_details={}, genPageMapping=True):
        """
        Create Comic object with id
        This is a default to create Comic with simple details and comicFile link
        To reload a comic from database, use BuildComic static function 
        """

        super().__init__(comic_id)

        self.logger = logging.getLogger('Comic')

        # id NOTE: (might remove or turn into digit)
        self.comic_id:str = comic_id # unique id 
        
        # Reference to comicFile
        self.comicFile:ComicFile = comicFile
        # Links to volumes
        self.volumeLink:Set["Volume"] = set() 

        # Comic metadata on media
        # NOTE: Add page flagging per page?
        self.pageMapping:List[int] = []
        if genPageMapping:
            self.genPageMapping()
        
        # NOTE: Deprecated, pageCount & pageRange are superceded by pageMapping
        # self.pageCount:int = 0
        # self.pageRange:Readable.PageRange = pageRange   

        # Set cover pages & etc
        self.skipCover:bool = False
        self.coverPageTrueIdx:int = None
        if self.pageMapping:
            self.coverPageTrueIdx = Comic.DEFAULT_PAGE_COVER_IDX
        # self.coverImage:QImage = None
        self.coverImageFileName:Path = None

        # datetime & history objects
        self.readHistory:List[datetime] = []
        self.downloadDate:datetime = None
        if self.comicFile and not self.comicFile.missing:
            self.downloadDate = self.comicFile.getModifiedDate() # NOTE: This gets unnecessary computed on builds

        # Generate at least title for details
        # TODO: If a Comic is made with no details.title & no comicFile, an error
        if self.comicFile and not comic_details:
            comic_details = {
                "title": self.comicFile.filename
            }
        self.details = Readable.Details(**comic_details)



    def genPageMapping(self):
        """
        Generates pageMapping automatically from the comicFile using
        a natural* string sort from the comicFile directory
        Will only execute if comicFile is available.
        """

        if not self.comicFile or self.comicFile.missing: # skip if CF doesn't exist
            return
        
        # Generate page_mapping based on the files within the current comicFile
        # if genPageMapping:
        self.comicFile.calcDirectoryList() # NOTE: Recalc directory list
        naturalSortIdxes:List[int] = pageFnBreakSort(self.comicFile.directoryList, idxesOnly=True)
        self.pageMapping = naturalSortIdxes



    # TODO: Revisit when pageMapping editing becomes available.
    @property
    def pageCount(self) -> int:
        "Calculate automatically from the comicFile"
        return len(self.pageMapping) if self.pageMapping else 0

    def getAllComicFiles(self) -> Tuple[ComicFile]:
        "Return a list of all comicFiles for this Readable"
        return (self.comicFile,) if self.comicFile else tuple()

    def mapToChapter(self, page_idx: int) -> "Comic":
        ""
        return self

    def mapToComicFileAndFileIdx(self, page_idx: int) -> Tuple[ComicFile, int]:
        """
        Return the comicFile & pageMapping idx
        Since comicFile is fixed, just returning that
        """
        if page_idx >= len(self.pageMapping): raise IndexError("Page out of bounds")
        return (self.comicFile, self.pageMapping[page_idx])

    def getPage(self, page_idx:int, cacheOnly=True) -> QImage:
        "Return QImage/QMovie depending on Comic mapping to comicFile"
        # n_page_idx = self.mapToPageComicFileIdx(page_idx)
        # return self.comicFile.getPage(n_page_idx, noPrefetch=True, cacheOnly=cacheOnly)
        cf, n_page_idx = self.mapToComicFileAndFileIdx(page_idx)
        return cf.getPage(n_page_idx, noPrefetch=True, cacheOnly=cacheOnly)

    def loadPageToCache(self, page_idx:int) -> None:
        "Load QImage/QMoive without returning value"
        cf, n_page_idx = self.mapToComicFileAndFileIdx(page_idx)
        return cf.getPage(n_page_idx, noPrefetch=True)

    @property
    def orphaned(self):
        "Helper func to tell if the Comic is missing on-disk"
        return not self.comicFile or self.comicFile.missing

    @staticmethod
    def Build(comic_id:str, comicFile:ComicFile, comicJSON:Dict) -> "Comic":
        """
        Build a Comic object from a written database (dict). Core values are expected to exist
        ComicFile is expected to be already imported.
        """

        cf:ComicFile = comicFile # NOTE: Can be None, must be passed

        new_comic = Comic(comic_id, comicFile=cf, genPageMapping=False)
        
        # TODO: if pageCount changes, raise flag for user to correct

        new_comic.coverPageTrueIdx = comicJSON[Comic.JSONName.COVER_IMG_IDX]
        new_comic.coverImageFileName = Path(comicJSON[Comic.JSONName.COVER_IMG_FILENAME])
        
        new_comic.skipCover = comicJSON.get(Comic.JSONName.SKIP_COVER)
        # NOTE: datetime gets created automatically
        new_comic.readHistory = comicJSON[Comic.JSONName.READ_HISTORY]
        new_comic.downloadDate = datetime.fromisoformat(comicJSON[Comic.JSONName.DOWNLOAD_DATE])

        new_comic.pageMapping = comicJSON[Comic.JSONName.PAGE_MAPPING]
        # new_comic.pageCount = len(new_comic.pageMapping) # pageCount is not saved
        # new_comic.hiddenPages = comicJSON.get('hiddenPages')
        
        # new_comic.volumeLink = set(comicJSON.get(Comic.JSONName.VOLUME_LINK, []))
        # NOTE: VolumeLinks should be generated on READ, ignore directory/relative dbs for now

        # Details
        new_comic.details = Readable.Details.Build(comicJSON[Comic.JSONName.DETAILS])

        return new_comic


    def __repr__(self) -> str:
        "Not intended to recreate the Comic object, only print for debug"
        return f"Comic({self.comic_id}:{self.details.title})"

    def setCoverThumbnail(self, page_idx:int=None, img_filename:Path=None, unloadImg:bool=False, directQImg:QImage=None) -> QImage:
        """
        Generate a new cover thumbnail based on a comicFile idx or a separate file.
        Once the scaled image is created, the image is yielded and then written to file.
        Any older cover images are deleted.
        """
        coverImgObj:object = None
        coverImgFull:QImage = None
        
        if directQImg:
            coverImgFull:QImage = directQImg
        
        elif img_filename:
            coverImgFull = ComicFile.createQImageFromReaderFN(str(img_filename.absolute()))
        
        else:
            if page_idx != None :
                self.coverPageTrueIdx = page_idx
            elif self.coverPageTrueIdx == None:
                # TODO: Volume might need to support its own pageMapping
                self.coverPageTrueIdx = self.mapToComicFileAndFileIdx(0)[1] # get index by pageMapping
                
            coverImgObj = self.getPage(self.coverPageTrueIdx, False)

        if coverImgObj:
            coverImgFull = ComicFile.getQImg(coverImgObj)
        
        coverImg:QImage = coverImgFull.scaledToHeight(IconSettings.MED_ICON_H, mode=Qt.TransformationMode.SmoothTransformation).convertToFormat(QImage.Format.Format_RGB32)
        self._antenna.madeNewCoverImgSgl.emit(coverImg) # Throw signal that new coverImage is available
        
        # Begin to save the page to disk
        # HACK: If you have a comic open, do not unload the image, but think about this*
        if not unloadImg and not img_filename:
            self.unloadPage(self.coverPageTrueIdx)
        
        # Check for thumbnail directory NOTE: Move to settings startup?
        thumbnail_loc:Path = AppSettings.ROOT_LOC.joinpath(AppSettings.THUMBNAIL_FOLDER)
        if not thumbnail_loc.exists():
            thumbnail_loc.mkdir(exist_ok=False)
        
        # Testing shows this can handle 1M thumbnails without issue
        if not self.coverImageFileName: # Search for available filename
            attempts = 0
            while attempts < 100: # NOTE: Need lock for getting this random-str
                self.coverImageFileName = thumbnail_loc.joinpath(f"{genRandomStr(10)}.{AppSettings.IMG_SAVE_FORMAT}")
                if not self.coverImageFileName.exists():
                    break
            if not (attempts < 100):
                raise Exception("Couldnt generate unqiue thumbnail name")
            else:
                self.logger.info(f"Generated new thumbnail for {self} in ({attempts}) attempts")
        
        coverImg.save(str(self.coverImageFileName), AppSettings.IMG_SAVE_FORMAT, quality=100)
        return coverImg

    def genCoverThumbnail(self, page_idx:int=None, img_filename:Path=False,  readableOpen:bool=False) -> QImage:
        """
        Generates a thumbnail image, writes it to file, updates variable and returns
        If filename exists, load that and return
        """
        
        if not self.coverImageFileName or not self.coverImageFileName.exists():
            coverImg = self.setCoverThumbnail(page_idx, img_filename, readableOpen)
            # NOTE: set method emits an event before writing to file
        
        elif (self.coverImageFileName) and self.coverImageFileName.exists():
            # coverImg = QImage(str(self.coverImageFileName)) #.convertToFormat(QImage.Format.Format_RGB32)
            coverImg = ComicFile.createQImageFromReaderFN(str(self.coverImageFileName))
            self._antenna.madeNewCoverImgSgl.emit(coverImg)
        
        return coverImg

    class JSONName(object):
        ID = 'id'
        COMIC_FILE = 'comicFile'
        COMIC_ID = 'comic_id'
        UNSEARCHABLE = 'unsearchable'
        READ_HISTORY = 'readHistory'
        SKIP_COVER = 'skipCover'
        DETAILS = 'details'
        COVER_IMG_FILENAME = 'coverImageFileName'
        COVER_IMG_IDX = 'coverPageTrueIdx'
        PAGE_MAPPING = "pageMapping"
        DOWNLOAD_DATE = "downloadDate"
        VOLUME_LINK = "volumeLink"

    def toJSON(self) -> object:
        "Return JSON representation of identifying info"

        superJson = super().toJSON()

        json_obj = {
            # 'id': self.id,
            Comic.JSONName.COMIC_ID: self.comic_id,
            Comic.JSONName.PAGE_MAPPING: self.pageMapping,
            # 'pageRange': self.pageRange,
            Comic.JSONName.DETAILS: self.details,
            Comic.JSONName.COMIC_FILE: None if (not self.comicFile) else self.comicFile.absPath,
            Comic.JSONName.COVER_IMG_IDX: self.coverPageTrueIdx,
            Comic.JSONName.COVER_IMG_FILENAME: self.coverImageFileName,
            # 'hiddenPages': self.hiddenPages,
            Comic.JSONName.READ_HISTORY: self.readHistory,
            Comic.JSONName.DOWNLOAD_DATE: self.downloadDate,
            # Comic.JSONName.UNSEARCHABLE: self.unsearchable,
            Comic.JSONName.VOLUME_LINK: self.volumeLink, # FIXME: Review volumeLink
        }

        return superJson | json_obj 

    def trunJSON(self) -> object:
        """
        Return trun JSON repr of Comic
        Used as quick pointer for DB_Manager so the full JSON is not required
        """

        json_obj = {
            Readable.JSONName.ID: self.id,
            Comic.JSONName.PAGE_MAPPING: self.pageMapping,
            Comic.JSONName.COMIC_FILE: None if (not self.comicFile) else self.comicFile.absPath,
            "trunJSON": True
        }

        return json_obj

    def toVolumeJSON(self) -> object:
        """
        If indexed Comic, return actual JSON
        if virtual, return truncated JSON
        """
        if self.isVirtual:
            return self.toJSON()
        else:
            return self.trunJSON()


class Volume(Comic):
    """
    Represents a bunch of readable comics together
    """

    volumeComicListChangeSgl:pyqtSignal = pyqtSignal(Readable)

    def __init__(self, volume_id:str, comicList:List[Comic], volume_details={}, genPageVars=False):
        """
        Create a Volume object with an id
        This ingests the comicList and sets Detail object
        NOTE: comicList should be created before the Volume is init.
              This removes the dependacy on DB_Manager for retrieving those links.
        """

        if comicList and not volume_details:
            volume_details = {
                "title": comicList[0].details.title
            }

        super().__init__(volume_id, None, comic_details=volume_details, genPageMapping=genPageVars)

        self.logger = logging.getLogger('Volume')

        # Volume link
        self.volume_id:str = volume_id # unique volume id

        # Ordered list of comics
        self.chapterList:List[Comic] = comicList
        # self.genPageVariables(genPageVars=genPageVars)

        self.createDate = datetime.now() # Creation of Volume
        # Inherited data
        # pageMapping
        # pageCount
        # coverImageFileName
        # readHistory*
        # downloadDate

        # 

    # NOTE: Do not recheck pageMapping/pageCount.
    #       Whatever the comic pages are, use it for pageMapping until its updated
    #       I cannot infer this information without editing the Comic

    @property
    def pageCount(self) -> int:
        "Calculate automatically from the Comics (not ComicFiles)"
        return sum([comic.pageCount for comic in self.chapterList])

    def __repr__(self) -> str:
        "Not intended to recreate the Volume object, only print for debug"
        return f"Volume({self.volume_id}:{self.details.title};{len(self.chapterList)})"

    def getAllComicFiles(self) -> Tuple[ComicFile]:
        "Return the list of Comics for this Volume"
        return tuple([comic.comicFile for comic in self.chapterList])

    # def mapToPageComicFileIdx(self, page_idx: int) -> int:
    #     "Map page_idx of overall Volume to internal Comic"
    #     # Volume has no page mapping, comicList is the pageMapping
    #     if page_idx >= self.pageCount: raise IndexError("Page out of bounds.")
    #     return page_idx

    def mapToComic(self, page_idx:int) -> Tuple[Comic, int]:
        "Get Comic based on page_idx & comicList"
        if page_idx >= self.pageCount: raise IndexError("Page out of bounds.")
        page_st:int = 0
        for comic in self.chapterList:
            if page_idx < comic.pageCount+page_st:
                return (comic, page_idx-page_st)
            page_st += comic.pageCount

        raise IndexError(f"Failed to find page_idx {page_idx}")

    def mapToChapter(self, page_idx:int) -> Comic:

        return self.mapToComic(page_idx)[0]

    def mapToComicFileAndFileIdx(self, page_idx: int) -> Tuple[ComicFile, int]:
        """
        Return the comicFile & pageMapping idx
        """
        comic, norm_page_idx = self.mapToComic(page_idx)
        return (comic.comicFile, norm_page_idx)

    # NOTE: getPage & loadPage should work by default
    # TODO: Get range for Comics so ComicReader can skip ahead
    # TODO: Helper function to know when I pass a chapter boundary

    @property
    def orphaned(self):
        "Helper func to know if all page data* exists"
        if self.chapterList:
            for comic in self.chapterList: # TODO: use firstTrue
                if comic.orphaned:
                    return True
            return False
        else:
            return True

    # NOTE: Should define how (forgot my thought)

    @staticmethod
    def Build(volume_id:str, comicList:List[Comic], volumeJSON:Dict) -> "Volume":
        """
        Build a Volume object from a database. 
        ComicList will be built in advance by DB_Manager
        """

        new_vol:Volume = Volume(volume_id, comicList=comicList, volume_details=volumeJSON[Comic.JSONName.DETAILS], genPageVars=False)

        new_vol.coverPageTrueIdx = volumeJSON['coverPageTrueIdx']
        new_vol.coverImageFileName = Path(volumeJSON[Comic.JSONName.COVER_IMG_FILENAME])

        new_vol.skipCover = volumeJSON.get(Comic.JSONName.SKIP_COVER)
        new_vol.readHistory = volumeJSON[Comic.JSONName.READ_HISTORY]
        new_vol.createDate = volumeJSON[Volume.JSONName.CREATE_DATE]

        new_vol.details = Readable.Details.Build(volumeJSON[Comic.JSONName.DETAILS])

        return new_vol

    @staticmethod
    def isVirtualComicJSON(comicJSON:Dict) -> bool:
        "Return bool if this comicJSON is virtual and should be built by DB_Manager"
        return comicJSON[Comic.JSONName.ID].startswith(Readable.ID_Type.VIRTUAL_COMIC)

    class JSONName(object):
        VOLUME_ID = 'volume_id'
        CREATE_DATE = 'createDate'
        COMIC_LIST = 'comicList'

    def toJSON(self) -> object:
        "Return JSON represenation of Volume for recreation"

        superJson = super().toJSON()
        del superJson[Comic.JSONName.PAGE_MAPPING]
        del superJson[Comic.JSONName.DOWNLOAD_DATE]
        del superJson[Comic.JSONName.COMIC_FILE]

        json_obj = {
            Volume.JSONName.COMIC_LIST: [comic.toVolumeJSON() for comic in self.chapterList],
            Volume.JSONName.CREATE_DATE: self.createDate,
        }

        return json_obj | superJson

    # --------------------- Volume functions ---------------------------------

    def setComicList(self, comicList:List[Comic]):
        "Set the internal comicList, and update their links"

        if self.chapterList:
            for comic in self.chapterList:
                try:
                    comic.volumeLink.remove(self)
                except KeyError as e:
                    self.logger.warning(f'Attempted to remove a VolumeLink from non-linked Comic {comic}')
        
        self.chapterList = comicList
        
        for comic in comicList:
            comic.volumeLink.add(self)
            # NOTE: Emitting change just in case
            comic._antenna.detailChangedSgl.emit()

        self._antenna.detailChangedSgl.emit()

    def enteredNewChapter(self, pageIdx:int, prevPageIdx:int) -> Tuple[bool, Comic]:
        "Helper function to check if a chapter boundary was crossed"

        if len(self.chapterList) <= 1:
            return (False, self.chapterList[0])
        else:
            comic1:Comic = self.mapToChapter(prevPageIdx)
            comic2:Comic = self.mapToChapter(pageIdx)

            return (comic1 != comic2, comic2)

    def getChapterList(self) -> List[Tuple[Comic, int]]:
        "Loop through Comics and get Chapter Comic + start position"

        retVal:List[Tuple[Comic, int]] = []
        pg_st:int = 0
        for comic in self.chapterList:
            retVal.append(tuple(comic, pg_st))
            pg_st += comic.pageCount
        
        return retVal

    def getCurrentChapter(self, page_idx:int) -> Tuple[Comic, int]:
        "Get the current Chapter and what index"
        pg_st:int = 0
        for c_idx, comic in enumerate(self.chapterList):
            if page_idx < comic.pageCount+pg_st:
                return (comic, c_idx)
            pg_st += comic.pageCount