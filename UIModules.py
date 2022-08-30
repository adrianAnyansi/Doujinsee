# UI Modules (display/visual)

import logging
from math import ceil
from PyQt6.QtWidgets import QLabel, QGridLayout, QFrame, QScrollArea, QStackedWidget, \
    QSizePolicy, QApplication, QWidget, QTextEdit, QVBoxLayout, QCompleter
from PyQt6.QtGui import QImage, QPixmap, QShortcut, QKeySequence, QKeyEvent, QAction, \
    QMouseEvent, QResizeEvent, QWheelEvent, QTextCursor
from PyQt6.QtCore import QRect, Qt, pyqtSignal, pyqtSlot

from typing import Iterator, List, Tuple
from functools import reduce, partial

from DatabaseModules import ComicReadable, DB_Manager
from dds_utils import Image_Framing, LLNode, AppTiming, SearchExp, parseSearchString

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
    COVER_PAGE_H_HEIGHT = 284 # Center image within this box
    # TODO: formalize right column width
    RIGHT_SIDE_WIDTH = 35
    COVER_PAGE_H_WIDTH = COVER_PAGE_V_WIDTH * 2 + RIGHT_SIDE_WIDTH # cover + right_icons + spacing + cover. So gotta pass that info

    BOTTOM_HEIGHT = 25

    classLogger = logging.getLogger("ComicPanel")

    # Signals are declared as class variables but used as instances
    openComicSignal = pyqtSignal(ComicReadable, name="open_comic_signal")
    editComicDetailsSignal = pyqtSignal(ComicReadable, name="edit_comic_details_signal")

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
        # self.imageLabel.update()

    def showImage(self, page_idx):
        """Update image Label with current image index"""

        self.MAIN_WINDOW_REF.timing.startWatch('Set_ComicPanel')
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

        self.readable.unloadPage(page_idx)
        self.classLogger.debug(f"Set ComicPanel took {self.MAIN_WINDOW_REF.timing.stopWatch('Set_ComicPanel')}ms")
        # self.imageLabel.setPixmap(qimg.scaledToWidth(self.imageLabel.width(),
        #          Qt.TransformationMode.SmoothTransformation))
        
        self.imageLabel.update()

    def resizeImgAndTitle(self, ratio:int):
        "Resize image and corresponding title bit"
        # Add super vertical* to if-else
        if ratio < Image_Framing.VERTICAL:
            self.imageLabel.setFixedSize(ComicPanel.COVER_PAGE_V_WIDTH, ComicPanel.COVER_PAGE_H_HEIGHT)
            self.titleLabel.setMaximumWidth(ComicPanel.COVER_PAGE_V_WIDTH + self.gridLayout.horizontalSpacing() + ComicPanel.RIGHT_SIDE_WIDTH)
        else:
            img_width = ratio * ComicPanel.COVER_PAGE_H_HEIGHT
            self.imageLabel.setFixedSize(img_width, ComicPanel.COVER_PAGE_H_HEIGHT)
            self.titleLabel.setMaximumWidth(img_width + self.gridLayout.horizontalSpacing() + ComicPanel.RIGHT_SIDE_WIDTH)

    # def old_init(self, ref:str, qimage:QImage, page_num:int, title:str, rank:int=1):
    #     super().__init__()
        
    #     # Set cover_image
    #     # self.ref = image_url
    #     self.ref = ref
    #     # self.image = QImage(image_url)
    #     self.image = qimage
    #     self.imageLabel = QLabel()
    #     image_sz = self.image.size()
    #     if image_sz.height() == 0:
    #         raise Exception("Image not found")
    #     ratio = image_sz.width() / image_sz.height()
        
    #     self.titleLabel = QLabel(f"{title}")
    #     self.gridLayout = QGridLayout()
    #     self.gridLayout.setHorizontalSpacing(2)
    #     horizontalOffset = self.gridLayout.horizontalSpacing() + ComicPanel.RIGHT_SIDE_WIDTH
    #     # horizontalOffset = 0
    #     self.verticalPanel = ratio < 1.2 # Square is treated as vertical
    #     self.sqaurePanel = ratio < 1.2 and ratio > 0.9 # NOTE: Formalize

    #     if self.verticalPanel: # vertical cover
    #         self.imageLabel.setFixedSize(ComicPanel.COVER_PAGE_V_WIDTH, ComicPanel.COVER_PAGE_H_HEIGHT) 
    #         self.titleLabel.setMaximumWidth(ComicPanel.COVER_PAGE_V_WIDTH + horizontalOffset)
    #     else: # if width is larger
    #         self.imageLabel.setMaximumWidth(int(ratio*ComicPanel.COVER_PAGE_H_HEIGHT)) 
    #         self.titleLabel.setMaximumWidth(int(ratio*ComicPanel.COVER_PAGE_H_HEIGHT) + horizontalOffset)
        
    #     # NOTE: Smooth transform is slower but looks much worse for detailed images
    #     self.imageLabel.setPixmap(QPixmap.fromImage(self.image
    #         .scaledToWidth(self.imageLabel.width(),
    #         Qt.TransformationMode.SmoothTransformation)))
        
    #     self.imageLabel.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter) # NOTE: Maybe center based on vertical/horiz
    #     self.imageLabel.setStyleSheet("QLabel { background-color: red}")

    #     # Page Num
    #     # TODO: Circular backgrounds requires styling, or SVG idk
    #     self.pageNumLabel = QLabel(f"{page_num}")
    #     self.pageNumLabel.setMaximumWidth(ComicPanel.RIGHT_SIDE_WIDTH)
    #     self.pageNumLabel.setStyleSheet("QLabel { background-color: green; color: snow; font-weight: 800; padding:2px}")
    #     # TODO: Background & font colour styling

    #     # Ranking
    #     # TODO: Create images to use here

    #     # Title
    #     # self.titleLabel = QLabel(f"{title}")
    #     self.titleLabel.setStyleSheet("QLabel { background-color: blue; color: white}")

    #     self.setStyleSheet("QFrame.focused {background-color: yellow}")

    #     # arrange using a gridlayout with stretch on first row
    #     self.gridLayout.setRowStretch(0,1)
    #     # Row, col, rowspan, colspan
    #     self.gridLayout.addWidget(self.imageLabel, 0, 0, 4, 1)
    #     self.gridLayout.addWidget(self.pageNumLabel, 2, 1, Qt.AlignmentFlag.AlignCenter)
    #     self.gridLayout.addWidget(self.titleLabel, 4, 0, 1, 2, Qt.AlignmentFlag.AlignCenter)

    #     self.titleLabel.setToolTip(f"{title}")
    #     self.setMouseTracking(True)
    #     self.setLayout(self.gridLayout)

    #     self.openComicSignal.connect(ComicPanel.MAIN_WINDOW_REF.openComicFile) # NOTE: Figure out better way

    def enterEvent(self, event:QMouseEvent) -> None:
        self.setStyleSheet("QFrame {background-color: #555}")

    def leaveEvent(self, event) -> None:
        self.setStyleSheet("") # reset the stylesheet

    def mouseDoubleClickEvent(self, event):
        self.classLogger.debug(f"Double-clicked = Open {self.readable}")
        self.openComicSignal.emit(self.readable) # TODO: Fix this btw

    def mousePressEvent(self, event):
        pass
        # TODO: Handle middle mouse click here to open in new tab. Double click should go to tab
        # self.classLogger.debug(f"Click occurred on img {self.ref}")


