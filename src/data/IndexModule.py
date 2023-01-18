# Index setting

from typing import Any, List, Tuple, Set, Dict, Iterable
from PyQt6.QtGui import QColor
import logging


class IndexTerm(object):
    """
    Helper class to save terms to be searched, but display a case-sensitive value.
    artists/groups/tags need different display & hashable strings
    """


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
        # return f"「{self.true_str}」"

    def validate(self):
        self.valid = True

    HALF_WHITESPACE = ' '
    
    @staticmethod
    def toDisplayStr(string:str):
        # return f"<{string}>"
        return f"「{string}」"



class IndexTagColor(object):

    PUNC_WHITESPACE = ' '

    ARTIST = QColor("#20248a") # dark blue
    GROUP = QColor("#8a206a") # Purplish
    TAG = QColor("#298a20") # ForestGreen

    NEW_INDEX = QColor("#2b2e33")
    DEFAULT = QColor("#fa6a2d")
    
    dict = {
        IndexTerm.Flag.ARTIST: ARTIST,
        IndexTerm.Flag.GROUP: GROUP,
        IndexTerm.Flag.TAG: TAG
    }
    
    HASH_WIDTH = 16
    COLOR_BAND = 15
    COLOR_RANGE = 70

    @staticmethod
    def hash(hash_str:str, lowerNow=False) -> int:
        if not lowerNow:
            hash_str = hash_str.lower()
        
        # Using DJBX33A for a very simple version atm
        hash = 5381
        for lt in hash_str:
            hash = ((hash << 5) + hash) + ord(lt)
        
        return hash & (2**IndexTagColor.HASH_WIDTH-1)

    @staticmethod
    def calcColor(indexTerm:IndexTerm=None, flag:IndexTerm.Flag=None) -> QColor:
        if indexTerm and isinstance(indexTerm, IndexTerm):
            tagColor = IndexTagColor.dict.get(indexTerm.flag, IndexTagColor.NEW_INDEX)
        
            if indexTerm.flag != IndexTerm.Flag.TAG:
                hash_str = indexTerm.hash_str
                index_hash_num = IndexTagColor.hash(hash_str)/2**IndexTagColor.HASH_WIDTH
                index_darker_offset:int = (((index_hash_num * 120) // 30)*30) + 50
                tagColor = tagColor.darker(int(index_darker_offset))
                # logging.getLogger("IndexTagColor").info(f"For term:{hash_str}, calc is {tagColor.name()}")
        elif flag:
            tagColor = IndexTagColor.dict.get(flag, IndexTagColor.NEW_INDEX)
        else: # return default
            tagColor = IndexTagColor.DEFAULT
        
        return tagColor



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
        
        self.indexFlag = indexFlag
        self.strList = strList
        
        self.int_indexSet = None # NOTE: If unvalidated, iter/add/remove will throw an error
        if indexList:
            self.int_indexSet = set(indexList)

    def validateIndexes(self, force=False):
        "In-place validate the indexes of the IndexSet"
        if force or self.int_indexSet:
            return
        else:
            indexList = IndexValidator.retrieveIndexes(self.strList, self.indexFlag)
            self.int_indexSet = set(indexList)

    def __str__(self):
        "Return str representation for JSON encoder"
        return str(self.int_indexSet)

    def __iter__(self):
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
        self.strList = [it.true_str for it in self.int_indexSet]

    def toJSON(self):
        return self.int_indexSet



class IndexValidator(object):
    """
    This class encapsulates the validation of indexes away from the DB_Manager class
    It acts  like a singleton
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