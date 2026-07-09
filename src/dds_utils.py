from enum import Enum, StrEnum
from functools import reduce
import heapq
import mimetypes
from threading import Lock
import sys
from string import ascii_letters
from typing import FrozenSet, Generic, Iterable, Set, Tuple, List, Union, Dict, \
        Any, Callable, Sequence, Type, TypeVar, Optional
import logging, time
from pathlib import Path
from random import randint
from PyQt6.QtWidgets import QLabel
from PyQt6.QtCore import QMetaObject
from PyQt6.QtGui import QColor, QImage, QMovie, QTextCharFormat
from contextlib import contextmanager

utilLogger = logging.getLogger(__name__)

VERSION = "0.2.1a"
NEWLINE = "\n"

# TODO: Move this to UIWidget
class GLOBAL_REF_OBJECT(object):

    ISW_WIDGET = None # TODO: Circular dependancy, might move this or ISW somewhere else
    widgetConn:QMetaObject.Connection = None
    widgetLock:Lock = None
    status1:QLabel = None
    status2:QLabel = None
    schedulePageLoad:Callable = None

class Image_Framing(object):
    "Image page sizing"
    VERTICAL = 0.8
    SQUARE = 1.4
    HORIZONTAL = 2


class IconSettings(object):
    "Status"
    TINY_ICON_SZ = (48,48)
    TINY_ICON_W = TINY_ICON_SZ[0]
    TINY_ICON_H = TINY_ICON_SZ[0]

    SMALL_ICON_W = 144
    SMALL_ICON_H = 100
    SMALL_ICON_SZ = (SMALL_ICON_W, SMALL_ICON_H)

    MED_ICON_H = 284
    MED_ICON_W = MED_ICON_H * Image_Framing.VERTICAL
    MED_ICON_SZ = (MED_ICON_W, MED_ICON_H)


class ReadableColorScheme(object):

    ZIP = QColor.yellow
    RAR = QColor.blue
    FOLDER = QColor.red
    MISSING = QColor.red


class ComicLanguageEnum(object):
    ENGLISH = 0
    JAPANESE = 1


class PageTypes(object):
    COVER = 0
    FILLER = 1
    STORY = 2
    SPREAD = 3
    BACK = 4


class File_Formats(StrEnum):
    WEBP = 'webp'
    PNG = 'png'
    JPG = 'jpg'
    JPEG = 'jpeg'

    BMP = 'bmp' # Dont use this actually, its here for completeness/testing
    SVG = 'svg' # Dont use this either, best used for icons
    APNG = 'apng'
    ICO = 'ico'

    GIF = 'gif'
    MP4 = 'mp4'

    ZIP = 'zip'
    RAR = 'rar'
    _7ZIP = '7z'
    CBZ = 'cbz'

    @classmethod
    def getFileExtension(cls, file_name:str, throwError:bool=True) -> Optional["File_Formats"]:
        """
        Parse a filename/path and return the matching File_Formats enum.
        String parsing is intentionally used here for speed.
        """
        last_sep = max(file_name.rfind('/'), file_name.rfind('\\'))
        base_name = file_name[last_sep + 1:]
        dot_pos = base_name.rfind('.')

        # Reject missing extensions, hidden files (e.g. .gitignore), and trailing dots.
        if dot_pos <= 0 or dot_pos >= len(base_name) - 1:
            if throwError:
                raise Exception(f"No file extension was found in {file_name}")
            return cls.UNKNOWN

        suffix = base_name[dot_pos + 1:].lower()
        if not suffix:
            if throwError:
                raise Exception(f"No file extension was found in {file_name}")
            return cls.UNKNOWN

        try:
            return cls(suffix)
        except ValueError:
            if throwError:
                raise Exception(f"Unsupported file extension '{suffix}' in {file_name}")
            return cls.UNKNOWN

    @property
    def mimeType(self) -> "MimeType":
        return File_Formats.type_map.get(self, MimeType.OCTET_STREAM)


class MimeType(StrEnum):
    """
    Declaration of common mimetypes since 
    Python thought an enum was too much work apparently
    """

    CBZ_deprecated = "application/x-cbz"
    CBZ = "application/vnd.comicbook+zip"
    ZIP = "application/zip"
    RAR = "application/vnd.rar"
    _7ZIP = "application/x-7z-compressed"

    PNG = "image/png"
    JPG = "image/jpeg"
    JPEG = "image/jpeg"
    
    WEBP = "image/webp"
    SVG = "image/svg+xml"
    ICO = "image/vnd.microsoft.icon"
    GIF = "image/gif"
    APNG = "image/apng"

    XML = "application/xml"
    ATOM = "application/atom+xml"

    EPUB = "application/epub+zip"

    OCTET_STREAM = "application/octet-stream"
    PLAIN_TEXT = "text/plain"

    @property
    def fileFormat(self) -> "File_Formats":
        return MimeType.type_map.get(self, File_Formats.UNKNOWN)


