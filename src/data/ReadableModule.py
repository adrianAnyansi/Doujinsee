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
                        pageFnBreakSort
import yaml
from util.SearchExpModule import SearchExp
from threading import Lock

class Readable(object):
    "Superclass for Comic / Volume"

    class PageRange(object):
        "Small class to represent page ranges for Comics"

        def __init__(self, range, start_idx=0):
            self.startIdx = start_idx
            self.range = range

        def toJSON(self):
            return [self.range, self.startIdx]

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

    
    class Signals(QObject):
        "Instance to emit signals"
        detailChangedSgl = pyqtSignal()
        madeNewCoverImgSgl = pyqtSignal(QImage)

    def __init__(self, id):
        self.id:str = id
        self.isVolume:bool = self.id.startswith('v_') # NOTE: Make these props so you cant set these*
        self.isComic:bool =  self.id.startswith('c_')
        
        self.unsearchable:bool = False

        self.pageMapping:List[int] = None # Mapping of page to comicFile index
        self.pageCount:int = None # Number of pages

        self.rating:int = -1

        # self.coverImage:QImage = None
        # self.coverImageLock = Lock()
        self.coverImageFileName:Path = None

        self.readHistory:List[datetime] = []

        self.details:Readable.Details = None
        self._antenna:Readable.Signals = Readable.Signals()

    def toJSON(self):
        json_obj = {
            "id": self.id,
            "isVolume": self.isVolume,
            "isComic": self.isComic,
            "pageMapping": self.pageMapping,
            "details": self.details.__dict__
        }

        return json_obj

    @property
    def searchExpValues(self):
        "List of valid attributes that can be searched"

        return ['id', 'isVolume', 'isComic', 'pageMapping', 'pageCount'
                'rating']

    def mapToComicFileAndFileIdx(self, page_idx:int) -> Tuple[ComicFile, int]:
        """
        Return the right comicFile and page_idx based on the page & volume mapping
        """
        raise NotImplementedError("Abstract ComicReadable doesn't implement")

    def mapToPageComicFileIdx(self, page_idx:int) -> int:
        """
        Return the mapping of the page_idx to the page_idx on disk/comicFile
        """
        raise NotImplementedError("Abstract ComicReadable doesn't implement page mapping")

    def getAllComicFiles(self) -> Tuple[ComicFile]:
        "Return the list of comicFiles* in order"
        raise NotImplementedError("Abstract Readable doesn't have comicFiles")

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
        for comicFile in self.getAllComicFiles():
            comicFile.unloadAllPages()

    @property
    def orphaned(self):
        "Helper function to know if the pages on disk do not exist"
        raise NotImplementedError("Abstract")
        
        
    SHORTHAND_PROPS = {
        'a':'artists',
        't':'title',
        'tg':'tags',
    }

    def getPropValue(self, attrName:str) -> Any:
        "Return propValue from this readable if attribute exists"

        if attrName in Readable.SHORTHAND_PROPS:
            attrName = Readable.SHORTHAND_PROPS[attrName]
        
        propValue = None
        if hasattr(self, attrName):
            propValue = getattr(self, attrName, None)
        elif hasattr(self.details, attrName):
            propValue = self.details.__dict__.get(attrName, None)
            if isinstance(propValue, IndexSet):
                propValue = propValue.strList
            # propValue = getattr(self.details, attrName, None)

        return propValue

    def matchSearchExp(self, searchExp:SearchExp, preCalcValue:Any=None, preCalcd:bool=False) -> bool:
        "Compare a detail/property of a Readable to a SearchExp"

        propValue:Any = self.getPropValue(searchExp.prop)
        if propValue == None:
            return False

        if preCalcd:
            return SearchExp.EvalSearchExp(propValue, searchExp.compareOp, preCalcValue, True)
        else:
            return SearchExp.EvalSearchExp(propValue, searchExp.compareOp, searchExp.value)
        
        # return SearchExp.EvalSearchExp(propValue, searchExp.compareOp, searchExp.value)

    def genCoverThumbnail(self, page_idx:int, img_filename:str, readableOpen:bool=None):
        "Creates a cover image, to be generated by the super class"
        raise NotImplementedError("Abstract class has no need for cover images")


# ========================== COMIC =====================================================


