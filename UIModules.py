# UI Modules (display/visual)

import logging
# from PyQt6.QtWidgets import QLabel, QGridLayout, QFrame, QScrollArea, QStackedWidget, \
#     QSizePolicy, QApplication, QWidget, QTextEdit, QVBoxLayout, QListWidget, QHBoxLayout, \
#     QLineEdit, QScrollBar
from PyQt6.QtWidgets import *
    
# from PyQt6.QtGui import QImage, QPixmap, QShortcut, QKeySequence, QKeyEvent, QAction, \
#     QMouseEvent, QResizeEvent, QWheelEvent, QTextCursor, QTextCharFormat, QBrush, QColor, \
#         QColorConstants
from PyQt6.QtGui import * # TODO: Reduce imports but searching for every stupid location of a class is driving me insane

# from PyQt6.QtCore import QRect, Qt, pyqtSignal, pyqtSlot, QTimer, QTimerEvent, QSize 
from PyQt6.QtCore import *
        
from typing import Iterator, List, Tuple
from functools import reduce, partial

from DatabaseModules import ComicFile, ComicReadable, DB_Manager
from UIWidgets import TransparentScrollBar
from dds_utils import Image_Framing, LLNode, AppTiming, SearchExp, parseSearchString

class ComicPanel (QFrame):
    """
    Displays a comic/volume in the library. 
    Displays a cover page and icons to give info about it.
    Can be clicked to reveal more details
    Can be double-clicked to open the comic as a new tab.
    """
    PAGE_ICON_RADIUS = 32
    # TODO: Perform certain tranformations on super tall/wide pictures*
    COVER_PAGE_V_WIDTH = 149 #159
    COVER_PAGE_H_HEIGHT = 284 # Center image within this box
    # TODO: formalize right column width
    RIGHT_SIDE_WIDTH = 35
    COVER_PAGE_H_WIDTH = COVER_PAGE_V_WIDTH * 2 + RIGHT_SIDE_WIDTH # cover + right_icons + spacing + cover. So gotta pass that info

    BOTTOM_HEIGHT = 25

    classLogger = logging.getLogger("ComicPanel")

    # Signals are declared as class variables but used as instances
    openComicSignal = pyqtSignal(ComicReadable, name="open_comic_signal")
    openAndReadComicSignal = pyqtSignal(ComicReadable, name="open_read_comic_signal")
    editComicDetailsSignal = pyqtSignal(ComicReadable, name="edit_comic_details_signal")

    # Required global reference to the Main Window
    MAIN_WINDOW_REF = None

    def __init__(self, readable:ComicReadable):
    # def __init__(self, parent=None):
        """
        New init that creates a blank image BG & displays other info
        """
        super(ComicPanel, self).__init__(parent=None)
        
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

        # NOTE: Figure out better way that this static reference
        self.openComicSignal.connect(ComicPanel.MAIN_WINDOW_REF.openComicFile) 
        self.openAndReadComicSignal.connect(partial(ComicPanel.MAIN_WINDOW_REF.openComicFile, switchTab=True))
        # self.imageLabel.update()

    def showImage(self, page_idx):
        """Update image Label with current image index"""

        self.MAIN_WINDOW_REF.timing.startWatch('Set_ComicPanel')
        qimg:QImage = self.readable.getPage(page_idx, cacheOnly=True) # NOTE: Assuming that page is already in cache
        
        self.classLogger.debug(f"Showing image {page_idx} from readable {self.readable}")

        image_sz = qimg.size()
        if image_sz.height() == 0:
            self.classLogger.warning(f"Image not found/retrieved from {self.readable}")
            self.MAIN_WINDOW_REF.timing.stopWatch('Set_ComicPanel')
            return
            # raise Exception("Image not found/retrieved")

        # Assuming imageLabel is scaled correctly, just fill the size
        self.imageLabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(self.imageLabel.width(),
                Qt.TransformationMode.SmoothTransformation)))

        self.readable.unloadPage(page_idx)
        self.classLogger.debug(f"Set ComicPanel took {self.MAIN_WINDOW_REF.timing.stopWatch('Set_ComicPanel')}ms")
        # self.imageLabel.setPixmap(qimg.scaledToWidth(self.imageLabel.width(),
        #          Qt.TransformationMode.SmoothTransformation))
        
        self.MAIN_WINDOW_REF.statusBarLabel.setText(f"Loaded {self.readable.id}")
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

    def enterEvent(self, event:QMouseEvent) -> None:
        self.setStyleSheet("QFrame {background-color: #555}")

    def leaveEvent(self, event) -> None:
        self.setStyleSheet("") # reset the stylesheet

    def mouseDoubleClickEvent(self, event:QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.classLogger.debug(f"Double-click = Read {self.readable}")
            self.openAndReadComicSignal.emit(self.readable) # TODO: Fix this btw

    def mousePressEvent(self, event:QMouseEvent):
        if event.button() == Qt.MouseButton.MiddleButton:
            self.classLogger.debug(f"Middle-click = Open {self.readable}")
            self.openComicSignal.emit(self.readable)
        # TODO: Handle middle mouse click here to open in new tab. Double click should go to tab
        


class ComicReader(QScrollArea):
    """
    This is the main reader for comics/pictures. It takes up the 100% parent width and has 
    different display options.
    
    See implementation notes 
    """

    PAGE_MAX_WIDTH = 1280

    def __init__(self, readable:ComicReadable, inputSize=None, initialPageIdx:int=0, prefetchAmount:int=3, loadInitial=False, parent=None):
        super(ComicReader, self).__init__(parent=parent)

        self.logger:logging.Logger = logging.getLogger("ComicReader")
        self.logger.debug(f"ComicReader displaying {readable.details.title}")


        self.readable:ComicReadable = readable
        self.debug:bool = False
        self.timing = AppTiming()
        # NOTE: if readable is a volume, some UI stuff will be different

        # Odd number, min 1. Represents the number of pages loaded at once INCLUDING current
        self.prefetchPageCount:int = max(1, prefetchAmount if prefetchAmount % 2 == 1 else prefetchAmount - 1)
        if prefetchAmount % 2 == 0:
            self.logger.warning(f"Prefetch page count was {prefetchAmount}. Correcting to {self.prefetchPageCount}")
        # TODO: Logic to unload pages stored here
        self.currPageIdx:int = initialPageIdx
        self.pageCount:int = readable.pageCount

        # UI Time

        
        self.mouseRightControl:QWidget = QWidget(parent=self)
        self.mouseLeftControl:QWidget  = QWidget(parent=self)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.hiddenVSB = self.verticalScrollBar()

        self.VscrollBar = TransparentScrollBar(autoHide=True, parent=self, scrollBarLink=self.hiddenVSB)

        def setScrollBarValue(value):
            self.VscrollBar.blockSignals(True)
            self.VscrollBar.setValue(value)
            self.VscrollBar.blockSignals(False)

        def setScrollBarRange(min, max):    
            self.VscrollBar.setPageStep(self.hiddenVSB.pageStep())
            self.VscrollBar.setRange(min, max)

        self.hiddenVSB.valueChanged.connect(setScrollBarValue)
        self.hiddenVSB.rangeChanged.connect(setScrollBarRange)


        self.stackPagesWidget:QStackedWidget = QStackedWidget()
        self.setWidget(self.stackPagesWidget)
        self.stackPagesWidget.setStyleSheet('background-color: blue')
        self.stackPagesWidget.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

        self.pageWidgets:List[LLNode] = LLNode.CreateLinkedList([QLabel() for page_idx in range(min(self.prefetchPageCount, self.pageCount))], circular=True) # list of pages
        self.currPageWidget:LLNode = self.pageWidgets[0]

        # self.imgRatioAvg = [] # Img ratio of the first prefetch images*
        # Later this can be determined from parsing the file/directory

        self.resizeTimer = QTimer()
        self.resizeTimer.setSingleShot(True)
        self.resizeTimer.timeout.connect(self.resizeAllPageResolver)

        if inputSize: # Send tabParent/fullScreen area early so initialImages are not resized instantly
            self.resize(inputSize) # resize early so resize doesnt happen on tabOpen. However this relies on other tabs for size.

        pageRange = self.getPageRange()
        for page_idx in pageRange:
            self.currPageWidget.val.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            self.stackPagesWidget.addWidget(self.currPageWidget.val)
            # self.logger.debug(f"Hard loading page_idx {page_idx} for {self.readable.details.title}")
            
            # qimg = self.readable.getPage(page_idx, cacheOnly=False) # TODO: Defer this page load
            # self.imgRatioAvg.append(qimg.width()/qimg.height())
            # self.resizePage(self.currPageWidget.val, qimg, resizeFlag=(page_idx == initialPageIdx)) # Scale based on resize factors

            # if not hardLoad, set page to current size
            self.currPageWidget.val.setFixedSize(self.size())
            # if page_idx == initialPageIdx:
            self.loadPage(self.currPageWidget.val, page_idx, hardLoad=(page_idx == initialPageIdx))
            
            self.currPageWidget = self.currPageWidget[1] # Move forward by 1
            QApplication.processEvents() 

        # Correct to right index
        self.currPageWidget = self.currPageWidget[initialPageIdx - pageRange[0]]


        # Mouse controls [Actions]

        # Use map for stuff, this is really verbose
        self.mouseRightControl.setStyleSheet('background: transparent; border: 1px dashed red')
        self.mouseLeftControl.setStyleSheet('background: transparent; border: 1px dashed blue')
        # self.mouseRightControl.setFixedSize(200,300)
        # self.mouseLeftControl.setFixedSize(200,300)
        self.mouseRightControl.move(600, 0)
        self.mouseLeftControl.move(0, 0)

        self.mouseRightControl.mousePressEvent = lambda ev: self.changePage(forwards=True)
        self.mouseLeftControl.mousePressEvent = lambda ev: self.changePage(forwards=False)
        def mouseControlWheelHandler (event:QWheelEvent):
            event.ignore()
            self.wheelEvent(event)
        self.mouseRightControl.wheelEvent = mouseControlWheelHandler
        self.mouseLeftControl.wheelEvent = mouseControlWheelHandler

        # Key controls [Actions]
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

        self.toggleDebugAction = QAction(self)
        self.toggleDebugAction.setShortcut(Qt.Key.Key_D)
        self.toggleDebugAction.triggered.connect(partial(self.toggleDebugMenu, None))

        self.addActions([self.nextPageAction, self.prevPageAction, self.toggleDebugAction])

        self.debug = False
        self.debugList = []
        self.addDebugMenu()
        
    def addDebugMenu(self):
        """
        Function to add debug menu on top of comicReader
        """

        # self.debug = True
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

        self.debugList = [self.readableTitle, self.pageNumLabel, self.pageLoadedLabel, self.imageFormat]

        self.toggleDebugMenu(self.debug)
        # self.updateDebugMenu()

    def updateDebugMenu(self):
        """
        Update all debug text
        """

        if self.debug:
            self.pageNumLabel.setText(f"{self.currPageIdx+1}/{self.pageCount}")
            self.pageNumLabel.adjustSize()
            bci = lambda x: f"|{x}|" if x == self.currPageIdx else str(x)
            self.pageLoadedLabel.setText(f"[{','.join([bci(x) for x in self.debugPageRange])}] \ [{','.join([bci(x) for x in self.getPageRange()])}]")
            self.pageLoadedLabel.adjustSize()
            qimg:QImage = self.readable.getPage(self.currPageIdx)
            if qimg:
                dimensions = f"{qimg.size().width()}x{qimg.size().height()}"
                self.imageFormat.setText(f"{qimg.format()} \ {dimensions} \ {qimg.sizeInBytes()/2**20:.2f}MB") # bytes to MB
                self.imageFormat.adjustSize()
            else:
                self.imageFormat.setText(f"Image not found")

   
    def toggleDebugMenu(self, force=None):
        "Show/Hide Debug labels"
        # self.logger.info(f"Toggle debug into {force}/{self.debug}")
        self.debug = force if force != None else not self.debug

        for qObject in self.debugList:
            qObject.setVisible(self.debug)

        if self.debug:
            self.updateDebugMenu()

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

        # Resize the scrollbar
        self.VscrollBar.move(re.size().width()-self.VscrollBar.sizeHint().width(), 0) # TODO: Vscroll resizes for some reason
        self.VscrollBar.setFixedHeight(re.size().height())

        # Resize mouse controls
        for mouseControl in [self.mouseRightControl, self.mouseLeftControl]:
            mouseControl.setFixedSize(re.size().width()/3, re.size().height())
        self.mouseRightControl.move(re.size().width() * 2/3, 0)

        # FIXME: Trying to processEvents can cause infinite recursion since eventHandlers can stack

        self.resizeTimer.stop() # Stop and restart timer

        # Resize all pages to fit the new width from scrollarea
        pageRange = self.getPageRange()
        self.logger.debug(f"ScrollArea RESIZE: size {re.oldSize()} {re.size()} RANGE {pageRange} currIdx {self.currPageIdx}")
        
        self.loadPage(self.currPageWidget.val, self.currPageIdx, hardLoad=False)
        self.resizeTimer.start(500) # 500ms
        return

        for idx in range(len(self.pageWidgets)):
            page_idx = pageRange[idx] # NOTE: Page range does not line up with pageWidgets
            idx_offset_from_curr = pageRange[idx] - self.currPageIdx # Line up page range with currPage

            qlabel = self.currPageWidget[idx_offset_from_curr].val
            
            if page_idx != self.currPageIdx:
                self.loadPage(qlabel, page_idx, False)
            qimg = self.readable.getPage(page_idx)

            # TODO: Figure out what pages to pull and how to update this without refreshing like 30 tabs at once
            resizeStackedWidgetFlag = self.pageWidgets[idx] == self.currPageWidget
            # if resizeStackedWidgetFlag:
            self.logger.debug(f"From SA resize: Resize idx {idx} page_idx {page_idx} into {idx_offset_from_curr}")
            self.resizePage(qlabel, qimg, resizeFlag=resizeStackedWidgetFlag) # NOTE: Resize the pixmap instead?
            
            # QApplication.processEvents() # FIXME: DO NOT USE, this can cause infinite recursion and crash

    def resizeAllPageResolver(self) -> None:
        """
        Resize all pages (except displayed page) based on delayed QTimer from the resizeEvent
        Assume all pages are loaded during the resize but ResizePage will ignore unloaded pages
        """
        pageRange = self.getPageRange()
        self.logger.debug(f"Timeout on resizeTimer: resizing unviewedPages to {self.size()}")

        # FIXME: Possible for user to resize then change currPageIdx before this resolves
        
        for idx in range(len(self.pageWidgets)):
            page_idx = pageRange[idx]
            if page_idx == self.currPageIdx:
                continue # Already resized
            
            idx_offset_from_curr = pageRange[idx] - self.currPageIdx # Line up page range with currPage
            qlabel = self.currPageWidget[idx_offset_from_curr].val
            qimg = self.readable.getPage(page_idx)
            self.logger.debug(f"From Timer resize: Resize page_idx {page_idx}: idx {idx} <- {idx_offset_from_curr}")
            self.resizePage(qlabel, qimg, resizeFlag=(self.pageWidgets[idx] == self.currPageWidget))

    # def keyPressEvent(self, event:QKeyEvent):
    #     "Key handler"
    #     print(f"Recieved event {event}")

    def loadPage(self, qlabel:QLabel, page_idx:int, hardLoad:bool=False) -> None:
        """
        Load a page (either lazy or hard), then display/resize it into the qlabel
        If hardLoad, load the page synchronously and resize/display it
        If not, send to scheduler then call back as if hard-loaded
        """
        self.logger.debug(f"{'Hard' if hardLoad else 'Lazy'} loaded page_idx {page_idx} for {self.readable.details.title}")
        if hardLoad:
            qimg = self.readable.getPage(page_idx, cacheOnly=False) # hardload if forced
        else: # Send to scheduler 
            ComicPanel.MAIN_WINDOW_REF.schedulePageLoad(self.readable, page_idx,
                partial(self.loadPage, qlabel, page_idx, True))
            return
        
        self.resizePage(qlabel, qimg, resizeFlag=(qlabel==self.currPageWidget.val))

    def resizePage(self, qlabel:QLabel, qimg:QImage, resizeFlag=False):
        """
        Called when image is loaded & displayed.  (and on RESIZE (but maybe scale pixmap instead of redrawing?))
        If the image is vertical or square, make QImage max width the current viewbox. (image is already centered)
        If horizontal, allow image to scale horizontally relative to previous img ratio
        """

        if not qimg: # Do not resize/display, ignore resize request
            self.logger.warn(f"Image is not available, resize was ignored")
            return
        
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
            # imgRatioAvg = img_ratio # Set to current
            # if len(self.imgRatioAvg) > 0:
            #     imgRatioAvg = sum(self.imgRatioAvg) / len(self.imgRatioAvg)

            # NOTE: Might be better to set pageSpread manually.
            if True: # or imgRatioAvg * 1.9 > img_ratio: # Page is not a spread of page average, max width
                # self.logger.info(f"Displaying horizontal page as max_width {img_ratio} vs {[float(f'{n:.2f}') for n in self.imgRatioAvg]}")
                self.logger.debug(f"Displaying horizontal page as max_width {img_ratio:.2f}")
                width = scrollAreaSize.width()
                qlabel.setFixedWidth(width)

                self.timing.startWatch('setpixmap')
                qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)))
                self.logger.debug(f"Set pixmap took {self.timing.stopWatchMs('setpixmap')}ms")

                height = width / img_ratio
                qlabel.setFixedHeight(height)
            else: # DISABLED This is a spread, use the same height as other vertical pages
                self.logger.debug(f"Displaying horizontal page as spread {img_ratio} vs {self.imgRatioAvg}")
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
            # qimg = self.readable.getPage(preloadPageIdx, cacheOnly=False)
            # self.resizePage(lastPageWidget.val, qimg, resizeFlag=False)
            self.loadPage(lastPageWidget.val, preloadPageIdx, hardLoad=False)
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
        self.readable.unloadAllPages()
        pass