File_Formats.UNKNOWN = None
File_Formats.IMAGE_SET = {File_Formats.WEBP, File_Formats.PNG, File_Formats.JPG, File_Formats.JPEG}
File_Formats.IMAGE_LIKE_SET = {File_Formats.WEBP, File_Formats.PNG, File_Formats.JPG, File_Formats.JPEG, File_Formats.GIF}
File_Formats.MOVIE_SET = {File_Formats.GIF, File_Formats.MP4}
File_Formats.ARCHIVE_SET = {File_Formats.ZIP, File_Formats.RAR, File_Formats._7ZIP}

MimeType.type_map = {
    MimeType.ZIP: File_Formats.ZIP,
    MimeType.RAR: File_Formats.RAR,
    MimeType._7ZIP: File_Formats._7ZIP,
    MimeType.CBZ: File_Formats.CBZ,
    MimeType.CBZ_deprecated: File_Formats.CBZ,
    MimeType.PNG: File_Formats.PNG,
    MimeType.JPG: File_Formats.JPG,
    MimeType.JPEG: File_Formats.JPEG,
    MimeType.WEBP: File_Formats.WEBP,
    MimeType.SVG: File_Formats.SVG,
    MimeType.ICO: File_Formats.ICO,
    MimeType.GIF: File_Formats.GIF,
    MimeType.APNG: File_Formats.APNG,
}

File_Formats.type_map = {
    File_Formats.ZIP: MimeType.ZIP,
    File_Formats.RAR: MimeType.RAR,
    File_Formats._7ZIP: MimeType._7ZIP,
    File_Formats.CBZ: MimeType.CBZ,
    File_Formats.WEBP: MimeType.WEBP,
    File_Formats.PNG: MimeType.PNG,
    File_Formats.JPG: MimeType.JPG,
    File_Formats.JPEG: MimeType.JPEG,
    File_Formats.BMP: MimeType.OCTET_STREAM,
    File_Formats.SVG: MimeType.SVG,
    File_Formats.APNG: MimeType.APNG,
    File_Formats.ICO: MimeType.ICO,
    File_Formats.GIF: MimeType.GIF,
    File_Formats.MP4: MimeType.OCTET_STREAM,
}


def getFileExtension(file_name:str, throwError:bool=True) -> Optional[File_Formats]:
    """
    Backward-compatible helper. Prefer File_Formats.getFileExtension.
    """
    return File_Formats.getFileExtension(file_name, throwError)
    
def getMimeType(file_ext:str) -> str:
    if file_ext[0] != '.':
        file_ext = '.'+file_ext
    return mimetypes.types_map.get(file_ext)

class Bracket_Type(object):
    SQUARE = '['
    SQUARE_CLOSE = ']'
    SQUARE_DOUBLE = '[]'
    ROUND = '('
    ROUND_CLOSE = ')'
    ROUND_DOUBLE = '()'
    ALL = [SQUARE, SQUARE_CLOSE, ROUND, ROUND_CLOSE] # NOTE: Break this
    CLOSING = [ROUND_CLOSE, SQUARE_CLOSE]

# See https://ehwiki.org/wiki/Renaming for details

