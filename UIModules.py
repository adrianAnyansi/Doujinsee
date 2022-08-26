# UI Modules (display/visual)

import logging
from math import ceil
from re import I
from tkinter import Image
from PyQt6.QtWidgets import QLabel, QGridLayout, QFrame, QScrollArea, QStackedWidget, QSizePolicy, QApplication
from PyQt6.QtGui import QImage, QPixmap, QShortcut, QKeySequence, QKeyEvent, QAction, QMouseEvent, QResizeEvent
from PyQt6.QtCore import QRect, Qt, pyqtSignal, pyqtSlot

from typing import Iterator, List, Tuple
from functools import reduce, partial
from itertools import accumulate

from DatabaseModules import ComicFile, ComicReadable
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

    classLogger = logging.getLogger("ComicPanel")

    # Signals are declared as class variables but used as instances
    openComicSignal = pyqtSignal(ComicFile, name="open_comic_signal")
    editComicDetailsSignal = pyqtSignal(ComicFile, name="edit_comic_details_signal")

    # Required global reference to the Main Window
    MAIN_WINDOW_REF = None

    def __init__(self, readable:ComicReadable):
        """
        New init that creates a blank image BG & displays other info
        """
        super().__init__()

        self.readable = readable # details included in readable
        # self.details = details

        self.gridLayout = QGridLayout()
        self.gridLayout.setHorizontalSpacing(2)
        horizontalOffset = self.gridLayout.horizontalSpacing() + ComicPanel.RIGHT_SIDE_WIDTH

        self.imageLabel = QLabel()
        # set up imageLabel later, for now set to default vertical size
        # self.imageLabel.setFixedSize(ComicPanel.COVER_PAGE_V_WIDTH, ComicPanel.COVER_PAGE_H_HEIGHT)
        self.imageLabel.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter) # NOTE: Maybe center based on vertical/horiz
        self.imageLabel.setStyleSheet("QLabel { background-color: lightgray }")

        # Set title to max width
        self.titleLabel = QLabel(readable.details.title)
        self.titleLabel.setMaximumWidth(ComicPanel.COVER_PAGE_V_WIDTH + horizontalOffset)
        self.titleLabel.setStyleSheet("QLabel { background-color: blue; color: white}")

        self.resizeImgAndTitle(Image_Framing.VERTICAL)

        self.pageNumLabel = QLabel(str(self.readable.pageCount))
        self.pageNumLabel.setFixedWidth(ComicPanel.RIGHT_SIDE_WIDTH)
        self.pageNumLabel.setStyleSheet("QLabel { background-color: green; color: snow; font-weight: 800; padding:2px}")

        # TODO: Ranking, Overlays, etc

        self.gridLayout.setRowStretch(0,1) # Allow row 0 to stretch for image size
        # Row, col, rowspan, colspan
        self.gridLayout.addWidget(self.imageLabel, 0, 0, 4, 1)
        self.gridLayout.addWidget(self.pageNumLabel, 2, 1, Qt.AlignmentFlag.AlignCenter)
        self.gridLayout.addWidget(self.titleLabel, 4, 0, 1, 2, Qt.AlignmentFlag.AlignCenter)

        self.titleLabel.setToolTip(readable.details.title)
        self.setMouseTracking(True)
        self.setLayout(self.gridLayout)

        self.openComicSignal.connect(ComicPanel.MAIN_WINDOW_REF.openComicFile) # NOTE: Figure out better way
        self.imageLabel.update()

    def showImage(self, page_idx):
        """Update image Label with current image index"""
        qimg:QImage = self.readable.getPage(page_idx, cacheOnly=True) # NOTE: Assuming that page is already in cache
        
        self.classLogger.debug(f"Showing image {page_idx} from readable {self.readable}")

        image_sz = qimg.size()
        if image_sz.height() == 0:
            self.classLogger.warning(f"Image not found/retrieved from {self.readable}")
            return
            # raise Exception("Image not found/retrieved")

        # Assuming imageLabel is scaled correctly, just fill the size
        self.imageLabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(self.imageLabel.width(),
                Qt.TransformationMode.SmoothTransformation)))
        
        self.imageLabel.update()

    def resizeImgAndTitle(self, ratio:int):
        "Resize image and corresponding title bit"
        # Add super vertical* to if-else
        if ratio < Image_Framing.HORIZONTAL:
            self.imageLabel.setFixedSize(ComicPanel.COVER_PAGE_V_WIDTH, ComicPanel.COVER_PAGE_H_HEIGHT)
            self.titleLabel.setMaximumWidth(ComicPanel.COVER_PAGE_V_WIDTH + self.gridLayout.horizontalSpacing() + ComicPanel.RIGHT_SIDE_WIDTH)
        elif ratio > Image_Framing.HORIZONTAL:
            img_width = ratio * ComicPanel.COVER_PAGE_H_HEIGHT
            self.imageLabel.setFixedSize(img_width, ComicPanel.COVER_PAGE_H_HEIGHT)
            self.titleLabel.setMaximumWidth(img_width + self.gridLayout.horizontalSpacing() + ComicPanel.RIGHT_SIDE_WIDTH)

    def old_init(self, ref:str, qimage:QImage, page_num:int, title:str, rank:int=1):
        super().__init__()
        
        # Set cover_image
        # self.ref = image_url
        self.ref = ref
        # self.image = QImage(image_url)
        self.image = qimage
        self.imageLabel = QLabel()
        image_sz = self.image.size()
        if image_sz.height() == 0:
            raise Exception("Image not found")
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
        self.classLogger.debug(f"Double-click occurred on img {self.readable}")
        self.openComicSignal.emit(self.ref) # TODO: Fix this btw

    def mousePressEvent(self, event):
        pass
        # self.classLogger.debug(f"Click occurred on img {self.ref}")


