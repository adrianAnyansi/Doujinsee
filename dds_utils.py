from typing import Iterable, Tuple
import logging

utilLogger = logging.getLogger(__name__)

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
            