class ComicReader(QScrollArea):
    """
    This is the main reader for comics/pictures. It takes up the 100% parent width and has 
    different display options.
    
    See implementation notes 
    """

    PAGE_MAX_WIDTH = 1280

    def __init__(self, readable:ComicReadable, inputSize=None, initialPageIdx:int=0, prefetchAmount:int=3):
        super().__init__()

        self.logger = logging.getLogger("ComicReader")
        self.logger.debug(f"ComicReader displaying {readable.details.title}")

        self.readable:ComicReadable = readable
        self.debug:bool = False
        self.timing = AppTiming()
        # NOTE: if readable is a volume, some UI stuff will be different

        # Odd number, min 1. Represents the number of pages loaded at once INCLUDING current
        self.prefetchPageCount:int = max(1, prefetchAmount if prefetchAmount % 2 == 1 else prefetchAmount - 1)
        # self.prefetchPageCount:int = (prefetchAmount // 2)*2 + ((prefetchAmount+1) % 2) # a lot of logic for a rounded down odd number
        if prefetchAmount % 2 == 0:
            self.logger.warning(f"Prefetch page count was {prefetchAmount}. Correcting to {self.prefetchPageCount}")
        # TODO: Logic to unload pages stored here

        self.currPageIdx:int = initialPageIdx
        self.pageCount:int = readable.pageCount

        # TODO: imgRatio stuff, if readable provides that
        pageRange = self.getPageRange()

        # UI Time
        self.stackPagesWidget:QStackedWidget = QStackedWidget()
        self.setWidget(self.stackPagesWidget)
        self.stackPagesWidget.setStyleSheet('background-color: blue')
        self.stackPagesWidget.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

        self.pageWidgets:List[LLNode] = LLNode.CreateLinkedList([QLabel() for page_idx in range(min(self.prefetchPageCount, self.pageCount))], circular=True) # list of pages
        self.currPageWidget:LLNode = self.pageWidgets[0]

        self.imgRatioAvg = [] # Img ratio of the first 5 images*
        # Later this can be determined from parsing the file/directory
        # If only 1 file exists, display entire file

        if inputSize: # Send tabParent/fullScreen area early so initialImages are not resized instantly
            self.resize(inputSize) # resize early so resize doesnt happen on tabOpen. However this relies on other tabs for size.

        for page_idx in pageRange:
            qimg = self.readable.getPage(page_idx, cacheOnly=False) # TODO: Defer this page load

            self.currPageWidget.val.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            # self.currPageWidget.val.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.MinimumExpanding)
            self.stackPagesWidget.addWidget(self.currPageWidget.val)
            self.imgRatioAvg.append(qimg.width()/qimg.height())
            self.logger.debug(f"Hard loading page_idx {page_idx} for {self.readable.details.title}")
            self.resizePage(self.currPageWidget.val, qimg, resizeFlag=(page_idx == initialPageIdx)) # Scale based on resize factors
            self.currPageWidget = self.currPageWidget[1] # Move forward by 1
            QApplication.processEvents() 

        # Correct to right index
        self.currPageWidget = self.currPageWidget[initialPageIdx - pageRange[0]]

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

        self.addDebugMenu()
        
    def addDebugMenu(self):
        """
        Function to add debug menu on top of comicReader
        """

        self.debug = True
        self.debugPageRange = list(self.getPageRange())

        self.pageNumLabel = QLabel(parent=self)
        self.pageLoadedLabel = QLabel(parent=self) # Should be manually determining this instead of relying on abstraction
        self.readableTitle = QLabel(f"{self.readable.mapToComicFileAndFileIdx(0)[0].filename}", parent=self)
        self.imageFormat = QLabel(parent=self)

        genericStylesheet = ["color: white", "background-color: rgba(0,0,0,50%)", "font-size: 20px", "padding: 2px"]

        for label in [self.pageNumLabel, self.pageLoadedLabel, self.readableTitle, self.imageFormat]:
            label.setStyleSheet(';'.join(genericStylesheet))

        self.readableTitle.move(0,0)
        self.pageNumLabel.move(0,50)
        self.pageLoadedLabel.move(0,100)
        self.imageFormat.move(0, 150)

        self.updateDebugMenu()

    def updateDebugMenu(self):
        """
        Update all debug text
        """

        self.pageNumLabel.setText(f"{self.currPageIdx+1}/{self.pageCount}")
        self.pageNumLabel.adjustSize()
        bci = lambda x: f"|{x}|" if x == self.currPageIdx else str(x)
        self.pageLoadedLabel.setText(f"[{','.join([bci(x) for x in self.debugPageRange])}] \ [{','.join([bci(x) for x in self.getPageRange()])}]")
        self.pageLoadedLabel.adjustSize()
        qimg:QImage = self.readable.getPage(self.currPageIdx)
        dimensions = f"{qimg.size().width()}x{qimg.size().height()}"
        self.imageFormat.setText(f"{qimg.format()} \ {dimensions} \ {qimg.sizeInBytes()/2**20:.2f}MB") # bytes to MB
   
    def wheelEvent(self, scrEvent:QWheelEvent) -> None:
        """
        Scroll handler so I can go faster for the love of god
        """
        
        dist = scrEvent.angleDelta().y() # -negative is downwards
        # self.logger.debug(f"I scrolled btw {dist}")
        # but scrollbar uses computer graphics formats
        self.verticalScrollBar().setValue(self.verticalScrollBar().value() - dist*0.8)
        
        
    def resizeEvent(self, re:QResizeEvent) -> None:
        """
        This event is triggered when scrollarea is added or when centerWindow is changed
        ScrollArea is resized by the TabWidget resize, this resizes the images
        """
        # self.logger.debug("Comic Reader internal resize")
        # Automatically the scrollarea will resize to the max width/height of the parent tabWidget
        # But the stackedWidget/pages will not. 
        # So resize page to scrollarea THEN resize stackedWidget to fit scrollarea

        # FIXME: Trying to processEvents can cause infinite recursion since eventHandlers can stack

        # Resize all pages to fit the new width from scrollarea
        pageRange = self.getPageRange()
        self.logger.debug(f"ScrollArea RESIZE: size {re.oldSize()} {re.size()} RANGE {pageRange} currIdx {self.currPageIdx}")
        for idx in range(len(self.pageWidgets)):
            page_idx = pageRange[idx] # NOTE: Page range does not line up with pageWidgets
            # if page_idx != self.currPageIdx:
            #     continue

            idx_offset_from_curr = pageRange[idx] - self.currPageIdx # Line up page range with currPage
            qlabel = self.currPageWidget[idx_offset_from_curr].val
            qimg = self.readable.getPage(page_idx)

            # TODO: Figure out what pages to pull and how to update this without refreshing like 30 tabs at once
            resizeStackedWidgetFlag = self.pageWidgets[idx] == self.currPageWidget
            # if resizeStackedWidgetFlag:
            self.logger.debug(f"From SA resize: Resize idx {idx} page_idx {page_idx} into {idx_offset_from_curr}")
            self.resizePage(qlabel, qimg, resizeFlag=resizeStackedWidgetFlag) # NOTE: Resize the pixmap instead?
            
            # QApplication.processEvents() # FIXME: DO NOT USE, this can cause infinite recursion and crash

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
        
        self.timing.startWatch('resizePage')
        img_ratio = qimg.width() / qimg.height()
        scrollAreaSize = self.size()
        stackedPageWidget = qlabel.parentWidget() # self.stackPagesWidget is parentWidget
        self.logger.debug(f"ComicReader Page resize: {img_ratio}, container:{stackedPageWidget.size()}, SA size:{scrollAreaSize}")

        if img_ratio < Image_Framing.SQUARE:
            width = scrollAreaSize.width() # Remove scrollbar width
            qlabel.setFixedWidth(width)
            
            self.timing.startWatch('setpixmap')
            qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)))
            self.logger.debug(f"Set pixmap took {self.timing.stopWatchMs('setpixmap')}ms")

            height = width / img_ratio
            qlabel.setFixedHeight(height)
        else:
            imgRatioAvg = sum(self.imgRatioAvg) / len(self.imgRatioAvg)
            # NOTE: Might be better to set pageSpread manually.
            if True or imgRatioAvg * 1.9 > img_ratio: # Page is not a spread of page average, max width
                self.logger.info(f"Displaying horizontal page as max_width {img_ratio} vs {[float(f'{n:.2f}') for n in self.imgRatioAvg]}")
                width = scrollAreaSize.width()
                qlabel.setFixedWidth(width)

                self.timing.startWatch('setpixmap')
                qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)))
                self.logger.debug(f"Set pixmap took {self.timing.stopWatchMs('setpixmap')}ms")

                height = width / img_ratio
                qlabel.setFixedHeight(height)
            else: # This is a spread, use the same height as other vertical pages
                self.logger.info(f"Displaying horizontal page as spread {img_ratio} vs {self.imgRatioAvg}")
                v_ratio = [img_r for img_r in self.imgRatioAvg if img_r < Image_Framing.SQUARE]
                height = scrollAreaSize.width() / v_ratio[0] # r = w/h so h = w/r
                qlabel.setFixedHeight(height)
                width = img_ratio / height # r=w/h so w=r/h
                qlabel.setFixedWidth(width)
                # NOTE: If qlabel causes a resize, SA will resize and force all other pages to resize
                # Need a flag to disable this to prevent this recursion and act as normal?

                self.timing.startWatch('setpixmap')
                qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(height, Qt.TransformationMode.SmoothTransformation)))
                self.logger.debug(f"Set pixmap took {self.timing.stopWatchMs('setpixmap')}ms")
        
        if resizeFlag:
            self.logger.debug(f"Resizing the stackedWidget")
            self.resizeStackedWidget(height=True, width=True)

        self.logger.debug(f"ResizePage took {self.timing.stopWatchMs('resizePage')}ms")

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
        preloadOffset = dir*(self.prefetchPageCount//2)
        preloadPageIdx = self.currPageIdx + preloadOffset
        
        if preloadPageIdx >= 0 and preloadPageIdx < self.pageCount and preloadPageIdx not in list(self.getPageRange(self.currPageIdx-dir)):
            self.logger.debug(f"Hard preloading page {preloadPageIdx}")
            lastPageWidget = self.currPageWidget[preloadOffset]
            qimg = self.readable.getPage(preloadPageIdx, cacheOnly=False)
            self.resizePage(lastPageWidget.val, qimg, resizeFlag=False)
            if self.debug:
                if dir > 0:
                    self.debugPageRange.pop(0)
                    self.debugPageRange.append(preloadPageIdx)
                else:
                    self.debugPageRange.pop()
                    self.debugPageRange.insert(0, preloadPageIdx)
        else: # NOTE: Better logic for the UI, note to user at end/start of comic
            self.logger.debug(f"Out of range, no preload {preloadPageIdx} for pageRange {list(self.getPageRange())}")

        if self.debug:
            self.updateDebugMenu()

    def resizeStackedWidget(self, height=True, width=False):
        "Only resize stackedWidget to the current displayed image. Helper function"

        currQLabel:QLabel = self.currPageWidget.val
        if height: # Vertical pages will resize height
            self.stackPagesWidget.setFixedHeight(currQLabel.height())
        if width:  # Horizontal pages will resize width
            self.stackPagesWidget.setFixedWidth(currQLabel.width())

    def getPageRange(self, currPageIdx=None) -> Iterator:
        """
        Helper function to return a generator for the current page display range
        """
        currPageIdx = self.currPageIdx if not currPageIdx else currPageIdx

        if currPageIdx - self.prefetchPageCount//2 < 0:
            return range(0, min(self.prefetchPageCount, self.pageCount))
        elif currPageIdx + self.prefetchPageCount//2 > self.pageCount:
            return range(self.pageCount - self.prefetchPageCount, self.pageCount)
        else:
            return range(currPageIdx-self.prefetchPageCount//2, currPageIdx + self.prefetchPageCount//2+1)

    def destroy(self) -> None:
        "Due to memory limits, book resources should be destroyed after tabs are closed."
        pass

class ReadableLibrary(QScrollArea):

    # TODO: Add support for different view

    def __init__(self, DB:DB_Manager):
        "Create Readable Library"
        super().__init__()

        self.cellCount = 0
        self.columnCount = 5
        self.logger = logging.getLogger("ReadableLibrary")

        # Generate home/library tab. TODO: Change to flow layout
        self.resizeEvent = self.libSAResizeHandler
        self.gLayout = QGridLayout()
        for i in range(self.columnCount):
            self.gLayout.setColumnStretch(i, 0)
        for i in range(100):
            self.gLayout.setRowStretch(i, 1)

        # Create and set search bar
        self.searchWidget = QWidget(parent=self)
        self.searchWidget.setLayout(QVBoxLayout())
        self.searchTextEdit = QTextEdit()

        self.searchTextEdit.setPlaceholderText("Search...")
        self.searchTextEdit.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.searchTextEdit.setCursorWidth(2)
        self.searchTextEdit.setMaximumHeight(30) # Use FontMetrics class for font sizes if necessary
        # TODO: Add X button
        self.searchWidget.setStyleSheet('color: white; background-color: rgba(20,20,20,70%); font-weight: 800')
        self.searchWidget.layout().addWidget(self.searchTextEdit)
        self.searchWidget.setFixedWidth(250)
        self.searchWidget.move(self.width()-self.searchWidget.width(), 0) # move this on resize
        
        # self.searchTextEdit.setCompleter(self.searchCompleter)
        self.searchTextEdit.document().setDefaultStyleSheet("""
            span.prop { color: orange; } 
            span.compareOp { color: red; }
            span.value { color: blue; }
        """)
        
        self.searchTextEdit.textChanged.connect(self.handleSearchTextStr)
        self.searchTextEdit.cursorPositionChanged.connect(self.handleCursorPosChange)

        # Grid -> Container -> ScrollArea -> CenterTab
        self.containerWidget = QWidget()
        self.containerWidget.resizeEvent = self.libraryWidgetResizeHandler
        self.containerWidget.setLayout(self.gLayout)
        self.setWidget(self.containerWidget)
        # self.logger.debug(f"Scroll Area policy is {self.libraryScrollArea.sizePolicy().horizontalPolicy(), self.libraryScrollArea.sizePolicy().verticalPolicy()}")

        self.containerWidget.setStyleSheet('QWidget { background-color: purple }')
        self.setStyleSheet('QScrollArea { background-color: darkgray } ')

        self.containerWidget.setFixedHeight(10000) # TODO: Dynamically expanded but yeah
        parentWidgetSize = self.size()
        # self.logger.debug(f"Current library scrollarea size is {self.libraryScrollArea.size()}")
        self.containerWidget.setMinimumWidth(parentWidgetSize.width())
        self.containerWidget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        # self.libContainerWidget.update()
        # self.libContainerWidget.repaint()

    def libSAResizeHandler(self, resizeEvent:QResizeEvent):
        self.logger.debug(f"Resize event for SA is {resizeEvent.size()} {resizeEvent.oldSize()}")
        # Send resize to lib container widget
        self.containerWidget.resize(resizeEvent.size())

    def libraryWidgetResizeHandler(self, resizeEvent:QResizeEvent):
        "Resize handler"
        self.logger.debug(f"Resize event for the libContainerWidget {resizeEvent.size()} {resizeEvent.oldSize()}")

    def placeCell(self, span=1):
        """
        Place a cell in a gridLayout with X columns
        Resetting column count starts from the beginning
        """
        if span > 1 and (self.cellCount+1) % self.columnCount == 0: # Skip a cell if a span would add an extra column
            self.cellCount += 1
        retVal = [self.cellCount // self.columnCount, self.cellCount % self.columnCount]
        self.cellCount += span # now imagine if I could add after the statement
        # row, column
        return retVal

    def placePanel(self, widget, row_span=1):
        "Helper function to place thingy"
        self.gLayout.addWidget(widget, *self.placeCell(row_span), 1, row_span)

    def updateStringList(self, stringList):
        return
        self.searchCompleter:QCompleter = QCompleter(stringList) # 
        from PyQt6.QtCore import Qt
        self.searchCompleter.setFilterMode(Qt.MatchFlag.MatchContains)
        self.searchCompleter.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.searchTextEdit.setCompleter(self.searchCompleter)
        # self.searchTextEdit.update()
        # self.searchCompleter.model().setStringList(stringList)

    def handleSearchTextStr(self):
        "Handle syntax highlighting of text when changed"

        # text_str = self.searchTextEdit.toHtml()
        text_str = self.searchTextEdit.toPlainText()
        cursorPosition = self.searchTextEdit.textCursor().position()
        
        # need an xml parser now ew
        # self.logger.info(f"Replacing text in str {text_str}")
        # body_str = text_str[text_str.rfind('<p>')+len('<p>'): text_str.rfind('</p>')]
        searchArr = parseSearchString(text_str)

        textArr = []

        for searchTerm in searchArr:
            if isinstance(searchTerm, SearchExp):
                if searchTerm.prop:
                   textArr.append(f"<span class='prop'>{searchTerm.prop}</span>")
                if searchTerm.compareOp:
                    textArr.append(f"<span class='compareOp'>{searchTerm.compareOp}</span>")
                if searchTerm.value:
                    textArr.append(f"<span class='value'>{searchTerm.value}</span>")
            else:
                textArr.append(f"{searchTerm}")

        final_text_str = ' '.join(textArr)
        # self.logger.info(f"Text is now {final_text_str}")
        
        
        self.searchTextEdit.blockSignals(True)
        self.searchTextEdit.setHtml(final_text_str)
        self.searchTextEdit.moveCursor(QTextCursor.MoveOperation.End)
        self.searchTextEdit.blockSignals(False)

    def handleCursorPosChange(self):
        "Handle highlighting spans when cursor is moved and etc"

        pass
        # NOTE: Triggered when text is inserted/deleted
        # NOTE: Handles index selection when mouse used

        cursorPosition = self.searchTextEdit.textCursor().position()
        # self.logger.info(f"Triggers when text is inserted")