class ComicReader(QScrollArea):
    """
    This is the main reader for comics/pictures. It takes up the 100% parent width and has 
    different display options.
    
    See implementation notes 
    """

    PAGE_MAX_WIDTH = 1280

    def __init__(self, inputSize, comicFileList:Tuple[ComicFile], title:str=None, initialPageIdx=0, prefetchAmount=ComicFile.PREFETCH_DEFAULT):
        super().__init__()

        self.logger = logging.getLogger(__name__)
        self.logger.debug(f"ComicReader displaying {title}")
        
        if isinstance(comicFileList, ComicFile):
            comicFileList = tuple(comicFileList) # Dont pass single comicbooks btw
        self.comicFileList = comicFileList

        self.prefetchPageCount = (prefetchAmount // 2)*2 + ((prefetchAmount+1) % 2) # a lot of logic for a rounded down number
        [comicFile.setPrefetch(self.prefetchPageCount) for comicFile in comicFileList]
        self.currPageIdx = initialPageIdx # current displayed page
        self.pageLookUp = list(accumulate([comicFile.pageCount for comicFile in comicFileList], initial=-1))[1:] # Gotta remove the -1
        self.pageCount = reduce(lambda a,b: a+b, [cf.pageCount for cf in comicFileList], 0)

        self.imgRatio = 1
        self.imgSizeList = []
        pageRange = self.getPageRange()
        # self.logger.debug(f"PageRange {list(pageRange)}")

        self.stackPagesWidget = QStackedWidget()
        self.pageWidgets = LLNode.CreateLinkedList([QLabel() for page in range(self.prefetchPageCount)], circular=True) # list of pages
        self.currPageWidget:LLNode = self.pageWidgets[0]
        self.resize(inputSize) # resize early so resize doesnt happen on tabOpen. However this relies on other tabs for size.

        for page_idx in pageRange:
            qimg = self.getPageFromVolume(page_idx)
            # TODO: Since you're likely to open a tab then switch to it THEN read, might wanna prefetch on a thread
            # NOTE: ComicReader almost never prefetches in the same call. so helper func doesnt prefetch by default
            self.currPageWidget.val.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            # self.currPageWidget.val.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.MinimumExpanding)
            self.stackPagesWidget.addWidget(self.currPageWidget.val)
            self.imgSizeList.append((qimg.width(), qimg.height()))
            self.logger.debug(f"page_idx {page_idx}, initialPageIdx {initialPageIdx}")
            self.resizePage(self.currPageWidget.val, qimg, resizeFlag=(page_idx == initialPageIdx)) # Scale based on resize factors
            self.currPageWidget = self.currPageWidget[1] # Move forward by 1
            QApplication.processEvents() 
            # NOTE: Return when first page is loaded
        
        self.logger.debug(f"Loaded {list(pageRange)} over widgets")
        self.logger.debug(f"img sizes is {self.imgSizeList}")
        # Correct to the right index
        self.currPageWidget = self.currPageWidget[initialPageIdx - pageRange[0]] # Go to offset
        self.logger.debug(f"Correct from idx {pageRange[0]} back by {initialPageIdx - pageRange[0]}")

        # NOTE: Handle width resizing in the mainWindow class, not here   
        self.setWidget(self.stackPagesWidget)
        # self.stackPagesWidget.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.stackPagesWidget.setStyleSheet('QStackedWidget {background-color: blue}')
        
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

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
        self.logger.debug("Comic Reader internal resize")
        # Automatically the scrollarea will resize to the max width/height of the parent tabWidget
        # But the stackedWidget/pages will not. 
        # So resize page to scrollarea THEN resize stackedWidget to fit scrollarea

        # FIXME: If done fast, QT will try and resize images when the reference has expired. So do not do this

        # Resize all pages to fit the new width from scrollarea
        pageRange = self.getPageRange()
        self.logger.debug(f"SA RESIZE: RANGE {pageRange} currIdx {self.currPageIdx}")
        for idx in range(len(self.pageWidgets)):
            page_idx = pageRange[idx] # NOTE: Page range does not line up with pageWidgets
            # if page_idx != self.currPageIdx:
            #     continue

            idx_offset_from_curr = pageRange[idx] - self.currPageIdx # Line up page range with currPage
            qlabel = self.currPageWidget[idx_offset_from_curr].val
            qimg = self.getPageFromVolume(page_idx)
            self.logger.debug(f"From SA resize: Resize idx {idx} page_idx {page_idx} into {idx_offset_from_curr}")

            # TODO: Figure out what pages to pull and how to update this without refreshing like 30 tabs at once
            resizeStackedWidgetFlag = self.pageWidgets[idx] == self.currPageWidget
            if resizeStackedWidgetFlag:
                self.resizePage(qlabel, qimg, resizeFlag=resizeStackedWidgetFlag) # NOTE: Resize the pixmap instead?
            QApplication.processEvents()

    # def keyPressEvent(self, event:QKeyEvent):
    #     "Key handler"
    #     print(f"Recieved event {event}")

    # NOTE: Formalize resizing when the page is edited

    def resizePage(self, qlabel:QLabel, qimg:QImage, resizeFlag=False):
        """
        Called when image is loaded & displayed.  (and on RESIZE (but maybe scale image instead of redrawing?))
        If the image is vertical or square, make QImage max width the current viewbox. (image is already centered)
        If horizontal, allow image to scale horizontally relative to previous img ratio
        """
        img_ratio = qimg.width() / qimg.height()
        scrollAreaSize = self.size()
        stackedPageWidget = qlabel.parentWidget() # self.stackPagesWidget is parentWidget
        self.logger.debug(f"ComicReader Page resize: {img_ratio}, container:{stackedPageWidget.size()}, SA size:{scrollAreaSize}")

        if img_ratio < Image_Framing.SQUARE:
            width = scrollAreaSize.width() # Remove scrollbar width
            qlabel.setFixedWidth(width)
            qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)))
            height = width / img_ratio
            qlabel.setFixedHeight(height)

            if resizeFlag:
                self.logger.debug(f"Resizing the stackedWidget")
                self.resizeStackedWidget(height=True, width=True)
        else:
            self.logger.info("HORIZONTAL NOT IMPLEMENTED")
            pass
            # height = stackedPageWidget.height() # NOTE: Check if we have cached ratio, else do this
            # qlabel.setFixedHeight(height)
            # qlabel.setMaximumWidth(9999)
            # qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToHeight(height, Qt.TransformationMode.SmoothTransformation)))


    def changePage(self, forwards=True):
        """
        Visually change pages while preloading the next page
        """

        dir = 1 if forwards else -1
        displayPageIdx = self.currPageIdx + dir

        if displayPageIdx < 0 or displayPageIdx >= self.pageCount:
            self.logger.debug(f"Page {displayPageIdx} out of range")
            return
        else:
            self.logger.debug(f"Change page: {self.currPageIdx} {'->' if forwards else '-<'} {displayPageIdx}. ")
        
        self.currPageWidget = self.currPageWidget[dir]
        self.currPageIdx += dir # Change page number
        self.stackPagesWidget.setCurrentWidget(self.currPageWidget.val) # Set current widget to new page
        self.resizeStackedWidget(height=True, width=True)
        self.verticalScrollBar().setValue(0) # reset to top of page
        QApplication.processEvents() # display page before continuing

        # Preload and resize next page in that direction, odd number so use n-1/2 in same direction
        preloadOffset = dir*((self.prefetchPageCount-1)//2)
        preloadPageIdx = self.currPageIdx + preloadOffset
        
        if preloadPageIdx >= 0 and preloadPageIdx < self.pageCount:
            self.logger.debug(f"Preloading page {preloadPageIdx}")
            lastPageWidget = self.currPageWidget[preloadOffset]
            qimg = self.getPageFromVolume(preloadPageIdx)
            self.resizePage(lastPageWidget.val, qimg, resizeFlag=False)
        else: # NOTE: Better logic for the UI
            self.logger.debug("Out of range, no preload")

    def resizeStackedWidget(self, height=True, width=False):
        "Only resize stackedWidget to the current displayed image. Helper function"

        currQLabel:QLabel = self.currPageWidget.val
        if height: # Vertical pages will resize height
            self.stackPagesWidget.setFixedHeight(currQLabel.height())
        if width:  # Horizontal pages will resize width
            self.stackPagesWidget.setFixedWidth(currQLabel.width())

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

    def getPageFromVolume(self, page_idx) -> QImage:
        "Get page. Assume page is preloaded for now"

        cf_idx = self._getComicFileIdx(page_idx)
        # TODO: Need to reference the Comic instead of raw page lookup
        #       Since the page_idx might not line-up with Comic order/offset
        #       Or have Comic overload the getPage
        pageOffset = 0 if cf_idx == 0 else self.pageLookUp[cf_idx-1]
        return self.comicFileList[cf_idx].getPage(page_idx - pageOffset, noPrefetch=True)


    def getPageRange(self, currPageIdx=None) -> Iterator:
        """
        Helper function to return a generator for the current page display range
        """
        currPageIdx = self.currPageIdx if not currPageIdx else currPageIdx

        if currPageIdx - self.prefetchPageCount <= 0:
            return range(0, self.prefetchPageCount)
        elif currPageIdx + self.prefetchPageCount > self.pageCount:
            return range(self.pageCount - self.prefetchPageCount, self.pageCount)
        else:
            return range(currPageIdx-self.prefetchPageCount//2, currPageIdx + self.prefetchPageCount//2+1)