class ReadableLibrary(QScrollArea):
    """
    A Library displays all comics given to it as ComicPanels
    Might get changed slightly to accommodate Shelves
    """
    # TODO: Add support for different view

    propFmt:QTextCharFormat = None
    objFmt:QTextCharFormat = None
    compareFmt:QTextCharFormat = None
    valueFmt:QTextCharFormat = None
    operatorFmt:QTextCharFormat = None

    def setCharFormats(logger:logging.Logger):
        "Set class formats"
        ReadableLibrary.propFmt = QTextCharFormat()
        ReadableLibrary.propFmt.setForeground(QBrush(QColor('orange')))

        ReadableLibrary.objFmt = QTextCharFormat()
        ReadableLibrary.objFmt.setForeground(QBrush(QColor('darkorange')))
        
        ReadableLibrary.compareFmt = QTextCharFormat()
        ReadableLibrary.compareFmt.setForeground(QBrush(QColor('lightblue')))

        ReadableLibrary.valueFmt = QTextCharFormat()
        ReadableLibrary.valueFmt.setForeground(QBrush(QColor('teal')))

        ReadableLibrary.operatorFmt = QTextCharFormat()
        ReadableLibrary.operatorFmt.setForeground(QBrush(QColor('white')))

        logger.info("Set char formats for syntax")

    def __init__(self:"ReadableLibrary", DB:DB_Manager):
        """
        Create Readable Library
        TODO: Pass in a list of readables to display
        """
        super(ReadableLibrary, self).__init__()

        self.cellCount = 0
        self.columnCount = 5
        self.logger = logging.getLogger("ReadableLibrary")
        
        if not ReadableLibrary.propFmt:
            ReadableLibrary.setCharFormats(self.logger)

        # Generate home/library tab. TODO: Change to flow layout
        self.resizeEvent = self.libSAResizeHandler
        self.gLayout = QGridLayout()
        # TODO: Dynamically set height/sizeHint based on layout contents
        # self.gLayout.setSizeConstraint(QGridLayout.SizeConstraint.SetMaximumSize)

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
        self.searchTextEdit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        height = self.searchTextEdit.fontMetrics().height()
        # self.searchTextEdit
        self.searchTextEdit.setFixedHeight(self.searchTextEdit.document().size().height()+3)
        # self.searchTextEdit.setMaximumHeight(30) # Use FontMetrics class for font sizes if necessary
        # TODO: Add X button
        self.searchWidget.setStyleSheet('color: snow; background-color: rgba(20,20,20,70%); font-weight: 800; white-space: pre')
        self.searchWidget.layout().addWidget(self.searchTextEdit)
        self.searchWidget.setFixedWidth(250)
        self.searchWidget.move(self.width()-self.searchWidget.width(), 0) # move this on resize
        
        self.searchTextEdit.setStyleSheet('color: lightgray; background-color: rgba(70,20,20,70%)')
        self.searchTextEdit.textChanged.connect(self.handleSearchTextStr)
        self.searchTextEdit.cursorPositionChanged.connect(self.handleCursorPosChange)
        self.searchTextEdit.superKeyPressEvent = self.searchTextEdit.keyPressEvent
        self.searchTextEdit.keyPressEvent = self.handleSearchKeyPress

        # self.searchList:QWidget = QWidget(parent=self.searchWidget)
        # self.searchList.setLayout(QVBoxLayout())
        # self.searchList.layout().setSpacing(0)
        # self.searchList.layout().setContentsMargins(0,0,0,0)
        

        # for obj in range(6):
        #     qlabel = QLabel(f"obj {obj}")
        #     # qlabel.setContentsMargins(0,0,0,0)
        #     # qlabel.setMargin(0)
        #     # qlabel.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.MinimumExpanding)
        #     # self.logger.info(f"{qlabel.contentsRect()} {qlabel.size()}")
        #     self.searchList.layout().addWidget(qlabel)

        # # self.searchList.setStyleSheet('color: snow; background: purple; border-color: red;\
        # #     padding-bottom:0px; padding-top:0px; margin-top: 0px; margin-bottom: 0px')
        # self.searchList.move(10,30)
        # self.searchList.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        # self.searchList.setMinimumHeight(150)
        # self.searchList.layout().setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)
        
        self.setVerticalScrollBar(TransparentScrollBar(autoHide=False))

        # Grid -> Container -> ScrollArea -> CenterTab
        self.containerWidget = QWidget()
        self.containerWidget.resizeEvent = self.libraryWidgetResizeHandler
        self.containerWidget.setLayout(self.gLayout)
        self.setWidget(self.containerWidget)
        # self.logger.debug(f"Scroll Area policy is {self.libraryScrollArea.sizePolicy().horizontalPolicy(), self.libraryScrollArea.sizePolicy().verticalPolicy()}")

        self.containerWidget.setStyleSheet('QWidget { background-color: purple }')
        self.setStyleSheet('QScrollArea:vertical { background-color: purple; background: purple } ')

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

    def highlightSearchString(self, search_string:str):
        "Highlight search string by encasing html within text"

        # TODO: Use QTextCharFormat for highlighting instead of HTML

        searchArr, textHintArr = parseSearchString(search_string)
        hint_pt = 0

        cursorPos:int = self.searchTextEdit.textCursor().position()
        currCursor:QTextCursor = self.searchTextEdit.textCursor()

        propFmt = QTextCharFormat()
        propFmt.setForeground(QBrush(QColor('orange')))
        hint_pt = 0
        linkFmt = {
            'obj': ReadableLibrary.operatorFmt,
            'prop': ReadableLibrary.propFmt,
            'value': ReadableLibrary.valueFmt,
            'compareOp': ReadableLibrary.compareFmt
        }

        # self.logger.info(f'string text is {search_string}')

        self.searchTextEdit.blockSignals(True)

        for searchTerm in searchArr:
            if isinstance(searchTerm, SearchExp):
                for attr in SearchExp.attrStrings:
                    if getattr(searchTerm, attr, None):
                        textHint = textHintArr[hint_pt]
                        currCursor.setPosition(textHint[0], QTextCursor.MoveMode.MoveAnchor)
                        currCursor.setPosition(textHint[1], QTextCursor.MoveMode.KeepAnchor)
                        currCursor.setCharFormat(linkFmt[attr])
                        hint_pt += 1
            elif isinstance(searchTerm, SearchExp.Term):
                textHint = textHintArr[hint_pt]
                currCursor.setPosition(textHint[0], QTextCursor.MoveMode.MoveAnchor)
                currCursor.setPosition(textHint[1], QTextCursor.MoveMode.KeepAnchor)
                currCursor.setCharFormat(ReadableLibrary.operatorFmt)
                hint_pt += 1
        
        currCursor.setPosition(cursorPos, QTextCursor.MoveMode.MoveAnchor)

        self.searchTextEdit.setTextCursor(currCursor)
        self.searchTextEdit.blockSignals(False)

    def handleSearchTextStr(self):
        "Handle syntax highlighting of text when changed"

        # self.logger.info('text got changed')

        text_str = self.searchTextEdit.toPlainText()
        
        self.highlightSearchString(text_str)

    def handleCursorPosChange(self):
        """Handle text suggestions and etc when cursor position gets changed
        Note this happens before textChange
        """
        # self.logger.info('cursor pos got changed')
        pass
        # NOTE: Triggered when text is inserted/deleted
        # NOTE: Handles index selection when mouse used

        cursorPosition = self.searchTextEdit.textCursor().position()
        # self.logger.info(f"Triggers when text is inserted")

    def handleSearchKeyPress(self, keyEvent:QKeyEvent):
        "Do any special handling on keys for searching"

        # self.logger.info(f'key {keyEvent.key()}')
        if keyEvent.key() == Qt.Key.Key_Return:
            # self.logger.info('ignoring enter press')
            pass
        else:
            self.searchTextEdit.superKeyPressEvent(keyEvent)