def parseDoujinshiFileName(filename:str, filepath:Path=None):
    "Takes comic filename and best-fit them into the e-hentai.org format"

    comic_details = {
        "title": "",
        "artist": None,
        "group": None,
        "location": None,
        "parody": None
    }

    if len(filename) == 0:
        return comic_details

    track_pt = 0
    if filename[track_pt] == Bracket_Type.ROUND: # Location release (C91)
        bracket_pt = getTilNextBracket(filename, track_pt+1)
        comic_details["location"] = filename[track_pt+1:bracket_pt]
        track_pt = bracket_pt+1

    track_pt = skipSpaces(filename, track_pt)
    # Artist / Group name
    if filename[track_pt] == Bracket_Type.SQUARE: # Artist name
        bracket_pt = getTilNextBracket(filename, track_pt+1)
        
        if filename[bracket_pt] == Bracket_Type.ROUND:
            comic_details["group"] = filename[track_pt+1:bracket_pt]
            round_end_pt = getTilNextBracket(filename, bracket_pt+1)
            if filename[round_end_pt] == Bracket_Type.ROUND_CLOSE: # Group enclosed
                comic_details["artist"] = filename[bracket_pt+1:round_end_pt]
            else:
                utilLogger.warning(f"Group name was unclosed within after artist{filename}")
            
            track_pt = getTilNextBracket(filename, round_end_pt+1) # ] char
            if filename[track_pt] == Bracket_Type.SQUARE_CLOSE:
                track_pt += 1
            else:
                utilLogger.warning(f"[Group (Artist)] end square not found. {filename}")

        elif filename[bracket_pt] == Bracket_Type.SQUARE_CLOSE: # Just save artist name
            # NOTE: If text == Anthology, need to ignore text
            comic_details["artist"] = filename[track_pt+1:bracket_pt]
            track_pt = bracket_pt+1
        else:
            utilLogger.warning(f"Artist brackets unclosed {filename}")

    # Capture title (this includes spaces between artist -> title)
    bracket_pt = getTilNextBracket(filename, track_pt)
    # TODO: Should check if folder, not period check
    if filename[bracket_pt] not in Bracket_Type.ALL: # If no other brackets, title until the period (if exists)
        
        period_pt = len(filename)
        # FIXME: Verify filename is always from Path.name and therefore the suffix is removed by default
        # if filepath and filepath.is_dir():
        #     period_pt = len(filename)
        # else:
        #     period_pt = filename.rfind('.', track_pt) # last period
        #     if period_pt == -1:
        #         period_pt = len(filename)
        comic_details["title"] = filename[track_pt:period_pt]
        # return comic_details
    else:
        comic_details["title"] = filename[track_pt:bracket_pt]
        track_pt = bracket_pt
    
        # NOTE: Ignore (complete), (uncensored)
        # Try and find parody names and other stuff at end*
        track_pt = skipSpaces(filename, track_pt)
        if filename[track_pt] == Bracket_Type.ROUND: # Parody name or Magazine name
            bracket_pt = getTilNextBracket(filename, track_pt+1)
            if filename[bracket_pt] == Bracket_Type.ROUND_CLOSE:
                comic_details["parody"] = filename[track_pt+1:bracket_pt]
                track_pt = bracket_pt+1
            else:
                utilLogger.warning(f"Parody/Comic name unclosed {filename}")

    # Mostly unimportant [] text for scanlation/ tags in here
    
    # NOTE: Capture the words Ch or part and flag as volumes?

    # Certain files break eng/jpn titles with -, but others dont. So ignore and add everything
    comic_details["title"] = comic_details["title"].replace("_", " ").strip()

    # Sometimes artist is in () brackets
    if comic_details['location'] and not comic_details['artist']:
        comic_details["artist"] = comic_details['location']
        comic_details['location'] = None
    
    for attr in ["title", "location"]: # "artist", "group", "parody"
        if comic_details[attr]:
            comic_details[attr] = comic_details[attr].strip()

    for attr in ["artist", "group", "parody"]:
        if comic_details[attr]:
            comic_details[attr+"List"] = [detl.strip() for detl in comic_details[attr].split(',') if detl]

    # DEBUG so title's are not empty
    if comic_details["title"] == " " or not comic_details["title"]:
        comic_details["title"] = filename 

    # TODO: Maybe return Detail object directly
    return comic_details


def getTilNextBracket(string:str, start_pointer:int):
    """
    Advance pointer until a bracket/end of string is reached
    Return bracket_pt (or end of string)
    """
    last_idx = len(string) - 1
    while start_pointer < last_idx and string[start_pointer] not in Bracket_Type.ALL:
        start_pointer += 1
    
    return start_pointer


def skipSpaces(string:str, start_pointer:int):
    "Continue advancing pointer until non-space character or last index"
    SPACE = ' '
    last_idx = len(string) - 1
    while start_pointer < last_idx and string[start_pointer] == SPACE:
        start_pointer += 1
    return start_pointer


class PerfTimer(object):
    "Keeps track of perf timer for debugging functions"

    def __init__(self, name:str=""):
        self.name = name
        self.time = time.perf_counter()

    def read(self):
        return (time.perf_counter() - self.time) * 1000

    def readStr(self):
        return f'{self.name}:{self.read():.3f}ms'

    def readHStr(self, full=False):
        return f'{self.name}:{msToHUnits(self.read())}'

    def addMsg(self, msg:str):
        return f'{msg} {self.readStr()}'

    @contextmanager
    def timeCode(*args, **kwds):
        p_timer:PerfTimer = PerfTimer(kwds.get('name', ''))
        yield
        return p_timer

