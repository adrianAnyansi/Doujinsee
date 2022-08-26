from typing import Iterable, Tuple
import logging

utilLogger = logging.getLogger(__name__)

class ComicLanguageEnum(object):
    ENGLISH = 0
    JAPANESE = 1

class PageTypes(object):
    COVER = 0
    FILLER = 1
    STORY = 2
    SPREAD = 3
    BACK = 4

class Image_Framing(object):
    VERTICAL = 0.8
    SQUARE = 1.4
    HORIZONTAL = 2

class File_Formats(object):
    UNKNOWN = None

    WEBP = 'webp'
    PNG = 'png'
    JPG = 'jpg'
    JPEG = 'jpeg'

    BMP = 'bmp' # Dont use this actually, its here for completeness
    SVG = 'svg' # Dont use this either, best used for icons

    IMAGE_SET = set([WEBP, PNG, JPG, JPEG])

    GIF = 'gif'
    MP4 = 'mp4'

    MOVIE_SET = set([GIF, MP4])

    ZIP = 'zip'
    RAR = 'rar'
    _7ZIP = '7z'

    ARCHIVE_SET = set([ZIP, RAR, _7ZIP])

def getFileExtension(file_name:str, throwError=True):
    period_pos = file_name.rfind('.')

    if period_pos == -1:
        if throwError:
            # TODO: Throw better error
            raise Exception(f"No file extension was found in {file_name}")
        return None
    else:
        return file_name[period_pos+1:].lower()

class Bracket_Type(object):
    SQUARE = '['
    SQUARE_CLOSE = ']'
    SQUARE_DOUBLE = '[]'
    ROUND = '('
    ROUND_CLOSE = ')'
    ROUND_DOUBLE = '()'
    ALL = [SQUARE, SQUARE_CLOSE, ROUND, ROUND_CLOSE] # NOTE: Break this
    CLOSING = [ROUND_CLOSE, SQUARE_CLOSE]

def GetBracketString(str, bracketType):
    idx = Bracket_Type.ALL.find(bracketType)
    if idx == -1:
        raise Exception("invalid Bracket Type was received")
    # TODO: finish this maybe?
    
# See https://ehwiki.org/wiki/Renaming for details

def parseDoujinshiFileName(filename:str):
    "Takes comic filename and best-fit them into the e-hentai.org format"

    comic_details = {
        "title": "",
        "artist": "",
        "group": "",
        "location": "",
        "parody": ""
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
    if filename[bracket_pt] not in Bracket_Type.ALL: # If no other brackets, title until the period (if exists)
        period_pt = filename.rfind('.', track_pt)
        if period_pt == -1: period_pt = len(filename) # before last period or end of string
        comic_details["title"] = filename[track_pt:period_pt]
        return comic_details
    
    comic_details["title"] = filename[track_pt:bracket_pt]
    track_pt = bracket_pt
    # NOTE: Early out if at end?
    
    # NOTE: Ignore (complete), (uncensored)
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
    comic_details["title"] = comic_details["title"].replace("_", " ")
    for attr in ["title", "location", "artist", "group", "parody"]:
        comic_details[attr] = comic_details[attr].strip()

    comic_details["artistList"] = comic_details["artist"].split(",")
    comic_details["groupList"] = comic_details["group"].split(",")
    comic_details["parodyList"] = comic_details["parody"].split(",")
    # NOTE: collapse spaces

    return comic_details




def getTilNextBracket(string, start_pointer):
    """
    Advance pointer until a bracket/end of string is reached
    Return bracket_pt (or end of string)
    """
    last_idx = len(string) - 1
    while start_pointer < last_idx and string[start_pointer] not in Bracket_Type.ALL:
        start_pointer += 1
    
    return start_pointer

def skipSpaces(string, start_pointer):
    "Continue advancing pointer until non-space character or last index"
    SPACE = ' '
    last_idx = len(string) - 1
    while start_pointer < last_idx and string[start_pointer] == SPACE:
        start_pointer += 1
    return start_pointer
        

def CreateLinkedList(iterable:Iterable, circular=False) -> "LLNode":
    return LLNode.CreateLinkedList(iterable, circular)

class LLNode(object):
    """
    Single Linked List (Node). 
    """

    def CreateLinkedList(iterable:Iterable, circular=False) -> "LLNode":
        head = None
        lastNode = None

        for val in reversed(iterable):
            head = LLNode(val, head)
            if not lastNode:
                lastNode = head
        
        if circular:
            lastNode.next = head
        
        return head

    def __init__(self, value, next=None):
        self.val = value
        self.next = next
    
    def transverseN(self, steps) -> "LLNode":
        "Take N steps from current node. Negative numbers return self"
        # node = self
        # while steps > 0 and node.next:
        #     node = node.next
        #     steps -= 1
        nodeIter = LLNodeIterator(self, True)
        node = next(nodeIter)
        for i in range(steps):
            node = next(nodeIter)
        return node

    def transReverseN(self, steps) -> "LLNode":
        """
        Get N nodes from end. 
        0 is the looping/None node 
        -1 is the previous Node...

        steps > 0 is undefined behaviour
        """

        # create a stack and use list reading
        # queue = [self]
        # visited = set([self])
        # node = self.next

        # while node and node not in visited:
        #     visited.add(node)
        #     queue.append(node)
        #     node = node.next

        queue = [node for node in LLNodeIterator(self)]
        return queue[steps]

    def __getitem__(self, num) -> "LLNode":
        if num < 0:
            return self.transReverseN(num)
        else:
            return self.transverseN(num)

    # TODO: Prevent set/del item from working

    def __len__(self):
        "Get linked list length"

        utilLogger.debug("LLNode len called")
        # len = 1
        # node = self
        # while node.next:
        #     len += 1
        #     node = node.next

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
        # node:LLNode = self.next
        # valList = [self.val]
        # visited = set([self])
        circularFlag = ""

        nodeIter = iter(self)
        valList = [node.val for node in nodeIter]

        if valList[-1].next:
            # circular list
            valList.append(f"{valList[-1].next.val}*")

        return "->".join([str(val) for val in valList])

    def __repr__(self) -> str:
        """
        NOTE: Do not return what this links to
        """
        # node:LLNode = self.next
        # valList = [self.val]
        # visited = set([self])

        # while node:
        #     if node not in visited:
        #         visited.add(node)
        #         valList.append(node.val)
        #         node = node.next
        #     else:
        #         valList.append(f"{node.val}*")
        #         break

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
            