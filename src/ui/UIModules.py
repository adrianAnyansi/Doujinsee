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
        
from typing import Iterator, List, Set, Tuple, Dict, Any
from functools import reduce, partial
from queue import Queue
from random import randint
from pathlib import Path
from math import ceil
from threading import Lock
import time

from data.DatabaseModules import Readable, DB_Manager, AppSettings
from data.IndexModule import IndexTerm
from Scripting import QThreadSignals
from ui.FlowLayout import FlowLayout
from ui.UIWidgets import SearchWidget, SuggestionWidget, SettingsProperty, \
     TransparentScrollBar, SettingsProperty, QCustomTextEdit
from dds_utils import Image_Framing, LLNode, AppTiming, fuzz, \
    genRandomStr, getFirstTrue, is_release, GLOBAL_REF_OBJECT, PerfTimer, bytesToUnits, \
        ternaryIfIfElse, getDataFile

from util.SearchExpModule import SearchExp
from data.ComicFileSystem import ComicFile
from ui.UIDataView import VolumeComicListEditor, CollapsableWidget


class ReadableSignals(object):
    openComicSignal:pyqtSignal = pyqtSignal(Readable, name="open_comic_signal")
    openAndReadComicSignal:pyqtSignal = pyqtSignal(Readable, name="open_read_comic_signal")
    editComicDetailsSignal:pyqtSignal = pyqtSignal(Readable, name="edit_comic_details_signal")



