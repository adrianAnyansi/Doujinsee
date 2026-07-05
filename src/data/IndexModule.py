# Index setting

from typing import Any, List, Optional, Tuple, Set, Dict, Iterable
from PyQt6.QtGui import QColor
import logging
from dds_utils import minmax
from data.AppSettings import AppSettings

class IndexTerm(object):
    """
    Helper class to save terms to be searched, but display a case-sensitive value.
    artists/groups/tags need different display & hashable strings
    """

    LEFT_BRACKET = '「'
    RIGHT_BRACKET = '」'
    HALF_WHITESPACE = ' '

    class Flag(object):
        "Flags/namespaces for the index"
        GENERIC = "Z:"
        ARTIST = "A:"
        GROUP = "G:"
        TAG = "TG:"

        # NOTE: Maybe explicit str concat operation

    def __init__(self, string:str, flag:"IndexTerm.Flag") -> None:
        self.true_str = string
        self.flag = flag
        self.hash_str = flag+string.lower()
        self.hash_val = hash(self.hash_str) # Using python's sipHash function
        self.valid = False

    def __str__(self) -> str:
        return self.true_str

    def __repr__(self) -> str:
        return f"IndexTerm({self.hash_str})"

    def __hash__(self) -> int:
        return self.hash_val 

    # Required for dict hash to work as intended
    def __eq__(self, other:object) -> bool:
        if not isinstance(other, IndexTerm):
            return NotImplemented
        return self.hash_val == other.hash_val

    @property
    def displayStr(self) -> str:
        return IndexTerm.toDisplayStr(self.true_str)
    
    @property
    def plainStr(self) -> str:
        return self.true_str # TODO: Ensure proper capitalization

    def validate(self):
        "Do not call this manually, should be called by IndexValidator"
        self.valid = True
    
    @staticmethod
    def toDisplayStr(string:str):
        return f"{IndexTerm.LEFT_BRACKET}{string}{IndexTerm.RIGHT_BRACKET}"
    
    @staticmethod
    def splitTerms(indexTermStr:str, allowNonDisplayStr:bool=True):
        "Split a string into valid indexTerms. The indexTerm delimiter is the only valid one"
        indexes:List[str] = []
        st_pt = 0 if allowNonDisplayStr else None

        for idx, lt in enumerate(indexTermStr):
            if lt == IndexTerm.LEFT_BRACKET:
                st_pt = idx+1
            elif lt == IndexTerm.RIGHT_BRACKET:
                if st_pt != None and st_pt != idx:
                    indexes.append(indexTermStr[st_pt:idx])
                if allowNonDisplayStr:
                    st_pt = idx+1
        
        if allowNonDisplayStr and st_pt != None and st_pt < len(indexTermStr)-1:
            indexes.append(indexTermStr[st_pt:])
        return indexes