class Comic(Readable):
    """
    This represents a single comic to be read.
    It is linked to a ComicFile object and has a list of pages to view.
    """

    def __init__(self, comic_id:str, comicFile:ComicFile=None, pageRange:Readable.PageRange=None, comic_details={}, genPageMapping=True):
        """
        Create Comic object with id
        This is a default to create Comic with simple details and comicFile link
        To reload a comic from database, use BuildComic static function 
        """

        super().__init__(comic_id)

        self.logger = logging.getLogger('Comic')

        # Comic & volume link
        self.comic_id:str = comic_id # unique id 
        self.volumeLink:List["Volume"] = [] # Links to volumes
        
        # Reference to physical media
        self.comicFile:ComicFile = comicFile

        # Comic metadata on media
        self.hiddenPages:List[int] = [] # NOTE: hiddenPages is irrelevant for pageMapping?
        # NOTE: Add page flagging per page?
        self.pageMapping:List[int] = []
        self.pageCount:int = 0
        self.pageRange:Readable.PageRange = pageRange   # NOTE: PageRange is irrelevant?

        self.genPageVariables(genPageMapping=genPageMapping)

        # Set cover pages & etc
        self.skipCover:bool = False
        self.coverPageTrueIdx:int = None
        if self.pageRange:
            self.coverPageTrueIdx = self.pageRange.startIdx
        # self.coverImage:QImage = None
        self.coverImageFileName:Path = None

        self.readHistory:List[datetime] = []
        self.downloadDate:datetime = None

        if not self.comicFile or not self.comicFile.missing:
            self.downloadDate = self.comicFile.getModifiedDate()

        # Generate at least title for details
        if self.comicFile and not comic_details:
            comic_details = {
                "title": self.comicFile.filename
            }
        self.details = Readable.Details(**comic_details)

    def genPageVariables(self, genPageMapping:bool):
        """
        Generates pageMapping, pageRange, pageCount automatically from the comicFile using
        a natural* string sort & available number of files.
        Will only execute if comicFile is available.
        """

        if not self.comicFile or self.comicFile.missing: # skip if CF doesn't exist
            return
        
        self.comicFile.calcDirectoryList()

        # Generate page_mapping & count based on the files within the current comicFile
        if genPageMapping:
            # self.pageMapping:List[int] = [p_idx for p_idx in range(self.pageRange.startIdx, 
            #         self.pageRange.startIdx+self.comicFile.pageCount)] # generate default

            naturalSortIdxes:List[int] = pageFnBreakSort(self.comicFile.directoryList, idxesOnly=True)
            self.pageMapping = naturalSortIdxes
            self.pageCount = self.comicFile.pageCount

        self.pageRange = Readable.PageRange(self.comicFile.pageCount)

    def getAllComicFiles(self) -> Tuple[ComicFile]:
        "Return a list of all comicFiles for this Readable"
        return (self.comicFile,) if self.comicFile else tuple()

    def mapToPageComicFileIdx(self, page_idx: int) -> int:
        "Map page_idx of overall Comic to internal ComicFile"
        if page_idx >= len(self.pageMapping): raise IndexError("Page out of bounds")
        return self.pageMapping[page_idx]

    def mapToComicFileAndFileIdx(self, page_idx: int) -> Tuple[ComicFile, int]:
        """
        Return the comicFile & pageMapping idx
        Since comicFile is fixed, just returning that
        """
        if page_idx >= len(self.pageMapping): raise IndexError("Page out of bounds")
        return (self.comicFile, self.pageMapping[page_idx])

    def getPage(self, page_idx:int, cacheOnly=True) -> QImage:
        "Return QImage/QMovie depending on Comic mapping to comicFile"
        n_page_idx = self.mapToPageComicFileIdx(page_idx)
        return self.comicFile.getPage(n_page_idx, noPrefetch=True, cacheOnly=cacheOnly)

    def loadPageToCache(self, page_idx:int) -> None:
        "Load QImage/QMoive without returning value"
        n_page_idx = self.mapToPageComicFileIdx(page_idx)
        return self.comicFile.loadPageToCache(n_page_idx, noPrefetch=True)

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

        cf:ComicFile = comicFile

        if not cf: # Missing differs from None
            return None

        new_comic = Comic(comic_id, comicFile=cf, genPageMapping=False)
        # TODO: if pageRange changes, it will be overriden by set values
        # new_comic.id = comic_dict['id']
        # new_comic.comic_id = comic_dict['comic_id']
        new_comic.isVolume = comicJSON['isVolume']
        new_comic.isComic = comicJSON['isComic']
        
        new_comic.unsearchable = comicJSON.get(Comic.JSONName.UNSEARCHABLE)

        new_comic.coverPageTrueIdx = comicJSON['coverPageTrueIdx']
        new_comic.coverImageFileName = Path(comicJSON['coverImageFileName'])
        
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
        new_comic.details = Readable.Details.Build(comicJSON["details"])


        return new_comic


    def __repr__(self) -> str:
        "Not intended to recreate the Comic object, only print for debug"
        return f"Comic({self.comic_id}:{self.details.title})"

    def setCoverThumbnail(self, page_idx:int=None, img_filename:Path=None, readableOpen:bool=False) -> QImage:
        """
        Generate a new cover thumbnail based on a comicFile idx or a separate file.
        Once the scaled image is created, the image is yielded and then written to file.
        Any older cover images are deleted.
        """
        if page_idx or img_filename:
            if page_idx:
                self.coverPageTrueIdx = page_idx
                coverImgFull:QImage = self.comicFile.getPage(self.coverPageTrueIdx)
            else:
                coverImgFull = QImage(str(img_filename.absolute()))
        
        else: # Use default coverPageTrueIdx
            if self.coverPageTrueIdx == None:
                self.coverPageTrueIdx = self.getPage(0) # Use Readable pageMapping
            coverImgFull = self.comicFile.getPage(self.coverPageTrueIdx)

        if isinstance(coverImgFull, QMovie):
            coverImgFull.jumpToFrame(0)
            coverImgFull = coverImgFull.currentImage()

        coverImg:QImage = coverImgFull.scaledToHeight(IconSettings.MED_ICON_H, mode=Qt.TransformationMode.SmoothTransformation).convertToFormat(QImage.Format.Format_RGB32)
        self._antenna.madeNewCoverImgSgl.emit(coverImg) # Throw signal that new coverImage is available

        
        # HACK: If you have a comic open, do not unload the image, but think about this*
        if not readableOpen and not img_filename:
            self.comicFile.unloadPage(self.coverPageTrueIdx)
        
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
            return coverImg
        
        elif (self.coverImageFileName) and self.coverImageFileName.exists():
            coverImg = QImage(str(self.coverImageFileName)) #.convertToFormat(QImage.Format.Format_RGB32)
            self._antenna.madeNewCoverImgSgl.emit(coverImg)
            return coverImg


    class JSONName(object):
        id = 'id'
        COMIC_FILE = 'comicFile'
        COMIC_ID = 'comic_id'
        UNSEARCHABLE = 'unsearchable'

    def toJSON(self) -> object:
        "Return JSON representation of identifying info"

        superJson = super().toJSON()

        json_obj = {
            'id': self.id,
            Comic.JSONName.COMIC_ID: self.comic_id,
            'pageMapping': self.pageMapping,
            'pageRange': self.pageRange,
            'details': self.details,
            Comic.JSONName.COMIC_FILE: None if self.orphaned else self.comicFile.absPath,
            'coverPageTrueIdx': self.coverPageTrueIdx,
            'coverImageFileName': self.coverImageFileName,
            'hiddenPages': self.hiddenPages,
            'readHistory': self.readHistory,
            'downloadDate': self.downloadDate,
            Comic.JSONName.UNSEARCHABLE: self.unsearchable,
        }

        return superJson | json_obj 



class Volume(Readable):
    """
    Represents a bunch of readable comics together
    """

    def __init__(self, volume_id:str, comicList:List[Comic], volume_details={}, genPageVars=False):
        """
        Create a Volume object with an id
        This ingests the 
        """
        super().__init__(volume_id)

        self.logger = logging.getLogger('Volume')

        # Volume link
        self.volume_id:str = volume_id # unique volume id

        # Ordered list of comics
        self.comicList:List[Comic] = comicList

        # Volume metadata
        self.pageMapping:List[int] = []
        self.pageCount:int = 0

        self.genPageVariables(genPage=genPageVars)

        self.coverImageFileName:Path = None

        self.readHistory:List[datetime] = []
        self.createDate:datetime = None

        if comicList and not volume_details:
            volume_details = {
                "title": self.comicList[0].details.title
            }
        
        self.details = Readable.Details(**volume_details)

    def genPageVariables(self, genPageVars:bool):
        """
        Generate pageMapping based on the comicList 
        Skippable if being built from the database
        """