# No longer being used
class AppTiming(object):
    
    def __init__(self):
        "Do nothing"
        self.timers = {}

    def startWatch(self, watchName) -> str:
        "Save value of stopwatch at this time"
        if self.timers.get(watchName):
            raise KeyError(f"Watch {watchName} is already used")
        self.timers[watchName] = time.perf_counter()
        return watchName

    def readWatch(self, watchName):
        "Read value of stopwatch to current time"
        val = self.timers.get(watchName)
        return time.perf_counter() - val

    def readWatchMs(self, watchName):
        "Read value of stopwatch to current in milliseconds"
        return self.readWatch(watchName) * 1000

    def readWatchMsStr(self, watchName):
        return f"{watchName}:{self.readWatchMs(watchName):.3f}ms"

    def stopWatch(self, watchName):
        "Stop and clear stopWatch"
        val = self.readWatch(watchName)
        self.clearWatch(watchName)
        return val

    def stopWatchMs(self, watchName):
        return self.stopWatch(watchName) * 1000

    def stopWatchMsStr(self, watchName):
        return f"{watchName}:{self.stopWatchMs(watchName):.3f}ms"

    def clearWatch(self, watchName):
        del self.timers[watchName]

NodeValue = TypeVar("NodeValue")

def CreateLinkedList(iterable:Iterable[NodeValue], circular=False) -> "LLNode[NodeValue]":
    return LLNode.CreateLinkedList(iterable, circular)

class LLNode(Generic[NodeValue]):
    """
    Single Linked List (Node). 
    """

    def CreateLinkedList(iterable:Iterable[NodeValue], circular:bool=False) -> "LLNode[NodeValue]":
        head:LLNode = None
        lastNode:LLNode = None

        for val in reversed(iterable):
            head = LLNode(val, head)
            if not lastNode:
                lastNode = head
        
        if circular:
            lastNode.next = head
        
        return head

    def __init__(self, value:NodeValue, next:"LLNode"=None):
        self.val:NodeValue = value
        self.next:LLNode = next
    
    def transverseN(self, steps:int) -> "LLNode":
        "Take N steps from current node. Negative numbers return self"
        nodeIter = LLNodeIterator(self, True)
        node = next(nodeIter)
        for i in range(steps):
            node = next(nodeIter)
        return node

    def transReverseN(self, steps:int) -> "LLNode":
        """
        Get N nodes from end. 
        0 is the looping/None node 
        -1 is the previous Node...

        steps > 0 is undefined behaviour
        """
        if steps > 0:
            return None # Return error

        queue = [node for node in LLNodeIterator(self)]
        if steps < -len(queue):
            if queue[-1].next != queue[0]: # if not circular, return None
                return None
            
            while -steps > len(queue):
                steps += len(queue)
        return queue[steps]

    def __getitem__(self, num:int) -> "LLNode":
        if num < 0:
            return self.transReverseN(num)
        else:
            return self.transverseN(num)

    # TODO: Prevent set/del item from working

    def __len__(self):
        "Get linked list length"

        utilLogger.debug("LLNode len called") # logging this as multiple calls can cause slow downs

        return len([node for node in self])

    def __bool__(self):
        """
        Only return True if the value is non null
        Needed to implement so len isnt constantly called
        """
        return self.val is not None

    def __str__(self) -> str:
        """
        Informal repr of model
        """

        nodeIter:Iterable = iter(self)
        valList:List[LLNode] = [node.val for node in nodeIter]

        if valList[-1].next:
            # circular list
            valList.append(f"{valList[-1].next.val}*")

        return "->".join([str(val) for val in valList])

    def __repr__(self) -> str:
        """
        NOTE: Do not return what this links to
        """

        return f"{[node.val for node in self]}"

    def __iter__(self) -> "LLNodeIterator":
        return LLNodeIterator(self)

class LLNodeIterator(Iterable):
    "Separate iterator class for Linked List"

    def __init__(self, node:LLNode, loop=False):
        "Take LLNode and create iterator"
        self.currNode = node
        self.loop = loop
        self.visited = set()

    def __iter__(self):
        return self

    def __next__(self):
        if self.currNode:
            if not self.loop:
                if self.currNode not in self.visited:
                    self.visited.add(self.currNode)
                else:
                    raise StopIteration(self.currNode)
            checkedNode = self.currNode
            self.currNode = self.currNode.next
            return checkedNode
        else:
            raise StopIteration()
            