class ComicPanel (QFrame):
    """
    Displays a comic/volume in the library. 
    Displays a cover page and icons to give info about it.
    Can be clicked to reveal more details
    Can be double-clicked to open the comic as a new tab.
    """
    PAGE_ICON_RADIUS:int = 32
    # TODO: Perform certain tranformations on super tall/wide pictures*
    COVER_PAGE_V_WIDTH:int = 149 #159
    COVER_PAGE_H_HEIGHT:int = 284 # Center image within this box
    # TODO: formalize right column width
    RIGHT_SIDE_WIDTH:int = 35
    COVER_PAGE_H_WIDTH:int = COVER_PAGE_V_WIDTH * 2 + RIGHT_SIDE_WIDTH # cover + right_icons + spacing + cover. So gotta pass that info

    BOTTOM_HEIGHT:int = 25

    classLogger:logging.Logger = logging.getLogger("ComicPanel")

    # Signals are declared as class variables but used as instances
    
    openComicSignal:pyqtSignal = ReadableSignals.openComicSignal
    openAndReadComicSignal:pyqtSignal = ReadableSignals.openAndReadComicSignal
    editComicDetailsSignal:pyqtSignal = ReadableSignals.editComicDetailsSignal

    # Required global reference to the Main Window
    MAIN_WINDOW_REF = None

    def __init__(self, readable:Readable):
        """
        New init that creates a blank image BG & displays other info
        """
        super(ComicPanel, self).__init__(parent=None)
        
        self.readable = readable # details included in readable
        self.readable._antenna.detailChangedSgl.connect(self.refreshDetails)
        self.readable._antenna.madeNewCoverImgSgl.connect(self.showCoverImage, type= Qt.ConnectionType.QueuedConnection)
        self.timing = AppTiming()

        self.gridLayout = QGridLayout()
        self.gridLayout.setVerticalSpacing(0)
        self.gridLayout.setHorizontalSpacing(2)
        horizontalOffset:int = int(self.gridLayout.horizontalSpacing() + ComicPanel.RIGHT_SIDE_WIDTH)

        self.imageLabel:QLabel = QLabel()
        # set up imageLabel later, for now set to default vertical size
        # self.imageLabel.setFixedSize(ComicPanel.COVER_PAGE_V_WIDTH, ComicPanel.COVER_PAGE_H_HEIGHT)
        self.imageLabel.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter) # NOTE: Maybe center based on vertical/horiz
        self.imageLabel.setStyleSheet("QLabel { background-color: lightgray }")

        # Set title to max width
        self.titleLabel:QLabel = QLabel(readable.details.title)
        self.titleLabel.setToolTip(readable.details.title)
        textShadow:QGraphicsDropShadowEffect = QGraphicsDropShadowEffect()
        textShadow.setBlurRadius(2)
        textShadow.setOffset(2)
        textShadow.setColor(QColor("black"))
        self.titleLabel.setGraphicsEffect(textShadow)
        self.titleLabel.setMaximumWidth(ComicPanel.COVER_PAGE_V_WIDTH + horizontalOffset)
        self.titleLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.titleLabel.setFont(QFont('Candara', 11, weight=600))
        self.titleLabel.setStyleSheet("""
            QLabel {
            background-color: rgba(74, 2, 64, 150); 
            background: transparent;
            color: white;
            padding-top: 0.1em;
            }
            """)


        self.artistLabel:QLabel = QLabel(', '.join(readable.details.artists.strList))
        self.artistLabel.toolTip = readable.details.artists.strList
        self.titleLabel.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.artistLabel.setFont(QFont('Candara', 9, weight=600))
        self.artistLabel.setStyleSheet("""background: transparent; color: lightgray; padding-top: 0.1em""")

        # img_ratio = qimg.width() / qimg.height()
        # self.resizeImgAndTitle(Image_Framing.VERTICAL)
        self.imageLabel.setFixedHeight(ComicPanel.COVER_PAGE_H_HEIGHT)
        self.imageLabel.setMinimumWidth(ComicPanel.COVER_PAGE_V_WIDTH)

        # Page Num Label
        self.pageNumLabel:QLabel = QLabel(str(self.readable.pageCount))
        self.pageNumLabel.setFixedWidth(ComicPanel.RIGHT_SIDE_WIDTH)
        self.pageNumLabel.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
        self.pageNumLabel.setStyleSheet("""background-color: green; color: snow; 
            font-weight: 800; padding:2px; border-radius: 5px""")

        # TODO: Ranking, Overlays, etc

        self.gridLayout.setRowStretch(0,1) # Allow row 0 to stretch for image size
        self.gridLayout.setRowStretch(1,0) # Allow row 0 to stretch for image size

        self.gridLayout.setColumnStretch(0,1) # Allow row 0 to stretch for image size
                                           # NOTE: Row, col, rowspan, colspan
        self.gridLayout.addWidget(self.imageLabel, 0, 0, 4, 2, Qt.AlignmentFlag.AlignCenter)
        self.gridLayout.addWidget(self.pageNumLabel, 2, 1, Qt.AlignmentFlag.AlignLeft)
        self.gridLayout.addWidget(self.artistLabel, 4, 0, 1, 2, Qt.AlignmentFlag.AlignCenter)
        self.gridLayout.addWidget(self.titleLabel, 5, 0, 1, 2, Qt.AlignmentFlag.AlignCenter)

        self.setMouseTracking(True)
        self.setLayout(self.gridLayout)

    def refreshDetails(self):
        """ Update the details shown based on the Readable Details/etc"""

        self.titleLabel.setText(self.readable.details.title)
        self.titleLabel.setToolTip(self.readable.details.title)

        self.artistLabel.setText(', '.join(self.readable.details.artists.strList))
        self.artistLabel.toolTip = self.readable.details.artists.strList

        self.pageNumLabel.setText(str(self.readable.pageCount))


    def showCoverImage(self, qimg:QImage):
        "Update image label with cover image"

        # NOTE: filename var check is not fast should
        if self.readable.coverImageFileName:
            self.classLogger.debug(f"Showing image {self.readable.coverImageFileName} from readable {self.readable}")
        else:
            self.classLogger.debug(f"Showing new image from readable {self.readable}")
        
        # NOTE: If DNE, do/show nothing # TODO: Dont send signal if the image doesn't exist
        if qimg.size().height() == 0:
            self.classLogger.warning(f"Image not found/retrieved from {self.readable}")
            return

        qpixmap:QPixmap = QPixmap.fromImage(qimg.scaledToHeight(self.imageLabel.height(),
                Qt.TransformationMode.FastTransformation)) # Already near/close to same height

        # formalize and move out of this image
        paintbrush:QPainter = QPainter(qpixmap)
        
        if self.readable.orphaned:
            paintbrush.fillRect(QRect(0,0,20,80), QColorConstants.DarkBlue)

        elif self.readable.getAllComicFiles()[0].type == ComicFile.FOLDER:
            # paintbrush:QPainter = QPainter(qpixmap)
            # paintbrush.setPen(QColorConstants.Red)
            # paintbrush.setBackground(QColorConstants.Red)
            paintbrush.rotate(45.0)
            paintbrush.fillRect(QRect(0,-20,20,80), QColorConstants.Red)
            paintbrush.resetTransform()


        if paintbrush:
            paintbrush.end()

        self.imageLabel.setPixmap(qpixmap)

        GLOBAL_REF_OBJECT.status1.setText(f"{'New ' if not self.readable.coverImageFileName else ''}Cover Img: {self.readable.id}")
        self.imageLabel.update()
        img_width:int = int(self.imageLabel.pixmap().width())
        # TODO: Link title & artist width to this value
        self.titleLabel.setMaximumWidth(img_width-2)

    def resizeImgAndTitle(self, ratio:float):
        "Resize image and corresponding title bit"
        # Add super vertical* to if-else
        if ratio < Image_Framing.VERTICAL:
            self.imageLabel.setFixedSize(ComicPanel.COVER_PAGE_V_WIDTH, ComicPanel.COVER_PAGE_H_HEIGHT)
            self.titleLabel.setMaximumWidth(ComicPanel.COVER_PAGE_V_WIDTH + int(self.gridLayout.horizontalSpacing()) + ComicPanel.RIGHT_SIDE_WIDTH)
        else:
            img_width = int(ratio * ComicPanel.COVER_PAGE_H_HEIGHT)
            self.imageLabel.setFixedSize(img_width, ComicPanel.COVER_PAGE_H_HEIGHT)
            self.titleLabel.setMaximumWidth(img_width + int(self.gridLayout.horizontalSpacing()) )

    def enterEvent(self, event:QMouseEvent) -> None:
        self.setStyleSheet("QFrame {background-color: #9f22a3}")

    def leaveEvent(self, event:QMouseEvent) -> None:
        self.setStyleSheet("") # reset the stylesheet

    def mouseDoubleClickEvent(self, event:QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.classLogger.debug(f"Double-click = Read {self.readable}")
            self.openAndReadComicSignal.emit(self.readable) # TODO: Fix this btw

    def mousePressEvent(self, event:QMouseEvent):
        if event.button() == Qt.MouseButton.MiddleButton:
            self.classLogger.debug(f"Middle-click = Open {self.readable}")
            self.openComicSignal.emit(self.readable)
        elif event.button() == Qt.MouseButton.RightButton:
            self.classLogger.debug(f"Right-click = Edit/Details {self.readable}")
            self.editComicDetailsSignal.emit(self.readable)
        # TODO: Handle middle mouse click here to open in new tab. Double click should go to tab
        
    class LoadCreateCoverImage(QRunnable):
        "Thread for loading cover image"
        def __init__(self, readable:Readable, type=None) -> None:
            super().__init__()
            self.readable:Readable = readable
            self.deleted = False

        def run(self):
            self.readable.genCoverThumbnail()
            # fuzz(3)
            self.deleted = True

    # class LoadCreateCoverImage(QRunnable):
    #     "Thread for loading cover image"
    #     def __init__(self, readable:Readable) -> None:
    #         super().__init__()
    #         self.readable:Readable = readable
    #         self.deleted = False

    #     def run(self):
    #         self.readable.generateCoverThumbnail()
    #         # fuzz(3)
    #         self.deleted = True




class ComicReader(QScrollArea):
    """
    This is the main reader for comics/pictures. It takes up the 100% parent width and has 
    different display options.
    
    See implementation notes 
    """

    closeReaderSgl = pyqtSignal()

    PAGE_V_MAX_WIDTH = 1400
    MOUSE_CONTROL_PCT = 0.4 # Must be a value below 0.5

    def __init__(self, readable:Readable, inputSize=None, initialPageIdx:int=0, prefetchAmount:int=3, backgroundLoad=False, parent=None):
        super(ComicReader, self).__init__(parent=parent)

        self.logger:logging.Logger = logging.getLogger("ComicReader")
        self.logger.debug(f"ComicReader displaying {readable.details.title}")

        self.setStyleSheet("""
            QMenu {
                background-color:purple; 
                color: white;
                font-weight: bold;
                }
            QMenu::item[objectName^="closeMenu"]:selected {
                background-color: red; 
                color: darkblue;
                }
            QMenu::item#closeMenu:selected {
                background-color: red; 
                color: darkblue;
                }
            QMenu::item:selected {
                background-color: pink; 
                color: darkblue;
                }
            """)

        # TODO: Separate UI and logic if possible
        self.readable:Readable = readable
        self.debug:bool = False
        self.deleteConn = self.readable._antenna.deletedDiskSgl.connect(lambda: self.closeReaderSgl.emit())
        self.timing = AppTiming()
        # NOTE: if readable is a volume, some UI stuff will be different

        self.detailPane:DetailsPane = None
        self.detailPaneFocusEl:QWidget = None

        # Odd number, min 1. Represents the number of pages loaded at once INCLUDING current
        self.prefetchPageCount:int = max(1, prefetchAmount if prefetchAmount % 2 == 1 else prefetchAmount - 1)
        if prefetchAmount % 2 == 0:
            self.logger.warning(f"Prefetch page count was {prefetchAmount}. Correcting to {self.prefetchPageCount}")
        # TODO: Logic to unload pages stored here
        self.currPageIdx:int = initialPageIdx
        self.pageCount:int = readable.pageCount

        # UI Time
        # -------------------------------------------
        self.setFrameShape(QFrame.Shape.NoFrame)
        
        self.mouseRightControl:QWidget = QWidget(parent=self)
        self.mouseLeftControl:QWidget  = QWidget(parent=self)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.hiddenVSB = self.verticalScrollBar()

        self.VscrollBar = TransparentScrollBar(autoHide=True, parent=self, 
            scrollBarLink=self.hiddenVSB, widthPx=16)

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
        self.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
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
            
            self.currPageWidget.val.setFixedSize(self.size())
            # TODO: Defer hardload if backgroundOpen
            self.loadPage(self.currPageWidget.val, page_idx, hardLoad=(not backgroundLoad and (page_idx == initialPageIdx)), 
                skipDisplay=True)
            
            self.currPageWidget = self.currPageWidget[1] # Move forward by 1
            QApplication.processEvents() 

        # Correct to right index
        self.currPageWidget = self.currPageWidget[initialPageIdx - pageRange[0]]
        
        # # If GIF, start watching
        # if self.currPageWidget.val.movie():
        #     self.logger.info("Started movie early")
        #     self.currPageWidget.val.movie().start()


        # Mouse controls [Actions]
        # -------------------------------------------------------

        # Use map for stuff, this is really verbose
        borderWidth = 0 if is_release() else 1
        self.mouseRightControl.setStyleSheet(f'background: transparent; border: {borderWidth}px dashed red')
        self.mouseLeftControl.setStyleSheet(f'background: transparent; border: {borderWidth}px dashed blue')
        self.mouseRightControl.move(600, 0)
        self.mouseLeftControl.move(0, 0)

        self.mouseRightControl.mousePressEvent = partial(self.handleMouseCtrlClickEvent, rightBool=True)
        self.mouseLeftControl.mousePressEvent = partial(self.handleMouseCtrlClickEvent, rightBool=False)
        def mouseControlWheelHandler (event:QWheelEvent):
            event.ignore()
            self.wheelEvent(event)
        self.mouseRightControl.wheelEvent = mouseControlWheelHandler
        self.mouseLeftControl.wheelEvent = mouseControlWheelHandler

        # Key controls [Actions]
        self.nextPageAction = QAction(self)
        self.nextPageAction.setShortcuts([Qt.Key.Key_Period, Qt.Key.Key_Right]) #Qt.Key.Key_L, 
        self.nextPageAction.triggered.connect(partial(self.changePage, forwards=True))
        
        self.prevPageAction = QAction(self)
        self.prevPageAction.setShortcuts([Qt.Key.Key_Comma, Qt.Key.Key_Left])
        self.prevPageAction.triggered.connect(partial(self.changePage, forwards=False))

        def scrollAmount(dist):
            self.verticalScrollBar().setValue(int(self.verticalScrollBar().value() - dist*0.8))

        upAction, downAction = QAction(self), QAction(self)
        upAction.setShortcuts([Qt.Key.Key_Up])
        downAction.setShortcuts([Qt.Key.Key_Down])
        upAction.triggered.connect(lambda: scrollAmount(50))
        downAction.triggered.connect(lambda: scrollAmount(-50))

        self.addActions([downAction, upAction])
        
        # TODO: 0 goes to start, support going to a particular idx
        # self.goToStart = QAction(self)
        # self.goToStart.setShortcuts([Qt.Key.Key_0])
        # self.goToStart.triggered.connect(partial(self.changePage, forwards=False))

        self.toggleDebugAction = QAction("Debug", self)
        self.toggleDebugAction.setShortcut(Qt.Key.Key_D)
        self.toggleDebugAction.triggered.connect(partial(self.toggleDebugMenu, None))

        self.detailAction = QAction("Open Detail", self)
        # self.detailAction.setShortcut(QKeySequence("Ctrl+D")) # Cannot set 2 things to same shortcut
        self.detailShortcut = QShortcut(QKeySequence("Ctrl+D"), self, self.toggleDetailPane)
        self.detailAction.triggered.connect(self.toggleDetailPane)

        self.addActions([self.nextPageAction, self.prevPageAction, 
            self.toggleDebugAction, self.detailAction])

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
        # self.readableTitle = QLabel(f"{self.readable.mapToComicFileAndFileIdx(0)[0].filename}", parent=self)
        cf, pg_map_idx = self.readable.mapToComicFileAndFileIdx(0)
        self.readableTitle = QLabel(f"{cf.directoryList[pg_map_idx]}", parent=self)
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

    def updateDebugMenu(self):
        """
        Update all debug text
        """

        if self.debug:
            self.pageNumLabel.setText(f"{self.currPageIdx+1}/{self.pageCount}")
            self.pageNumLabel.adjustSize()
            
            cf, pg_map_idx = self.readable.mapToComicFileAndFileIdx(self.currPageIdx)
            self.readableTitle.setText(f"{cf.directoryList[pg_map_idx]}")
            self.readableTitle.adjustSize()

            bci = lambda x: f"|{x}|" if x == self.currPageIdx else str(x)
            self.pageLoadedLabel.setText(f"[{','.join([bci(x) for x in self.debugPageRange])}] \ [{','.join([bci(x) for x in self.getPageRange()])}]")
            self.pageLoadedLabel.adjustSize()
            qimg:QImage = self.readable.getPage(self.currPageIdx)

            if isinstance(qimg, QMovie):
                qmovie:QMovie = qimg
                qimg = qmovie.currentImage()
                dimensions = f"{qimg.size().width()}x{qimg.size().height()}"
                # TODO: For filename & size need to reach back into ComicFile to get them
                cf, int_page_idx = self.readable.mapToComicFileAndFileIdx(self.currPageIdx)
                filename = cf.directoryList[int_page_idx]
                self.imageFormat.setText(f"{filename} \ {dimensions} \ {'??'}MB") # bytes to MB
            
            elif qimg:
                dimensions = f"{qimg.size().width()}x{qimg.size().height()}"
                self.imageFormat.setText(f"{qimg.format()} \ {dimensions} \ {qimg.sizeInBytes()/2**20:.2f}MB") # bytes to MB
            else:
                self.imageFormat.setText(f"Image not found")
            self.imageFormat.adjustSize()

    def toggleDebugMenu(self, force=None):
        "Show/Hide Debug labels"
        # self.logger.info(f"Toggle debug into {force}/{self.debug}")
        self.debug = force if force != None else not self.debug

        for qObject in self.debugList:
            qObject.setVisible(self.debug)

        if self.debug:
            self.updateDebugMenu()

    def handleMouseCtrlClickEvent(self,  mouseEvent:QMouseEvent, rightBool:bool):
        "Handle mouse control events"
        if mouseEvent.button() == Qt.MouseButton.LeftButton:
            self.changePage(rightBool)
        elif mouseEvent.button() == Qt.MouseButton.RightButton:
            contextEv = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, mouseEvent.pos())
            # self.mousePressEvent(mouseEvent)
            self.contextMenuEvent(contextEv)
            mouseEvent.ignore()

    def wheelEvent(self, scrEvent:QWheelEvent) -> None:
        """
        Scroll handler so I can go faster for the love of god
        """
        
        dist = scrEvent.angleDelta().y() # -negative is downwards
        # but scrollbar uses computer graphics formats
        self.verticalScrollBar().setValue(int(self.verticalScrollBar().value() - dist*0.8))
            
    def contextMenuEvent(self, ctxMenuEvent:QContextMenuEvent):
        "Show context Menu with options"

        ctxMenu:QMenu = QMenu(self)
        ctxMenu.addAction(self.detailAction)
        closeAction = QAction("Close", self)
        closeAction.setObjectName("closeMenu")
        closeAction.triggered.connect(lambda: self.closeReaderSgl.emit())
        ctxMenu.addAction(closeAction)
        # ctxMenu.addAction(None, "Close", lambda: self.closeReaderSgl.emit())
        ctxMenu.exec(ctxMenuEvent.globalPos())

    def toggleDetailPane(self):
        "Show or hide Detail Pane"

        if not self.detailPane or not self.detailPane.isVisible():
            if not self.detailPane:
                sgtWidget = GLOBAL_REF_OBJECT.ISW_WIDGET
                self.detailPane = DetailsPane(sgtWidget, self)
                
                self.detailPane.move(0,0)
                self.detailPane.setMinimumHeight(600)
                self.detailPane.detailsCloseSgl.connect(self.toggleDetailPane)

            self.detailPane.show()
            self.detailPane.setReadable(self.readable)

            if self.detailPaneFocusEl:
                self.detailPaneFocusEl.setFocus(Qt.FocusReason.PopupFocusReason)
        else:
            self.detailPaneFocusEl = self.detailPane.focusWidget()
            self.detailPane.hide()


    def resizeEvent(self, re:QResizeEvent) -> None:
        """
        This event is triggered when scrollarea is added or when centerWindow is changed
        ScrollArea is resized by the TabWidget resize, this resizes the images
        """
        # Automatically the scrollarea will resize to the max width/height of the parent tabWidget
        # But the stackedWidget/pages will not. 
        # So resize page to scrollarea THEN resize stackedWidget to fit scrollarea

        # Resize the scrollbar
        self.VscrollBar.move(re.size().width()-self.VscrollBar.sizeHint().width(), 0) # TODO: Vscroll resizes for some reason
        self.VscrollBar.setFixedHeight(int(re.size().height()))

        # Resize mouse controls
        for mouseControl in [self.mouseRightControl, self.mouseLeftControl]:
            mouseControl.setFixedSize(ceil(re.size().width() * ComicReader.MOUSE_CONTROL_PCT), re.size().height())
        self.mouseRightControl.move(ceil(re.size().width() * (1-ComicReader.MOUSE_CONTROL_PCT)), 0)

        self.resizeTimer.stop() # Stop and restart timer

        # Resize all pages to fit the new width from scrollarea
        pageRange = self.getPageRange()
        self.logger.log(logging.DEBUG, f"ScrollArea RESIZE: size {re.oldSize()} {re.size()} RANGE {pageRange} currIdx {self.currPageIdx}")
        
        self.loadPage(self.currPageWidget.val, self.currPageIdx, hardLoad=False) # Reload/resize current page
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
            self.logger.log(logging.NOTSET, f"From SA resize: Resize idx {idx} page_idx {page_idx} into {idx_offset_from_curr}")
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
            if isinstance(qimg, QMovie):
                continue # dont resize TODO: Review this
            self.logger.log(logging.NOTSET, f"From Timer resize: Resize page_idx {page_idx}: idx {idx} <- {idx_offset_from_curr}")
            self.resizePage(qlabel, qimg, resizeFlag=(self.pageWidgets[idx] == self.currPageWidget))

    # def keyPressEvent(self, event:QKeyEvent):
    #     "Key handler"
    #     print(f"Recieved event {event}")

    def loadPage(self, qlabel:QLabel, page_idx:int, hardLoad:bool=False, lazyCallback:bool=False, skipDisplay:bool=False) -> None:
        """
        Load a page (either lazy or hard), then display/resize it into the qlabel
        If hardLoad, load the page synchronously and resize/display it
        If not, send to scheduler then call back as if hard-loaded
        lazyCallback is a system variable, simply changes logs and acts like hardload
        skipDisplay should be used to skip displaying the image (i.e if the ComicReader is expecting a resize)
        """
        preText = ternaryIfIfElse(hardLoad, lazyCallback, 'Hard', "Lazy↺", "Lazy")
        self.logger.debug(f"{preText} loaded page_idx {page_idx} for {self.readable.details.title}")
        if hardLoad or lazyCallback:
            qimg = self.readable.getPage(page_idx, cacheOnly=False) # hardload if forced
        else: # Send to scheduler and lazy load
            GLOBAL_REF_OBJECT.schedulePageLoad(self.readable, page_idx,
                partial(self.loadPage, qlabel, page_idx, hardLoad=False, lazyCallback=True))
            return

        if skipDisplay: 
            return
        
        if isinstance(qimg, QImage):
            self.resizePage(qlabel, qimg, resizeFlag=(qlabel==self.currPageWidget.val))
        elif isinstance(qimg, QMovie):
            qmovie:QMovie = qimg
            self.resizeMovie(qlabel, qmovie, resizeFlag=(qlabel==self.currPageWidget.val))

    def resizePage(self, qlabel:QLabel, qimg:QImage, resizeFlag=False):
        """
        Called when image is loaded & displayed.  (and on RESIZE (but maybe scale pixmap instead of redrawing?))
        If the image is vertical or square, make QImage max width the current viewbox. (image is already centered)
        If horizontal, allow image to scale horizontally relative to previous img ratio
        """

        if not qimg: # Do not resize/display, ignore resize request
            # TODO: Get qlabel ref so I know which one is not available, also further defer that resize
            self.logger.warning(f"Image is not available, resize was ignored")
            return
        
        self.timing.startWatch('resizePage')
        img_ratio:float = qimg.width() / qimg.height()
        scrollAreaSize = self.size()
        stackedPageWidget = qlabel.parentWidget() # self.stackPagesWidget is parentWidget
        self.logger.log(logging.NOTSET, f"ComicReader Page resize: {img_ratio}, container:{stackedPageWidget.size()}, SA size:{scrollAreaSize}")

        if img_ratio < Image_Framing.SQUARE:
            width:int = int(scrollAreaSize.width()) # Remove scrollbar width
            width = min(ComicReader.PAGE_V_MAX_WIDTH, width) # Max width but doesn't center
            qlabel.setFixedWidth(width)
            
            self.timing.startWatch('setpixmap')
            qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)))
            self.logger.log(logging.NOTSET, f"Set pixmap took {self.timing.stopWatchMs('setpixmap')}ms")

            height = int(width / img_ratio) # Rounds down
            qlabel.setFixedHeight(height)
        else:

            # NOTE: Might be better to set pageSpread manually.
            if True: # or imgRatioAvg * 1.9 > img_ratio: # Page is not a spread of page average, max width
                # self.logger.info(f"Displaying horizontal page as max_width {img_ratio} vs {[float(f'{n:.2f}') for n in self.imgRatioAvg]}")
                self.logger.debug(f"Displaying horizontal page as max_width {img_ratio:.2f}")
                width = scrollAreaSize.width()
                # qlabel.setFixedWidth(width)
                height = int(width / img_ratio) # Rounds down
                # qlabel.setFixedHeight(height)
                qlabel.setFixedSize(width, height)

                self.timing.startWatch('setpixmap')
                qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)))
                self.logger.log(logging.NOTSET, f"Set pixmap took {self.timing.stopWatchMs('setpixmap')}ms")


            else: # DISABLED This is a spread, use the same height as other vertical pages
                self.logger.log(logging.NOTSET, f"Displaying horizontal page as spread {img_ratio} vs {self.imgRatioAvg}")
                v_ratio = [img_r for img_r in self.imgRatioAvg if img_r < Image_Framing.SQUARE]
                height = scrollAreaSize.width() / v_ratio[0] # r = w/h so h = w/r
                qlabel.setFixedHeight(height)
                width = img_ratio / height # r=w/h so w=r/h
                qlabel.setFixedWidth(width)
                # NOTE: If qlabel causes a resize, SA will resize and force all other pages to resize
                # Need a flag to disable this to prevent this recursion and act as normal?

                self.timing.startWatch('setpixmap')
                qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(height, Qt.TransformationMode.SmoothTransformation)))
                self.logger.log(logging.NOTSET, f"Set pixmap took {self.timing.stopWatchMs('setpixmap')}ms")
        
        if resizeFlag:
            self.logger.debug(f"Resizing the ComicReader stackedWidget")
            self.resizeStackedWidget(height=True, width=True)

        self.logger.log(logging.NOTSET, f"ResizePage took {self.timing.stopWatchMs('resizePage')}ms")

    def resizeMovie(self, qlabel:QLabel, qmovie:QMovie, resizeFlag=False):
        """
        Called when QMovie is loaded or being resized. 
        QMovie is started by changePage so do nothing here
        """

        if not qmovie:
            self.logger.warning(f"QMovie doesn't exist, ignoring")
            return

        self.logger.debug(f"Resizing a QMovie here {self.readable} {qlabel}")

        # size:QSize = qmovie.scaledSize()
        # img_ratio:float = size.width() / size.height()
        # if qmovie.state() == QMovie.MovieState.NotRunning:
        #     qmovie.start()
        if qmovie.currentFrameNumber() == -1:
            qmovie.jumpToFrame(0)
        qimageCheck = qmovie.frameRect()
        img_ratio = qimageCheck.width() / qimageCheck.height()
        scrollAreaSize = self.size()
        stackedPageWidget = qlabel.parentWidget() # self.stackPagesWidget is parentWidget
        self.logger.log(logging.NOTSET, f"ComicReader Page resize: {img_ratio}, container:{stackedPageWidget.size()}, SA size:{scrollAreaSize}")
        
        if True or img_ratio < Image_Framing.SQUARE:
            width = scrollAreaSize.width() # Remove scrollbar width
            width:int = min(ComicReader.PAGE_V_MAX_WIDTH, width) # Max width but doesn't center
            qlabel.setStyleSheet("background:yellow")
            # qlabel.setFixedWidth(width)
            height = int(width / img_ratio)
            # qlabel.setFixedHeight(height)
            qlabel.setFixedSize(width, height)
            
            pt = PerfTimer('setpixmap')
            qmovie.setScaledSize(QSize(width, height))
            if qlabel.movie() != qmovie:
                qlabel.setMovie(qmovie)
            
            self.logger.log(logging.NOTSET, f"{pt.readStr()}")

        if resizeFlag:
            self.logger.debug(f"Resizing the ComicReader stackedWidget")
            self.resizeStackedWidget(height=True, width=True)

        if qlabel == self.currPageWidget[0].val: # If resizing on visible page, ensure GIF is playing
            self.styleVisiblePage()
            pass

        # Going to fill the page with GIFs

    def changePage(self, forwards=True):
        """
        Visually change page, then preloading the next page
        """

        dir = 1 if forwards else -1
        displayPageIdx = self.currPageIdx + dir

        if displayPageIdx < 0 or displayPageIdx >= self.pageCount:
            self.logger.debug(f"Page {displayPageIdx} out of range")
            return
        else:
            self.logger.log(logging.NOTSET, f"Change page: {self.currPageIdx} {'->' if forwards else '-<'} {displayPageIdx}. ")
        
        self.currPageWidget = self.currPageWidget[dir]
        self.currPageIdx += dir # Change page number
        self.stackPagesWidget.setCurrentWidget(self.currPageWidget.val) # Set current widget to new page
        self.resizeStackedWidget(height=True, width=True)
        self.verticalScrollBar().setValue(0) # reset to top of page
        self.styleVisiblePage(startFromBegin=True) # Start playing GIF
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
            self.logger.log(logging.NOTSET, f"Out of range, no preload {preloadPageIdx} for pageRange {list(self.getPageRange())}")

        if self.debug:
            self.updateDebugMenu()

    def styleVisiblePage(self, startFromBegin=False):
        """
        Helper function to init / start stuff for the visible page
        Currently only used to ensure that GIFs play on the first page
        """

        # TODO: Draw/Add widget for GIF visibility? Or etc
        qmovie:QMovie = self.currPageWidget.val.movie()
        
        if qmovie:
            if startFromBegin:
                qmovie.jumpToFrame(0)
            if qmovie.state() == QMovie.MovieState.NotRunning:
                self.logger.debug("Started movie")
                qmovie.setSpeed(101)
                qmovie.start()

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
            return range(self.pageCount - self.prefetchPageCount, self.pageCount) # FIXME: wrong, first one is unbounded
        else:
            return range(currPageIdx-self.prefetchPageCount//2, currPageIdx + self.prefetchPageCount//2+1)

    def setTabToolTip(self, tabBarTab:QTabBar, index:int):
        "Set location for tabbar to update the tooltip"

        # TODO: Make sure this is fast and redone per page change event
        self.tabBarTab:QTabBar = tabBarTab
        self.tabIndex = index
        self.refreshTabToolTip()

    def refreshTabToolTip(self, page_idx=None):
        "Set tab tooltip to current tab"
        # Implementation stolen from StackOverflow
        img = self.readable.getPage(0, False)
        img = img.scaled(100, 100, aspectRatioMode=Qt.AspectRatioMode.KeepAspectRatio,
            transformMode=Qt.TransformationMode.SmoothTransformation)
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        img.save(buffer, "PNG", 70)
        image_bytes = bytes(buffer.data().toBase64()).decode()
        self.tabBarTab.setTabToolTip(self.tabIndex, f'<img src="data:image/png;base64, {image_bytes}>')

    def destroy(self) -> None:
        "Due to memory limits, book resources should be destroyed after tabs are closed."
        # NOTE: Let Doujinsee unload the readable based on number of pages for now
        # self.readable.unloadAllPages()
        self.readable._antenna.deletedDiskSgl.disconnect(self.deleteConn)
        pass



class ReadableLibrary(QScrollArea):
    """
    A Library displays all comics given to it as ComicPanels
    Might get changed slightly to accommodate Shelves
    """
    # TODO: Add support for different view

    loadedPanels = pyqtSignal()
    openComicSignal:pyqtSignal = ReadableSignals.openComicSignal
    openAndReadComicSignal:pyqtSignal = ReadableSignals.openAndReadComicSignal

    QUEUE_NOCOVER_TIME = 20
    QUEUE_COVER_TIME = 1
    PANEL_TIME_PER_ITER = 40
    QUEUE_CHECK_INTERVAL = 100
    
    def __init__(self:"ReadableLibrary", suggestWidget:SuggestionWidget, initReadableList:List[Readable]=None,
        shelfFilter:SearchExp=None):
        """
        Create Readable Library
        """
        super(ReadableLibrary, self).__init__()

        # Internal variables
        self.displayReadableList:List[Readable] = []
        self.randomComicChosen = [None] * 10
        self.panelList:List[ComicPanel] = []
        self.threadList:List[QThread] = []

        # self.timing = AppTiming()
        self.loadComicPanelsTimer:PerfTimer = None # debug timer
        self.filterId:int = -1
        self.filterIdLock:Lock = Lock()

        # Shelf Filter
        self.shelfFilter:SearchExp = shelfFilter # filter
        DB_Manager.DB_ANTENNA.comicAddedSgl.connect(self.queueComic)
        DB_Manager.DB_ANTENNA.volumeAddedSgl.connect(self.queueComic)
        DB_Manager.DB_ANTENNA.comicDeletedSgl.connect(self.removeComic)
        DB_Manager.DB_ANTENNA.volumeAddedSgl.connect(self.removeComic)

        # Queuing system
        self.comicLoadQueue:List[Readable] = [] # FIXME: USE QUEUE
        self.comicLoadTimer:QTimer = QTimer()
        self.comicLoadTimer.setInterval(ReadableLibrary.QUEUE_CHECK_INTERVAL)
        self.comicLoadTimer.timeout.connect(self.evalComicQueue)
        self.pauseComicQueueBool:bool = True

        self.logger:logging.Logger = logging.getLogger("ReadableLibrary")

        # Set UI elements around main scrollarea
        self.resizeEvent = self.libSAResizeHandler
        self.setVerticalScrollBar(TransparentScrollBar(autoHide=False, 
            bg_color='purple', widthPx=14))
        self.setFrameShape(QFrame.Shape.NoFrame)

        # FlowLayout -> Container -> ScrollArea -> CenterTab
        self.containerWidget:QWidget = QWidget()
        self.containerWidget.resizeEvent = self.containerLibWidgetResizeHandler
        
        self.fLayout:FlowLayout = FlowLayout()
        self.containerWidget.setLayout(self.fLayout)

        # TODO: Setup other views

        # self.tableView = QListView()
        # self.tableView.setStyleSheet('background: transparent')
        # self.tableView.resize(800, 500 )
        # self.listViewModel = QStandardItemModel(1000, 5)
        # self.tableView.setModel(self.listViewModel)
        # self.tableView.setViewMode(QListView.ViewMode.IconMode)
        # self.tableView.resizeEvent = self.containerLibWidgetResizeHandler
        # self.listViewIdx = 0
        # self.setWidget(self.tableView)

        self.fLayout.layoutResized.connect(lambda totalHeight: self.containerWidget.setFixedHeight(totalHeight))
        self.setWidget(self.containerWidget)
        
        # NOTE: Combine & palette
        self.containerWidget.setStyleSheet('QWidget { background-color: purple }')
        self.setStyleSheet('QScrollArea:vertical { background-color: purple;  } ')

        self.containerWidget.setFixedHeight(10000) # TODO: Bad default
        parentWidgetSize:QSize = self.size()
        self.containerWidget.setMinimumWidth(int(parentWidgetSize.width()))
        self.containerWidget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)

        # Detail pane
        self.detailPane:DetailsPane = DetailsPane(gblSuggestWidget=suggestWidget, parent=self)
        self.detailPane.move(0,0) # TODO: Pick left/right depending on location
        self.detailPane.hide()
        self.detailPane.setFixedHeight(500)
        self.detailPane.detailsCloseSgl.connect(self.hideDetailsPane)

        # Search Widget
        self.searchWidget:SearchWidget = SearchWidget(parent=self, suggestWidget=suggestWidget)
        self.lastSearchStr:str = ""
        vSB_width:int = self.verticalScrollBar().width()
        self.searchWidget.move(self.width()-self.searchWidget.width()-vSB_width, 2)
        # self.searchWidget.searchTextChangedSgl.connect(self.filterLibrary, type=Qt.ConnectionType.QueuedConnection)
        self.searchWidget.searchTextChangedSgl.connect(self.queueFilterThread, type=Qt.ConnectionType.QueuedConnection)
        self.searchWidget.closeSearchWidgetSgl.connect(self.showHideSearch)
        self.searchWidget.hide()

        self.searchAction:QAction = QAction('Find/Search')
        self.searchAction.setShortcut(QKeySequence.StandardKey.Find)
        self.searchTimer:QTimer = QTimer()
        self.searchAction.triggered.connect(self.showHideSearch)
        self.addAction(self.searchAction)

        self.alphaAction:QAction = QAction()
        self.alphaAction.setShortcut("Ctrl+A")
        self.alphaAction.triggered.connect(self.alphabetaticalSort)
        self.addAction(self.alphaAction)

    # ===============================================================

    def wheelEvent(self, scrEvent:QWheelEvent) -> None:
        """
        Scroll handler so I can go faster for the love of god
        """
        # TODO: Proportional to the height of the box is limits
        dist = scrEvent.angleDelta().y() # -negative is downwards
        self.verticalScrollBar().setValue(self.verticalScrollBar().value() - dist*1)

    def libSAResizeHandler(self, resizeEvent:QResizeEvent):
        self.logger.log(logging.NOTSET, f"Resize event for Readable Lib SA is {resizeEvent.size()}<-{resizeEvent.oldSize()}")
        # Send resize to lib container widget
        vSB_width = self.verticalScrollBar().width()
        self.searchWidget.move(self.width()-self.searchWidget.width()-vSB_width, 2)
        self.containerWidget.resize(resizeEvent.size())

    def containerLibWidgetResizeHandler(self, resizeEvent:QResizeEvent):
        "Resize handler"
        self.logger.log(logging.NOTSET, f"Resize event for the Readable libContainerWidget {resizeEvent.size()}<-{resizeEvent.oldSize()}")
        # self.containerWidget.setMinimumWidth(resizeEvent.size().width())
        self.containerWidget.setFixedHeight(int(self.fLayout.heightForWidth(resizeEvent.size().width())))

    # ---------- Readable create/handling ------------------------

    def setReadableList(self, comicList:List[Readable], format=None):
        """
        Adds a list of readables to be displayed in this Library
        NOTE: Might have a special class that emits when list is changed elsewhere
        """
        
        if not comicList:
            return

        self.displayReadableList = []
        # TODO: re-use panels if possible
        self.panelList = []
        # TODO: Link readable -> panel so I can reuse panels
        self.threadList = []
        # self.debugTimer = QTimer()
        # self.debugTimer.timeout.connect(self.outputThreads)
        # self.debugTimer.start(1000)

        # self.containerWidget.hide()
        # self.containerWidget.setUpdatesEnabled(False)
        for readable in comicList:
            self.addComicPanel(readable, True)
        # self.containerWidget.setUpdatesEnabled(True)
        # self.containerWidget.show()
        self.comicTotalLabel.setText(f'Total: {len(self.displayReadableList)}')
        self.update() # re-paints the window

    def addComicPanel(self, readable:Readable,  paintWhenAdded=True):
        "Add a single readable to the library"

        # FIXME: Doesnt use panelList
        self.displayReadableList.append(readable)
        comicPanel:ComicPanel = ComicPanel(readable)

        coverImgThread = ComicPanel.LoadCreateCoverImage(readable)

        # def updateCPImage(qimg, m_index:QModelIndex):
            # self.logger.info(f"Set decoration role of {m_index.row()}, {m_index.column()}")
            # self.listViewModel.setData(m_index, qimg, Qt.ItemDataRole.DecorationRole)
        
        # m_idx = self.listViewIdx
        # m_index = self.listViewModel.index(m_idx//6, m_idx%6, QModelIndex())
        # m_index = self.listViewModel.index(m_idx, 0, QModelIndex())
        # readable._antenna.madeNewCoverImgSgl.connect(partial(updateCPImage, m_index=m_index))
        
        QThreadPool.globalInstance().start(coverImgThread)
        
        # self.containerWidget.setUpdatesEnabled(False)
        self.panelList.append(comicPanel)
        self.fLayout.addWidget(comicPanel)

        # item = QStandardItem(readable.details.title)
        # self.listViewModel.appendRow(item)
        # self.listViewModel.setData(m_index, readable.details.title, Qt.ItemDataRole.DisplayRole)
        # self.listViewIdx += 1

        # Define things that ReadableLib is allowed to do/send
        comicPanel.editComicDetailsSignal.connect(self.showDetailsPane)
        comicPanel.openComicSignal.connect(lambda readable: self.openComicSignal.emit(readable))
        comicPanel.openAndReadComicSignal.connect(lambda readable: self.openAndReadComicSignal.emit(readable))

        # Make sure comicPanel reacts to search query on input
        # NOTE: Does not work with searchExp
        if self.lastSearchStr:
            # comicPanel.setDisabled(not ReadableLibrary.isSearchTxtInReadable(readable, self.lastSearchStr))
            FlowLayout.setDisplayFlag(comicPanel, not ReadableLibrary.isSearchTxtInReadable(readable, self.lastSearchStr))
        
        QApplication.processEvents()
        # self.containerWidget.setUpdatesEnabled(True)
        if paintWhenAdded:
            self.update()

    def queueComic(self, readable:Readable):
        "Queue readable to visible stuff"

        # Filter based on shelf_filter
        if self.shelfFilter:
            if readable.matchSearchExp(self.shelfFilter):
                self.comicLoadQueue.append(readable)
        else: # If no filter, add anyway
            self.comicLoadQueue.append(readable)

    def evalComicQueue(self):
        "Pops off queue to add to library"
        # self.logger.info("Evaluating timer queue")
        amount = ReadableLibrary.PANEL_TIME_PER_ITER
        
        # self.containerWidget.setUpdatesEnabled(False)
        while amount > 0 and len(self.comicLoadQueue) > 0:
            readable = self.comicLoadQueue.pop(0)
            self.addComicPanel(readable, paintWhenAdded=True)
            
            minusAmount = ReadableLibrary.QUEUE_NOCOVER_TIME
            if readable.coverImageFileName and Path(readable.coverImageFileName).exists():
                minusAmount = ReadableLibrary.QUEUE_COVER_TIME

            amount -= minusAmount
        # self.containerWidget.setUpdatesEnabled(True)

        if self.pauseComicQueueBool and not self.comicLoadQueue:
            self.comicLoadTimer.stop()
            self.logger.info(f"Finished adding panels {self.loadComicPanelsTimer.readHStr()}")
        self.logger.log(logging.NOTSET, f"Comic queue was {len(self.comicLoadQueue)}")
    
    def startComicQueueTimer(self):
        """
        Start timer as new comics might be added to this library
        This is mostly for debug timing, the comicLoadTimer
        """
        self.loadComicPanelsTimer = PerfTimer('loadComicPanels')
        self.pauseComicQueueBool = False
        # TODO: Remove the comicLoadTimer reference and directly send sgls to queued timer
        self.comicLoadTimer.start()

    def stopComicQueueTimer(self):
        """
        No longer expecting more comics, end timer when queue empty
        """
        self.pauseComicQueueBool = True
        self.logger.debug(f"Pausing comic panel progressive {self.loadComicPanelsTimer.readHStr()}")

    def removeComic(self, del_Readable:Readable):
        "Remove Comic from library if exists"
        
        for idx, readable in enumerate(self.displayReadableList):
            if readable == del_Readable:
                self.displayReadableList.pop(idx)
                break
        # TODO: Prob could share displayReadable & panelList
        # Now remove the widget from layout
        for idx2, comicPanel in enumerate(self.panelList):
            if comicPanel.readable == del_Readable:
                self.panelList.pop(idx2)
                self.fLayout.removeWidget(comicPanel)
                comicPanel.deleteLater()
                break

    def updatedComic(self, upd_readable:Readable, prop_name:str):
        "Depending the shelf_filter, might add/remove this comic from the DB"

        # 1st, is readable being displayed* or not
        # 2nd, does it match the shelf_filter
        #      based on both, addComic or removeComic then 
        pass
    
    # ---------------- Misc functions ----------------------

    def openRandomComic(self):
        "Chooses a random comic and displays it"

        len_comics = len(self.displayReadableList)
        for i in range(10): # number of retries (calc chances)
            randNum:int = randint(0, len_comics-1)
            if self.displayReadableList[randNum] not in self.randomComicChosen:
                break
        self.openAndReadComicSignal.emit(self.displayReadableList[randNum])
        self.randomComicChosen.append(self.displayReadableList[randNum]) # TODO: Change to single-linked list
        self.randomComicChosen.pop(0)

    def shuffle(self):
        self.fLayout.shuffleContents()

    def alphabetaticalSort(self):
        self.fLayout.sortContents(lambda x: x.widget().readable.details.title)
    
    
    def setupSidebarBtns(self):
        "Setup widgets for sidebar in advance"

        self.comicTotalLabel = QLabel("Total: #")

        self.shuffleBtn = QToolButton()
        self.shuffleBtn.setToolTip("Shuffle order (cause I can)")
        self.shuffleBtn.setIcon(QIcon(str(getDataFile("shuffle.png", "icons").absolute())))
        # self.shuffleBtn.setDisabled(True)
        self.shuffleBtn.clicked.connect(lambda: self.shuffle()) # lambda to be replaced to check for lib widget existance

        self.openRandomBtn = QToolButton()
        self.openRandomBtn.setToolTip("Open a random comic")
        self.openRandomBtn.setIcon(QIcon(str(getDataFile("die.png", "icons").absolute())))
        # self.openRandomBtn.setDisabled(True)
        self.openRandomBtn.clicked.connect(lambda: self.openRandomComic())

        self.azSortBtn = QToolButton()
        self.azSortBtn.setToolTip("Sort alphabetatically")
        self.azSortBtn.setIcon(QIcon(str(getDataFile("sort.png", "icons").absolute())))
        self.azSortBtn.clicked.connect(lambda: self.alphabetaticalSort())

    def setSidebar(self, lowerSideBar:QWidget):
        "Set buttons for the sidebar"

        self.setupSidebarBtns()

        gridLayout = QGridLayout()
        lowerSideBar.setLayout(gridLayout)
        
        gridLayout.addWidget(self.comicTotalLabel, 0, 0, 1, 2)

        gridLayout.addWidget(self.azSortBtn, 1, 0)
        gridLayout.addWidget(self.shuffleBtn, 1, 1)

        gridLayout.addWidget(self.openRandomBtn, 2, 0)

    # -------------- Implement library searching ------------------
    
    def showHideSearch(self):
        "Show hide search widget depending on current state"
        if self.searchWidget.isVisible():
            self.searchWidget.hide()
        else:
            self.searchWidget.show()
            self.searchWidget.searchTextEdit.setFocus()
            self.searchWidget.searchTextEdit.selectAll()

    def queueFilterThread(self, search_txt:str):
        """
        Setup a single shot timer to run filter code
        """

        with self.filterIdLock:
            self.filterId = (self.filterId + 1) % 999
            currFilterId = self.filterId

        # self.filterTimer = QTimer()
        # self.filterTimer.timeout.connect(self.filterLibrary, search_txt, currFilterId)

        # TODO: I should be using a queue here and looking at the last input, not this
        # And then asynchronously have a thread that filters the library
        # TODO: I can also use a fixed QTimer so I can reset instead of queuing with filterLock
        QTimer.singleShot(10, partial(self.filterLibrary, search_txt=search_txt, currFilterId=currFilterId))

    def filterLibrary(self, search_txt:str, currFilterId:int=None):
        "Filter current library to show relevant comics"

        # currFilterId = currFilterId
        # self.logger.info(f"Starting filter txt:{search_txt} id:{currFilterId}")


        def filterInterrupt() -> bool:
            interruptChk = currFilterId != self.filterId
            # time.sleep(0.01)
            if interruptChk:
                self.logger.info("Filter interrupt!!")
            return interruptChk

        subSetFlag:bool = self.lastSearchStr in search_txt
        self.lastSearchStr:str = search_txt
        cmPanel:ComicPanel

        self.containerWidget.hide() # Hiding the container means the repaint occurs once instead of each widget

        if search_txt == "":
            for cmPanel in self.panelList:
                if filterInterrupt(): return
                FlowLayout.setDisplayFlag(cmPanel, False)
        else:
            ssearchExp:SearchExp = SearchExp(search_txt) # check if valid searchExp
            
            if ssearchExp.valid:
                try:
                    p_timer:PerfTimer = PerfTimer('searchExpParsing')
                    # NOTE: I might roll my own parser. It's actually super heavy but I only gotta do it once though.
                    yamlObj:Any = SearchExp.parseYAMLValue(ssearchExp.value)
                    for cmPanel in self.panelList:
                        if filterInterrupt(): return
                        # cmPanel.setDisabled(not cmPanel.readable.matchSearchExp(ssearchExp, yamlObj, preCalcd=True) )
                        FlowLayout.setDisplayFlag(cmPanel, not cmPanel.readable.matchSearchExp(ssearchExp, yamlObj, preCalcd=True))
                    self.logger.debug(f"SearchExp took {p_timer.readHStr()}")
                except:
                    self.logger.debug("Failed to parse searchExp value. early quit")

            else:
                # NOTE: This takes like 20ms, Im not interrupting that
                p_timer = PerfTimer()
                for cmPanel in self.panelList:
                    if filterInterrupt(): return
                    # cmPanel.setDisabled(not ReadableLibrary.isSearchTxtInReadable(cmPanel.readable, search_txt))
                    FlowLayout.setDisplayFlag(cmPanel, not ReadableLibrary.isSearchTxtInReadable(cmPanel.readable, search_txt))
                self.logger.debug(f"General search took {p_timer.readHStr()}")
                
        # Force re-layout manually
        # self.logger.info(f"Completed filter {currFilterId}")
        # self.containerWidget.layout().doLayout(self.containerWidget.contentsRect(), testOnly=False)
        self.containerWidget.show()
        # self.containerWidget.layout().activate()
        # self.containerWidget.update()

    def isSearchTxtInReadable(readable:Readable, search_txt:str) -> bool:
        """
        Return True if the Readable matches this search_txt
        """

        searchableStringList = [readable.details.title.lower()]
        allIndexStrs = [n.lower() for n in readable.details.artists.strList + readable.details.tags.strList +readable.details.groups.strList]
        allSearchableStrs = searchableStringList + allIndexStrs

        return getFirstTrue(lambda val: search_txt.lower() in val, allSearchableStrs)

    # --------------- Debug stuff ------------------------------------

    def outputThreads(self):
        "Tracking how long it takes for panel to load in callback"
        # Will remove this, debug only

        if reduce(lambda x,y: (x and y), [thread.deleted for thread in self.threadList]):
            self.debugTimer.stop()
            self.loadedPanels.emit()
            # self.logger.info(f"Library thread completed is {self.threadList}")

    # -------------------- DetailPane --------------------------------------

    def showDetailsPane(self, readable):
        "Show details pane and update properties"

        # TODO: Show detail pane with animation*
        self.detailPane.setReadable(readable)
        self.detailPane.show()

    def hideDetailsPane(self):
        "Hide details pane"
        self.detailPane.hide()


