# Flow Layout implementation

from PyQt6.QtCore import *
from PyQt6.QtWidgets import QLayout, QWidget, QLayoutItem, QStyle, QSizePolicy
from PyQt6.QtGui import *
from typing import Dict, Tuple, Set, List, Callable, Any
from dds_utils import PerfTimer
import logging
from random import shuffle

class FlowLayout(QLayout):
    "Flow layout with dynamic positioning"

    layoutResized:pyqtSignal = pyqtSignal(int)
    
    def __init__(self, parent:QWidget = None, margin:int = -1, 
        hSpacing:int = -1, vSpacing:int = -1) -> None:
        "Init FlowLayout"
        
        super().__init__(parent)
        
        self.logger = logging.getLogger("FlowLayout")
        self.setContentsMargins(*[margin]*4)
        
        self.layoutCache = {} # Cache of the idx to layoutItem
        self.itemPosCache = {} # Cache of the layout after the item is placed

        self.heightCache = None # Cache of the layout height
        self.cacheDirty = False # dirty cache is 
        
        self.itemList:List[QLayoutItem] = []
        self.m_hSpace:int = hSpacing
        self.m_vSpace:int = vSpacing

    def destroy(self):
        "Destroy the layout and delete all items"
        item:QLayoutItem = self.takeAt(0)
        while item:
            del item
            item = self.takeAt(0)

    def addItem(self, item: QLayoutItem) -> None:
        "Add item to layout"
        return self.itemList.append(item)

    def horizontalSpacing(self) -> int:
        "Returns horizontal spacing for layout"
        if (self.m_hSpace >= 0):
            return self.m_hSpace
        else:
            return self.smartSpacing(QStyle.PixelMetric.PM_LayoutHorizontalSpacing)

    def verticalSpacing(self) -> int:
        "Returns vertical spacing for layout"
        if (self.m_vSpace >= 0):
            return self.m_vSpace
        else:
            return self.smartSpacing(QStyle.PixelMetric.PM_LayoutVerticalSpacing)
    
    def count(self) -> int:
        return len(self.itemList)

    def itemAt(self, idx:int) -> QLayoutItem:
        "Return item at idx"
        if idx < 0 or idx >= len(self.itemList):
            return None # For QList, the default return value for pointer-types is None
        return self.itemList[idx]

    def takeAt(self, idx:int) -> QLayoutItem:
        "Get and remove an item from index"
        item:QLayoutItem = None
        if idx >= 0 and idx < len(self.itemList):
            item = self.itemList.pop(idx) # NOTE: Should do a swap
        return item

    def expandingDirections(self) -> Qt.Orientation:
        "Returns the orientations which the layout can make use of more space than its sizeHint()"
        return Qt.Orientation() # NOTE: I dunno what to return

    def hasHeightForWidth(self) -> bool:
        """
        Returns true if this layout's preferred height depends on its width; 
        otherwise returns false. - QT Docs """
        return False

    def heightForWidth(self, width: int) -> int:
        """
        Widgets whose height depends on width get passed to doLayout
        doLayout uses the arg for the layout rect-> bounds which the items are laid out
        TODO: Caching is highly recommended
        """
        # tupleList = tuple(self.itemList)
        # if self.layoutCache.get(tupleList):
        #     return self.layoutCache.get(tupleList)
        # else:
        #     height:int = self.doLayout(QRect(0, 0, width, 0), testOnly=True)
        #     self.layoutCache[tupleList] = height
        self.logger.log(logging.NOTSET, f"Height for width called {width}")

        if self.heightCache: # NOTE: little to no perf
            return self.heightCache
        height:int = self.doLayout(QRect(0, 0, width, 0), testOnly=True)
        
        return height

    def invalidate(self) -> None:
        self.cacheDirty = True
        super().invalidate()
        # self.logger.info("Cache is now dirty")

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        # if self.currGeometry != rect:
        # self.logger.debug(f"Set geometry calling doLayout {rect.getRect()}")
        # self.logger.info(f"Current list is {[e.widget().isVisible() for e in self.itemList]}")
        self.doLayout(rect, False)
        # self.currGeometry = rect

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        "Minimum size of the layout"
        size:QSize = QSize()
        for item in self.itemList:
            size = size.expandedTo(item.minimumSize())

        margins:QMargins = self.contentsMargins()
        size += QSize(margins.left()+margins.right(),
                        margins.top()+margins.bottom())
        return size



    def doLayout(self, rect:QRect, testOnly:bool) -> int:
        "Sets the spacing and geometry of each item based available space"

        # layoutT:PerfTimer = PerfTimer('layout')
        
        left, top, right, bottom = self.getContentsMargins()
        effectiveRect:QRect = rect.adjusted(+left, +top, -right, -bottom)
        x:int = effectiveRect.x()
        y:int = effectiveRect.y()
        lineHeight:int = 0

        LABEL_SZ_POLICY = QSizePolicy.ControlType.Label
        invisValues:int = 0

        lineBuffer:List[QLayoutItem] = []
        sizeHintArr:List[QSize] = []
        trueIdx:int = -1
        layoutInvalid:bool = False

        def placeWidgetsOnLine(buffer:List[QLayoutItem], setY:int, spaceX:int, initX:int=0):
            availWidth:int = effectiveRect.width()
            totalSize:int = sum([szh.width() for szh in sizeHintArr])
            availSpacing:int = availWidth - totalSize
            it_x:int  = effectiveRect.x() + initX
            stdSpace:int = availSpacing / (len(buffer)*2) if availSpacing/availWidth < 0.5 else spaceX

            for idx, item in enumerate(buffer):
                it_x += stdSpace
                item.setGeometry(QRect(QPoint(int(it_x), setY), sizeHintArr[idx]))
                it_x += sizeHintArr[idx].width()
                it_x += stdSpace
        
        # Spacing constants
        spaceX:int = self.horizontalSpacing()
        spaceY:int = self.verticalSpacing()

        for item in self.itemList:
            wid:QWidget = item.widget()
            if wid.isHidden():
                invisValues += 1
                continue

            # Cache improvement drops the layout time by 25%
            # TODO: By doing a backtrack, I can keep the cache performance but keep the weighted justify

            # trueIdx += 1 # if layoutInvalid, calc anyways
            # if self.layoutCache.get(trueIdx, None) == wid and not layoutInvalid:
            #     x, y, lineHeight = self.itemPosCache[trueIdx]
            #     continue # Do nothing, the wid is in its last known spot
            # layoutInvalid = True
            # self.layoutCache[trueIdx] = wid

            if spaceX == -1:
                spaceX = wid.style().layoutSpacing(
                    LABEL_SZ_POLICY, LABEL_SZ_POLICY, Qt.Orientation.Horizontal)
            if spaceY == -1:
                spaceY = wid.style().layoutSpacing(
                    LABEL_SZ_POLICY, LABEL_SZ_POLICY, Qt.Orientation.Vertical)
            
            curr_szHt = item.sizeHint()
            nextX:int = x + curr_szHt.width() + spaceX
            if (nextX - spaceX > effectiveRect.right() and lineHeight > 0): 
                
                placeWidgetsOnLine(lineBuffer, y, spaceX) # place items down
                lineBuffer.clear()
                sizeHintArr.clear()

                # go to next line
                x = effectiveRect.x()
                y = y + lineHeight + spaceY
                nextX = x + curr_szHt.width() + spaceX
                lineHeight = 0

            if (not testOnly):
                lineBuffer.append(item)
                sizeHintArr.append(curr_szHt)
                # item.setGeometry(QRect(QPoint(-10_000, -10_000), curr_szHt) ) # temp move offscreen
                # item.setGeometry(QRect(QPoint(x, y), curr_szHt))
            
            x = nextX
            lineHeight = max(lineHeight, curr_szHt.height())
            # self.itemPosCache[trueIdx] = (x, y, lineHeight)

        placeWidgetsOnLine(lineBuffer, y, spaceX)
        # self.logger.info(f'Invis is {invisValues}')
        self.layoutResized.emit((y + lineHeight - rect.y() + bottom))
        # self.logger.debug(f"Layout took {layoutT.readStr()} test={testOnly}")
        
        finalHeight:int = y + lineHeight - rect.y() + bottom
        self.heightCache = finalHeight
        return finalHeight

    def smartSpacing(self, pm:QStyle.PixelMetric) -> int:
        parent:QObject = self.parent()
        if not parent:
            return -1
        elif parent.isWidgetType():
            parentWdg:QWidget = parent # Pretend Im casting :)
            return parentWdg.style().pixelMetric(pm, None, parentWdg)
        else:
            parentLayout:QLayout = parent
            return parentLayout.spacing()

    def shuffleContents(self):
        "Shuffle contents, then re-do layout"

        shuffle(self.itemList)
        self.update()
        # TODO: Do I need to emit a signal here?

    def sortContents(self, sortLambda:Callable[[QLayoutItem], Any]):
        "Sort contents using callable as sort function"

        self.itemList.sort(key=sortLambda)
        self.update()

    def setHiddenFlag(cmPanel:QWidget, setFlag:bool):
        cmPanel.setHidden(setFlag)