# Database Modules (data)
from enum import Enum, StrEnum
from io import BufferedWriter
from os import listdir, scandir, getcwd, environ
import logging, json, time
from pathlib import Path
from types import MethodType
from typing import Any, List, Optional, Tuple, Set, Dict, Iterable, Callable, Union
from datetime import datetime
from traceback import format_exc
from threading import Lock

from PyQt6.QtGui import QImage
from PyQt6.QtCore import pyqtSignal, QObject, QTimer, Qt, QMetaObject

from data.ComicFileSystem import ComicFile
from dds_utils import genRandomStr, parseDoujinshiFileName, fuzz, GLOBAL_REF_OBJECT, PerfTimer, \
    VERSION
from data.IndexModule import IndexSet, IndexTerm, IndexValidator
from data.ReadableModule import Readable, Comic, Volume
from data.AppSettings import AppSettings
from data.TorrentFileModule import TorrentFileInfo
from ui.SearchFilterModule import SearchFilter


# ====================================================================================

class ComicJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if getattr(obj, 'toJSON', None):
            return obj.toJSON()
        elif isinstance(obj, Readable.Details):
            return obj.__dict__
        elif isinstance(obj, MethodType) or isinstance(obj, Callable):
            return obj()
        elif isinstance(obj, IndexTerm):
            return obj.true_str
        elif isinstance(obj, set):
            return list(obj)
        # elif isinstance(obj, Readable.PageRange):
        #     return [obj.startIdx, obj.range]
        elif isinstance(obj, Path):
            return str(obj)
        elif isinstance(obj, QImage):
            return 'qimage'
        elif isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, StrEnum) or isinstance(obj, Enum):
            return obj.value
        # elif isinstance(obj, SearchFilter):
        #     return obj.filterStr
        
        return json.JSONEncoder.default(self, obj)

class DB_Map(object):
    "DB Mapping between the objects"

    class ConnMap(object):
        "Mini-connection map to iterate over"
        
        def __init__(self) -> None:
            "init object"
            self.comics:List[Comic] = []
            self.comicFiles:List[ComicFile] = []
            self.volumes:List[Volume] = []

    def __init__(self) -> None:
        
        self.CF_Comic:Dict[ComicFile, List[Comic]] = {} # Comic file to Comic
        self.comic_CF:Dict[Comic, ComicFile] = {}
        self.comic_Volume:Dict[Comic, List[Volume]] = {}
        self.volume_Comic:Dict[Volume, List[Comic]] = {}

    def getDownConnections(self, db_obj:Union[ComicFile, Comic, Volume]) -> List[Union[Comic, ComicFile]]:
        "Get connected objects lower on this mapping"
        
        if isinstance(db_obj, ComicFile):
            return []
        elif isinstance(db_obj, Comic):
            return [db_obj.comicFile]
        elif isinstance(db_obj, Volume):
            return db_obj.contentList

    def getUpConnections(self, db_obj:Union[ComicFile, Comic, Volume]) -> List[Union[Comic, Volume]]:
        "Get connected objects higher on this mapping"
        
        if isinstance(db_obj, ComicFile):
            return self.CF_Comic.get(db_obj, [])
        elif isinstance(db_obj, Comic):
            return self.comic_Volume.get(db_obj, [])
        elif isinstance(db_obj, Volume):
            return []


    def getAllConnections(self, db_obj:Union[ComicFile, Comic, Volume]) -> ConnMap:
        "Get connected mappings from this object, including this object"

        ret_obj = DB_Map.ConnMap()

        if isinstance(db_obj, ComicFile):
            ret_obj.comicFiles = [db_obj]
            st_idx = 0
        elif isinstance(db_obj, Comic):
            ret_obj.comics = [db_obj]
            st_idx = 1
        elif isinstance(db_obj, Volume):
            ret_obj.volumes = [db_obj]
            st_idx = 2
        else:
            raise Exception(f"Non DB_Obj sent {db_obj}")
        
        ret_ref:List[List] = [ret_obj.comicFiles, ret_obj.comics, ret_obj.volumes]

        # Use the start idx to ignore start, and fill out the other fields
        # Fill downwards connections
        for idx in range(st_idx-1, -1, -1):
            fixed_ref:List = ret_ref[idx+1]
            lower_ref:Set = set()
            for db_obj in fixed_ref:
                lower_ref.update(self.getDownConnections(db_obj))
            
            ret_ref[idx].extend(list(lower_ref))

        # Fill upper connections
        for idx in range(st_idx+1, 3):
            fixed_ref:List = ret_ref[idx-1]
            higher_ref:Set = set()
            for db_obj in fixed_ref:
                higher_ref.update(self.getUpConnections(db_obj))

            ret_ref[idx].extend(list(higher_ref))
        
        return ret_obj
        