def fuzz(maxSecs:int=2, minSecs:int=0):
    """
    I watched the multi-threading Python video
    """
    time.sleep(minSecs + randint(0, maxSecs*1000)/1000)

def genRandomStr(stringlen=1):
    "Generate random ascii string length"
    return ''.join([ ascii_letters[randint(0,len(ascii_letters)-1)] for x in range(stringlen) ])

        
def boolDipole(bool_condition:bool, incl_negative=False) -> int:
    """
    Return [1,0] or [1,-1] depending on condition value
    I use this a lot for binary checks/direction checks
    """

    if bool_condition:
        return 1
    elif incl_negative:
        return -1
    else:
        return 0
        

T = TypeVar('T')
def getFirstTrue(func:Callable, iter:Iterable[T]) -> bool:
    """
    Return the True if func(iter_val) is truthy, else return False
    func/lambda return value will be checked for truthy instead of bool value
    """

    for val in iter:
        if func(val):
            return True

    return False


def getFirstTrueEl(func:Callable[[T], bool], iter:Iterable[T], 
                   default:Optional[T]=None) -> Optional[T]:
    """
    Return first true element that matches input function
    """

    next((item for item in iter if func(item)), default)

def getSuggestWidgetFromWidget(widget):
    """
    Find super SuggestionWidget by going to root
    """
    while widget.parent():
        widget = widget.parent()

    return widget.superISW

def is_release():
    "Returns true if this is RELEASE build"
    return hasattr(sys, '_MEIPASS')

def getDataFile(filename:str, extra_path='ext_lib'):
    """
    Receives a Path to a data file on disk.
    If in the pyInstaller via _MEIPASS extraction, return that
    Else return from the ext_lib location
    NOTE: Currently debug* uses the dds_utils location to find 
    """
    
    if hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS).joinpath(extra_path).joinpath(filename).absolute()
    else:
        curr_file_path = Path(__file__)
        src_path = None
        for path in curr_file_path.parents:
            if path.stem == 'src':
                src_path = path
                break
        if not src_path:
            raise FileNotFoundError('Src folder not found in parent category')
        else:
            return src_path.joinpath(extra_path).joinpath(filename)
            



def pageNameParser(page_filename:str, keepExt=False, leadZeroBias=False) -> List[Any]:
    """
    Assumptions: format is name.ext and all parts exist.
    Returns a tuple with strs/ints
    Note keepExt has no performance benefit as backwards iteration is used by default
    """

    if not page_filename:
        return page_filename

    pageFnStrList:List[Any] = []
    digitMode:bool = None
    lastPeriodLoc:int = -1
    leadingZeros:int = 0 # TODO: zero bias
    lastFlipIdx:int = 0

    for lt_idx in range(len(page_filename)):
        lt:str = page_filename[lt_idx]
        if lt == '.':
            lastPeriodLoc = lt_idx
        
        LTIsDigit = IS_DIGIT(lt)
        if digitMode == None or (digitMode and not LTIsDigit) or (digitMode==False and LTIsDigit):
            if digitMode != None:
                substr = page_filename[lastFlipIdx:lt_idx]
                pageFnStrList.append(int(substr) if digitMode else substr.lower())
                lastFlipIdx = lt_idx
            digitMode = LTIsDigit

    # Add final
    finalIdx = len(page_filename)
    if not keepExt and lastPeriodLoc >= 0 and lastPeriodLoc >= lastFlipIdx:
        finalIdx = lastPeriodLoc
    if lastFlipIdx != finalIdx: # Only possible when period is used
        substr = page_filename[lastFlipIdx:finalIdx]
        pageFnStrList.append(int(substr) if digitMode else substr.lower())

    return pageFnStrList

def getDigitList(page_filename:str) -> Tuple[List[int], bool]:
    """
    Assumptions: format is name.img_fmt and all parts exist.
    Returns a tuple with strs/ints
    Note the last idx in the DigitList is the position of the .
    """

    if not page_filename:
        return page_filename

    digitMode:bool = None
    skipTilPeriod:bool = True
    flipList:List[int] = []

    # TODO: Reverse iteration, skip until first period and save flip positions
    for i in range(len(page_filename)-1, -1, -1):
        lt = page_filename[i]
        lt_isDigit = IS_DIGIT(lt)
        if skipTilPeriod:
            if lt == '.':
                skipTilPeriod = False
            continue
        elif digitMode == None or (digitMode and not lt_isDigit) or (digitMode==False and lt_isDigit):
            flipList.append(i+1)
            digitMode = lt_isDigit

    return flipList, digitMode

