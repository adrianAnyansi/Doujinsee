# UI Modules (display/visual)

import logging
from math import ceil
from PyQt6.QtWidgets import QLabel, QGridLayout, QFrame, QScrollArea, QStackedWidget, QSizePolicy
from PyQt6.QtGui import QImage, QPixmap, QShortcut, QKeySequence, QKeyEvent, QAction, QMouseEvent, QResizeEvent
from PyQt6.QtCore import QRect, Qt, pyqtSignal, pyqtSlot

from typing import Iterator, List, Tuple
from functools import reduce, partial
from itertools import accumulate

from DatabaseModules import ComicFile
from dds_utils import Image_Framing, LLNode

class ComicPanel(QFrame):
    """
    Displays a comic/volume in the library. 
    Displays a cover page and icons to give info about it.
    Can be clicked to reveal more details
    Can be double-clicked to open the comic as a new tab.
    """
    PAGE_ICON_RADIUS = 32
    # TODO: Perform certain tranformations on super tall/wide pictures*
    COVER_PAGE_V_WIDTH = 159
    COVER_PAGE_H_HEIGHT = 224 # Center image within this box
    # TODO: formalize right column width
    RIGHT_SIDE_WIDTH = 35
    COVER_PAGE_H_WIDTH = COVER_PAGE_V_WIDTH * 2 + RIGHT_SIDE_WIDTH # cover + right_icons + spacing + cover. So gotta pass that info

    BOTTOM_HEIGHT = 25

    # Signals are declared as class variables but used as instances
    openComicSignal = pyqtSignal(ComicFile, name="open_comic_signal")
    editComicDetailsSignal = pyqtSignal(ComicFile, name="edit_comic_details_signal")

    # Required global reference to the Main Window
    MAIN_WINDOW_REF = None

    def __init__(self, ref:str, qimage:QImage, page_num:int, title:str, rank:int=1):
        super().__init__()
        
        # Set cover_image
        # self.ref = image_url
        self.ref = ref
        # self.image = QImage(image_url)
        self.image = qimage
        self.imageLabel = QLabel()
        image_sz = self.image.size()
        ratio = image_sz.width() / image_sz.height()
        
        self.titleLabel = QLabel(f"{title}")
        self.gridLayout = QGridLayout()
        self.gridLayout.setHorizontalSpacing(2)
        horizontalOffset = self.gridLayout.horizontalSpacing() + ComicPanel.RIGHT_SIDE_WIDTH
        # horizontalOffset = 0
        self.verticalPanel = ratio < 1.2 # Square is treated as vertical
        self.sqaurePanel = ratio < 1.2 and ratio > 0.9 # NOTE: Formalize

        if self.verticalPanel: # vertical cover
            self.imageLabel.setFixedSize(ComicPanel.COVER_PAGE_V_WIDTH, ComicPanel.COVER_PAGE_H_HEIGHT) 
            self.titleLabel.setMaximumWidth(ComicPanel.COVER_PAGE_V_WIDTH + horizontalOffset)
        else: # if width is larger
            self.imageLabel.setMaximumWidth(int(ratio*ComicPanel.COVER_PAGE_H_HEIGHT)) 
            self.titleLabel.setMaximumWidth(int(ratio*ComicPanel.COVER_PAGE_H_HEIGHT) + horizontalOffset)
        
        # NOTE: Smooth transform is slower but looks much worse for detailed images
        self.imageLabel.setPixmap(QPixmap.fromImage(self.image
            .scaledToWidth(self.imageLabel.width(),
            Qt.TransformationMode.SmoothTransformation)))
        
        self.imageLabel.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter) # NOTE: Maybe center based on vertical/horiz
        self.imageLabel.setStyleSheet("QLabel { background-color: red}")

        # Page Num
        # TODO: Circular backgrounds requires styling, or SVG idk
        self.pageNumLabel = QLabel(f"{page_num}")
        self.pageNumLabel.setMaximumWidth(ComicPanel.RIGHT_SIDE_WIDTH)
        self.pageNumLabel.setStyleSheet("QLabel { background-color: green; color: snow; font-weight: 800; padding:2px}")
        # TODO: Background & font colour styling

        # Ranking
        # TODO: Create images to use here

        # Title
        # self.titleLabel = QLabel(f"{title}")
        self.titleLabel.setStyleSheet("QLabel { background-color: blue; color: white}")

        self.setStyleSheet("QFrame.focused {background-color: yellow}")

        # arrange using a gridlayout with stretch on first row
        self.gridLayout.setRowStretch(0,1)
        # Row, col, rowspan, colspan
        self.gridLayout.addWidget(self.imageLabel, 0, 0, 4, 1)
        self.gridLayout.addWidget(self.pageNumLabel, 2, 1, Qt.AlignmentFlag.AlignCenter)
        self.gridLayout.addWidget(self.titleLabel, 4, 0, 1, 2, Qt.AlignmentFlag.AlignCenter)

        self.titleLabel.setToolTip(f"{title}")
        self.setMouseTracking(True)
        self.setLayout(self.gridLayout)

        self.openComicSignal.connect(ComicPanel.MAIN_WINDOW_REF.openComicFile) # NOTE: Figure out better way

    def enterEvent(self, event:QMouseEvent) -> None:
        self.setStyleSheet("QFrame {background-color: #555}")

    def leaveEvent(self, event) -> None:
        self.setStyleSheet("")

    def mouseDoubleClickEvent(self, event):
        print(f"Double-click occurred on img {self.ref}")
        self.openComicSignal.emit(self.ref)

    def mousePressEvent(self, event):
        print(f"Click occurred on img {self.ref}")