class DB_Manager(object):
    """
    The global management object for the Doujinsee Database system.
    Most variables are class variables to prevent duplication 
    Contains the list for ComicFiles, Comics, Volumes, Shelves & etc
    Tracks comic_id/volume_ids

    Has a serializer for saving database information
    """

    cls_logger = logging.getLogger("DBManager")

    # save_version:int = 0
    
    stopThread = False # If True, stop ingest/root/monitor threads

    # TODO: Add lock for comic_id/volume_id
    comic_seed:int = 1
    comic_seedLock:Lock = Lock()
    volume_seed:int = 1
    volume_seedLock:Lock = Lock()

    # NOTE: List of objects/files in no order
    comicFileSet:Set[ComicFile] = set() # All comic-files
    comicFileDict:Dict[str, ComicFile] = {} # ComicFile to path
    
    comicObjList:List[Comic] = [] # All comics
    comicById:Dict[str, Comic] = {} # Comics by id

    volumeObjList:List[Volume] = [] # All volumes

    readableById:Dict[str, Readable] = {} # Link all Readables by ID

    # ========================================================================

    filters:List[SearchFilter] = []
    # ========================================================================
    

    # shelfObjList:List["Shelf"] = [] # All shelf objects
    torrentFileDict:Set[TorrentFileInfo] = set()

    # TODO: Remove all references of these for indexBook
    # NOTE: Index sets for each attr
    artistMasterIndexSet: Set[str] = set()
    groupMasterIndexSet: Set[str] = set()
    tagMasterIndexSet: Set[str] = set()

    # Indexing by book
    bookByArtist: Dict[IndexTerm, Set] = {}
    bookByGroup: Dict[IndexTerm, Set] = {}
    bookByTitle: Dict[str, Set] = {}
    bookByTag: Dict[IndexTerm, Set] = {}

    # Auto-save variables
    lastAutoSaveDt:datetime = None
    autoSaveTimer:QTimer = QTimer()
    AUTO_SAVE_DELAY:int = 3_000
    WAIT_FOR_ROOT_READ:bool = True # Special flag to ignore certain conditions until the root DB has been read
    autoSaveSlotConn:QMetaObject.Connection = None

    # Super list of all index terms
    # I need an O(1) retrieval without using Set since the true_str can be different
    indexValidatorSingleton:IndexValidator = IndexValidator

    class IndexBook(object):
        "Keeps reference of multiple related propNames & ref together"
        def __init__(self, indexSet:Set[IndexTerm], indexToReadable:Dict[IndexTerm, Set], 
                indexPropName:str, indexFlag:IndexTerm.Flag) -> None:
            self.indexMasterSet = indexSet
            self.indexAppendix = indexToReadable
            self.indexPropName = indexPropName
            self.indexFlag = indexFlag

        def clear(self):
            "Clear this book for all indexes"
            self.indexMasterSet.clear()
            self.indexAppendix.clear()
    
    tagIndexBook = IndexBook(tagMasterIndexSet, bookByTag, Readable.Details.Prop.TAGS, 
        IndexTerm.Flag.TAG)
    artistIndexBook = IndexBook(artistMasterIndexSet, bookByArtist, Readable.Details.Prop.ARTISTS, 
        IndexTerm.Flag.ARTIST)
    groupIndexBook = IndexBook(groupMasterIndexSet, bookByGroup, Readable.Details.Prop.GROUPS, 
        IndexTerm.Flag.GROUP)
    
    indexBookByFlag = {
        IndexTerm.Flag.ARTIST: artistIndexBook,
        IndexTerm.Flag.GROUP: groupIndexBook,
        IndexTerm.Flag.TAG: tagIndexBook,
    }
    indexBookByProp = {
        Readable.Details.Prop.ARTISTS: artistIndexBook,
        Readable.Details.Prop.GROUPS: groupIndexBook,
        Readable.Details.Prop.TAGS: tagIndexBook,
    }

    class DB_Signals(QObject):
        "Instance to be used for emitting database stuff for a static class"

        # NOTE: Edit sgls come from the object themselves.
        # CF has no edit capability
        comicFileAddedSgl = pyqtSignal(ComicFile)
        comicFileDeletedSgl = pyqtSignal(ComicFile)
        
        comicAddedSgl = pyqtSignal(Readable)
        comicDeletedSgl = pyqtSignal(Readable)

        volumeAddedSgl = pyqtSignal(Volume)
        volumeDeletedSgl = pyqtSignal(Volume)

        autoSaveWriteSgl = pyqtSignal()
        _itrnAutoSaveSgl = pyqtSignal(str)


    DB_ANTENNA:DB_Signals = DB_Signals()
    

    def __init__(self):
        "Solely here to throw warning if you dare init"
        raise Exception()

    # ==========================================================================================

    def getComicId():
        "Get a comic_id to be applied to new comic"
        with DB_Manager.comic_seedLock:
            comic_id = DB_Manager.comic_seed
            DB_Manager.comic_seed += 1
        return f"{Readable.ID_Type.COMIC}{comic_id}"

    def getVolumeId():
        "Get a volume id to identify the volume"
        with DB_Manager.volume_seedLock:
            vol_id = DB_Manager.volume_seed
            DB_Manager.volume_seed += 1
        return f"{Readable.ID_Type.VOLUME}{vol_id}"

    # ========================================================

    def addComicFile(comicFile:ComicFile) -> bool:
        "ComicFiles should be unique to the file on disk, add to comicFile"
        if comicFile and comicFile not in DB_Manager.comicFileSet:
            DB_Manager.comicFileSet.add(comicFile)
            DB_Manager.comicFileDict[str(comicFile.filepath.absolute())] = comicFile
            
            DB_Manager.DB_ANTENNA.comicFileAddedSgl.emit(comicFile)
            DB_Manager.DB_ANTENNA._itrnAutoSaveSgl.emit("Added ComicFile")
            return True
        return False

    def retrieveComicFile(filepath:str) -> ComicFile:
        "Retrieve a comicFile from the set, return None if DNE"
        return DB_Manager.comicFileDict.get(filepath, None)

    def deleteComicFile(comicFile:ComicFile, comicList:Iterable[Comic]=None, deleteOnDisk:bool=False) -> bool:
        "Delete ComicFile from DB, also remove references to Comics"
        DB_Manager.comicFileSet.remove(comicFile)
        del DB_Manager.comicFileDict[str(comicFile.filepath.absolute())]

        if deleteOnDisk and not comicFile.missing:
            filepath = comicFile.filepath
            comicFile.deleteFileOnDisk()
            # del comicFile
        
        DB_Manager.DB_ANTENNA._itrnAutoSaveSgl.emit("Deleted ComicFile")
        DB_Manager.cls_logger.info(f"""ComicFile {comicFile} deleted from the DB {'and from disk' if deleteOnDisk else ''}""")
        # del comicFile

        # Delete Comic reference to ComicFile
        for comic in comicList:
            comic.comicFile = None
            comic._antenna.deletedDiskSgl.emit()
            # NOTE: If I want ComicReader to keep the reference, it must copy the comicFile first
            DB_Manager.cls_logger.debug(f"Comic {comic} orphaned from comicFile")

        DB_Manager.DB_ANTENNA.comicFileDeletedSgl.emit(comicFile)

    def addComic(comic:Comic):
        "Add comic to Library* Set, then update all search indexes."
        if not comic:
            return
        DB_Manager.comicObjList.append(comic) # Add to total library set
        DB_Manager.comicById[comic.id] = comic
        DB_Manager.indexReadableID(comic)
        DB_Manager.addReadableIndexes(comic) # Update indexes
        DB_Manager.DB_ANTENNA.comicAddedSgl.emit(comic)
        DB_Manager.DB_ANTENNA._itrnAutoSaveSgl.emit("Added Comic")

    @staticmethod
    def createEmptyComic(comicFile:ComicFile, title="") -> Comic:
        "Create Empty Comic and add to DB"
        comic_details = parseDoujinshiFileName(comicFile.filename, comicFile.filepath)
        if title:
            comic_details[Comic.Details.Prop.TITLE] = title
        comic = Comic(DB_Manager.getComicId(), comicFile, comic_details=comic_details)
        # DB_Manager.addComic(comic)
        return comic

    def deleteComic(comic:Comic, volumeList:Iterable[Volume]):
        "Delete Comic, delete indexes, then delete Volume references"

        DB_Manager.comicObjList.remove(comic) # NOTE: ew remove from list
        if DB_Manager.comicById.get(comic.id):
            del DB_Manager.comicById[comic.id]
        DB_Manager.removeComicFromIndexes(comic)
        # No need to delete volume links
        # NOTE: If anything other than volumeLink is calc'ed from comicList, use a helper function
        # TODO: Use Volume link instead
        for volume in volumeList:
            if comic in volume.contentList:
                volume.contentList.remove(comic)
        
        DB_Manager.cls_logger.info(f"Comic {comic} deleted from the DB")
        DB_Manager.DB_ANTENNA.comicDeletedSgl.emit(comic)
        DB_Manager.DB_ANTENNA._itrnAutoSaveSgl.emit("Deleted Comic")

    def retrieveComic(comic_json:Dict):
        """
        If comic_id, retrieve comic for DB.
        If a comic_id is in valid, retrieve from DB.
            If not in DB, turn into virtual comic
        If virtual_id, create the Comic and add
        """

        comic_id:str = comic_json[Readable.JSONName.ID]

        if comic_id.startswith(Readable.ID_Type.COMIC):
            if DB_Manager.comicById.get(comic_id):
                return DB_Manager.comicById[comic_id]
            else: # Error, make into virtual comic
                DB_Manager.cls_logger.warning("Failed to retrieving Comic from DB, creating virtual comic.")
                # TODO: If a volume has a comic but comic isnt in DB, should I put comic in DB?
                # FIXME: Virtual comics are not built here...
        
        return DB_Manager.createComicWithDB(comic_json)
    
    def getComicById(comic_id:str):
        """
        Return comic based on id. Intended to be used by Volume on creation
        """
        comic:Comic = DB_Manager.comicById.get(comic_id)
        if comic:
            return comic
        else:
            DB_Manager.cls_logger.warning("Tried to retrieve a comic not in DB")
                
    def createComicWithDB(c_json:Dict, keepId:bool=False):
        """
        Create comic from JSON, pulling comicFile from DB
        """
        cf:ComicFile = DB_Manager.retrieveComicFile(c_json[Comic.JSONName.COMIC_FILE])
        c_comic:Comic = Comic.Build(c_json[Comic.JSONName.COMIC_ID], cf, c_json)
        # TODO: use keepId 
        return c_comic

    def addReadableIndexes(readable:Readable):
        """
        Go through every index, add to fullList and relevant indexSet
        NOTE: Every index on a readable is assumed invalid. Do not create indexes without validation
        """

        c_details:Readable.Details = readable.details
        indexes:List[IndexSet] = c_details.indexList

        # compare artist to index and add
        for indexList in indexes:
            indexList.validateIndexes()
            for ind_index in indexList:
                DB_Manager.addIndexTerm(ind_index) # add to index list
                indexRef = DB_Manager.indexBookByFlag[ind_index.flag].indexAppendix
                indexRef.setdefault(ind_index, set()).add(readable) # add to index ref
        
        # TODO: Resolve duplicate titles
        DB_Manager.updateReadableTitle(readable, None, c_details.title) # Add to title index

    def removeComicFromIndexes(readable:Readable):
        """
        Remove comic from all index books. 
        Indexes are not removed from the fullList
        """
        c_details = readable.details
        indexes = c_details.indexList

        for indexList in indexes:
            indexList.validateIndexes() # This index is already validated
            for ind_index in indexList:
                indexRef = DB_Manager.indexBookByFlag[ind_index.flag].indexAppendix
                indexRef[ind_index].remove(readable)

    def addVolume(volume:Volume):
        """
        Add Volume to DB, and update indexes
        """
        if not volume:
            return
        DB_Manager.volumeObjList.append(volume) # Add to total library
        DB_Manager.indexReadableID(volume)
        DB_Manager.addReadableIndexes(volume) # TODO: Review
        DB_Manager.DB_ANTENNA.volumeAddedSgl.emit(volume)
        DB_Manager.DB_ANTENNA._itrnAutoSaveSgl.emit("Added Volume")

    def deleteVolume(volume:Volume):
        """
        Delete volume from list. Delete indexes, no links to delete
        """
        DB_Manager.volumeObjList.remove(volume) # ew list removal
        DB_Manager.removeComicFromIndexes(volume)
        for comic in volume.contentList:
            try:
                comic.volumeLink.remove(volume)
            except KeyError as e:
                DB_Manager.cls_logger.warning(f"DNE volume {volume} for link to  {comic}")

        DB_Manager.cls_logger.info(f"Volume {volume} deleted from the DB")
        DB_Manager.DB_ANTENNA.volumeDeletedSgl.emit(volume)
        DB_Manager.DB_ANTENNA._itrnAutoSaveSgl.emit("Deleted Volume")

    def createEmptyVolume() -> Volume:
        "Create an empty Volume no ComicList and default title"
        vol = Volume(Readable.ID_Type.VOLUME, 
                [], {'title':f'New Volume id:{DB_Manager.volume_seed}'})
        [idxSet.validateIndexes() for idxSet in vol.details.indexList]
        return vol
        

    def createVolumeWithDB(v_json) -> Volume:
        "Build Volume using Comics or VirtualComics in current DB"
        contentList:List[Comic] = [DB_Manager.getComicById(comic_id) 
                                   for comic_id in v_json[Volume.JSONName.CONTENT_LIST]]
        return Volume.Build(v_json[Readable.JSONName.ID], contentList, v_json)

    def addNewReadableToDB(readable:Readable):
        "If without id, add an id and add to DB"

        if readable.isNotInDB:
            if readable.isVolume:
                readable.id = DB_Manager.getVolumeId()
                DB_Manager.addVolume(readable)
            elif readable.isComic:
                readable.id = DB_Manager.getComicId()
                DB_Manager.addComic(readable)
            else:
                DB_Manager.cls_logger.warning(f"Invalid Readable to be added to DB {readable}")

    def indexReadableID(readable:Readable):
        "Add readable to dict for quick access by id"
        DB_Manager.readableById[readable.id] = readable

    def GetReadableList() -> List[Readable]:
        "Get all Readables (Comics [not virtual] & Volumes)"
        return (
            [comic for comic in DB_Manager.comicObjList
                    if comic.isVirtual is False] 
            + DB_Manager.volumeObjList)

    # ====================================================================================
    # Shelving thingy

    def addReadableToShelf(readable:Readable):
        "Add comic manually to shelf"
        raise NotImplementedError()

    # =================================================================================

    class PropEdit(object):
        L_INDEXES = [Readable.Details.Prop.ARTISTS,
        Readable.Details.Prop.GROUPS,
        Readable.Details.Prop.TAGS]

        GENERIC_PROPS = [Readable.Details.Prop.JPN_TITLE]

    def addIndexTerm(indexTerm:IndexTerm):
        """
        Add new index term to IndexValidator and appropriate indexMasterSet
        Note index should be validated with retrieveIndexTerm before added
        """
        DB_Manager.indexBookByFlag[indexTerm.flag].indexMasterSet.add(indexTerm)
        IndexValidator.add(indexTerm)

    # ========================================================================
    # Readable editing functions
    # ========================================================================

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

        if propName in [Readable.Details.Prop.TITLE, Readable.Details.Prop.JPN_TITLE]:
            stripped_title:str = add_prop.strip()
            # TODO: Remove_prop should just be the previous title, dont rely on upstream
            if propName == Readable.Details.Prop.TITLE:
                DB_Manager.updateReadableTitle(readable, remove_prop, stripped_title)
            else:
                DB_Manager.updateReadableGenericDetail(readable, propName, stripped_title)
        elif propName in DB_Manager.PropEdit.GENERIC_PROPS:
            DB_Manager.updateReadableGenericDetail(readable, propName, add_prop)
        elif propName in DB_Manager.PropEdit.L_INDEXES:
            DB_Manager.updateReadableWIndex(readable, remove_prop, add_prop)
        elif propName == Volume.JSONName.CONTENT_LIST:
            readable:Volume = readable
            readable.setContentList(add_prop) # NOTE: Because order is important, diff is ignored
        
        DB_Manager.DB_ANTENNA._itrnAutoSaveSgl.emit("Readable Prop Changed")
        
    def updateReadableTitle(readable:"Readable", remove_prop:str=None, add_prop:str=None):
        "Update the readable detail title. NOTE: either remove/add can be omitted"

        if remove_prop and readable.details.title in DB_Manager.bookByTitle:
            del DB_Manager.bookByTitle[readable.details.title]
        if add_prop:
            readable.details.title = add_prop
            DB_Manager.bookByTitle[readable.details.title] = readable

    def updateReadableGenericDetail(readable:Readable, prop_name:str, prop_val:str):
        "Generic Readable props can be overwritten without affecting other systems"
        setattr(readable.details, prop_name, prop_val)
        
    def updateReadableWIndex(readable:Readable, remove_indexSet:Set[IndexTerm]=set(), add_indexSet:Set[IndexTerm]=set()):
        "Update readable indexes & groups. NOTE: Either can be None"

        if not remove_indexSet and not add_indexSet:
            DB_Manager.cls_logger.warning(f'For {readable} {remove_indexSet} & {add_indexSet} are empty')
            return

        check_indexTerm:IndexTerm = next(iter(remove_indexSet or add_indexSet)) # gen iterator for first value
        indexBook:DB_Manager.IndexBook = DB_Manager.indexBookByFlag[check_indexTerm.flag]
        dtlIndexSet:IndexSet = getattr(readable.details, Readable.Details.FLAG_PROP_MAP.get(check_indexTerm.flag))
        
        if remove_indexSet:
            for indexTerm in remove_indexSet:
                # indexBook.indexMasterSet.remove(indexTerm) # NOTE: Dont remove from master set
                indexBook.indexAppendix[indexTerm].remove(readable) # throw an exception here
                dtlIndexSet.remove(indexTerm)

        if add_indexSet:
            # add_val_indexTermList:List[IndexTerm] = DB_Manager.retrieveIndexTerms(add_indexSet, check_indexTerm.flag) # validate first
            add_val_indexTermList:List[IndexTerm] = IndexValidator.retrieveIndexTerms(add_indexSet) # validate first
            for indexTerm in add_val_indexTermList:
                DB_Manager.addIndexTerm(indexTerm)
                indexRef = DB_Manager.indexBookByFlag[indexTerm.flag].indexAppendix
                indexRef.setdefault(indexTerm, set()).add(readable) # add to index ref
                dtlIndexSet.add(indexTerm)

    def updateReadableVirtualState(readable:Readable, new_virtual_state:bool):
        "Update readable virtual flag, throwing an error if invalid"

        # NOTE: Only available for comics
        if (readable.isComic):
            if (readable.virtualFlag != new_virtual_state):
                readable.virtualFlag = new_virtual_state
                readable._antenna.detailChangedSgl.emit()
                DB_Manager.DB_ANTENNA._itrnAutoSaveSgl.emit("Virtual flag changed")

    def updateContentMappingFromFullMapping(volume:Volume, fullContentMapping:Volume.ContentMapping):
        """
        Update a Volume based on the contentMapping from PageEditor
        This function will delete/add new Virtual Comics to meet the number of chapters
        specified by the contentMapping.
        """

        # Result stuff
        # Keep track of CF+Chp_start to Comic in Volume
        pgMapToVComic:Dict[Tuple[ComicFile, int], Comic] = {}
        # Keep track of CF to chp_start
        CF_ForChp:Dict[ComicFile, int] = {}
        curr_cfToChp:Dict[ComicFile, List[Tuple[int, Comic]]] = {}
        

        # Build the chapterList from the Volume
        for content in volume.contentList:
            if content.isVirtual:
                # NOTE: This is always the 1st visible page
                st_idx = content.mapToComicFileAndFileIdx(0)[1]
                # curr_cfToChp.setdefault(content.comicFile, set()).add(st_idx)
                pgMapToVComic[(content.comicFile, st_idx)] = content
                curr_cfToChp.setdefault(content.comicFile, []).append((st_idx, content))
                CF_ForChp.setdefault(content.comicFile, 0)
                CF_ForChp[content.comicFile] += 1

        # Match & update as many ComicFile+chp_st to the Volume content
        # handleContent:List[Volume.ContentMapping] = []
        newContentList:List[Comic] = []
        insertContentIdxList:List[int] = []

        for content_idx, new_content in enumerate(fullContentMapping):
            if isinstance(new_content, Comic):
                newContentList.append(new_content)
            else:
                # if exact match, update that v_comic
                (CF, file_st_idx, fullPageMapping) = new_content
                CF_ForChp[CF] -= 1
                v_comic_for_update = pgMapToVComic.get((CF, file_st_idx))
                if v_comic_for_update:
                    # TODO: Need to check if v_comic is used by another volume, could cause sync issues
                    v_comic_for_update.setFullPageMapping(fullPageMapping)
                    newContentList.append(v_comic_for_update)
                    del pgMapToVComic[(CF, file_st_idx)]
                else:
                    # Request handling
                    # handleContent.append(new_content)
                    newContentList.append(None)
                    insertContentIdxList.append(content_idx)

        # NOTE: The best way would be generating new comics based on the index of new
        # chapter boundaries, but only if there's not an old one to use
        # Cant think of a good way to do this without 2 iteration
        # (Im trying to detect a swap/removal/insert with minimum movement)
        # Since I cant tell if an insert/swap is possible at iteration, 2nd loop

        # Sort remaining v_comics that can be reused
        vComicByCF:Dict[ComicFile, List[Comic]] = {}
        for (CF, st_idx), vcomic in pgMapToVComic.items():
            vComicByCF.setdefault(CF, []).append(vcomic)
        # Generate/Remove v_comics from the DB
        v_comic_index = 1
        for CF in CF_ForChp:
            chp_diff = CF_ForChp[CF]

            while chp_diff > 0:
                v_comic = vComicByCF[CF].pop(-1)
                # volume.removeContent(v_comic) # remove from Volume
                DB_Manager.deleteComic(v_comic, [volume]) # NOTE: DB_Manager will modify the contentList
                chp_diff -= 1
            
            while chp_diff < 0:
                v_comic = DB_Manager.createEmptyComic(CF)
                vComicByCF.setdefault(CF, []).append(v_comic)
                # Set some defaults for v_comics generated this way
                v_comic.details.title += f'_{v_comic_index}'
                v_comic_index += 1
                v_comic.virtualFlag = True
                chp_diff += 1
                
        # Add the remaining v_comics to the volume
        while insertContentIdxList:
            cnt_idx = insertContentIdxList.pop(0)
            CF, _file_st_idx, pgMap = fullContentMapping[cnt_idx]
            v_comic = vComicByCF[CF].pop(0)
            v_comic.setFullPageMapping(pgMap)
            DB_Manager.addComic(v_comic)
            # insert back into pageMapping
            newContentList[cnt_idx] = v_comic

        # At this point, all v_comics are updated & sorted. Update contentList
        volume.setContentList(newContentList)
        return volume
            

    # ======================================================================================================
    # Root database clearing & ingestion
    # ======================================================================================================

    def clearDatabase():
        """
        Only use for testing, Removes all data from database as if new
        To reset the user database(?) NOTE: Think about this
        """
        DB_Manager.save_version = 0

        # TODO: Add lock for comic_id/volume_id
        DB_Manager.comic_seed = 1
        DB_Manager.volume_seed = 1

        # NOTE: List of objects/files in no order
        DB_Manager.comicFileSet = set() # All comic-files
        DB_Manager.comicFileDict = {} # path to ComicFile
        DB_Manager.comicObjList = [] # All comics
        DB_Manager.volumeObjList = [] # All volumes
        # shelfObjList = [] # All shelf objects

        # NOTE: Index Sets (for indexes in/not-use)
        DB_Manager.artistMasterIndexSet = set()
        DB_Manager.groupMasterIndexSet = set()
        DB_Manager.tagMasterIndexSet = set()

        # Indexing by book
        DB_Manager.bookByArtist = {}
        DB_Manager.bookByGroup = {}
        DB_Manager.bookByTitle = {}
        DB_Manager.bookByTag = {}

        # Super list of all index terms
        DB_Manager.indexValidatorSingleton.clear()
        DB_Manager.cls_logger.warning("Internal database was cleared.")

    @staticmethod
    def loadRootDatabase(db_save_filename:Path=None) -> Dict:
        """
        Load root database from file
        This will overwrite all current values so only use on startup
        Returns a dict verifying if file was found & doc was loaded
        """
        if not db_save_filename:
            db_save_filename:Path = AppSettings.ROOT_LOC.joinpath(AppSettings.ROOT_DB)

        logger = logging.getLogger('DBManager:RootDBLoad')
            
        # TODO: Formalize errors, do try-catch, throw fileNotFound error?
        #       I want better error handling if this quits early, although with try-catch 
        #       its rare a single error can kill the ingest
        loadedDB = {'load':False, 'file':False, 'json':False}

        highestComicId:int = 0 # NOTE: Still track used ids and update DB
        highestVolumeId:int = 0

        # Begin ingest
        try:
            with open(db_save_filename, mode='r', encoding='utf8') as root_db_file: # read-only
                loadedDB['file'] = True
                json_text = root_db_file.read()
                json_obj = json.loads(json_text)
                loadedDB['json'] = True

                logger.info(f"Reading Root Database at {db_save_filename}")
                
                # ---------------- ComicFiles
                for cf_json in json_obj[AppSettings.COMIC_FILE_INT_DB]:
                    if DB_Manager.stopThread:
                        logger.warning("Stopping rootLoad thread early")
                        return
                    try:
                        cf = ComicFile.Build(cf_json, skipDirList=True)
                        DB_Manager.addComicFile(cf)
                        DB_Manager.updateStatusText(len(DB_Manager.comicFileSet), "Read {length} CFs")
                    except Exception as e:
                        logger.warning(f"Failed to load ComicFile {cf_json} exception: {str(e)}")
                
                logger.info(f"Pulled {len(DB_Manager.comicFileSet)} comicFiles from Root DB")

                # ---------------- Comics
                for c_json in json_obj[AppSettings.READABLE_INT_DB]:
                    if DB_Manager.stopThread:
                        logger.warning("Stop rootLoad thread early")
                        return
                    
                    try:    # NOTE: Comic id is trusted for ROOT DB
                        c_comic:Comic = DB_Manager.createComicWithDB(c_json)
                        highestComicId = max(highestComicId, c_comic.getIdNum())

                        DB_Manager.addComic(c_comic)
                        DB_Manager.updateStatusText(len(DB_Manager.comicObjList), "Read {length} Comics")
                    except Exception as e:
                        logger.warning(f"Failed to load Comic {c_json} exception: {str(e)}")
                    
                logger.info(f"Built {len(DB_Manager.comicObjList)} comics from Root DB")

                # ---------- Volume readin
                for v_json in json_obj[AppSettings.VOLUME_INT_DB]:
                    if DB_Manager.stopThread:
                        logger.warning("Stop rootLoad thread early")
                        return
                    
                    try:    # NOTE: Volume id is trusted for ROOT DB
                        n_volume:Volume = DB_Manager.createVolumeWithDB(v_json)
                        n_volume.getIdNum()
                        highestVolumeId = max(highestVolumeId, n_volume.getIdNum())
                        DB_Manager.addVolume(n_volume)
                        DB_Manager.updateStatusText(len(DB_Manager.volumeObjList), "Read {length} Volumes")
                    except Exception as e:
                        logger.warning(f"Failed to load Volume {v_json} exception: {str(e)}")

                logger.info(f"Built {len(DB_Manager.volumeObjList)} volumes from Root DB")

                # Load JSON object
                DB_Manager.loadSearchFilters(json_obj)

                # Clean-up DB stuff
                loadedDB['load'] = True
                # AppSettings.QUICK_LOAD = False  # Set quick load to false after
                # This turns off quick_load, set a proper variable for when database ingest is complete
                DB_Manager.comic_seed = highestComicId+1    
                DB_Manager.volume_seed = highestVolumeId+1

        except FileNotFoundError as fne:
            logger.warning(f"Root database. File not found {fne}")
        except Exception as e:
            logger.warning(f"Generic exception {db_save_filename} as {e}")

        return loadedDB
    
    @staticmethod
    def loadSearchFilters(json_obj:Any):
        """
        Load search Filters into the database
        """
        logger = logging.getLogger('DBManager:RootDBLoad')

        for filter_json in json_obj.get(AppSettings.FILTERS_INT_DB, []):
            if DB_Manager.stopThread:
                logger.warning("Stop rootLoad thread early")
                return
            try:
                n_filter:SearchFilter = SearchFilter.fromJSON(filter_json)
                DB_Manager.filters.append(n_filter)
                DB_Manager.updateStatusText(len(DB_Manager.filters), "Read {length} filters")
            except Exception as e:
                logger.warning(f"Failed to load filter {filter_json}, exception: {str(e)}")
        
        logger.info(f"Added {len(DB_Manager.filters)} filters from Root DB")

    @staticmethod   
    def writeRootDatabase(db_save_filename:Optional[Path]=None) -> bool:
        """
        Write database to file. 
        Create a valid JSON UTF8 string and write to file.
        NOTE: Write cannot be interrupted.
        """
        logger = logging.getLogger('DBManager:RootDBWrite')
        if not db_save_filename:
            db_save_filename:Path = AppSettings.ROOT_LOC.joinpath(AppSettings.ROOT_DB)
        logger.debug(f"Writing down the root database to {db_save_filename}")

        namespace = genRandomStr(26) # TODO: Change to based on time

        # TODO: Add schema
        root_obj = {AppSettings.COMIC_FILE_INT_DB:[],
                    AppSettings.READABLE_INT_DB: [],
                    AppSettings.VOLUME_INT_DB: [],
                    AppSettings.FILTERS_INT_DB: [],
                    'write_date': datetime.now(),
                    'version':  VERSION,
                    "namespace": namespace,
                    "authority": "MAIN"}
        
        # Write all comicFiles
        root_obj[AppSettings.COMIC_FILE_INT_DB] = DB_Manager.comicFileSet
        
        # TODO: Write all readables
        root_obj[AppSettings.READABLE_INT_DB] = DB_Manager.comicObjList

        root_obj[AppSettings.VOLUME_INT_DB] = DB_Manager.volumeObjList

        root_obj[AppSettings.FILTERS_INT_DB] = DB_Manager.filters

        # TODO: Write to temp file before overwriting?
        # FIXME: If an object fails to deserialize, must handle crash and retry
        try:
            json_str = json.dumps(root_obj, ensure_ascii=False, cls=ComicJSONEncoder, indent=2)
            root_db_file:BufferedWriter = open(db_save_filename, mode='w', encoding='utf8')
            root_db_file.write(json_str)
            root_db_file.close()
        except Exception as e:
            logger.warning(f"Error occurred writing root db {e}")    
            return False

        logger.debug(f"Finished the root db to {db_save_filename}")
        return True

    # ==========================================================================================
    # Auto Save code
    # ==========================================================================================

    def setupAutoSave():
        "Helper function to set up internal variables for auto-saving"

        # In-order to affect timer on main thread, must use a signal
        DB_Manager.DB_ANTENNA._itrnAutoSaveSgl.connect(DB_Manager.queueAutoSave)
        DB_Manager.autoSaveTimer.timeout.connect(DB_Manager.performAutoSave)

    def queueAutoSave(reason:str):
        "Delay auto-save for a little while before saving"

        if AppSettings.WRITE_DB_ON_EXIT and not DB_Manager.WAIT_FOR_ROOT_READ:
            DB_Manager.cls_logger.debug(f"Queueing auto-save; {reason}")
            DB_Manager.autoSaveTimer.stop()
            DB_Manager.autoSaveTimer.setSingleShot(True)    # Ensuring proper reset
            DB_Manager.autoSaveTimer.start(DB_Manager.AUTO_SAVE_DELAY)
    
    def performAutoSave():
        """
        Perform auto-save after delay timer
        """
        DB_Manager.cls_logger.debug("Writing root DB backup")
        DB_Manager.writeRootDatabase(AppSettings.ROOT_LOC.joinpath(AppSettings.ROOT_DB).with_suffix('.ddsbk'))
        DB_Manager.lastAutoSaveDt = datetime.now()
        DB_Manager.DB_ANTENNA.autoSaveWriteSgl.emit()

    # ======================================================================================================
    # handle ingesting non-root directories & files
    # ======================================================================================================


    def ingestDirectoryDatabase(dir_path:Path, logger:logging.Logger=None) -> Set[ComicFile]:
        """
        Given an directory path, find the database file and ingest CF & Readable data
        Then return the CF set of the ingested set for ingested the rest of the directory
        """
        return set() # Why am I calling this
        raise NotImplementedError()

        # NOTE: Going to review what this means in the future
        #       Unclear how I want to handle partial comic transfer, by file or by directory
        retSet = set()
        if dir_path.exists() and dir_path.is_dir():
            logger = logger or logging.getLogger("DB_Manager:IngestDir")
            db_dir = dir_path.joinpath(AppSettings.DB_FOLDER)

            if not db_dir.exists():
                logger.info(f"DB directory {db_dir} does not exist")
                return retSet
            
            logger.info(f"Importing DB directory at {db_dir}")

            # Generate CFs and add to DB
            comicDBPath = db_dir.joinpath(AppSettings.LIBRARY_DB)
            if not comicDBPath.exists():
                logger.info(f"File {comicDBPath} does not exist")
                return retSet
            
            # TODO: Fix function
            return
            comicJson = json.loads(comicDBPath)
            comicFileJson = comicJson[AppSettings.COMIC_FILE_INT_DB]
            readableJson = comicJson[AppSettings.READABLE_INT_DB]

            for comicFileDict in comicFileJson: 
                # comicFileDBInfo = ComicFile.BuildComicFile(**comicFileDict)
                comicFile = ComicFile.Build(comicFileDict)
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
        if dir_path.exists():
            logger.debug(f"Ingesting directory {dir_path} for comicFiles, ignoring DB cfs {len(ignoreCFSet)}")
        else:
            logger.warning(f"Directory {dir_path} does not exist for ingestion")

        # Read in comicFiles based on files
        for comicFilePath in dir_path.iterdir():
            if DB_Manager.stopThread:
                logger.warning(f"Stop ingestDir {str(dir_path)} thread early")
                return
            try:
                comicFilePath = comicFilePath.absolute()    # Cast to absolute since we don't want to use relative folders
                if str(comicFilePath) in DB_Manager.comicFileDict:
                    continue
                
                comicFile:ComicFile = ComicFile.Create(comicFilePath, skipDirectoryList=False)
                if not DB_Manager.isComicFileValid(comicFile, logger, filepath=comicFilePath):
                    continue
                if comicFile in ignoreCFSet:
                    logger.debug(f"File is in ignore set {comicFilePath}")
                    continue
                addedCF = DB_Manager.addComicFile(comicFile)
                DB_Manager.updateStatusText(len(DB_Manager.comicFileSet), "Ingested {length} CFs")
                if addedCF:
                    comicFileSet.add(comicFile)
            except Exception as e:
                logger.warning(f"Could not ingest comicFile {str(comicFilePath)} exception: {format_exc()}")
        
        logger.info(f"Loaded {len(comicFileSet)} comicFiles from {dir_path}")

        # FIXME: If auto-import, create new comics
        # ------------------------------------------------------------------------------
        logger = logging.getLogger("DBManager:DirReader")
        logger.debug(f"Generating Comics from {len(comicFileSet)} comicFiles")

        comicList:List[Comic] = []
        for comicFile in comicFileSet:
            if DB_Manager.stopThread:
                logger.warning(f"Stop ingestDir {str(dir_path)} thread early")
                return
            try:
                # TODO: Move this to create new comic?
                comic_details = parseDoujinshiFileName(comicFile.filename, comicFile.filepath)
                comic = Comic(DB_Manager.getComicId(), comicFile, comic_details=comic_details)
                DB_Manager.addComic(comic)
                comicList.append(comic)
                DB_Manager.updateStatusText(len(DB_Manager.comicObjList), "Ingested {length} Comics")
            except Exception as e:
                logger.warning(f"Could not ingest Comic/Readable {str(comicFilePath)} exception: {format_exc()}")

        logger.debug(f"Created {len(comicList)} comics and generated thumbnail images")
        
        logger.info(f"Finished loading items from {dir_path}")

    def ingestTorrentDirectory(dir_path:Path, logger:logging.Logger=None) -> None:
        """
        Ingest torrent files from this directory. If auto-link, try to find a match from the Comic directory.
        This is scheduled to run after ComicFiles and Comics have been loaded.
        """

        torrentFileSet:Set[TorrentFileInfo] = set()
        torrentNoMatch:List[TorrentFileInfo] = []
        comicFNDict:Dict[str:Readable] = {comic.comicFile.filename: comic for comic in DB_Manager.comicObjList}

        logger = logger or logging.getLogger('DBManager:DirTorrent')
        if dir_path.exists():
            logger.debug(f"Ingesting directory {dir_path} for torrents")
        else:
            logger.warning(f"Directory {dir_path} does not exist for torrent ingestion")

        for file in dir_path.iterdir():
            if DB_Manager.stopThread:
                logger.warning(f"Stop ingestTDir {str(dir_path)} thread early")
                return
            # If file is not a .torrent, ignore
            if file.suffix[1:].lower() != 'torrent':
                logger.debug(f"Filename {file.name} is not considered a valid torrent file.")
                continue
            
            try:
                torrentInfo:TorrentFileInfo = TorrentFileInfo(file)
                # Attempt to match with Comic
                if comicFNDict.get(torrentInfo.torrentFileName):
                    del comicFNDict[torrentInfo.torrentFileName]
                    torrentFileSet.add(torrentInfo)
                else:
                    logger.warning(f"Torrent file: {torrentInfo.filepath.name} did not match any Comic")
                    torrentNoMatch.append(torrentInfo)
            except Exception as e:
                logger.warning(f"Error reading torrent file {file.name}", e)
        
        # Finally output/return mismatch
        return torrentFileSet, torrentNoMatch
    
    def isComicFileValid(comicFile:ComicFile, logger:logging.Logger, filepath:str) -> bool:
        "Helper func to return if comicFile is valid to be displayed*"

        # TODO: Review this, change the comicFile/Readable viewing relationship
        if comicFile == None:
            logger.debug(f"Filename {filepath} was unparsable")
            return False
        elif comicFile.pageCount == 0:
            logger.debug(f"Filename {comicFile.filepath} has no valid pages")
            return False
        return True

    # ========================================================================
    # Database Mapping 
    # ========================================================================

    def findLinkedComics(comicFile:ComicFile, logger:logging.Logger) -> List[Comic]:
        "Return Comics that use this ComicFile"
        
        start_clock:PerfTimer = PerfTimer("ComicFinder")
        match_comics:List[Comic] = []
        for comic in DB_Manager.comicObjList:
            if comic.comicFile == comicFile:
                match_comics.append(comic)
        
        logger.debug(f'Found {len(match_comics)} in {start_clock.readHStr()}')

    def buildDBMap() -> DB_Map:
        "Build a double-linked list of everything"

        start_clock:PerfTimer = PerfTimer("DB Map Builder")
        DB_MAP:DB_Map = DB_Map()

        duplCFSet:Set = DB_Manager.comicFileSet.copy() # shallow copy

        for comic in DB_Manager.comicObjList:
            DB_MAP.comic_Volume[comic] = [] # Setup for later
            DB_MAP.comic_CF[comic] = comic.comicFile
            if comic.comicFile:
                DB_MAP.CF_Comic.setdefault(comic.comicFile, []).append(comic)
                duplCFSet.discard(comic.comicFile)

        for comicFile in duplCFSet:
            DB_MAP.CF_Comic[comicFile] = [] # set remaining comicfiles to empty

        for volume in DB_Manager.volumeObjList:
            DB_MAP.volume_Comic[volume] = []
            for comic in volume.contentList:
                if comic.isComic: # Don't add virtual
                    DB_MAP.volume_Comic[volume].append(comic)
                    DB_MAP.comic_Volume[comic].append(volume)

        DB_Manager.cls_logger.debug(f'Build DB_MAP in {start_clock.readHStr()}')
        return DB_MAP

    def updateStatusText(length:int, msg:str):
        "Helper func to update status text during database stuff"

        if length % 13 == 0:
            GLOBAL_REF_OBJECT.status2.setText(msg.format(length=length))