# NOTE: Fastnumbers could speed up number conversion
# NOTE: DEPRECATED 
# Str update is irrelevant, list v. string comparison is similar and I need to transverse ths strings for parsing
def pageParserStrUpdate(pageFilenames:List[str]) -> List[str]:
    """
    Given a list of page file_names, using the flipList update incorrect filenames
    """
    DIGIT_PAD = '0'
    LT_PAD = '_'

    # quick length check
    lenCheck = {}
    lenMax = 0
    for pagefn in pageFilenames:
        pageLen = len(pagefn)
        lenCheck.setdefault(pageLen, 0)
        lenCheck[pageLen] += 1
        lenMax = max(lenMax, pageLen)
    
    for pageLen in lenCheck:
        if lenCheck[pageLen] == len(pageFilenames):
            return pageFilenames
    
    # Look through filenames for formatting
    flipLoc:Dict[Tuple, Set] = {}
    pageFlipList:List[List[int], bool] = [getDigitList(page) for page in pageFilenames]

    for page_idx, (flipList, startDigitMode) in enumerate(pageFlipList):
        flipList.append(0)
        flipList.reverse()

        for f_spot, val in enumerate(flipList):
            if f_spot == 0:
                continue
            elif startDigitMode and (f_spot % 2 != 0) or not startDigitMode and (f_spot % 2 == 0):
                keyTuple = (flipList[f_spot-1], val)
                flipLoc.setdefault(keyTuple, set())
                flipLoc[keyTuple].add(page_idx)

    sIdxDict:Dict[int, List[Tuple[int, FrozenSet]]] = {}
    for flipTuple in flipLoc:
        sIdxDict.setdefault(flipTuple[0], list())
        sIdxDict[flipTuple[0]].append(( flipTuple[1], frozenset(flipLoc[keyTuple]) ))

    checkingPageIdx = set()
    masterDigitTrace = []
    for sIdx in sIdxDict:   # track digit ranges that are not aligned
        e_IdxWSets = sIdxDict[sIdx]
        if len(e_IdxWSets) > 1:
            e_IdxWSets.sort(key=lambda x: x[0])
            for ii in range(len(e_IdxWSets)-1):
                eIdx, pageIdxSet = e_IdxWSets[ii]
                checkingPageIdx.update(pageIdxSet) # store the smaller sets
            
            masterDigitTrace.append(e_IdxWSets[-1]) # store largest set
    
    for checkPageIdx in checkingPageIdx:
        refFlipList = pageFlipList[checkPageIdx]
        # Determine lowest moves to match master set    


SUFFIX_PERCENT = .3
VALID_UNICODE_DIGITS = set(
    r'0 1 2 3 4 5 6 7 8 9'.split(' ') +
    r'０１２３４５６７８９'.split(' ') +
    r'𝟢 𝟣 𝟤 𝟥 𝟦 𝟧 𝟨 𝟩 𝟪 𝟫'.split(' ') # Math Sans-serif digits
    # [r"߀"] + # Nko Digit Zero
    # [r"০"] + # Bengali Digit Zero
    # [r"੦"] + # Gurmukhi Digit Zero
    # [r"૦"] + # Gujarati Digit Zero
    # [r"୦"] + # Oriya Digit Zero
    # [r"௦"] + # Tamil Digit Zero
    # [r"߀"] + # Nko Digit Zero
    # Will evalulate other unicode digits when necessary
    )
VALID_UNICODE_ZEROES = set(r'0 ０ 𝟢'.split(' '))

def IS_DIGIT(char:str):
    return char in VALID_UNICODE_DIGITS

# NOTE: For leading zeros, note 02 > 2. So I bias leading zeros to subtract from number
# NOTE: So I spent like- 2 days writing this function and when running without debug, the 
#       1/3 speedup I was chasing completely disappeared. Sucks but holy shit this thing got so
#       complex. Glad I can use the easy one.
# TODO: So... if I pause iteration of the string for the first index, I'll prob get back the speedups I lost

