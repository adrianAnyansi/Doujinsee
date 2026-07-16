#Readable Module

from io import BytesIO
from zipfile import ZIP_STORED, ZIP_DEFLATED, ZipFile

from PyQt6.QtGui import QImage, QMovie
from PyQt6.QtCore import Qt, pyqtSignal, QObject
from datetime import datetime
from typing import IO, Dict, Optional, Set, List, Tuple, Any, Sequence, Union
import logging
from pathlib import Path
from bisect import bisect_left
from stat import S_IWRITE
from threading import Lock

from data.ComicFileSystem import ComicFile, ComicZipFile, QImgLike, QImageNotFoundError
from data.IndexModule import IndexSet, IndexTerm
from data.AppSettings import AppSettings
from util.SearchExpModule import SearchExp
from dds_utils import genRandomStr, IconSettings, ComicLanguageEnum, getFileExtension, \
                        pageFnBreakSort, getFirstTrue, MimeType, File_Formats

class Readable(object):
    "Superclass for Comic / Volume"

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
            IndexTerm.Flag.TAG: Prop.TAGS,
        }

        @property
        def indexList(self):
            "Return current valid index list"
            # NOTE: Is this necessary when I have L_INDEXES to iterate through
            return [self.artists, self.groups, self.tags]

        def getProp(self, stringName:str) -> Any:
            "Helper func to get property (hopefully by ref)"
            return getattr(self, stringName)

        def __init__(self, title, artistList=[], 
            groupList=[], tagList=[], characters=[], parodyList=[],
            language=ComicLanguageEnum.ENGLISH, createDate=None, 
            jpnTitle="", **kwargs) -> None:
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



        def Build(comic_detail_dict:Dict[str,Any]):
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
        coverInvalidatedSgl = pyqtSignal()
        madeNewCoverImgSgl = pyqtSignal(QImage)
        deletedDiskSgl = pyqtSignal()

    THUMBNAIL_LOC:Path = None
    _THUMBNAIL_PATH:Path = None

    PageMapping = List[int]
    FullPageMapping = List[Tuple[ComicFile, int, bool]]
    HiddenPages = List[Tuple[int, int]]
    
    def __init__(self, id):
        
        self.logger:logging.Logger = None # Not implemented
        
        # TODO: Refactor so that internally id is not a string but TYPE + INT
        self.id:str = id

        self.virtualFlag = False
        self.pageMapping:List[int] = None # Mapping of page to comicFile index
        self.rating:int = -1

        self.coverImageCF_PgIdx:Tuple[ComicFile, int] = None # CF, Page_file_idx
        self.coverImageFileName:Path = None
        self._coverThumbnailLock:Lock = Lock()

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
        "True if this Readable is only intended to be used by Volume"
        raise NotImplementedError("Virtual is not implmented by class")
        # return self.id.startswith(Readable.ID_Type.VIRTUAL_COMIC)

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
        Return the right comicFile and page_file_idx based on the page & volume mapping
        """
        raise NotImplementedError("Abstract ComicReadable doesn't implement")

    def mapToChapter(self, page_idx:int) -> "Comic":
        "Return the Comic/Chapter the page is being read from"
        raise NotImplementedError("Abstract ComicReadable doesn't implement")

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

    def getPage(self, page_idx:int, cacheOnly=True, dummyPage=False) -> QImage:
        """
        Return page based on comic page mapping/volume page mapping
        Raise error if page not loaded without flag
        """
        # TODO: Return QImgLike instead of QImage
        cf, file_idx = self.mapToComicFileAndFileIdx(page_idx)
        try:
            return cf.getPage(file_idx, cacheOnly=cacheOnly)
        except IndexError as ie:
            if dummyPage:
                return ComicFile.createDummyPage(page_idx)
            raise ie

    def loadPageToCache(self, page_idx:int) -> None:
        "Load QImage/QMoive based on pageMapping without returning value"
        self.getPage(page_idx, cacheOnly=True)

    def hasPage(self, page_idx:int) -> bool:
        "Check page exists within apprioriate comicFile cache"
        comicFile, file_idx = self.mapToComicFileAndFileIdx(page_idx)
        return comicFile.hasPage(file_idx)

    # NOTE: If multiple comics have a CF open, they shouldn't overstep when unloading a resource
    def unloadPage(self, page_idx:int) -> None:
        "Unload page from ComicFile to free memory"
        comicFile, file_idx = self.mapToComicFileAndFileIdx(page_idx)
        comicFile.unloadPage(file_idx)

    def unloadAllPages(self) -> None:
        "Unload all pages from all ComicFiles"
        for comicFile in self.getAllComicFiles():
            if comicFile: # NOTE: It's possible to have an empty virtual comic
                comicFile.unloadAllPages()

    @property
    def orphaned(self):
        "Helper function to know if the pages on disk do not exist"
        raise NotImplementedError("Abstract Readable doesn't have ComicFiles")
        
    def getFullPageMapping(self) -> FullPageMapping:
        """
        Create a full pageMapping including hiddenPages
        Returns all pages in-order
        Tuple [ComicFile, file_idx, visible_bool, locked_bool]
        """
        raise NotImplementedError("Readable doesnt have a pageMapping")
    
    # ===== SEARCH HELPERS ======
        
    SHORTHAND_PROPS:Dict[str,str] = {
        'a':'artists',
        't':'title',
        'tg':'tags',
        'pg':'pageCount',
        'vol': 'isVolume'
    }

    COMIC_BASIC_ATTR_MAP = None
    READABLE_DETAILS_ATTR_MAP = None

    def getPropValue(self, attrName:str) -> Any:
        """
        Return propValue from this readable if attribute exists
        This is primarily used by Search to transform user-strings into values from the Readable object
        NOTE: Case-insensitive
        """

        # TODO: Change this into an object that contains the type 
        # to perform a type-check
        
        attrName = attrName.lower()

        # Translate shortcut names to attributes
        if attrName in Readable.SHORTHAND_PROPS:
            attrName = Readable.SHORTHAND_PROPS[attrName]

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
            # propValue = self.details.__dict__.get(detailsLowerDict[attrName], None)
            # NOTE: volume uses computed properties, so attr is better for this
            propValue = getattr(self.details, detailsLowerDict[attrName], None)
            if isinstance(propValue, IndexSet):
                propValue = propValue.strList
            return propValue

        return None

    def matchSearchChain(self, validSearchChain:Optional[SearchExp.Chain]) -> bool:
        "Helper: Compare a detail/property of a Readable to a SearchExp"

        if validSearchChain == None:
            return True
        propValues:List[SearchExp.PropTypeNSeq] = []
        
        currChain = validSearchChain
        while currChain:
            if currChain.isSearchExp:
                propValues.append(self.getPropValue(currChain.searchExp.prop))
            currChain = currChain.next

        return SearchExp.Eval(propValues, validSearchChain)
    
    def matchGenericText(self, search_txt:str) -> bool:
        "Helper: Match text in title/artists/tags"

        if search_txt == "":
            return True
        # Setup ordered array of checks
        searchStrList:List[str] = [
            self.details.title,
            *self.details.artists.strList,
            *self.details.tags.strList,
            *self.details.groups.strList,
            self.details.jpnTitle
        ]

        match_txt = search_txt.lower()
        # Iterator evals only during check
        matched = next((True for detail_txt in searchStrList 
                       if match_txt in detail_txt.lower()), False)

        return matched

    # ======= THUMBNAIL ============

    DEFAULT_PAGE_COVER_IDX = 0
    
    # ==========================================================================================
    # Thumbnail code
    # ==========================================================================================

    @classmethod
    def THUMBNAIL_PATH(cls) -> Path:
        "Return the thumbnail location for this class"

        if not cls._THUMBNAIL_PATH or AppSettings.ROOT_LOC not in cls._THUMBNAIL_PATH.parents:
            cls._THUMBNAIL_PATH = AppSettings.ROOT_LOC.joinpath(AppSettings.THUMBNAIL_FOLDER)

        return cls._THUMBNAIL_PATH

    def saveThumbnailToDisk(self, coverImg:QImage, 
                            imgFileName:Optional[Path]=None) -> Tuple[QImage, str]:
        """Saves an image to a random filename in the thumbnail directory.
        Returns the scaledImg, filename
        """
        # Check for thumbnail directory
        if not Readable.THUMBNAIL_LOC:
            Readable.THUMBNAIL_LOC = AppSettings.ROOT_LOC.joinpath(AppSettings.THUMBNAIL_FOLDER)
        if not Readable.THUMBNAIL_LOC.exists():
            Readable.THUMBNAIL_LOC.mkdir(exist_ok=False)

        # Testing shows this can handle 1M thumbnails without issue
        if not imgFileName: # Search for available filename
            attempts = 0
            while attempts < 100: # NOTE: Need lock for getting this random-str
                imgFileName = Readable.THUMBNAIL_LOC.joinpath(f"{genRandomStr(10)}.{AppSettings.IMG_SAVE_FORMAT}")
                if not imgFileName.exists():
                    break
            if not (attempts < 100):
                raise Exception("Couldnt generate unqiue thumbnail name")
            else:
                self.logger.info(f"Generated new thumbnail for {self} in ({attempts}) attempts.")
                self.logger.debug(f"Saved image at {imgFileName}")
        
        coverImg.save(str(imgFileName), AppSettings.IMG_SAVE_FORMAT, quality=100)
        return (coverImg, imgFileName)

    def deleteThumbnailFromDisk(self):
        "Delete thumbnail from disk and delete filename"

        if self.coverImageFileName and self.coverImageFileName.exists():
            self.coverImageFileName.chmod(S_IWRITE)
            self.coverImageFileName.unlink()
        self.coverImageFileName = None

    def setDefaultCoverThumbnail(self) -> QImage:
        """
        Set a default thumbnail based on class
        This returns a default QImage for a cover image
        """
        self.coverImageCF_PgIdx = self.mapToComicFileAndFileIdx(Readable.DEFAULT_PAGE_COVER_IDX)
        
        return self.getInternalCoverThumbnail()
    
    def getInternalCoverThumbnail(self) -> QImage:
        """
        Get thumbnail from internal coverImageCF_PgIdx variable
        This thumbnail points to internal ComicFiles*
        """
        if self.coverImageCF_PgIdx == None:
            raise FileNotFoundError("No internal pointer to ComicFile->File exists")

        CF, pg_file_idx = self.coverImageCF_PgIdx
        coverImgObj:QImgLike = CF.getPage(pg_file_idx)
        coverImgFull:QImage = ComicFile.getQImg(coverImgObj)
        return coverImgFull

    def setCoverThumbnail(self, directQImg:QImage=None, img_filename:Path=None, page_idx:int=None, unloadImg:bool=False) -> QImage:        
        """
        Generate a new cover thumbnail based on passed in inputs
        No valid inputs uses the default page_mapping (0)
        Once the scaled image is created, the image is yielded and then written to file.
        Any older cover images are deleted.
        """
        self._antenna.coverInvalidatedSgl.emit()
        coverImgFull:QImage = None      # QImg for pre-thumbnail size

        if directQImg:
            coverImgFull = directQImg
            self.coverImageCF_PgIdx = None
        elif img_filename:
            self.coverImageCF_PgIdx = None
            coverImgFull = ComicFile.createQImageFromReaderFN(str(img_filename.absolute()))
        elif page_idx != None:
            self.coverImageCF_PgIdx = self.mapToComicFileAndFileIdx(page_idx)
            coverImgFull = self.getInternalCoverThumbnail()
        else:
            self.coverImageCF_PgIdx = None
            coverImgFull = self.setDefaultCoverThumbnail()
            
        coverImg:QImage = coverImgFull.scaledToHeight(IconSettings.MED_ICON_H, 
                                mode=Qt.TransformationMode.SmoothTransformation).convertToFormat(QImage.Format.Format_RGB32)
        self._antenna.madeNewCoverImgSgl.emit(coverImg) # Throw signal that new coverImage has been created

        # Begin to save image to disk
        # HACK: If you have a comic open, do not unload the image, but think about this*
        if not unloadImg and self.coverImageCF_PgIdx:
            CF, pg_file_idx = self.coverImageCF_PgIdx
            CF.unloadPage(pg_file_idx)

        self.deleteThumbnailFromDisk()
        _, img_filename = self.saveThumbnailToDisk(coverImg)
        self.coverImageFileName = img_filename
        return coverImg

    def genCoverThumbnail(self, readableOpen:bool=False, signalOnCreateOnly:bool=True):
        """
        If coverImageFileName exists on file, retrieves it.
        Otherwise generates a QImage, using default page_idx or other super class impl
            returning the image on completion.
        Also emits a signal when the image is complete.
        If the image cannot be found, it will throw a QImageNotFoundError
        """
        with self._coverThumbnailLock:
            if not self.coverImageFileName or not self.coverImageFileName.exists():
                try:
                    # NOTE: set method emits an event before writing to file
                    coverImg = self.setCoverThumbnail(unloadImg=readableOpen)
                except (IndexError, FileNotFoundError) as e:
                    raise QImageNotFoundError("QImage could not be created.")

            elif self.coverImageFileName.exists():
                # TODO: If load fails, raise Exception
                coverImg = ComicFile.createQImageFromReaderFN(str(self.coverImageFileName))
                if not signalOnCreateOnly:
                    self._antenna.madeNewCoverImgSgl.emit(coverImg)

        return coverImg
    
    def getFullTitle(self) -> str:
        "Return a legal title of the readable, using id if no details"
        if self.details:
            return f"[{', '.join(artist.plainStr for artist in self.details.artists)}] {self.details.title}"
        return f"[Unknown] Readable:{self.id}"

    @property
    def isSingleZip(self) -> bool:
        "Return true if source is in a single zip without reorder*"
        return (isinstance(self, Comic) and 
            isinstance(self.comicFile, ComicZipFile) and
            self.comicFile.type is ComicFile.ZIP_FILE and
            self.hasSequentialPageMapping
            )

    @property
    def hasSequentialPageMapping(self) -> bool:
        "Return true if pageMapping is increasing by 1 with no internal gaps."
        if self.pageMapping is None:
            return False
        if len(self.pageMapping) <= 1:
            return True

        start_idx = self.pageMapping[0]
        return all(page_idx == start_idx + offset for offset, page_idx in enumerate(self.pageMapping))
    
    def CreateZIPFile(self, 
                      createZIP=True, 
                      compression_level=ZIP_STORED,
                      image_type:Optional[MimeType]=None) -> IO[bytes]:
        """
        If a single zip on file with no pageMapping changes, return bytes
        If not, create zip in memory 
        If createZIP = False, throw exception if zip needs to be created
        """

        if isinstance(self, Comic) and self.isSingleZip and image_type is None:
            return open(self.comicFile.absPath, 'rb')
        else:
            if not createZIP:
                raise FileNotFoundError(f"ZIP is not on disk for readable {self}, createZIP is disabled.")

            out_format:Optional[File_Formats] = None if image_type is None else image_type.fileFormat
            # TODO: Test mimetype before entry
            # if out_format not in File_Formats.IMAGE_SET:
            #     raise ValueError(f"Unsupported image mime type for zip output: {image_type}")

            zip_buffer = BytesIO()
            max_digits:int = len(str(self.pageCount))
            # NOTE: Test compression level vs file-size
            with ZipFile(zip_buffer, "w", compresslevel=compression_level) as zf:
                for w_idx, file_idx in enumerate(self.pageMapping):
                    cf, file_idx = self.mapToComicFileAndFileIdx(w_idx)
                    page_bytes = cf.loadPageBytes(file_idx)

                    src_ext = File_Formats.getFileExtension(cf.directoryList[file_idx])
                    if out_format is not None:
                        page_bytes = ComicFile.convertImageBytes(page_bytes, src_ext, out_format, quality=100)
                        image_ext = out_format
                    else:
                        image_ext = src_ext

                    w_prefix = str(w_idx+1).zfill(max_digits)
                    w_filename = f"{w_prefix}.{image_ext}"
                    zf.writestr(w_filename, page_bytes)
            zip_buffer.seek(0)
            return zip_buffer
            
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
        self.virtualFlag:bool = False # Should comic be ignored by libraries
        
        # Reference to comicFile
        self.comicFile:ComicFile = comicFile
        # Links to volumes
        self.volumeLink:Set["Volume"] = set()

        # Comic metadata on media
        # NOTE: Add page flagging per page?
        self.pageMapping:List[int] = []
        if genPageMapping:
            self.setDefaultPageMapping()
        self.hiddenPages:List[Tuple[int, int]] = [] # NOTE: (Insert_Index, file_idx)
        # TODO: So I can expand this by baking pageLabels to this... but labels needs a heavy GUI and 
        # also doesn't have a use-case right now

        # Set cover pages & etc
        self.skipCover:bool = False
        self.coverImageCF_PgIdx:int = None
        # if self.pageMapping:
        #     self.coverImageCF_PgIdx = Comic.DEFAULT_PAGE_COVER_IDX
        self.coverImageFileName:Path = None

        # datetime & history objects
        self.readHistory:List[datetime] = [] # NOTE: This is redundant, already declared in Readable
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

    @property
    def isVirtual(self):
        return self.virtualFlag

    def setDefaultPageMapping(self) -> None:
        """
        Generates pageMapping automatically from the comicFile using
        a natural* string sort from the comicFile directory
        Will only execute if comicFile is available.
        """

        if not self.comicFile or self.comicFile.missing: # skip if CF doesn't exist
            return
        
        # Generate page_mapping based on the files within the current comicFile
        self.comicFile.calcDirectoryList() # NOTE: Recalc directory list
        naturalSortIdxes:List[int] = pageFnBreakSort(self.comicFile.directoryList, idxesOnly=True)
        self.pageMapping = naturalSortIdxes
        self.hiddenPages = []

    def getFullPageMapping(self) -> Readable.FullPageMapping:
        """
        Given pageMapping, return all pages in the ComicFile in the order
        List[Tuple[page_file_idx, visible_bool]]
        This should be generated from merging pageMapping & hiddenPages.
        
        If pageMapping doesn't exist, generate with setDefaultPageMapping
        If hiddenPages doesn't exist or invalid, generate from pageMapping gaps
        """

        # FIXME: Force recalculate comicFile.pageCount since it may not be loaded
        # In future comicFile pages/dir should be evaluated on load for the page/check
        self.comicFile.calcDirectoryList()

        if not self.pageMapping: # None or []
            # Reset mapping completely
            self.setDefaultPageMapping()
            self.hiddenPages = []

        elif (len(self.pageMapping) + len(self.hiddenPages) < 
                    self.comicFile.pageCount):
            # NOTE: Recalc if pages don't match, don't care about the hiddenPage order
        # elif not self.hiddenPages: # only None should be triggered
            self.comicFile.calcDirectoryList()
            pageMapToIndex = {page_num:idx 
                            for (idx, page_num) in enumerate(self.pageMapping) }
            missingPages = [
                page_num for page_num in range(self.comicFile.pageCount)
                if page_num not in pageMapToIndex
            ]

            self.hiddenPages = []
            for page_num in missingPages:
                if page_num == 0:
                    insert_page_idx = -1
                else:
                    # Naively insert after previous page if not found
                    insert_page_idx = pageMapToIndex.get(page_num-1, len(self.pageMapping)-1)
                self.hiddenPages.append((insert_page_idx, page_num))

        # Generate the fullMapping
        hiddenPageClone = list(self.hiddenPages) # deep-copy for pop
        fullPageMapping:Readable.FullPageMapping = []
        
        page_count = -1
        
        while page_count < len(self.pageMapping):
            if page_count >= 0:
                fullPageMapping.append((self.comicFile, self.pageMapping[page_count], True))
            
            while (hiddenPageClone and hiddenPageClone[0][0] <= page_count):
                fullPageMapping.append((self.comicFile, hiddenPageClone.pop(0)[1], False))
            page_count += 1

        return fullPageMapping
    
    def setFullPageMapping(self, fullPageMapping:Readable.FullPageMapping):
        """
        Set pageMapping & hiddenPages based on fullPageMapping
        """

        newHiddenPages:Readable.HiddenPages = []
        newPageMapping:Readable.PageMapping = []
        page_count = -1

        for (_cf, page_file_idx, visible_bool) in fullPageMapping:
            if visible_bool:
                newPageMapping.append(page_file_idx)
                page_count += 1
            else:
                newHiddenPages.append((page_count, page_file_idx))
        
        self.hiddenPages = newHiddenPages
        self.pageMapping = newPageMapping

    # TODO: Generate ordered map
    # HiddenPages is a messy implementation, and hard to parse
    # Should have an All Files + hidden/etc metadata in order
    # All Files
    #       list- {filename:path, hidden:bool, metadata, alternate}
    # then pageMapping & fullPageMapping is computed from this
    # And I know if the pageCount has changed and which files to map

    @property
    def pageCount(self) -> int:
        "Calculate automatically from the comicFile"
        return len(self.pageMapping) if self.pageMapping else 0

    def getAllComicFiles(self) -> Tuple[ComicFile]:
        "Comic returns the only comicFile if exists"
        return (self.comicFile,) if self.comicFile else tuple()

    def mapToComicFileAndFileIdx(self, page_idx: int) -> Tuple[ComicFile, int]:
        """
        Return the comicFile & pageMapping idx
        Since comicFile is fixed, just returning that
        """
        if page_idx >= len(self.pageMapping): raise IndexError("Page out of bounds")
        return (self.comicFile, self.pageMapping[page_idx])
    
    def mapToChapter(self, page_idx: int) -> "Comic":
        "Comic doesn't have Chapters, should throw a different error or not be called"
        return self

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
        # new_comic.coverImageCF_PgIdx = comicJSON.get(Comic.JSONName.COVER_IMG_IDX2)
        new_comic.coverImageCF_PgIdx = comicJSON.get(Comic.JSONName.COVER_IMG_IDX)
        if comicJSON[Comic.JSONName.COVER_IMG_FILENAME]:
            new_comic.coverImageFileName = Path(comicJSON[Comic.JSONName.COVER_IMG_FILENAME])
        else:
            new_comic.coverImageFileName = None

        new_comic.skipCover = comicJSON.get(Comic.JSONName.SKIP_COVER)
        # NOTE: datetime gets created automatically
        new_comic.readHistory = comicJSON[Comic.JSONName.READ_HISTORY]
        new_comic.downloadDate = datetime.fromisoformat(comicJSON[Comic.JSONName.DOWNLOAD_DATE])

        new_comic.pageMapping = comicJSON[Comic.JSONName.PAGE_MAPPING]
        new_comic.hiddenPages = comicJSON.get(Comic.JSONName.HIDDEN_PAGES, [])
        new_comic.virtualFlag = comicJSON.get(Comic.JSONName.VIRTUAL_FLAG, False)
        
        # new_comic.volumeLink = set(comicJSON.get(Comic.JSONName.VOLUME_LINK, []))
        # NOTE: VolumeLinks should be generated on READ, ignore directory/relative dbs for now

        # Details
        new_comic.details = Readable.Details.Build(comicJSON[Comic.JSONName.DETAILS])

        return new_comic


    def __repr__(self) -> str:
        "Not intended to recreate the Comic object, only print for debug"
        return f"Comic({self.comic_id}:{self.details.title})"

    class JSONName(object):
        ID = 'id'
        VIRTUAL_FLAG = 'virtualFlag'
        COMIC_FILE = 'comicFile'
        COMIC_ID = 'comic_id'
        UNSEARCHABLE = 'unsearchable'
        READ_HISTORY = 'readHistory'
        SKIP_COVER = 'skipCover'
        DETAILS = 'details'
        COVER_IMG_FILENAME = 'coverImageFileName'
        COVER_IMG_IDX = 'coverImageCF_PgIdx'
        # COVER_IMG_IDX2 = 'coverPageTrueIdx'
        PAGE_MAPPING = "pageMapping"
        DOWNLOAD_DATE = "downloadDate"
        HIDDEN_PAGES = "hiddenPages"
        VOLUME_LINK = "volumeLink"

    def toJSON(self) -> object:
        "Return JSON representation of identifying info"

        superJson = super().toJSON()

        json_obj = {
            Comic.JSONName.COMIC_ID: self.comic_id,
            Comic.JSONName.PAGE_MAPPING: self.pageMapping,
            Comic.JSONName.DETAILS: self.details,
            Comic.JSONName.COMIC_FILE: None if (not self.comicFile) else self.comicFile.absPath,
            Comic.JSONName.COVER_IMG_IDX: self.coverImageCF_PgIdx,
            Comic.JSONName.COVER_IMG_FILENAME: self.coverImageFileName,
            Comic.JSONName.HIDDEN_PAGES: self.hiddenPages,
            Comic.JSONName.READ_HISTORY: self.readHistory,
            Comic.JSONName.DOWNLOAD_DATE: self.downloadDate,
            Comic.JSONName.VIRTUAL_FLAG: self.virtualFlag,
            # Comic.JSONName.VOLUME_LINK: self.volumeLink, # FIXME: Review volumeLink
        }

        return superJson | json_obj 

    def trunJSON(self) -> object:
        """
        Used by Volume to store references to ComicData in chapterList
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
        Used by Volume to store references to ComicData in chapterList
        If indexed Comic, return actual JSON
        if virtual, return truncated JSON
        """
        if self.isVirtual:
            return self.toJSON()
        else:
            return self.trunJSON()


class Volume(Readable):
    """
    Represents a bunch of readable comics together
    Supports Chapter Navigation and multiple Comics together
    """

    volumeContentListChangeSgl:pyqtSignal = pyqtSignal(Readable)

    class VolumeDetails(Readable.Details):
        """
        Inherits Readable.Details for Volume, 
        allowing overriding of etc and separating volume tags
        NOTE: Still not thread-safe; see super
        """

        def __init__(self, title, contentList:List[Comic], jpnTitle="", volumeTags=[], 
                    createDate=None, **kwargs) -> None:
            """
            Create a detail object with title declared
            """

            self.title:str = title
            self.jpnTitle:str = jpnTitle

            self._contentList:List[Comic] = contentList

            self.volumeTags:IndexSet = IndexSet(IndexTerm.Flag.TAG, strList=volumeTags)
            # NOTE: All non-tag indexes are computed from chapterList
            # TODO: See if I can cache these tags instead of computing on each fetch

            self.language:ComicLanguageEnum = ComicLanguageEnum.ENGLISH
            self.createDate:datetime = createDate

        @property
        def artists(self):
            """Return computed artists from the chapterList"""
            return IndexSet.concat([cpt.details.artists for cpt in self._contentList], 
                                       IndexTerm.Flag.ARTIST)
        
        @property
        def groups(self):
            """Return computed groups from the chapterList"""
            return IndexSet.concat([cpt.details.groups for cpt in self._contentList], 
                                       IndexTerm.Flag.GROUP)
        
        @property
        def tags(self):
            """Return computed tags from the contentList + volumeTags"""
            cpt_idxSetList = [cpt.details.tags for cpt in self._contentList]
            return IndexSet.concat([self.volumeTags]+cpt_idxSetList, IndexTerm.Flag.TAG)#
        
        def toJSON(self):
            """JSON representation of VolumeDetails, omitting computed properties"""
            return {
                'volumeTags': self.volumeTags,
                'title': self.title,
                'jpnTitle': self.jpnTitle
            }
        
    # Volume

    def __init__(self, volume_id:str, contentList:List[Comic], volume_details={}, captureHiddenPages=False):
        """
        Create a Volume object with an id
        This ingests the contentList and sets Detail object
        NOTE: contentList should be created before the Volume is init.
              This removes the dependacy on DB_Manager for retrieving those links.
        """

        Readable.__init__(self, volume_id)
        # super().__init__(volume_id, None, comic_details=volume_details, genPageMapping=False)

        self.logger = logging.getLogger('Volume')

        # Volume link
        self.volume_id:str = volume_id # unique volume id

        # Ordered list of comics
        self.contentList:List[Comic] = []
        self.setContentList(contentList)

        # TODO: Readable should represent Volume and Comic only- so I need to make sure that 
        # functions & vars are properly inherited

        self.pageMapping:List[int] = None # Just here so it breaks things that shouldn't run
        # self.chapterHiddenPages:List[Tuple[int, int]] = None
        # NOTE: Don't run pageMapping, Volume doesn't control order
        
        # generate hidden pages from contentList
        # if captureHiddenPages:
        #     self.genHiddenPages()
        
        self.skipCover:bool = False # Currently unused
        self.coverImageCF_PgIdx:int = None
        self.coverImageFileName:Path = None

        self.createDate = datetime.now() # Creation of Volume

        # Create Volume-overridden Detail object
        if contentList and not volume_details:
            volume_details = {
                "title": "Vol:"+contentList[0].details.title
            }
        self.details:Volume.VolumeDetails = Volume.VolumeDetails(**volume_details, contentList=self.contentList)


    # TODO: Cache this value? Signal tells me when this is changed - need to know when comics change as well
    @property
    def pageCount(self) -> int:
        "Calculate automatically from the Comics (not ComicFiles)"
        return sum([comic.pageCount for comic in self.contentList])
    
    def genPageMapping(self):
        """
        Volume doesn't implement this, use genContentMapping
        Only Content List order and hiddenPages per object is implmented by Volume.
        """
        raise NotImplementedError("Volume object has no internal PageMapping")
    
    def genHiddenPages(self):
        """
        DEPRECATED: Only use the pages available in the contentList
        Go through the chapter list and generate a List based on the current hiddenPages.
        This will be modified separate to the underlying Comics and is only linked during creation
        """

        raise Exception('Deprecated, do not use')
        self.chapterHiddenPages:List[Tuple[int, int]] = []
        for chapter in self.contentList:
            self.chapterHiddenPages.append(chapter.hiddenPages.copy()) # Shallow copy but tuple is immutable

    FullVolumePage = Union[Tuple[ComicFile, int, bool, bool], Comic]
    FullVolumeMapping = List[FullVolumePage]

    def getFullContentMapping(self) -> FullVolumeMapping:
        """
        Generating page mapping of all contentList pages, and whether it's locked on not
        Returns the format List[comicFile, file_idx, visible, locked]
        - ComicFile
        - file_idx = file_idx in comicFile
        - visible = file_idx is shown
        - locked = page cannot be moved
        """

        # FIXME: Future implementation assumes all v_comics have the same overall mapping
        # So the 1st v_comic for CF determines the mapping - and other v_comics merge into it
        # Always generate the hidden mapping using the fullmapping call to Comic

        # Dict of all comicFiles and combined mapping
        # NOTE: Dict keeps insertion order in Python 3
        cf_dict:Dict[ComicFile, List[int]] = {}
        cf_file_index:Dict[Tuple[ComicFile, int], int] = {}
        # contains first use of comicfile for hidden indexes
        # ComicFile -> [pageMapping_idx, file_idx]
        cf_st_index:Dict[ComicFile, Tuple[int, int]] = {}

        # Generate full page mapping
        # ComicFile, file_idx, visible, chapter start
        fullPageMapping:Volume.FullVolumeMapping = []

        for content in self.contentList:
            if not content.isVirtual:
                # Return just the Comic, user should handle this
                fullPageMapping.append(content)
                continue
            
            comicFile = content.comicFile
            comicFile.calcDirectoryList()
            # Merge all comicFile pageMapping when virtual
            cf_dict.setdefault(comicFile, []).extend(content.pageMapping)

            # Set comicFile start
            # cf_st_index.setdefault(comicFile, (self.pageCount, self.pageCount))
            # Compare file_idx to earliest file_idx
            # if cf_st_index[comicFile][1] > content.pageMapping[0]:
            #     cf_st_index[comicFile] = (len(fullPageMapping), content.pageMapping[0])

            # Add to pageMapping and track index
            firstPageIdx:bool = True
            for file_idx in content.pageMapping:
                fullPageMapping.append((comicFile, file_idx, True, firstPageIdx))
                # cf_file_index[(comicFile, file_idx)] = len(fullPageMapping) - 1
                firstPageIdx = False

        # For each virtual Comic, generate hiddenFile indexes
        # FIXME: If the contentList has overlaps in CF (which it SHOULDNT)
        # This will error when pruning for hiddenPages.
        hd_dict:Dict[ComicFile, List[int]] = {}
        for cf, pageList in cf_dict.items():
            cf_file_set = set([file_idx for file_idx in range(cf.pageCount)])
            # Remove visible indexes 
            for file_idx in pageList:
                cf_file_set.remove(file_idx)
            
            # Save remaining files to hiddenList
            hd_dict[cf] = cf_file_set

        # cf_insert_list:List[int] = []
        # NOTE: Because insertion can be random, iteration is required to find the
        # closest index while increasing indexes on all pgs.
        # After 4 hours I couldn't think of other solutions
        for comicFile, h_file_list in hd_dict.items():
            for h_file_idx in h_file_list:
                if h_file_idx == 0: # insert this into the earliest index
                    # FIXME: If v_comic is empty, this will error
                    for idx, fullPage in enumerate(fullPageMapping):
                        if fullPage[0] == comicFile:
                            insert_index = idx
                            break
                    # insert_index = cf_st_index[comicFile][0]
                # Else, find the index of previous page
                else:
                    for idx, fullPage in enumerate(fullPageMapping):
                        if not isinstance(fullPage, Comic) and \
                            fullPage[:2] == (comicFile, h_file_idx-1):
                            insert_index = idx + 1
                            break
                    # insert_index = cf_file_index[(comicFile, h_file_idx-1)] + 1
                # NOTE: Holding a last index loc is way better than log n
                # might need to loop as well
                # for idx, item in enumerate(fullPageMapping):
                #     if isinstance(item, Comic):
                #         continue 
                #     if item[1] == h_file_idx-1:
                #         insert_index = idx
                #         break
                # if insert_index == None:
                #     raise Exception("Could not find previous index, warning")
                
                # Insert into pageMapping
                # insert_offset = bisect_left(cf_insert_list, insert_index)
                fullPageMapping.insert(insert_index, (comicFile, h_file_idx, False, False)) 
                # cf_file_index[(comicFile, h_file_idx)] = insert_index
                # cf_insert_list.append(insert_index)

        return fullPageMapping
    
    ContentPage = Union[Tuple[ComicFile, int, Readable.FullPageMapping], Comic]
    ContentMapping = List[ContentPage]

    # NOTE: Only external code can setContentMapping
    # As the implication of removing/adding Chapters requires DB Management
    # See DB_Manager.updateContentMappingFromFullMapping

    def __repr__(self) -> str:
        "Not intended to recreate the Volume object, only print for debug"
        return f"Volume({self.volume_id}:{self.details.title};{len(self.contentList)}cpts)"

    def getAllComicFiles(self) -> Tuple[ComicFile]:
        "Return the list of Comics for this Volume"
        # TODO: Use set? I will remain 1-to-1
        return tuple([comic.comicFile for comic in self.contentList])

    def mapToComic(self, page_idx:int) -> Tuple[Comic, int]:
        "Get Comic based on page_idx & contentList"
        if page_idx >= self.pageCount: raise IndexError("Page out of bounds.")
        page_st:int = 0
        for comic in self.contentList:
            if page_idx < comic.pageCount+page_st:
                return (comic, page_idx-page_st)
            page_st += comic.pageCount

        raise IndexError(f"Failed to find page_idx {page_idx}")

    def mapToChapter(self, page_idx:int) -> Comic:
        "Return the Chapter & Chapter_Index of the current page"
        return self.mapToComic(page_idx)[0]

    def mapToComicFileAndFileIdx(self, page_idx: int) -> Tuple[ComicFile, int]:
        """
        Return the comicFile & pageMapping idx
        """
        comic, norm_page_idx = self.mapToComic(page_idx)
        comicFile, file_idx = comic.mapToComicFileAndFileIdx(norm_page_idx)
        return (comicFile, file_idx)
    
    @property
    def isVirtual(self):
        """
        Volume might be virtual in the future, but currently every Volume isnt virtual
        """
        return False

    # NOTE: getPage & loadPage should work by default

    @property
    def orphaned(self):
        "Helper func to know if all page data* exists"
        if self.contentList:
            for comic in self.contentList: # TODO: use firstTrue
                if comic.orphaned:
                    return True
            return False
        else:
            return True
        
    @property
    def downloadDate(self):
        """
        Return lowest downloadDate for the Volume ContentList
        """

        if self.contentList:
            return min([rdb.downloadDate for rdb in self.contentList])
        else:
            # NOTE: Not sure what to do in this case, no downloadDate should be invalid
            return datetime.now()

    @staticmethod
    def Build(volume_id:str, contentList:List[Comic], volumeJSON:Dict) -> "Volume":
        """
        Build a Volume object from a database. 
        ContentList will be built in advance by DB_Manager
        """

        new_vol:Volume = Volume(volume_id, contentList=contentList, 
                                volume_details=volumeJSON[Comic.JSONName.DETAILS], 
                                captureHiddenPages=False)

        new_vol.coverImageCF_PgIdx = volumeJSON[Comic.JSONName.COVER_IMG_IDX]
        new_vol.coverImageFileName = Path(volumeJSON[Comic.JSONName.COVER_IMG_FILENAME])

        new_vol.skipCover = volumeJSON.get(Comic.JSONName.SKIP_COVER)
        new_vol.readHistory = volumeJSON[Comic.JSONName.READ_HISTORY]
        new_vol.createDate = volumeJSON[Volume.JSONName.CREATE_DATE]

        return new_vol

    # NOTE: I don't know the use-case of this
    @staticmethod
    def isVirtualComicJSON(comicJSON:Dict[str,Any]) -> bool:
        "Return bool if this comicJSON is virtual and should be built by DB_Manager"
        return comicJSON[Comic.JSONName.ID].startswith(Readable.ID_Type.VIRTUAL_COMIC)

    class JSONName(object):
        VOLUME_ID = 'volume_id'
        CREATE_DATE = 'createDate'
        CONTENT_LIST = 'contentList'
        # CHAPTER_HIDDEN_PAGES = 'chapterHiddenPages'

    def toJSON(self) -> object:
        "Return JSON represenation of Volume for recreation"

        superJson = super().toJSON()

        json_obj = {
            Volume.JSONName.VOLUME_ID: self.volume_id,
            Volume.JSONName.CONTENT_LIST: [comic.id for comic in self.contentList],
            Comic.JSONName.DETAILS: self.details.toJSON(),
            Comic.JSONName.COVER_IMG_IDX: self.coverImageCF_PgIdx,
            Comic.JSONName.COVER_IMG_FILENAME: self.coverImageFileName,
            Volume.JSONName.CREATE_DATE: self.createDate,
            # Volume.JSONName.CHAPTER_HIDDEN_PAGES: self.chapterHiddenPages
        }

        return superJson | json_obj

    # --------------------- Volume functions ---------------------------------

    def setContentList(self, newContentList:List[Comic]):
        "Set the internal contentList, and update their links"

        if self.contentList:
            for comic in self.contentList:
                try:
                    comic.volumeLink.remove(self)
                except KeyError as e:
                    self.logger.warning(f'Attempted to remove a VolumeLink from non-linked Comic {comic}')
        
        self.contentList.clear()
        self.contentList.extend(newContentList)
        
        for comic in self.contentList:
            comic.volumeLink.add(self)
            # NOTE: Emitting change just in case
            comic._antenna.detailChangedSgl.emit()

        self._antenna.detailChangedSgl.emit()

    def removeContent(self, del_content:Comic):
        "Remove a single Comic from the contentList."

        for idx in reversed(range(self.contentList)):
            content = self.contentList[idx]
            if del_content == content:
                content.volumeLink.remove(self)
                # content._antenna.detailChangedSgl.emit()
                del self.contentList[idx]
                return True
        
        return False
    
    def enteredNewChapter(self, pageIdx:int, prevPageIdx:int) -> Tuple[bool, Comic]:
        """
        Helper function to check if a chapter boundary was crossed
        Since readers can jump across pages, needs to be a lookback function
        """

        if len(self.contentList) <= 1:
            return (False, self.contentList[0])
        else:
            comic1:Comic = self.mapToChapter(prevPageIdx)
            comic2:Comic = self.mapToChapter(pageIdx)

            return (comic1 != comic2, comic2)

    # TODO: Use mapTo instead of get for inner object function naming
    def getChapterList(self) -> List[Tuple[Comic, int]]:
        "Loop through Comics and get Chapter Comic + start position"

        retVal:List[Tuple[Comic, int]] = []
        pg_st:int = 0
        for comic in self.contentList:
            retVal.append((comic, pg_st))
            pg_st += comic.pageCount
        
        return retVal

    def getCurrentChapter(self, page_idx:int) -> Tuple[Comic, int]:
        "Get the current Chapter and what index"
        pg_st:int = 0
        for c_idx, comic in enumerate(self.contentList):
            if page_idx < comic.pageCount+pg_st:
                return (comic, c_idx)
            pg_st += comic.pageCount


class ReadableSearch(object):
    "Helper class to search through Readable objects"

    # TODO: Caching maybe?

    def GenericSearchMatch(search_txt:str, 
                      readable_list:List[Readable]
                      ) -> List[Readable]:
        "Quickly search all the top-level fields of a Readable"

        return [read for read in readable_list 
                if read.matchGenericText(search_txt)]
    
    def SearchExpMatch(searchExp:SearchExp.Chain, 
                       readable_list:List[Readable]) -> List[Readable]:
        "Return readables matching searchChain. Does not check valid"

        return [read for read in readable_list
                  if read.matchSearchChain(searchExp)]
    
    def checkIfSearchExp(search_txt:str) -> Optional[SearchExp.Chain]:
        "If this evaluates to a chain, return the valid chain else None"
        searchExpChain = SearchExp.ParseText(search_txt)
        if searchExpChain and searchExpChain.isChainAlmostValid():
            validChain = SearchExp.Validate(searchExpChain, getPartial=True)
            return validChain
        
    def searchChainOrGeneric(search_txt:str, 
                             readable_list:List[Readable]) -> List[Readable]:
        "Helper function to search both chain or generic"

        validChain = ReadableSearch.checkIfSearchExp(search_txt)
        if validChain:
            return ReadableSearch.SearchExpMatch(validChain, readable_list)
        else: 
            return ReadableSearch.GenericSearchMatch(search_txt, readable_list)