class ComicReader(QScrollArea):
    """
    This is the main reader for comics/pictures. It takes up the 100% parent width and has 
    different display options.
    
    See implementation notes 
    """

    PAGE_MAX_WIDTH = 1280

    def __init__(self, comicFileList:Tuple[ComicFile], title:str=None, initialPageNum=0):
        super().__init__()

        self.logger = logging.getLogger(__name__)
        self.logger.debug(f"Displaying {title}")
        # Pages stacked on each other
        self.comicFileList = comicFileList

        self.stackPagesWidget = QStackedWidget()        
        self.preloadPageCount = ComicFile.PREFETCH_DEFAULT
        self.pageWidgets = LLNode.CreateLinkedList([QLabel() for page in range(self.preloadPageCount)], circular=True) # list of pages
        
        self.currPageIdx = initialPageNum # current displayed page
        self.pageLookUp = list(accumulate([comicFile.pageCount for comicFile in comicFileList], initial=-1))[1:] # Gotta remove the -1
        self.pageCount = reduce(lambda a,b: a+b, [cf.pageCount for cf in comicFileList], 0)
        self.pagePreloadCount = ComicFile.PREFETCH_DEFAULT

        self.currPageWidget:LLNode = self.pageWidgets[0]
        self.imgRatio = 1

        # NOTE: need custom logic for edge cases, 0 & pageCount
        pageRange = self.getPageRange()
        imgSizeList = []
        # self.logger.debug(f"PageRange {list(pageRange)}")
        for page_idx in pageRange:
            qimg = self.getComicFileByPage(page_idx).getPage(page_idx, noPrefetch=False)
            # TODO: Since you're likely to open a tab then switch to it THEN read, might wanna prefetch on a thread
            self.currPageWidget.val.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            self.stackPagesWidget.addWidget(self.currPageWidget.val)
            imgSizeList.append((qimg.width(), qimg.height()))
            self.resizePage(self.currPageWidget.val, qimg) # Scale based on resize factors
            self.currPageWidget = self.currPageWidget[1] # Move forward by 1
        
        self.logger.debug(f"Loaded {list(pageRange)} over widgets")
        self.logger.debug(f"img sizes is {imgSizeList}")
        # Correct to the right index
        self.currPageWidget = self.currPageWidget[initialPageNum - pageRange[0]] # Go to offset
        self.logger.debug(f"Correct from idx {pageRange[0]} back by {initialPageNum - pageRange[0]}")

        # NOTE: Handle width resizing in the mainWindow class, not here   
        self.setWidget(self.stackPagesWidget)
        # self.stackPagesWidget.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.stackPagesWidget.setStyleSheet('QStackedWidget {background-color: blue}')

        # TODO: Turn off auto-complete (note forgot why I typed this)
        self.nextPageAction = QAction(self)
        self.nextPageAction.setShortcuts([Qt.Key.Key_L, Qt.Key.Key_Period])
        self.nextPageAction.triggered.connect(partial(self.changePage, forwards=True))

        self.prevPageAction = QAction(self)
        self.prevPageAction.setShortcuts([Qt.Key.Key_Comma])
        self.prevPageAction.triggered.connect(partial(self.changePage, forwards=False))
        
        # TODO: 0 goes to start, support going to a particular idx
        # self.goToStart = QAction(self)
        # self.goToStart.setShortcuts([Qt.Key.Key_0])
        # self.goToStart.triggered.connect(partial(self.changePage, forwards=False))

        self.addActions([self.nextPageAction, self.prevPageAction])
        
        
    def resizeEvent(self, re:QResizeEvent) -> None:
        """
        This event is triggered when scrollarea is added or when centerWindow is changed
        ScrollArea is resized by the TabWidget resize, this resizes the images
        """
        self.logger.debug("Comic reader internal resize")
        # Since the scrollarea got resized, resize the stacked widget width
        # self.stackPagesWidget.setFixedWidth(re.size().width())

        pageRange = self.getPageRange()
        for idx in range(len(self.pageWidgets)):
            qlabel = self.pageWidgets[idx].val
            page_idx = pageRange[idx]
            qimg = self.getComicFileByPage(page_idx).getPage(page_idx) 

            # TODO: Figure out what pages to pull and how to update this without refreshing like 30 tabs at once
            self.resizePage(qlabel, qimg)

    # def keyPressEvent(self, event:QKeyEvent):
    #     "Key handler"
    #     print(f"Recieved event {event}")

    # NOTE: Formalize resizing when the page is edited

    def resizePage(self, qlabel:QLabel, qimg:QImage):
        """
        Called when image is loaded & displayed.  (and on RESIZE (but maybe scale image instead of redrawing?))
        If the image is vertical or square, make QImage max width the current viewbox. (image is already centered)
        If horizontal, allow image to scale horizontally relative to previous img ratio
        """
        img_ratio = qimg.width() / qimg.height()
        # self.stackPagesWidget is parentWidget
        stackedPageWidget = qlabel.parentWidget() 
        self.logger.debug(f"ComicReader Page resize: {img_ratio}, {stackedPageWidget.objectName()} @ {stackedPageWidget.size()}")

        if img_ratio < Image_Framing.SQUARE:
            width = stackedPageWidget.width() # NOTE: Remove scrollbar width
            qlabel.setFixedWidth(width)
            qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)))
            height = width / img_ratio
            stackedPageWidget.setFixedHeight(height)
            qlabel.setMaximumHeight(height)
        else:
            height = stackedPageWidget.height() # NOTE: Check if we have cached ratio, else do this
            qlabel.setFixedHeight(height)
            qlabel.setMaximumWidth(9999)
            qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToHeight(height, Qt.TransformationMode.SmoothTransformation)))


    def changePage(self, forwards=True):
        """
        Visually change pages while preloading the next page
        """

        dir = 1 if forwards else -1
        displayPageIdx = self.currPageIdx + dir
        self.logger.debug(f"Change page: {self.currPageIdx} {'->' if forwards else '<-'} {displayPageIdx}. ")

        if displayPageIdx < 0 or displayPageIdx >= self.pageCount:
            self.logger.debug(f"Page out of range")
            return
        
        # Logic: show widget in move direction
        self.currPageWidget = self.currPageWidget[dir]
        self.stackPagesWidget.setCurrentWidget(self.currPageWidget.val)
        self.verticalScrollBar().setValue(0) # reset to top

        # Change page number
        self.currPageIdx += dir
        # Preload is an odd number, n-1/2
        preloadOffset = dir*((self.preloadPageCount-1)//2)
        preloadPageIdx = self.currPageIdx + dir*((self.preloadPageCount-1)//2) # keep following the same dir
        
        # NOTE: Preload next widget in the opposite that been shown
        if preloadPageIdx >= 0 and preloadPageIdx < self.pageCount:
            self.logger.debug(f"Preloading page {preloadPageIdx}")
            lastPageWidget = self.currPageWidget[preloadOffset]
            qimg = self.getComicFileByPage(preloadPageIdx).getPage(preloadPageIdx, noPrefetch=False)
            self.resizePage(lastPageWidget.val, qimg)
        else: # TODO: Better logic
            self.logger.debug("Out of range, no preload")

    def _getComicFileIdx(self, page_idx) -> int:
        cf_idx = 0
        while cf_idx < len(self.pageLookUp) and page_idx > self.pageLookUp[cf_idx]:
            cf_idx += 1

        return cf_idx

    def getComicFileByPage(self, page_idx) -> ComicFile:
        """
        Return the ComicFile containing this page
        """
        cf_idx = self._getComicFileIdx(page_idx)
        return self.comicFileList[cf_idx]

    def getPage(self, page_idx) -> QImage:
        "Get page. Assume page is preloaded for now"

        cf_idx = self._getComicFileIdx(page_idx)
        # TODO: Need to reference the Comic instead of raw page lookup
        #       Since the page_idx might not line-up with Comic order/offset
        #       Or have Comic overload the getPage
        pageOffset = 0 if cf_idx == 0 else self.pageLookUp[cf_idx-1]
        return self.comicFileList[cf_idx].getPage(page_idx - pageOffset)


    def getPageRange(self, currPageIdx=None) -> Iterator:
        """
        Helper function to return a generator for the current page display range
        """

        currPageIdx = self.currPageIdx if not currPageIdx else currPageIdx

        if currPageIdx - self.pagePreloadCount <= 0:
            return range(0, self.pagePreloadCount)
        elif currPageIdx + self.pagePreloadCount > self.pageCount:
            return range(self.pageCount - self.pagePreloadCount, self.pageCount)
        else:
            return range(currPageIdx, self.currPageIdx + self.pagePreloadCount)