# TODO: This shouldn't be here, move to file
def pageSuffixSort(pageFilenames:List[str], retPageFn=False) -> List[int]:
    """
    Partially parse each page_number from the filname and group into suffixes.
    Sort those suffixes and return the final value
    """
    
    suffix_dict:Dict[str, List[Tuple[int, str]]] = {} # (suffixTuple, d_idx) -> heap[(idx,pageFn)]
    collidedSuffixPg:Set[Tuple[str, int]] = set() # Suffix is considered unique
    ignoreSuffix:Set[str] = set() # Suffix is considered not-unqiue
    # altSuffix:Dict[str, List[Tuple[int,str]]] = {} # fall-back if suffix wasn't unique
    pausedExecution:Dict[str, int] = {}

    def getDecentSuffix(pageFn:str):
        "Tries to find a suffix that matches* the actual suffix"
        cand_suffixSet = [suffix for suffix in suffix_dict]
        
        cacheDigitEdge = {}
        for idx in range(len(cand_suffixSet)):
            suffix = cand_suffixSet[idx]
            chkLt = len(suffix)
            if chkLt == 0 or len(pageFn) <= len(suffix):  # Outcome doesn't matter
                return None

            if not chkLt in cacheDigitEdge:
                cacheDigitEdge[chkLt] = ( suffix[-1] == pageFn[chkLt-1] and
                    IS_DIGIT(pageFn[chkLt]) )
            
            if not cacheDigitEdge[chkLt]:
                return None

            s_step = int(len(suffix) / (len(suffix) * SUFFIX_PERCENT)) # round down
            valid = True
            for s_idx in range(0, len(suffix), s_step):
                if suffix[s_idx] != pageFn[s_idx]:
                    valid = False
                    break
            
            if valid: # suffix matches by X%
                return suffix

    def calcLeadZeroBias(leadZeroCount:int, pg_num:int):
        if pg_num == 0:
            leadZeroCount = max(0, leadZeroCount-1)
        return 0 if (leadZeroCount == 0) else 1-1/(leadZeroCount+1)

    def invalidateSuffix(suffix):
        ignoreSuffix.add(suffix)
        invalidSuffix = suffix_dict[suffix] 
        del suffix_dict[suffix] # delete invalid suffix

        for inv_pg_num, inv_pageFn in invalidSuffix: # loop through invalid and add alts if possible
            # added = False
            if inv_pageFn in pausedExecution:
                st_lt_idx, curr_digitMode = pausedExecution[inv_pageFn]
                del pausedExecution[inv_pageFn]
                parsePageFN(pageFilename=inv_pageFn, startIdx=st_lt_idx, currDigitMode=curr_digitMode)
            else:
                raise Exception() # Duplicate filenames is the only way this happens

    def addSuffixPage(suffix:str, pg_num:int, pageFn:str):
        if suffix in ignoreSuffix:
            return False
        elif (suffix, pg_num) in collidedSuffixPg:
            invalidateSuffix(suffix)
            return False
        else:
            collidedSuffixPg.add((suffix, pg_num))
            heapq.heappush(suffix_dict.setdefault(suffix, []), (pg_num, pageFn))
            return True

    def parsePageFN(pageFilename:str, startIdx:int=0, currDigitMode:bool=None):
        lt_idx:int = startIdx
        digit_st_idx:int = startIdx
        digitMode:bool = currDigitMode
        if currDigitMode != None:
            lt_idx += 1
        
        checkZeros:bool = True
        leadingZeros:int = 0
        
        while lt_idx < len(pageFilename):
            lt:str = pageFilename[lt_idx]
            lt_is_digit = IS_DIGIT(lt)
            if lt_is_digit and checkZeros:
                # TODO: Add zero bias function numbers
                pass
                # if lt == '0':
                #     leadingZeros += 1
                # else:
                #     checkZeros = False

            if digitMode == None or (digitMode and not lt_is_digit) or (digitMode==False and lt_is_digit):
                if digitMode: # exiting digit mode, add suffix
                    suffix:str = pageFilename[0:digit_st_idx].lower()
                    pg_num:int = int(pageFilename[digit_st_idx:lt_idx])
                    pg_num += calcLeadZeroBias(leadingZeros, pg_num)

                    if addSuffixPage(suffix=suffix, pg_num=pg_num, pageFn=pageFilename): # attempt to add page
                        pausedExecution[pageFilename] = (lt_idx, lt_is_digit)
                        return
                    # else continue loop & searching for page_num
                else: # entering digit mode
                    digit_st_idx = lt_idx
                digitMode = lt_is_digit
            lt_idx += 1
        # TODO: assert this is never False
        addSuffixPage(suffix=pageFilename.lower(), pg_num=-1, pageFn=pageFilename) 

    for pageFn in pageFilenames:
        suffix:str = getDecentSuffix(pageFn) # Attempt to find a suffix match to start
        if suffix:
            parsePageFN(pageFn, len(suffix)-1, currDigitMode=False)
        else:
            parsePageFN(pageFn)

    # Now sort the suffixes
    suffix_sort = [suffix for suffix in suffix_dict]
    suffix_sort.sort()

    returnVal = []
    for suffix in suffix_sort:
        suffixHeap = suffix_dict[suffix]
        retIdxVal = boolDipole(retPageFn)
        while suffixHeap:
            returnVal.append(heapq.heappop(suffixHeap)[retIdxVal])

    return returnVal