class DetailsPane(QScrollArea):
    """
    A panel that's available for editing comic/volume data.
    This shows up in both ComicReader & Library/Shelf objects and can edit the readable details object.
    (this means that I must handle locks for editing the details urgh)
    When opened, this shows a Settings page that the user can edit.
    When the edit is saved, a signal is produced with the new information

    DetailsPanel should be reusable
    """

    backgroundColor = 'rgba(97, 58, 153, 100%)'
    bgDisabledColor = '#40226b'
    color = 'snow'

    MAX_HEIGHT = 700

    # detailsChanged = pyqtSignal()
    detailsCloseSgl = pyqtSignal()

    def __init__(self, gblSuggestWidget, parent:QWidget = None) -> None:
        "Create DetailsPanel, readable to be added later"
        super().__init__(parent)

        # Variable declare
        self.readable:Readable = None  # readable to be edited
        self.locked:bool = True             # locked editing
        self.dirtyFlags:Set = set()         # ref to dirty values
        self.logger:logging.Logger = logging.getLogger("DetailsPane")
        self.gblSuggestWdg:SuggestionWidget = gblSuggestWidget

        # Internal Widgets and styling
        self.containerWidget = QWidget()
        self.contnLayout = QVBoxLayout()
        self.containerWidget.setLayout(self.contnLayout)
        
        self.setWidget(self.containerWidget)
        self.setVerticalScrollBar(TransparentScrollBar(autoHide=False, bg_color=DetailsPane.backgroundColor))
        # self.verticalScrollBar()
        # TODO: Size should be editable via style sheet
        # TODO: Disable horizontal, should never be larger than main window

        self.resizeEvent = self.resizeHandler # override resize
        self.containerWidget.resize(450, DetailsPane.MAX_HEIGHT)
        self.setFixedWidth(450)
        # self.containerWidget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.MinimumExpanding)

        self.containerWidget.setStyleSheet(f"""
        QWidget {{
            background: {DetailsPane.backgroundColor};
            color: {DetailsPane.color};
        }}
        QToolTip {{
            background-color: {DetailsPane.backgroundColor};
            color: {DetailsPane.color};
            border: 1px solid snow;
        }}
            """
        )


        # Add editable fields within the container widget.
        self.indpTitle = QLabel("Details Pane")
        self.indpTitle.setFont(QFont("Candara", 18, QFont.Weight.Bold))
        self.indpTitle.setStyleSheet("color: white")

        self.byteSize = QLabel("Size")
        self.byteSize.setFont(QFont("Candara", 8))
        self.byteSize.setStyleSheet("color: lightgray")

        self.buttonContnr = QWidget()
        self.buttonContnr.setLayout(QHBoxLayout())
        self.dragBtn = QPushButton("Drag")
        self.saveChgBtn = QPushButton("Save")
        self.exitBtn = QPushButton("Exit")

        self.dragBtn.setMaximumWidth(100)
        
        self.saveChgBtn.setDisabled(True)
        self.saveChgBtn.setStyleSheet("""
            QPushButton {background: forestgreen}
            QPushButton::disabled {background: gray}""")
        self.saveChgBtn.clicked.connect(self.updateReadableDetails)

        self.exitBtn.setStyleSheet("background: red")
        self.exitBtn.clicked.connect(lambda: self.detailsCloseSgl.emit())
        # I need variables to tie text -> properties

        self.buttonContnr.layout().addWidget(self.dragBtn)
        self.buttonContnr.layout().addWidget(self.saveChgBtn)
        self.buttonContnr.layout().addWidget(self.exitBtn) 

        self.comicFileDetails = QLabel("ComicFileDetails")
        self.comicFileDetails.setFont(QFont("Consolas", 9))
        self.comicFileDetails.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        
        # NOTE: Adding variables to display 
        self.titleStng = SettingsProperty(title='Title', 
            desc='Default Readable title, usually in English or Romanji', 
            type=SettingsProperty.Type.STRING, value='title here')
        
        self.jpnTitleStng = SettingsProperty(title='JpnTitle',
            desc='Japanese title, Romanji or Kanji', 
            value="jpntitles here:")
        
        # self.jpnTitleStng.setStyleSheet("background-color: rgba(0,0,0,10%)")

        # NOTE: Move descriptions into Comic* instead of 
        self.artistStng = SettingsProperty(title="Artists:",
            desc="IndexList of artists that created this work.",
            value=None, type=SettingsProperty.Type.INDEX, suggestWidget=gblSuggestWidget)
            
        self.groupStng = SettingsProperty(title="Groups:",
            desc="IndexList of groups that created this work.",
            value=None, type=SettingsProperty.Type.INDEX, suggestWidget=gblSuggestWidget)

        self.tagsStng = SettingsProperty(title="Tags:",
            desc="IndexList of tags contained in this work",
            value=None, type=SettingsProperty.Type.INDEX, suggestWidget=gblSuggestWidget)
        
        self.volumeEditor = CollapsableWidget(QLabel("ComicList Editor"),
            VolumeComicListEditor(), collapsed=True)
        
        # TODO: Complete when PageEditor gets written
        # self.pageEditor = CollapsableWidget(QLabel("Page Editor"),
            # VolumeComicListEditor(), collapsed=True) 

        # Group elements and add them to layout
        defaultComicElem = [
            self.indpTitle, self.comicFileDetails, self.byteSize,
            self.buttonContnr,
            self.titleStng, self.jpnTitleStng,
            self.artistStng, self.groupStng, self.tagsStng,
            self.volumeEditor, # self.pageEditor
        ]

        self.stngs:List[SettingsProperty] = [ # Only for elem focus change
            self.titleStng, self.jpnTitleStng,
            self.artistStng, self.groupStng, self.tagsStng
        ]

        for elem in defaultComicElem:
            elem:QWidget
            elem.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
            # self.logger.info(f"elem is {elem.sizeHint()}")
            self.contnLayout.addWidget(elem, alignment=Qt.AlignmentFlag.AlignTop)
            if isinstance(elem, SettingsProperty):
                elem.isValueDiffSgl.connect(self.handleValueDiffSgl)
                elem.textBox.focusNextSgl.connect(partial(self.focusNextPrevSetting, checked=None, focusNext=True))
                elem.textBox.focusPrevSgl.connect(partial(self.focusNextPrevSetting, checked=None, focusNext=False))
        
        self.volumeEditor.content.isValueDiffSgl.connect(self.handleValueDiffSgl)
            
        # TODO: Set minimum size to height of parent
        self.contnLayout.addStretch(5)
        self.contnLayout.setSpacing(0)

        # Create prop maps of names TODO: Make static*
        self.indexFlagMap:Dict[SettingsProperty, DB_Manager.IndexBook] = {
            self.tagsStng: DB_Manager.tagIndexBook,
            self.artistStng: DB_Manager.artistIndexBook,
            self.groupStng: DB_Manager.groupIndexBook,
        }

        self.propMap:Dict[SettingsProperty, str] = {
            self.titleStng: Readable.Details.Prop.TITLE,
            self.jpnTitleStng: Readable.Details.Prop.JPN_TITLE
        }

        self.saveAction = QAction("Save")
        self.saveAction.setShortcuts([QKeySequence.StandardKey.Save])
        self.saveAction.triggered.connect(self.updateReadableDetails)
        self.saveChgBtn.addAction(self.saveAction)

        self.closeAction = QAction("Close")
        self.closeAction.setShortcuts([QKeySequence(QKeySequence.StandardKey.Cancel)])
        self.closeAction.triggered.connect(lambda: self.detailsCloseSgl.emit())
        self.exitBtn.addAction(self.closeAction)

        self.focusNextAction = QAction("Focus Next")
        self.focusNextAction.setShortcuts([QKeySequence(Qt.Key.Key_Shift, Qt.Key.Key_Down), 
                                            QKeySequence(Qt.Key.Key_PageDown)])
        self.focusNextAction.triggered.connect(self.focusNextPrevSetting)

        self.focusPrevAction = QAction("Focus Prev")
        self.focusPrevAction.setShortcuts([QKeySequence(Qt.Key.Key_Shift + Qt.Key.Key_Up), 
                                            QKeySequence(Qt.Key.Key_PageUp)])
        self.focusPrevAction.triggered.connect(partial(self.focusNextPrevSetting, focusNext=False))
        
        self.addActions([self.focusNextAction, self.focusPrevAction])
        

    def focusNextPrevSetting(self, checked, focusNext=True):
        "Switch focus to the next element"

        # self.logger.info(f"Focusing next? {focusNext}")
        p_dir:int = 1 if focusNext else -1
        focusWidget = self.focusWidget()
        for idx, elem in enumerate(self.stngs):
            if elem.textBox == focusWidget:
                self.stngs[(idx+p_dir) % len(self.stngs)].textBox.setFocus(Qt.FocusReason.MouseFocusReason)
                return

        # not focused on a SettingsProperty, just pick the first one
        self.stngs[0].textBox.setFocus()

        # self.focusNextPrevChild(focusNext)
        # while not isinstance(self.focusWidget(), QCustomTextEdit):
        #     self.logger.info(f"Skip")
        #     self.focusNextPrevChild(focusNext)
        self.logger.info(f"{self.focusWidget()}")

    def setReadable(self, readable:Readable):
        """
        Set values and editable properties to display
        Also shift display depending on volume/comic view
        """
        
        if self.readable:
            self.readable._antenna.detailChangedSgl.disconnect(self.refreshReadableDetails)

        self.readable = readable
        self.readable._antenna.detailChangedSgl.connect(self.refreshReadableDetails)

        self.volumeEditor.setVisible(self.readable.isVolume)
        if self.readable.isVolume:
            self.volumeEditor.content.setVolumeData(self.readable)

        self.refreshReadableDetails()

    def refreshReadableDetails(self):
        """
        Update readable details & detail fields
        """

        self.comicFileDetails.setText(','.join([cf.filename for cf in self.readable.getAllComicFiles()]))
        self.comicFileDetails.setToolTip(','.join([str(cf.filepath) for cf in self.readable.getAllComicFiles()]))

        totalBytes:int = sum([cf.getByteSize() for cf in self.readable.getAllComicFiles()])
        volumeAt:str = '*' if self.readable.isVolume else ''
        self.byteSize.setText(f'Size: {bytesToUnits(totalBytes)}{volumeAt}')

        self.titleStng.setValue(self.readable.details.title)
        self.jpnTitleStng.setValue(self.readable.details.jpnTitle)

        self.artistStng.setIndexValue(self.readable.details.artists,
            list(DB_Manager.bookByArtist.keys()))

        self.groupStng.setIndexValue(self.readable.details.groups,
            [indexTerm for indexTerm in DB_Manager.bookByGroup.keys()])
        
        self.tagsStng.setIndexValue(self.readable.details.tags, 
            list(DB_Manager.tagMasterIndexSet))


    def resizeHandler(self, resizeEvent:QResizeEvent):
        " Resize container widget"
        # self.logger.info(f"Detail Pane SA is {resizeEvent.size()} {resizeEvent.oldSize()}")
        # Send resize to lib container widget
        # self.resize(resizeEvent.size().width(), 600)
        self.containerWidget.resize(resizeEvent.size().width(), DetailsPane.MAX_HEIGHT)

    def handleValueDiffSgl(self, setWidget, bool_value):
        "Keep a running tab of changed values"

        if bool_value:
            self.dirtyFlags.add(setWidget)
        elif setWidget in self.dirtyFlags:
            self.dirtyFlags.remove(setWidget)

        self.saveChgBtn.setDisabled(not (len(self.dirtyFlags) > 0))

    def updateReadableDetails(self):
        "Detail Pane updates the readable based on current values"

        dirtySettings:Set[SettingsProperty] = self.dirtyFlags.copy()
        
        for settingProp in dirtySettings:

            if settingProp in self.propMap:
                propName = self.propMap[settingProp]
                old_value = self.readable.details.getProp(propName)

                DB_Manager.modifyReadableProperty(self.readable, propName, settingProp.getValue())
                # settingProp.setValue(self.readable.details.getProp(propName))

                self.logger.info(f"Saved & Updated prop {propName} from {old_value} to {self.readable.details.getProp(propName)}")
            
            elif settingProp in self.indexFlagMap: 
                indexStrList = settingProp.getValue()
                currIndexBook = self.indexFlagMap[settingProp]

                indexFlag = self.indexFlagMap[settingProp].indexFlag
                detailPropName = self.indexFlagMap[settingProp].indexPropName
                newIndexSet = set([IndexTerm(i_str, indexFlag) for i_str in indexStrList])
                
                # NOTE: Inefficient set conversion but can't spend time here
                readableIndexSet:Set[IndexTerm] = self.readable.details.getProp(detailPropName).int_indexSet
                removeDiff:Set[IndexTerm] = readableIndexSet - newIndexSet
                addDiff:Set[IndexTerm] = newIndexSet - readableIndexSet

                oldSet = readableIndexSet.copy()

                DB_Manager.updateReadableProperty(self.readable,
                    currIndexBook.indexPropName, remove_prop=removeDiff, add_prop=addDiff)
                
                # settingProp.setIndexValue(self.readable.details.getProp(detailPropName), 
                #     optObjList=list(currIndexBook.indexMasterSet))
        
                self.logger.info(f"Saved/Updated prop {currIndexBook.indexPropName} from {oldSet} to {newIndexSet}")

        self.readable._antenna.detailChangedSgl.emit()
                
                