class IndexTagColor(object):

    # PUNC_WHITESPACE = ' '
    
    class ColorRange(object):
        def __init__(self, baseColor:QColor, band:int=30, range:int=120) -> None:
            self.baseColor:QColor = QColor(baseColor)
            self.band:int = band
            self.range:int = range

    # ARTIST = QColor("#20248a") # dark blue
    ARTIST = ColorRange(QColor("#0b106d"), 30, 90)
    GROUP = ColorRange(QColor("#b53995"), 36, 65) # Purplish
    TAG = ColorRange(QColor("#1b8c00"), 46, 68) # ForestGreen

    NEW_INDEX = ColorRange(QColor("#2b2e33"), 0, 0) # Gray-ish
    # DEFAULT = QColor("#fa6a2d") # Orange
    
    dict = {
        IndexTerm.Flag.ARTIST: ARTIST,
        IndexTerm.Flag.GROUP: GROUP,
        IndexTerm.Flag.TAG: TAG
    }
    
    HASH_BIT_WIDTH = 16 # Width of the string hash

    @staticmethod
    def hash(hash_str:str, lowerNow=False) -> int:
        if not lowerNow:
            hash_str = hash_str.lower()
        
        # Using DJBX33A for a very simple version atm
        hash = 5381
        for lt in hash_str:
            hash = ((hash << 5) + hash) + ord(lt)
        
        return hash & (2**IndexTagColor.HASH_BIT_WIDTH-1)

    @staticmethod
    def calcColor(indexTerm:Optional[IndexTerm]=None, flag:Optional[IndexTerm.Flag]=None) -> QColor:
        
        if indexTerm and isinstance(indexTerm, IndexTerm):
            # tagColor:QColor = IndexTagColor.dict.get(indexTerm.flag, IndexTagColor.NEW_INDEX)
        
            if indexTerm.hash_str in AppSettings.INDEX_OVERRIDE:
                return QColor(AppSettings.INDEX_OVERRIDE[indexTerm.hash_str])
            else:
                hash_str:str = indexTerm.hash_str
                indexColorRange:IndexTagColor.ColorRange = IndexTagColor.dict.get(indexTerm.flag, IndexTagColor.NEW_INDEX)
                if indexColorRange.range == 0:
                    return indexColorRange.baseColor
                else:
                    # calc float between [0,1]
                    index_hash_ratio:float = IndexTagColor.hash(hash_str)/(2**IndexTagColor.HASH_BIT_WIDTH)
                    color_offset:int = (((index_hash_ratio * indexColorRange.range) // indexColorRange.band)*indexColorRange.band)
                    return IndexTagColor.shadeColor(indexColorRange.baseColor, int(color_offset))
                # tagColor = IndexTagColor.dict.get(indexTerm.flag, IndexTagColor.NEW_INDEX).calcColor(hash_str)
                # float between [0,1]
                # index_hash_ratio:float = IndexTagColor.hash(hash_str)/(2**IndexTagColor.HASH_BIT_WIDTH)

                # index_darker_offset:int = (((index_hash_ratio * 120) // 30)*30) + 50
                # tagColor = tagColor.darker(int(index_darker_offset))
                # logging.getLogger("IndexTagColor").info(f"For term:{hash_str}, calc is {tagColor.name()}")

        elif flag:
            return IndexTagColor.dict.get(flag, IndexTagColor.NEW_INDEX).baseColor
        else: # return default
            return IndexTagColor.NEW_INDEX.baseColor
        

    @staticmethod
    def shadeColor(init_color:QColor, offset:int) -> QColor:
        """
        Offset a colour linearly by an integer amount
        Does not affect transparency
        """
        if offset == 0:
            return init_color
        
        retColor:QColor = QColor(init_color)
        retColor.setRed(minmax(0, init_color.red() + offset, 255))
        retColor.setBlue(minmax(0, init_color.blue() + offset, 255))
        retColor.setGreen(minmax(0, init_color.green() + offset, 255))

        return retColor

class IndexSet(object):
    """
    Helper object to control the validating of indexes
    Can return a list of the indexes in a string format
    """

    def __init__(self, indexFlag:IndexTerm.Flag, indexList:List[IndexTerm]=[], strList:List[str]=[]):
        """
        Creates a set of indexes. 
        Does not validate either the indexList or the strList
        NOTE: Currently index & str list cannot both be defined
        """
        
        if indexList and strList:
            raise ValueError("Both indexList and strList cannot be declared")
        
        self.indexFlag:IndexTerm.Flag = indexFlag
        self.int_indexSet:Set[IndexTerm] = None # NOTE: If unvalidated, iter/add/remove will throw an error
        self.strList:List[str] = None
        if strList != None:
            self.strList:List[str] = strList
            self.validateIndexes()
        elif indexList != None:
            self.int_indexSet = set(indexList)
            self.updateStrList()
        else:
            raise Exception(f'Cannot create an IndexSet without defining either indexList {indexList} OR strList {strList}')

    def validateIndexes(self, force=False):
        "In-place validate the indexes of the IndexSet"
        if force or self.int_indexSet:
            return
        else:
            indexList:List[IndexTerm] = IndexValidator.retrieveIndexes(self.strList, self.indexFlag)
            self.int_indexSet = set(indexList)

    def __str__(self):
        "Return str representation for JSON encoder"
        return str(self.int_indexSet)

    def __iter__(self):
        return self.int_indexSet.__iter__()
    
    def __len__(self):
        return len(self.int_indexSet)

    def remove(self, indexTerm:IndexTerm):
        "Remove index from set & strList"
        self.int_indexSet.remove(indexTerm)
        self.updateStrList()

    def add(self, indexTerm:IndexTerm):
        "Add (validated) index to set "
        self.int_indexSet.add(indexTerm)
        self.updateStrList()

    def updateStrList(self):
        "Update str list after edits to indexSet"
        # TODO: Update in-place
        self.strList = [it.true_str for it in self.int_indexSet]

    def toJSON(self):
        return self.int_indexSet

    @staticmethod
    def concat(indexSets:List["IndexSet"], 
            flag:IndexTerm.Flag=IndexTerm.Flag.GENERIC) -> "IndexSet":
        "Combine multiple IndexSets into 1 indexSet"
        if len(indexSets) == 0:
            return IndexSet(flag, [])

        comb_IndexSet = IndexSet(flag, [])
        for indexList in indexSets:
            for indexT in indexList:
                comb_IndexSet.int_indexSet.add(indexT)
        
        comb_IndexSet.validateIndexes()
        comb_IndexSet.updateStrList()
        return comb_IndexSet

class IndexValidator(object):
    """
    This class encapsulates the validation of indexes away from the DB_Manager class
    It acts like a singleton
    """

    # class IndexBook(object):
    fullIndexDict:Dict[IndexTerm, IndexTerm] = {}
    
    def __init__(self) -> None:
        raise Exception()

    def add(indexTerm:IndexTerm):
        """
        Add index to fullIndexDict
        The index should be validated
        """
        if not indexTerm.valid:
            raise ValueError('Index is not validated.')
        IndexValidator.fullIndexDict[indexTerm] = indexTerm

    def clear():
        "clears the index list"
        IndexValidator.fullIndexDict = {}

    def retrieveIndex(string:str, flag:IndexTerm.Flag) -> IndexTerm:
        """
        Given an string, ensure the returned index is the correct one from the DB
        Return DB index if exists or return validated index
        """

        indexTerm = IndexTerm(string, flag=flag)
        return IndexValidator.retrieveIndexTerm(indexTerm, revalidCheck=False)

    def retrieveIndexes(string_iter:Iterable, flag:IndexTerm.Flag) -> List[IndexTerm]:
        "Create multiple index terms at once"
        return [IndexValidator.retrieveIndex(str(string), flag) for string in string_iter]

    def retrieveIndexTerm(indexTerm:IndexTerm, revalidCheck=True) -> IndexTerm:
        "Given an index, return validated indexTerm"
        if revalidCheck and indexTerm.valid:
            return indexTerm
        
        retVal = IndexValidator.fullIndexDict.get(indexTerm, None)
        if retVal:
            return retVal
        else:   # validate sent index
            indexTerm.validate()
            return indexTerm

    def retrieveIndexTerms(indexList:List[IndexTerm]) -> List[IndexTerm]:
        "Create multiple index terms at once"
        return [IndexValidator.retrieveIndexTerm(indexTerm) for indexTerm in indexList]