def pageFnBreakSort(pageFns:List[str], idxesOnly=False, pageFnOnly=False, keepSuffix=True) -> List[List[Any]]:
    """
    Given a list of pages with similar names, 
        parse all of them and provide a sorted list of broken pages + original indexes
    If idxesOnly == True, return only originalIndexes sorted for pageMapping
    else return the sorted (broken
    """

    idxToData = {int:[], str:[]}

    for idx, pageFn in enumerate(pageFns):
        pageList:List[Any] = pageNameParser(pageFn, keepExt=keepSuffix)
        idxToData[int if isinstance(pageList[0], int) else str].append( (pageList, idx) )

    # Sort string start & int start separately
    idxToData[int].sort()
    idxToData[str].sort()
    retVal = idxToData[int] + idxToData[str]

    if idxesOnly:
        return [tup[1] for tup in retVal]
    if pageFnOnly:
        return [pageFns[tup[1]] for tup in retVal]

    return retVal

def joinAnySeq(seq):
    return ''.join([str(el) for el in seq])

def negativeIndex(negativeIdx:int,  len:int):
    "Negative idx capping, Helper function"
    # NOTE: negativeIdxs loop from -len to -1 so offsetting by 1 before mod
    if -negativeIdx <= len:
        return negativeIdx
    else:
        return -((-(negativeIdx+1)) % len) - 1 


GIGA = 2**30
MEGA = 2**20
KILO = 2**10

def bytesToUnits(bytes:int):
    "Convert bytes to human-readable text"#
    if bytes == None:
        return "?B"

    if bytes > GIGA:
        return f"{bytes/GIGA:.1f}GB"
    elif bytes > MEGA:
        return f"{bytes/MEGA:.1f}MB"
    elif bytes > KILO:
        return f"{bytes/KILO:.1f}KB"
    else:
        return f"{bytes}B"

def msToHUnits(ms:float, decimalPlaces:int=2) -> str:
    "Convert milliseconds to human-readable upscale text"

    ans:float = float(ms)
    unit:str = "ms"

    if ans >= 1_000: # ms to seconds
        ans /= 1_000
        unit = 's'
    
        if ans >= 60:    # s to mins
            ans /= 60
            unit = 'm'

            if ans >= 60:    # mins to hours
                ans /= 60
                unit = 'h'

                if ans >= 24:   # hours to days
                    ans /= 24
                    unit = 'd'

                    if ans >= 7:    # days to weeks
                        ans /= 7
                        unit = 'w'

    return "{ans:.{decimalPlaces}f}{unit}".format(
        ans=ans, decimalPlaces=decimalPlaces, unit=unit)
    # return f"{ans:.2f}{unit}"

def ternaryIfIfElse(cond1:bool, cond2:bool, val1:Any, val2:Any, val3:Any) -> Any:
    """
    Ternary operation for one-line quick checks
    Breaks down to
    if cond1: return val1
    elif cond2: return val2
    else return val 3

    which would normally be cond1 ? (val2 ? con2: val1 ) else val3
        in saner languages, but python is much worse
    """

    if cond1:
        return val1
    elif cond2:
        return val2
    else:
        return val3


def minmax(min_value:int, value:int, max_value:int):
    """
    Return value within min/max
    """
    return min(max(value, min_value), max_value)


def makeTextCharFormat(foreground:QColor, background:QColor):
    "Make a text format"

    newTextCharFormat:QTextCharFormat = QTextCharFormat()
    if foreground:
        newTextCharFormat.setForeground(foreground)
    if background:
        newTextCharFormat.setBackground(background)
    
    return newTextCharFormat

def trunString(string:str, maxLength:int, postpend:str="..."):
    "Truncate a string with ... if longer than maxLength"

    return string if len(string) < maxLength else \
        string[:maxLength] + postpend