class OptionsTab(QScrollArea):
    """
    This is the Main Options menu for the Doujinsee program. 
    It's a long scroll of all possible options ala VSCode, but I might slight it up into tabs later.
    """

    def __init__(self, DB_Manager:DB_Manager=None, parent=None):
        super(QScrollArea, self).__init__(parent=parent)

        self.logger:logging.Logger = logging.getLogger("OptionsTab")
        
        self.cntnWgt:QWidget = QWidget()
        self.cntnWgt.setFixedSize(700, 700)
        self.cntnWgt.setLayout(QVBoxLayout())
        self.cntnWgt.setStyleSheet("background-color: darkpurple; color: white")
        self.setWidget(self.cntnWgt)

        # Start generating settings for stuff
        self.optionWidgets:List[QWidget] = []
        owList:List[QWidget] = self.optionWidgets

        owList.append(QLabel("Database Management"))
        owList[-1].setFont(QFont("Candara", 16, QFont.Weight.Bold))

        # Monitored directories
        owList.append(QLabel("Monitored Directories"))
        owList[-1].setFont(QFont("Candara", 12, QFont.Weight.Bold))
        owList.append(QListWidget())
        for dir_path in AppSettings.MONITORED_FOLDER:
            owList[-1].addItem(str(dir_path))
        
        owList[-1].contextMenuEvent = self.handleContextMenu
        
        owList[-1].setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        owList.append(QPushButton("Add M Dir"))
        owList[-1].setStyleSheet('background-color: blue')
        owList[-1].clicked.connect(self.addMonitoredDirectory)

        owList.append(QLabel("AutoConvert ComicFiles"))
        owList.append(QCheckBox("Upon new ComicFile import, create a default Readable for it"))
        
        # Add elemnts to stuff
        for owq in owList:
            owq.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            self.cntnWgt.layout().addWidget(owq, alignment=Qt.AlignmentFlag.AlignTop)
        
    def addMonitoredDirectory(self):
        "Create a FileDialog and add new dir if not monitored/sub directory"

        newDir = QFileDialog.getExistingDirectory(self, "Add Monitored Directory")
        if newDir != "":
            self.logger.info(f"Added {newDir} to the list of directories")

    def handleContextMenu(self, ctxMenuEvent:QContextMenuEvent):
        ctxMenu = QMenu(self)
        ctxMenu.addAction(None, "Remove")
        ctxMenu.exec(ctxMenuEvent.globalPos())