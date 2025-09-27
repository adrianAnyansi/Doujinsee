# UI Modules (display/visual)
# Shelf Module
# Contains anything relavant to displaying Readable in the UI (except reading)

import logging
from PyQt6 import QtGui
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
        
from typing import Callable, Iterator, List, Set, Tuple, Dict, Any, Optional
from functools import reduce, partial
from queue import Queue
from random import randint
from pathlib import Path
from math import ceil
from threading import Lock
import time
from dataclasses import dataclass

from data.DatabaseModules import DB_Manager
from data.AppSettings import AppPalette, AppSettings
from data.IndexModule import IndexTerm
from data.ReadableModule import Readable, Volume
from data.ComicFileSystem import GIF_Reference, ComicFile, QImageNotFoundError
from Scripting import QThreadSignals
from ui.FlowLayout import FlowLayout
from ui.SearchFilterModule import SearchFilter
from ui.UIWidgets import SearchWidget, SuggestionWidget, SettingsProperty, \
     TransparentScrollBar, SettingsProperty, QCustomTextEdit
from dds_utils import Image_Framing, LLNode, AppTiming, fuzz, \
    genRandomStr, getFirstTrue, is_release, GLOBAL_REF_OBJECT, PerfTimer, bytesToUnits, \
        ternaryIfIfElse, getDataFile, NEWLINE, getFileExtension
from util.SearchExpModule import SearchExp
from ui.UIDataView import VolumeComicListEditor, CollapsableWidget
from ui.ReadableEditModule import PageEditorAdv, QuickTagPanel


class ReadableSignals(object):
    "Generic signals for ComicReader"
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
    # MAIN_WINDOW_REF = None

    def __init__(self, readable:Readable):
        """
        New init that creates a blank image BG & displays other info
        """
        super(ComicPanel, self).__init__(parent=None)
        
        self.readable = readable # details included in readable
        self.readable._antenna.detailChangedSgl.connect(self.refreshDetails)
        self.readable._antenna.madeNewCoverImgSgl.connect(self.showCoverImage, type= Qt.ConnectionType.QueuedConnection)
        # self.timing = AppTiming()

        self.gridLayout = QGridLayout()
        self.gridLayout.setVerticalSpacing(0)
        self.gridLayout.setHorizontalSpacing(2)
        horizontalOffset:int = int(self.gridLayout.horizontalSpacing() + ComicPanel.RIGHT_SIDE_WIDTH)

        # self.baseQPixmap:QImage = None 
        self.imageLabel:QLabel = QLabel()
        # set up imageLabel later, for now set to default vertical size
        # self.imageLabel.setFixedSize(ComicPanel.COVER_PAGE_V_WIDTH, ComicPanel.COVER_PAGE_H_HEIGHT)
        self.imageLabel.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter) # NOTE: Maybe center based on vertical/horiz
        # TODO: Better loading/unloaded images here
        self.imageLabel.setStyleSheet("QLabel { background-color: lightgray }")

        # Set title to max width
        self.titleLabel:QLabel = QLabel(readable.details.title)
        self.titleLabel:QLabel = QLabel()
        # self.titleLabel.setToolTip(readable.details.title)
        textShadow:QGraphicsDropShadowEffect = QGraphicsDropShadowEffect()
        textShadow.setBlurRadius(2)
        textShadow.setOffset(2)
        textShadow.setColor(QColor("black"))
        self.titleLabel.setGraphicsEffect(textShadow)
        self.titleLabel.setMaximumWidth(ComicPanel.COVER_PAGE_V_WIDTH + horizontalOffset)
        self.titleLabel.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.titleLabel.setFont(QFont('Candara', 11, weight=600))
        self.titleLabel.setStyleSheet("""
            QLabel {
            background-color: rgba(74, 2, 64, 150); 
            background: transparent;
            color: white;
            padding-top: 0.1em;
            }
                                
            """)


        # self.artistLabel:QLabel = QLabel(', '.join(readable.details.artists.strList))
        self.artistLabel:QLabel = QLabel()
        # self.artistLabel.toolTip = readable.details.artists.strList
        # self.titleLabel.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.artistLabel.setFont(QFont('Candara', 9, weight=600))
        self.artistLabel.setStyleSheet("""background: transparent; color: lightgray; padding-top: 0.1em""")

        # img_ratio = qimg.width() / qimg.height()
        # self.resizeImgAndTitle(Image_Framing.VERTICAL)
        self.imageLabel.setFixedHeight(ComicPanel.COVER_PAGE_H_HEIGHT)
        self.imageLabel.setMinimumWidth(ComicPanel.COVER_PAGE_V_WIDTH)

        # Page Num Label
        self.pageNumLabel:QLabel = QLabel()
        pageNumExtraWidth = 10 if self.readable.isVolume else 0
        self.pageNumLabel.setFixedWidth(ComicPanel.RIGHT_SIDE_WIDTH + pageNumExtraWidth)
        self.pageNumLabel.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
        
        pageNumColor = 'green' if self.readable.isComic else 'purple'
        self.pageNumLabel.setStyleSheet(f"""background-color: {pageNumColor}; color: snow; 
            font-weight: 800; padding:2px; border-radius: 5px""")

        # Tag color
        # self.tagCircleLabel:QLabel = QLabel()
        # self.tagCircleLabel.setStyleSheet("""background-color: green; color: snow; 
        #     font-weight: 800; padding:5px; border-radius: 5px """)
        self.refreshDetails()

        # TODO: Ranking, Overlays, etc
        #----------------------------

        self.gridLayout.setRowStretch(0,1) # Allow row 0 to stretch for image size
        self.gridLayout.setRowStretch(1,0) # Allow row 0 to stretch for image size

        self.gridLayout.setColumnStretch(0,1) # Allow row 0 to stretch for image size
                                           # NOTE: Row, col, rowspan, colspan
        self.gridLayout.addWidget(self.imageLabel, 0, 0, 4, 2, Qt.AlignmentFlag.AlignCenter)
        self.gridLayout.addWidget(self.pageNumLabel, 2, 1, Qt.AlignmentFlag.AlignLeft)
        
        # self.gridLayout.addWidget(self.tagCircleLabel, 1, 1, Qt.AlignmentFlag.AlignCenter)

        self.gridLayout.addWidget(self.artistLabel, 4, 0, 1, 2, Qt.AlignmentFlag.AlignCenter)
        self.gridLayout.addWidget(self.titleLabel, 5, 0, 1, 2, Qt.AlignmentFlag.AlignCenter)

        self.setStyleSheet(
            f"""
                QFrame:hover {{
                    background-color: {AppPalette.comic_panel_highlight}
                }}
            """
        )
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.setMouseTracking(True)
        self.setLayout(self.gridLayout)

    def refreshDetails(self):
        """ Update the details shown based on the Readable Details/etc"""

        self.titleLabel.setText(self.readable.details.title)
        self.titleLabel.setToolTip(self.readable.details.title)

        self.artistLabel.setText(', '.join(self.readable.details.artists.strList))
        self.artistLabel.toolTip = self.readable.details.artists.strList

        if isinstance(self.readable, Volume):
            self.pageNumLabel.setText(f'{str(len(self.readable.contentList))}/{str(self.readable.pageCount)}')
        else:
            self.pageNumLabel.setText(str(self.readable.pageCount))

        # NOTE: Redraw over cover image - but only if something significant was changed
        QThreadPool.globalInstance().start(ComicPanel.LoadCreateCoverImage(self.readable))

    def showCoverImage(self, qimg:QImage):
        "Update image label with cover image"

        # TODO: This check makes no sense now, review
        if self.readable.coverImageFileName:
            self.classLogger.log(logging.NOTSET,
                                 f"Showing image {self.readable.coverImageFileName} from readable {self.readable}",
                                 )
        else:
            self.classLogger.debug(f"Showing new image from readable {self.readable}")
        
        # NOTE: If DNE, do/show nothing # TODO: Dont send signal if the image doesn't exist
        if not qimg.rect().isValid():
            self.classLogger.warning(f"Image not found/retrieved from {self.readable}")
            return

        qpixmap:QPixmap = QPixmap.fromImage(qimg.scaledToHeight(self.imageLabel.height(),
                Qt.TransformationMode.FastTransformation)) # Already near/close to same height

        # self.baseQPixmap = qpixmap
        # formalize and move out of this image
        paintbrush:QPainter = QPainter(qpixmap)
        # self.classLogger.info(f"{self.readable.hasAnimated}")

        def fillTopCorner(color:QColor):
            paintbrush.rotate(45.0)
            paintbrush.fillRect(QRect(0,-20,20,80), color)
            paintbrush.resetTransform()

        def fillCircleFromBottom(color:QColor, offset:int=0, circleRadius=10.0):
            painterPath = QPainterPath()
            painterPath.addEllipse(QPointF(circleRadius, 
                        qpixmap.height()- (1+offset)*circleRadius), circleRadius, circleRadius)
            paintbrush.fillPath(painterPath, color)
        


        if self.readable.orphaned:
            paintbrush.fillRect(QRect(0,0,20,80), QColorConstants.Magenta)

        elif self.readable.isVolume:
            fillTopCorner(QColor("#5D3FD3"))

        elif self.readable.isVirtual:
            fillTopCorner(QColorConstants.Cyan)

        elif self.readable.hasAnimated: # TODO: Needs to be looked at
            fillTopCorner(QColorConstants.Yellow)
        
        # TODO: Formalize this
        circleOffset:int = 0
        if len(self.readable.details.tags) == 0 or 'untagged' in self.readable.details.tags.strList:
            fillCircleFromBottom( QColor(0, 200, 0, 170), circleOffset)
            circleOffset+=1

        if 'delete' in self.readable.details.tags.strList:
            fillCircleFromBottom( QColor("red"), circleOffset)
            circleOffset+=1

        if 'volume' in self.readable.details.tags.strList:
            fillCircleFromBottom( QColor("purple"), circleOffset)
            circleOffset+=1
        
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

    # def enterEvent(self, event:QMouseEvent) -> None:
    #     self.setStyleSheet("QFrame {background-color: %s}" % AppPalette.comic_panel_highlight)

    # def leaveEvent(self, event:QMouseEvent) -> None:
    #     self.setStyleSheet("") # reset the stylesheet

    def mouseDoubleClickEvent(self, event:QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.readable.orphaned:
                GLOBAL_REF_OBJECT.status1.setText(f"Can't open orphaned {self.readable.id}")
            else:
                self.classLogger.debug(f"Double-click = Read {self.readable}")
                self.openAndReadComicSignal.emit(self.readable) # TODO: Fix this btw

    def mousePressEvent(self, event:QMouseEvent):
        if event.button() == Qt.MouseButton.MiddleButton:
            if self.readable.orphaned:
                GLOBAL_REF_OBJECT.status1.setText(f"Can't open orphaned {self.readable.id}")
            else:
                self.classLogger.debug(f"Middle-click = Open {self.readable}")
                self.openComicSignal.emit(self.readable)
        elif event.button() == Qt.MouseButton.RightButton:
            self.classLogger.debug(f"Right-click = Edit/Details {self.readable}")
            self.editComicDetailsSignal.emit(self.readable)
        
    # NOTE: Should I replace this thread? Also could run it from ComicPanel creation itself
    class LoadCreateCoverImage(QRunnable):
        "Thread for loading cover image"
        def __init__(self, readable:Readable, type=None) -> None:
            super().__init__()
            self.readable:Readable = readable
            self.deleted = False

        def run(self):
            # fuzz(3)
            try:
                cv = self.readable.genCoverThumbnail(signalOnCreateOnly=False)
            except QImageNotFoundError:
                ComicPanel.classLogger.error(f"CoverImage was not retrieved. {self.readable}")
            self.deleted = True


class ReadableLibrary(QScrollArea):
    """
    A Library displays all comics given to it as ComicPanels
    Might get changed slightly to accommodate Shelves
    """
    # TODO: Add support for different views/layouts

    loadedPanels = pyqtSignal()
    openComicSignal:pyqtSignal = ReadableSignals.openComicSignal
    openAndReadComicSignal:pyqtSignal = ReadableSignals.openAndReadComicSignal

    # TODO: Revisit this logic and timing, some variables might not be used
    # Slight testing shows no change in per panel load due to flashing
    PANEL_TIME_PER_ITER = 200
    QUEUE_NOCOVER_TIME = 20
    QUEUE_COVER_TIME = PANEL_TIME_PER_ITER//20  # NOTE: Change when using visibility trick
    QUEUE_CHECK_INTERVAL = int(1000/10)

    # VIRTUAL_FILTER = SearchExp.Parse("virtualFlag = True")[0]
    # TODO: I don't have filtering working on Volume details yet, but can check by id
    # volumeFilter = SearchExp("")
    
    def __init__(self:"ReadableLibrary", 
                 suggestWidget:SuggestionWidget, 
                 initReadableList:List[Readable]=None,
                shelfFilter:SearchExp=None):
        """
        Create Readable Library
        """
        super(ReadableLibrary, self).__init__()

        # Internal variables
        self.displayReadableList:List[Readable] = []    # Currently displayed panels
        self.randomComicChosen = [None] * 10
        self.panelList:List[ComicPanel] = []            # All panels
        self.threadList:List[QThread] = []
        
        # Adding multiple widgets seems to have a rate-limiting effect, these numbers arent important
        # Also tested on a mid-CPU with a HDD
        # no QUICK_LOAD takes around 36s, while other takes 1s
        if AppSettings.QUICK_LOAD:  # Quick load library
            ReadableLibrary.QUEUE_COVER_TIME = 0 # load everything in one run
        else:
            ReadableLibrary.QUEUE_COVER_TIME = ReadableLibrary.PANEL_TIME_PER_ITER / 20 # Dont know if this has any effect

        # self.timing = AppTiming()
        self.loadComicPanelsTimer:PerfTimer = None # debug timer
        self.filterId:int = -1
        self.filterIdLock:Lock = Lock() # Lock used to prevent multiple filter threads
        self.displayedFilterStatusTxt:str = 'Total:'

        # Shelf Filter
        self.shelfFilter:SearchExp = shelfFilter # filter
        self.searchFilters:List[SearchFilter] = [] # list of filters
        DB_Manager.DB_ANTENNA.comicAddedSgl.connect(self.queueComic)
        DB_Manager.DB_ANTENNA.volumeAddedSgl.connect(self.queueComic)
        DB_Manager.DB_ANTENNA.comicDeletedSgl.connect(self.removeComic)
        DB_Manager.DB_ANTENNA.volumeDeletedSgl.connect(self.removeComic)

        # Queuing system
        self.comicLoadQueue:List[Readable] = [] # This is sequential, its fine
        self.comicLoadTimer:QTimer = QTimer()
        self.comicLoadTimer.setInterval(ReadableLibrary.QUEUE_CHECK_INTERVAL)
        self.comicLoadTimer.timeout.connect(self.evalComicQueue)
        self.pauseComicQueueBool:bool = True

        # Default filters
        self.virtualFilterBool = False
        self.volumeFilterBool = False

        self.logger:logging.Logger = logging.getLogger("ReadableLibrary")

        # Set UI elements around main scrollarea
        # ---------------------------------------------------------------------
        # ---------------------------------------------------------------------
        self.resizeEvent = self.libSAResizeHandler
        self.setVerticalScrollBar(TransparentScrollBar(autoHide=False, 
            bg_color=AppPalette.tab_bg_color, widthPx=14))
        self.setFrameShape(QFrame.Shape.NoFrame)

        # FlowLayout -> Container -> ScrollArea -> CenterTab
        self.containerWidget:QWidget = QWidget()
        self.containerWidget.resizeEvent = self.containerLibWidgetResizeHandler
        
        # self.fLayout:FlowLayout = FlowLayout()
        self.layoutType = FlowLayout
        self.fLayout = FlowLayout()
        self.containerWidget.setLayout(self.fLayout)
        self.fLayout.layoutResized.connect(lambda totalHeight: self.containerWidget.setFixedHeight(totalHeight))
        # self.containerWidget.setFixedHeight(10000)

        self.setWidget(self.containerWidget)
        
        self.containerWidget.setStyleSheet('QWidget { background-color: %(lib_bg_color)s }' % {
            "lib_bg_color": AppPalette.tab_bg_color
        })
        self.setStyleSheet('QScrollArea:vertical { background-color:  %(lib_bg_color)s;  }' % {
                            "lib_bg_color": AppPalette.tab_bg_color})

        self.containerWidget.setFixedHeight(10000) # TODO: Bad default
        parentWidgetSize:QSize = self.size()
        self.containerWidget.setMinimumWidth(int(parentWidgetSize.width()))
        self.containerWidget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        
        if (AppSettings.QUICK_LOAD):
            self.containerWidget.setVisible(False)

        # Detail pane
        self.detailPane:DetailsPane = DetailsPane(gblSuggestWidget=suggestWidget, parent=self)
        self.detailPane.move(20,20) # TODO: Pick left/right depending on location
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

        # Actions
        self.searchAction:QAction = QAction('Find/Search')
        self.searchAction.setShortcut(QKeySequence.StandardKey.Find)
        self.searchTimer:QTimer = QTimer()
        self.searchAction.triggered.connect(self.showHideSearch)
        self.addAction(self.searchAction)

        self.alphaAction:QAction = QAction()
        self.alphaAction.setShortcut("Ctrl+A")
        self.alphaAction.triggered.connect(self.alphabetaticalSort)
        self.addAction(self.alphaAction)

        self.hideDetailPaneAction:QAction = QAction()
        self.hideDetailPaneAction.setShortcut("Ctrl+D")
        self.hideDetailPaneAction.triggered.connect(self.hideDetailsPane)
        self.addAction(self.hideDetailPaneAction)

        self.scrollToEnd:QAction = QAction()
        self.scrollToEnd.setShortcut(Qt.Key.Key_End)
        self.scrollToEnd.triggered.connect(partial(self.scrollToEndHandler, True))
        self.addAction(self.scrollToEnd)

        self.scrollToStart:QAction = QAction()
        self.scrollToStart.setShortcut(Qt.Key.Key_Home)
        self.scrollToStart.triggered.connect(partial(self.scrollToEndHandler, False))
        self.addAction(self.scrollToStart)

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
        if self.layoutType == FlowLayout:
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

        self.excludePanelList = []
        # self.debugTimer = QTimer()
        # self.debugTimer.timeout.connect(self.outputThreads)
        # self.debugTimer.start(1000)

        # self.containerWidget.hide()
        # self.containerWidget.setUpdatesEnabled(False)
        for readable in comicList:
            self.addComicPanel(readable, True)
        # self.containerWidget.setUpdatesEnabled(True)
        # self.containerWidget.show()
        # self.updateComicDisplayLabel(f'Total: {len(self.displayReadableList)}')
        self.update() # re-paints the window

    def addComicPanel(self, readable:Readable,  paintWhenAdded=True):
        "Add a single readable to the library"

        self.displayReadableList.append(readable)
        comicPanel:ComicPanel = ComicPanel(readable)

        coverImgThread = ComicPanel.LoadCreateCoverImage(readable)
        
        QThreadPool.globalInstance().start(coverImgThread)
        
        # self.containerWidget.setUpdatesEnabled(False)
        self.panelList.append(comicPanel)
        self.fLayout.addWidget(comicPanel)
        
        # NOTE: Need to pre-filter some attributes
        if not self.virtualFilterBool and comicPanel.readable.isVirtual:
            FlowLayout.setHiddenFlag(comicPanel, True)
        # TODO: Volume check

        # TODO: I am not changing the comicPanel display based on details update,
        # as this will cause the panel to vanish (and in some causes should be removed from the shelf)
        # which would be strange.
        # Instead I'll force the filterThread once the detailPane is closed

        # Define things that ReadableLib is allowed to do/send
        comicPanel.editComicDetailsSignal.connect(self.showDetailsPane)
        comicPanel.openComicSignal.connect(lambda readable: self.openComicSignal.emit(readable))
        comicPanel.openAndReadComicSignal.connect(lambda readable: self.openAndReadComicSignal.emit(readable))

        # Make sure comicPanel reacts to search query on input
        # TODO: Does not work with searchExp
        if self.lastSearchStr:
            # comicPanel.setDisabled(not ReadableLibrary.isSearchTxtInReadable(readable, self.lastSearchStr))
            FlowLayout.setHiddenFlag(comicPanel, not ReadableLibrary.isSearchTxtInReadable(readable, self.lastSearchStr))
        
        QApplication.processEvents()
        # self.containerWidget.setUpdatesEnabled(True)
        if paintWhenAdded:
            self.updateComicDisplayLabel(f'Total: {len(self.displayReadableList)}')
            self.update()

    def queueComic(self, readable:Readable):
        "Queue readable to visible stuff"

        # Filter based on shelf_filter
        # if self.shelfFilter:
        #     if readable.matchSearchChain(self.shelfFilter):
        #         self.comicLoadQueue.append(readable)
        # else: # If no filter, add anyway
        self.comicLoadQueue.append(readable)
        
        # Manual add if queue is not running
        if not self.comicLoadTimer.isActive():
            self.evalComicQueue()

    def evalComicQueue(self):
        "Pops off queue to add to library"
        # self.logger.info("Evaluating timer queue")
        amount:int = ReadableLibrary.PANEL_TIME_PER_ITER
        
        # self.containerWidget.setUpdatesEnabled(False)
        # if (AppSettings.QUICK_LOAD):
        #     self.containerWidget.setVisible(False)
        
        while amount > 0 and len(self.comicLoadQueue) > 0:
            readable:Readable = self.comicLoadQueue.pop(0)
            self.addComicPanel(readable, paintWhenAdded=False)
            
            minusAmount = ReadableLibrary.QUEUE_NOCOVER_TIME
            if readable.coverImageFileName and Path(readable.coverImageFileName).exists():
                minusAmount = ReadableLibrary.QUEUE_COVER_TIME

            amount -= minusAmount
        # QApplication.processEvents()
        # if (AppSettings.QUICK_LOAD):
        #     self.containerWidget.setVisible(True)
        # self.containerWidget.setUpdatesEnabled(True)

        # queue is empty and pauseFlag is triggered
        if self.pauseComicQueueBool and not self.comicLoadQueue:
            self.comicLoadTimer.stop()
            self.logger.info(f"Finished library panels {self.loadComicPanelsTimer.readHStr()}")
            self.dateSort() # Sort by download-date by default
            self.containerWidget.setVisible(True)
            GLOBAL_REF_OBJECT.status1.setText(f"{self.loadComicPanelsTimer.readHStr()}")
            if self.comicTotalLabel:
                self.comicTotalLabel.setText(f'{self.displayedFilterStatusTxt} {len(self.panelList)}')
        self.logger.log(logging.NOTSET, f"Comic queue was {len(self.comicLoadQueue)}")
    
    def startComicQueueTimer(self):
        """
        Start timer as new comics might be added to this library
        This is mostly for debug timing, the comicLoadTimer
        """
        self.loadComicPanelsTimer = PerfTimer('loadComicPanels')
        self.pauseComicQueueBool = False
        # TODO: Remove the comicLoadTimer reference and directly send sgls to queued timer
        if not self.comicLoadTimer.isActive():
            self.comicLoadTimer.start()

    def stopComicQueueTimerWhenComplete(self):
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

        ctrlModifier:bool = (QApplication.queryKeyboardModifiers() | QApplication.keyboardModifiers().ControlModifier) != 0

        currDisplayList = [comicPanel.readable for comicPanel in self.panelList if not comicPanel.isHidden()]
        len_comics:int = len(currDisplayList)

        for i in range(10): # number of retries (calc chances)
            randNum:int = randint(0, len_comics-1)
            if currDisplayList[randNum] not in self.randomComicChosen:
                break

        if not ctrlModifier:
            self.openAndReadComicSignal.emit(currDisplayList[randNum])
        else:
            self.openComicSignal.emit(currDisplayList[randNum])
        
        self.randomComicChosen.append(currDisplayList[randNum]) # TODO: Change to single-linked list
        self.randomComicChosen.pop(0)

    def shuffle(self):
        self.fLayout.shuffleContents()

    def alphabetaticalSort(self):
        self.fLayout.sortContents(lambda x: x.widget().readable.details.title)

    def artistSort(self):
        self.fLayout.sortContents(lambda x: sorted(x.widget().readable.details.artists.strList))

    def dateSort(self):
        self.fLayout.sortContents(lambda item: item.widget().readable.downloadDate)

    # Aux functions
    # ---------------------------------------------------------

    def scrollToEndHandler(self, down=True):
        scrollGoal = 1_000_000 if down else 0
        self.verticalScrollBar().setValue(int(scrollGoal))
    
    SIDEBAR_ICON_SIZE = QSize(25, 25)
    
    def setupSidebarBtns(self):
        "Setup widgets for sidebar in advance"

        self.sideBarFrame = None

        self.comicTotalLabel = QLabel(self.displayedFilterStatusTxt)
        def delLabelRef ():
            self.logger.debug("Sidebar: Deleting ref to total label")
            self.comicTotalLabel = None
        self.comicTotalLabel.destroyed.connect(delLabelRef)

        self.shuffleBtn = QToolButton()
        self.shuffleBtn.setToolTip("Shuffle order")
        self.shuffleBtn.setIcon(QIcon(str(getDataFile("shuffle_draft.png", "icons").absolute())))
        self.shuffleBtn.setIconSize(ReadableLibrary.SIDEBAR_ICON_SIZE)
        self.shuffleBtn.clicked.connect(self.shuffle) # lambda to be replaced to check for lib widget existance

        self.openRandomBtn = QToolButton()
        self.openRandomBtn.setToolTip("Open a random comic")
        self.openRandomBtn.setIcon(QIcon(str(getDataFile("die_draft.png", "icons").absolute())))
        # self.openRandomBtn.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        self.openRandomBtn.setIconSize(ReadableLibrary.SIDEBAR_ICON_SIZE)
        self.openRandomBtn.clicked.connect(self.openRandomComic)

        self.azSortBtn = QToolButton()
        self.azSortBtn.setToolTip("Sort by Title")
        self.azSortBtn.setIcon(QIcon(str(getDataFile("sort_draft.png", "icons").absolute())))
        self.azSortBtn.setIconSize(ReadableLibrary.SIDEBAR_ICON_SIZE)
        self.azSortBtn.clicked.connect(self.alphabetaticalSort)

        self.artstSortBtn = QToolButton()
        self.artstSortBtn.setToolTip("Sort by Artist")
        self.artstSortBtn.setIcon(QIcon(str(getDataFile("artist_sort.png", "icons").absolute())))
        self.artstSortBtn.setIconSize(ReadableLibrary.SIDEBAR_ICON_SIZE)
        self.artstSortBtn.clicked.connect(self.artistSort)

        self.virtualCheckbox = QCheckBox("Virtual")
        # self.virtualCheckbox.setFont(QFont('Candara', 6))
        # TODO: Set based on Shelf properties
        def updateVirtualFlag():
            self.virtualFilterBool = self.virtualCheckbox.isChecked()
            self.queueFilterThread(self.searchWidget.searchTextEdit.getEditablePlainText())
        self.virtualCheckbox.stateChanged.connect(updateVirtualFlag)
        self.virtualCheckbox.setStyleSheet(f"""
            {AppPalette.qcheckbox_stylesheet}""")

        # NOTE: Currently disabled
        self.volumeCheckbox = QCheckBox("Volumes")
        self.volumeCheckbox.setFont(QFont('Candara', 6))

    def setSidebar(self, lowerSideBar:QWidget):
        "Set buttons for the sidebar"

        self.setupSidebarBtns()

        gridLayout = QGridLayout()
        lowerSideBar.setLayout(gridLayout)
        
        gridLayout.addWidget(self.comicTotalLabel, 0, 0, 1, 2)

        gridLayout.addWidget(self.azSortBtn, 1, 0)
        gridLayout.addWidget(self.shuffleBtn, 1, 1)

        gridLayout.addWidget(self.openRandomBtn, 2, 0)
        gridLayout.addWidget(self.artstSortBtn, 2, 1)

        gridLayout.addWidget(self.virtualCheckbox, 3, 0, 1, 2)
    
    def unloadSidebar(self):
        "Delete sidebar button references"
        self.comicTotalLabel = None

    def updateComicDisplayLabel(self, upd_text:str):
        "Helper function to update the library status"

        self.displayedFilterStatusTxt = upd_text
        if self.comicTotalLabel and self.comicTotalLabel:
            self.comicTotalLabel.setText(self.displayedFilterStatusTxt)

    # -------------- Implement library searching ------------------
    
    def showHideSearch(self):
        "Show hide search widget depending on current state"
        if self.searchWidget.isVisible():
            self.searchWidget.hide()
        else:
            self.searchWidget.show()
            self.searchWidget.searchTextEdit.setFocus()
            self.searchWidget.searchTextEdit.selectAll()

    def addSearchFilter(self, search_filter:SearchFilter):
        "Add new SearchFilter"
        
        if search_filter not in self.searchFilters:
            self.searchFilters.append(search_filter)
            self.queueFilterThread() # Need a blank preprocess function

    def removeSearchFilter(self, search_filter:SearchFilter):
        "Remove curr SearchFilter"
        
        if search_filter in self.searchFilters:
            self.searchFilters.remove(search_filter)
            self.queueFilterThread() # Need a blank preprocess function

    def buildFilterQuery(self) -> SearchExp.Chain:
        "Build the full query for parsing the Library"

        fullQuery = SearchExp.Chain.MergeAll(
            [searchFilter.searchChain for searchFilter in self.searchFilters])
        return fullQuery

    def queueFilterThread(self, search_txt:Optional[str]=None):
        """
        Setup a single shot timer to run filter code
        """

        with self.filterIdLock:
            self.filterId = (self.filterId + 1) % 999
            currFilterId = self.filterId

        if search_txt == None:
            search_txt = self.searchWidget.getText()

        # TODO: I should be using a queue here and looking at the last input, not this
        # And then asynchronously have a thread that filters the library
        # TODO: I can also use a fixed QTimer so I can reset instead of queuing with filterLock
        QTimer.singleShot(10, partial(self.filterAllLibrary, 
                                      search_txt=search_txt, currFilterId=currFilterId))

    def shouldFilterReadable(self, 
            readable:Readable, 
            mergedFilter:SearchExp.Chain, 
            search_txt:str) -> bool:
        """
        Show/hide Readable based on shelfMergedFilter
        search_txt should only be used for text comparison
        Return comicPanel.isVisible
        """
        staticPass = (
            (self.virtualFilterBool or not readable.isVirtual) and 
            # TODO: Add volume filter if needed
            readable.matchSearchChain(mergedFilter)
        )
        if not search_txt or search_txt.strip() == "":
            return staticPass
        
        return (
            staticPass and
            ReadableLibrary.isSearchTxtInReadable(readable, search_txt)
        )
    
    def filterAllLibrary(self, search_txt:str, currFilterId:int=None):
        """
        Filter the entire library to show comicPanels not affected by filter
        """

        def filterInterrupt() -> bool:
            interruptChk = currFilterId != self.filterId
            # time.sleep(0.01)
            if interruptChk:
                self.logger.info("Filter interrupt!!")
            return interruptChk
        
        self.lastSearchStr:str = search_txt
        cmPanel:ComicPanel

        self.containerWidget.hide() # repaint will only trigger when shown

        # get & build SearchExpChain if possible
        mergedFilter = self.buildFilterQuery()
        searchExpChain = SearchExp.ParseText(search_txt)
        useSearchChain = searchExpChain and searchExpChain.isChainAlmostValid() # bool to check if X should be used
        validChain = SearchExp.Validate(searchExpChain, getPartial=True)

        if useSearchChain and validChain: # update merged filter
            mergedFilter = SearchExp.Chain.MergeAll([mergedFilter, validChain])

        passedFilter:int = 0    # Track number of matches
        errorFilter:int = 0
        p_timer = PerfTimer()
        for cmPanel in self.panelList:
            if filterInterrupt(): return
            showPanel = True
            try:
                showPanel = self.shouldFilterReadable(cmPanel.readable, mergedFilter,
                                search_txt=(None if useSearchChain else search_txt))
                FlowLayout.setHiddenFlag(cmPanel, not showPanel)
            except Exception as e:
                self.logger.debug(f"Search parse exception: {e} Early quit")
                errorFilter += 1
            
            if showPanel:
                passedFilter += 1
        self.logger.log(logging.DEBUG, f"Compound search took {p_timer.readHStr()}")

        searchFilterLt = ternaryIfIfElse(useSearchChain, search_txt == "", 'S', '-', 'T')
        searchFlag = f"{'M+' if mergedFilter else ''}{searchFilterLt}"
        self.updateComicDisplayLabel('\n'.join([
            f'{searchFlag}',
            f'{passedFilter} | {(passedFilter/len(self.displayReadableList)*100):.1f}%', 
            f'E: {errorFilter}'
        ]))

        self.containerWidget.show()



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

        # subSetFlag:bool = self.lastSearchStr in search_txt
        self.lastSearchStr:str = search_txt
        cmPanel:ComicPanel

        self.containerWidget.hide() # Hiding the container means the repaint occurs once instead of each widget

        # If virtualFlag on, pre-filter the list
        excludePanels = set()
        if not self.virtualFilterBool:
            for cmPanel in self.panelList:
                # if cmPanel.readable.matchSearchChain(ReadableLibrary.virtualFilter):
                if cmPanel.readable.isVirtual:
                    FlowLayout.setHiddenFlag(cmPanel, True)
                    excludePanels.add(cmPanel)

        if search_txt == "":
            for cmPanel in self.panelList:
                if filterInterrupt(): return
                if cmPanel in excludePanels: continue
                FlowLayout.setHiddenFlag(cmPanel, False)
            self.updateComicDisplayLabel(f'Total: {len(self.displayReadableList)}')
        else:
            searchChain:SearchExp.Chain = SearchExp.ParseText(search_txt)
            passedFilter:int = 0
            searchFlag:str = 'Gnr'

            if searchChain.isChainValid():
                searchFlag = 'S.Exp'
                try:
                    p_timer:PerfTimer = PerfTimer('searchExpParsing')
                    for cmPanel in self.panelList:
                        if filterInterrupt(): return
                        if cmPanel in excludePanels: continue
                        displayBool:bool = not cmPanel.readable.matchSearchChain(searchChain)
                        FlowLayout.setHiddenFlag(cmPanel, displayBool)
                        if not displayBool:
                            passedFilter += 1
                    self.logger.log(logging.NOTSET, f"SearchExp took {p_timer.readHStr()}")
                except Exception as e:
                    self.logger.debug(f"Failed to parse searchExp value; error: {e} Early quit")

            else:
                # NOTE: This takes like 20ms, Im not interrupting that
                p_timer = PerfTimer()
                for cmPanel in self.panelList:
                    if filterInterrupt(): return
                    if cmPanel in excludePanels: continue
                    displayBool:bool = not ReadableLibrary.isSearchTxtInReadable(cmPanel.readable, search_txt)
                    FlowLayout.setHiddenFlag(cmPanel, displayBool)
                    if not displayBool:
                        passedFilter += 1
                self.logger.log(logging.NOTSET, f"General search took {p_timer.readHStr()}")
                
            self.updateComicDisplayLabel(f'{searchFlag}\n{passedFilter} | {(passedFilter/len(self.displayReadableList)*100):.1f}%')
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

        searchableStringList = [readable.details.title.lower(), readable.details.jpnTitle.lower()]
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

    MAX_HEIGHT = 800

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
        self.setVerticalScrollBar(TransparentScrollBar(autoHide=False, bg_color=AppPalette.scroll_pink_color))
        # self.verticalScrollBar()
        # TODO: Size should be editable via style sheet
        # TODO: Disable horizontal, should never be larger than main window
        self.setObjectName("DetailPane")
        self.setStyleSheet(f"""
        QFrame[objectName*="DetailPane"] {{
            border: 1px solid %s;
        }}
        """ % AppPalette.popup_border_color)

        self.resizeEvent = self.resizeHandler # override resize
        # self.containerWidget.resize(450, DetailsPane.MAX_HEIGHT)
        self.setMinimumSize(450, 450)
        self.containerWidget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.MinimumExpanding)

        self.containerWidget.setStyleSheet("""
        QWidget {
            background: %(popup_bg)s;
            color: %(font_color)s;
        }
        QToolTip {
                background-color: %(tooltip_bg)s;
                font: %(tooltip_font)s;
                color: %(font_color)s;
                padding: 1px;
                border: none;
            }
        """ % {
            "popup_bg": AppPalette.popup_bg_color,
            "font_color": AppPalette.font_color,
            "tooltip_font": AppPalette.tooltip_font,
            "tooltip_bg": AppPalette.tooltip_bg,
        }
        )
        # NOTE: There's a bug in PyQt6 that affects tooltip colors. This is a bandaid til that's fixed

        # Header
        self.header = QFrame()
        self.header.setLayout(QHBoxLayout())
        self.header.layout().setAlignment(Qt.AlignmentFlag.AlignBottom)

        # Add editable fields within the container widget.
        # TODO: Make ☰ an icon instead
        self.indpTitle = QLabel("☰Details Pane")
        self.indpTitle.setFont(QFont("Candara", 18, QFont.Weight.Bold))
        self.indpTitle.setStyleSheet("color: white")

        self.virtualCheckbox = QCheckBox("Virtual")
        self.virtualCheckbox.setFont(QFont(AppPalette.font_name, 12, QFont.Weight.Bold))
        self.virtualCheckbox.setStyleSheet(f"""
            {AppPalette.qcheckbox_stylesheet}""")
        self.virtualCheckbox.checkStateChanged.connect(self.updateVirtualState)

        self.header.layout().addWidget(self.indpTitle)
        self.header.layout().addWidget(self.virtualCheckbox)

        self.byteSize = QLabel("Size")
        self.byteSize.setFont(QFont("Candara", 8))
        self.byteSize.setStyleSheet("color: lightgray")

        self.buttonContnr = QWidget()
        self.buttonContnr.setLayout(QHBoxLayout())
        self.dragBtn = QPushButton("Drag")
        self.saveChgBtn = QPushButton("Save")
        self.exitBtn = QPushButton("Exit")

        self.openPageEditor = QPushButton("PageEditor")

        self.dragBtn.setMaximumWidth(100)
        
        self.saveChgBtn.setDisabled(True)
        self.saveChgBtn.setStyleSheet("""
            QPushButton {background: forestgreen}
            QPushButton::disabled {background: gray}""")
        self.saveChgBtn.clicked.connect(self.updateReadableDetails)

        self.exitBtn.setStyleSheet("background: red")
        self.exitBtn.clicked.connect(lambda: self.detailsCloseSgl.emit())

        def openPageEditor(mouseEvent:QMouseEvent):
            pg = PageEditorAdv(self.readable, self.parentWidget())
            pg.show()
            # pg.move(30, 30)
            pg.panelCloseSgl.connect(lambda: pg.deleteLater())

        self.openPageEditor.clicked.connect(openPageEditor)
        # I need variables to tie text -> properties

        # self.buttonContnr.layout().addWidget(self.dragBtn)
        self.buttonContnr.layout().addWidget(self.saveChgBtn)
        self.buttonContnr.layout().addWidget(self.exitBtn) 
        self.buttonContnr.layout().addWidget(self.openPageEditor) 
        # self.buttonContnr.layout().addWidget(self.cursorSplitBtn)
        
        self.header.layout().addWidget(self.dragBtn)
        # self.header.layout().addWidget(self.exitBtn)

        self.comicFileDetails = QLabel("ComicFileDetails")
        self.comicFileDetails.setFont(QFont("Consolas", 9))
        self.comicFileDetails.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        
        # NOTE: Adding variables to display 
        self.titleStng = SettingsProperty(title='Title', 
            desc='Default Readable title, usually in English or Romanji', 
            type=SettingsProperty.Type.STRING, value='title here')
        
        self.cursorSplitBtn = QPushButton("TitleSplit")
        self.cursorSplitBtn.clicked.connect(self.splitTitle)
        # TODO: Would love this btn to be where the dirtyFlag is
        self.titleStng.addHeaderButton(self.cursorSplitBtn)
        
        # TODO: Change icon when text is selected
        def updateCursorSplitIcon():
            text = ("SplitRightToJpn" 
                    if self.titleStng.textBox.textCursor().selectedText() == '' 
                    else "SplitSelectToJpn")
            self.cursorSplitBtn.setText(text)

        self.titleStng.textBox.selectionChanged.connect(
            updateCursorSplitIcon
        )
        # -------------------------------------------------
        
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
        
        # self.volumeEditor = CollapsableWidget(QLabel("ComicList Editor"),
        #     VolumeComicListEditor(), collapsed=False)
        self.volumeEditor = VolumeComicListEditor()
        
        # TODO: Complete when PageEditor gets written
        # self.pageEditor = CollapsableWidget(QLabel("Page Editor"),
        #     PageEditor(), collapsed=True)

        self.endLabel = QLabel('End') # NOTE: Helper function

        # Group elements and add them to layout
        defaultComicElem:List[QWidget] = [
            self.header, self.comicFileDetails, self.byteSize,
            self.buttonContnr,
            self.volumeEditor, # self.pageEditor,
            self.titleStng, self.jpnTitleStng,
            self.artistStng, self.groupStng, self.tagsStng,
            self.endLabel
        ]

        self.stngs:List[SettingsProperty] = [ # Only for elem focus change
            self.titleStng, self.jpnTitleStng,
            self.artistStng, self.groupStng, self.tagsStng
        ]

        for elem in defaultComicElem:
            # elem:QWidget
            elem.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
            # self.logger.info(f"elem is {elem.sizeHint()}")
            self.contnLayout.addWidget(elem, alignment=Qt.AlignmentFlag.AlignTop)
            if isinstance(elem, SettingsProperty):
                elem.isValueDiffSgl.connect(self.handleValueDiffSgl)
                elem.textBox.focusNextSgl.connect(partial(self.focusNextPrevSetting, checked=None, focusNext=True))
                elem.textBox.focusPrevSgl.connect(partial(self.focusNextPrevSetting, checked=None, focusNext=False))
            if isinstance(elem, VolumeComicListEditor):
                elem.isValueDiffSgl.connect(self.handleValueDiffSgl)
        
        self.volumeEditor.isValueDiffSgl.connect(self.handleValueDiffSgl)
            
        # TODO: Set minimum size to height of parent
        self.contnLayout.addStretch(5)
        self.contnLayout.setSpacing(0)

        # Create prop maps of names TODO: Make static in the class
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
        self.logger.info(f"{self.focusWidget()} in DetailPane")

    def setReadable(self, readable:Readable):
        """
        Set values and editable properties to display
        Also shift display depending on volume/comic view
        """
        
        # Disconnect last readable
        if self.readable:
            self.readable._antenna.detailChangedSgl.disconnect(self.refreshReadableDetails)

        self.readable = readable
        self.readable._antenna.detailChangedSgl.connect(self.refreshReadableDetails)

        self.refreshReadableDetails()
        # NOTE: Need to resize the containerWidget here so the scrollbar matches
        #       But sometimes the parent sizeHint is wrong and it breaks
        # self.containerWidget.resize(self.sizeHint().width(), self.containerWidget.sizeHint().height())

    def refreshReadableDetails(self):
        """
        Update readable details & detail fields
        """

        if self.readable.isNotInDB:
            self.saveChgBtn.setText('Create*')

        self.comicFileDetails.setText(','.join([cf.filepath.name for cf in self.readable.getAllComicFiles() if cf]))
        self.comicFileDetails.setToolTip('\n'.join([str(cf.filepath) for cf in self.readable.getAllComicFiles() if cf]))

        totalBytes:int = sum([cf.getByteSize() for cf in self.readable.getAllComicFiles() if cf])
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

        self.volumeEditor.setVisible(self.readable.isVolume)
        if self.readable.isVolume:
            self.volumeEditor.setContentList(self.readable)
        else:
            self.volumeEditor.clearValue()

        self.virtualCheckbox.setChecked(self.readable.isVirtual)
        self.virtualCheckbox.setEnabled(not self.readable.isVolume)

    def resizeHandler(self, resizeEvent:QResizeEvent):
        " Resize container widget"
        self.logger.debug(f"Detail Pane SA is {resizeEvent.size()} {resizeEvent.oldSize()}")
        # Send resize to lib container widget
        # self.resize(resizeEvent.size().width(), 600)
        # self.containerWidget.resize(resizeEvent.size().width(), DetailsPane.MAX_HEIGHT)
        # rs_size = resizeEvent.size()
        # self.containerWidget.resize(resizeEvent.size().width(), self.containerWidget.sizeHint().height())
        self.containerWidget.resize(resizeEvent.size().width(), max(resizeEvent.size().height(), self.containerWidget.sizeHint().height()))

    def handleValueDiffSgl(self, setWidget, bool_value):
        "Keep a running tab of changed values"

        if bool_value:
            self.dirtyFlags.add(setWidget)
        elif setWidget in self.dirtyFlags:
            self.dirtyFlags.remove(setWidget)

        self.saveChgBtn.setDisabled(not (len(self.dirtyFlags) > 0))

    def updateReadableDetails(self):
        "Detail Pane updates the readable based on current values"

        # Check if Readable is in DB, else add
        if self.readable.isNotInDB:
            # NOTE: Adding Volume updates contentList which will set all props and trigger detail update
            # This causes all data in DetailPane to get overwritten which is not intended
            self.readable._antenna.detailChangedSgl.disconnect(self.refreshReadableDetails)
            DB_Manager.addNewReadableToDB(self.readable)
            self.readable._antenna.detailChangedSgl.connect(self.refreshReadableDetails)
            self.saveChgBtn.setText('Save')

        dirtySettings:Set[SettingsProperty] = self.dirtyFlags.copy()
        # NOTE: Flags will be cleared when the values are reset
        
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

            elif settingProp == self.volumeEditor:
                newContentList:List[Readable] = settingProp.getValue()

                DB_Manager.updateReadableProperty(self.readable, Volume.JSONName.CONTENT_LIST, None, newContentList)
                pass
            # elif settingProp == self.pageEditor:
                # pass

        self.readable._antenna.detailChangedSgl.emit()
        # NOTE: If wasNew, close this

    def updateVirtualState(self, checkState:int):
        """
        Change the virtual flag of this Readable. Will be ignored for Volumes
        """

        checkBool = checkState == Qt.CheckState.Checked
        DB_Manager.updateReadableVirtualState(self.readable, checkBool)

    def splitTitle(self):
        """Split the title of the Readable between English & Japanese"""

        title = self.titleStng.value
        jpn_title, [st_idx, _end_idx] = self.titleStng.getSelectedText()

        # if selection is None, right side of cursor is english name
        if (jpn_title == ''):
            cursor_loc = self.titleStng.textBox.textCursor().anchor()
            jpn_title, title = title[:cursor_loc], title[cursor_loc:]
        else:
            title = title[:st_idx]

        self.titleStng.setValue(title.strip(), False)
        self.jpnTitleStng.setValue(jpn_title.strip(), False)


class ComicReader(QScrollArea):
    """
    This is the main reader for comics/pictures. It takes up the 100% parent width and has 
    different display options.
    
    See implementation notes 
    """

    closeReaderSgl = pyqtSignal()
    playMovieSgl = pyqtSignal(QMovie)

    PAGE_V_MAX_WIDTH = 1400
    MOUSE_CONTROL_PCT = 0.4 # Must be a value below 0.5 otherwise overlap
    SCROLLBAR_WIDTH = 16

    def __init__(self, readable:Readable, inputSize:QSize=None, initialPageIdx:int=0, prefetchAmount:int=3, backgroundLoad:bool=False, parent=None):
        super(ComicReader, self).__init__(parent=parent)

        self.logger:logging.Logger = logging.getLogger("ComicReader")
        self.logger.debug(f"ComicReader displaying {readable.details.title}")

        self.setStyleSheet(f"""
            {AppPalette.qmenu_stylesheet}
            """)

        self.readable:Readable = readable
        self.deleteConn = self.readable._antenna.deletedDiskSgl.connect(lambda: self.closeReaderSgl.emit())
        self.movieConn = self.playMovieSgl.connect(self.startQMovieTimer)
        # NOTE: if readable is a volume, some UI stuff will be different
        self.detailPane:DetailsPane = None
        self.detailPaneFocusEl:QWidget = None

        self.quickTag:QuickTagPanel = None

        # Odd number, min 1. Represents the number of pages loaded at once INCLUDING current
        self.prefetchPageCount:int = max(1, prefetchAmount if prefetchAmount % 2 == 1 else prefetchAmount - 1)
        if prefetchAmount % 2 == 0:
            self.logger.warning(f"Prefetch page count was {prefetchAmount}. Correcting to {self.prefetchPageCount}")
        self.currPageIdx:int = initialPageIdx
        # self.pageCount:int = readable.pageCount

        self.buildActionControls() # Moved up here to supercede left/right mouse controls

        # UI Time
        # -------------------------------------------
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.hiddenVSB = self.verticalScrollBar()

        self.VscrollBar = TransparentScrollBar(autoHide=True, parent=self, 
            scrollBarLink=self.hiddenVSB, widthPx=ComicReader.SCROLLBAR_WIDTH)
        # TODO: The scrollbar is unusable because the mouse-controls override them
        # Would be inconsistent to override if over the handle, think about this

        def setScrollBarValue(value):
            self.VscrollBar.blockSignals(True)
            self.VscrollBar.setValue(value)
            self.VscrollBar.blockSignals(False)

        def setScrollBarRange(min, max):    
            self.VscrollBar.setPageStep(self.hiddenVSB.pageStep())
            self.VscrollBar.setRange(min, max)

        self.hiddenVSB.valueChanged.connect(setScrollBarValue)
        self.hiddenVSB.rangeChanged.connect(setScrollBarRange)

        # Pages widget
        self.stackPagesWidget:QStackedWidget = QStackedWidget()
        self.setWidget(self.stackPagesWidget)
        self.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
        self.stackPagesWidget.setStyleSheet('background-color: blue')
        self.stackPagesWidget.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

        self.pageWidgets:List[LLNode[QLabel]] = LLNode.CreateLinkedList([QLabel() for page_idx in range(min(self.prefetchPageCount, self.readable.pageCount))], circular=True) # list of pages
        self.currPageWidgetNode:LLNode[QLabel] = self.pageWidgets[0]

        self.resizeQueue:Set[QLabel] = set() # Use this queue for resizing check
        self.resizeTimer:QTimer = QTimer()
        self.resizeTimer.setSingleShot(True)
        self.resizeTimer.timeout.connect(self.resizeQueueResolver)

        if inputSize: # Send tabParent/fullScreen area early so initialImages are not resized instantly
            self.resize(inputSize) # resize early so resize doesnt happen on tabOpen. However this relies on other tabs for size.

        pageRange = self.getPageRange()
        for page_idx in pageRange:
            self.currPageWidgetNode.val.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            self.stackPagesWidget.addWidget(self.currPageWidgetNode.val)
            
            self.currPageWidgetNode.val.setFixedSize(self.size())
            # NOTE: Defer hardload for first page if backgroundOpen
            # TODO: Delay the page load in an important way
            self.loadPageFromReadable(self.currPageWidgetNode.val, page_idx, hardLoad=(not backgroundLoad and (page_idx == initialPageIdx)), 
                skipResize=False)
            
            self.currPageWidgetNode = self.currPageWidgetNode[1] # Move forward by 1
            QApplication.processEvents()

        # NOTE: Correct to start index
        self.currPageWidgetNode = self.currPageWidgetNode[initialPageIdx - pageRange[0]]
        
        self.debug:bool = False
        self.debugList:List[QWidget] = []
        self.buildDebugMenu()


    def buildActionControls(self):
        "Build the mouse & ctxMenu UIs"
        # Mouse controls [Actions]
        # -------------------------------------------------------

        self.mouseRightControl:QWidget = QWidget(parent=self)
        self.mouseLeftControl:QWidget  = QWidget(parent=self)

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
        # Page move actions [left/right]
        self.nextPageAction = QAction(self)
        self.nextPageAction.setShortcuts([
                Qt.Key.Key_Period, 
                Qt.Key.Key_Right, 
                QKeySequence(QKeyCombination(Qt.KeyboardModifier.ControlModifier, Qt.Key.Key_Period)),
                Qt.Key.Key_PageDown,
        ])
        self.nextPageAction.triggered.connect(partial(self.changeOnePage, forwards=True))
        
        self.prevPageAction = QAction(self)
        self.prevPageAction.setShortcuts([
            Qt.Key.Key_Comma, 
            Qt.Key.Key_Left,
            QKeySequence(QKeyCombination(Qt.KeyboardModifier.ControlModifier, Qt.Key.Key_Comma)),
            Qt.Key.Key_PageUp,
            ])
        self.prevPageAction.triggered.connect(partial(self.changeOnePage, forwards=False))

        # Setup scroll actions [up/down]
        def scrollAmount(dist):
            self.verticalScrollBar().setValue(int(self.verticalScrollBar().value() - dist*0.8))

        self.scrollMap:Dict[Qt.Key, bool] = {Qt.Key.Key_Down: False, Qt.Key.Key_Up:False}
        self.scrollTimer = QTimer()
        SCROLL_AMT = 25
        def performScroll():
            # NOTE: Down overrides up
            amt = 0
            if self.scrollMap[Qt.Key.Key_Down]:
                amt = -SCROLL_AMT
            elif self.scrollMap[Qt.Key.Key_Up]:
                amt = SCROLL_AMT
            if amt != 0:
                scrollAmount(amt)
        self.scrollTimer.timeout.connect(performScroll)
        self.scrollTimer.start(1_000 // 60)

        KEY_ALIAS = {
            Qt.Key.Key_Home: Qt.Key.Key_Up,
            Qt.Key.Key_K: Qt.Key.Key_Up,
            Qt.Key.Key_End: Qt.Key.Key_Down,
            Qt.Key.Key_M: Qt.Key.Key_Down
        }

        def scrollKeyEvent(keyEvent:QKeyEvent, pressed:bool):
            "Handle scrollKeyEvent"
            
            # print(f"key{keyEvent.key()} was pressed? {pressed}")
            key_map = KEY_ALIAS.get(keyEvent.key(), keyEvent.key())
            if key_map in [Qt.Key.Key_Down, Qt.Key.Key_Up]:
                self.scrollMap[key_map] = pressed
                keyEvent.accept()

        self.keyPressEvent = partial(scrollKeyEvent, pressed=True)
        self.keyReleaseEvent = partial(scrollKeyEvent, pressed=False)

        def clearScrollMap(fe:QFocusEvent):
            self.scrollMap[Qt.Key.Key_Down] = False
            self.scrollMap[Qt.Key.Key_Up] = False
            QScrollArea.focusOutEvent(self, fe)

        self.focusOutEvent = clearScrollMap
        # FIXME: Need to add an event filter on Qt.NonClientAreaMouseButtonPress to reset on drag        
        
        # 0 goes to start
        self.goToStartAction = QAction(self)
        self.goToStartAction.setShortcuts([Qt.Key.Key_0])
        self.goToStartAction.triggered.connect(partial(self.goToPage, page_idx=0))

        self.goToNextChapterAction = QAction(self)
        self.goToNextChapterAction.setShortcut("CTRL+Right")
        self.goToNextChapterAction.triggered.connect(partial(self.goToChapter, True))

        self.goToPrevChapterAction = QAction(self)
        self.goToPrevChapterAction.setShortcut('CTRL+Left')
        self.goToPrevChapterAction.triggered.connect( partial(self.goToChapter, False))

        self.toggleDebugAction = QAction("Debug", self)
        self.toggleDebugAction.setShortcut(Qt.Key.Key_D)
        self.toggleDebugAction.triggered.connect(partial(self.toggleDebugMenu, None))

        self.detailAction = QAction("Open Detail", self)
        # self.detailAction.setShortcut(QKeySequence("Ctrl+D")) # Cannot set 2 things to same shortcut
        # self.detailShortcut = QShortcut(QKeySequence("Ctrl+D"), self, callingX)
        # NOTE: There is a bug where (I believe)
        # deleting a tab with Ctrl+W causes the Ctrl+D QShortcut to break. I don't see a bug
        # filed or any trailing pointers or something. Seems like using a QAction fixes this issue#
        # The QAction is also separate so the context menu can use it. (I assume it takes control from the parent?)
        
        self.detail2Action = QAction('Toggle Detail*', self)
        self.detail2Action.setShortcut(QKeySequence("Ctrl+D"))
        self.detailAction.triggered.connect(self.toggleDetailPane)
        self.detail2Action.triggered.connect(self.toggleDetailPane)

        self.quickTagShortcut = QShortcut(
            QKeySequence(QKeyCombination(Qt.Modifier.CTRL, Qt.Key.Key_Slash)), self)
        self.quickTagShortcut.activated.connect(self.toggleQuickTag)
        QShortcut(QKeySequence(Qt.Key.Key_Slash), self).activated.connect(self.toggleQuickTag)

        # Disabled due to DetailPane & this sharing shortcuts
        # self.closePanel = QShortcut(Qt.Key.Key_Escape, self)
        # self.closePanel.activated.connect(self.closeAllPanels)

        self.addActions([self.nextPageAction, self.prevPageAction, 
            self.toggleDebugAction, self.detailAction, self.detail2Action,
            self.goToStartAction, self.goToNextChapterAction, self.goToPrevChapterAction])

    # ----- Debug Controls -------------

    def buildDebugMenu(self):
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
            self.pageNumLabel.setText(f"{self.currPageIdx+1}/{self.readable.pageCount}")
            self.pageNumLabel.adjustSize()
            
            cf, pg_map_idx = self.readable.mapToComicFileAndFileIdx(self.currPageIdx)
            # TODO: Show the volume/chapter name??
            volumeText = '' 
            if isinstance(self.readable, Volume):
                c, i = self.readable.getCurrentChapter(self.currPageIdx)
                volumeText = f" - {c.details.title}[{i+1}/{len(self.readable.contentList)}]"
            self.readableTitle.setText(f"{cf.directoryList[pg_map_idx]}{volumeText}")
            self.readableTitle.adjustSize()

            bci = lambda x: f"|{x}|" if x == self.currPageIdx else str(x)
            self.pageLoadedLabel.setText(f"D[{','.join([bci(x) for x in self.debugPageRange])}] \ [{','.join([bci(x) for x in self.getPageRange()])}]")
            self.pageLoadedLabel.adjustSize()

            qimg:object = self.readable.getPage(self.currPageIdx)

            # QMovie needs extra processing
            if isinstance(qimg, GIF_Reference):
                qgif:GIF_Reference = qimg
                qrect:QRect = qimg.gif_movie.frameRect()
                dimensions = f"{qrect.width()}x{qrect.height()}"
                self.imageFormat.setText(f"{getFileExtension(qgif.filename)} \ {dimensions} \ {bytesToUnits(qgif.sizeInBytes())}") # bytes to MB
            elif qimg:
                dimensions = f"{qimg.size().width()}x{qimg.size().height()}"
                self.imageFormat.setText(f"{qimg.format()} \ {dimensions} \ {qimg.sizeInBytes()/2**20:.2f}MB") # bytes to MB
            else:
                self.imageFormat.setText(f"Image not found")
            self.imageFormat.adjustSize()

    def toggleDebugMenu(self, force:bool=None):
        "Show/Hide Debug labels"
        # self.logger.info(f"Toggle debug into {force}/{self.debug}")
        self.debug = force if force != None else not self.debug

        for qObject in self.debugList:
            qObject.setVisible(self.debug)

        if self.debug:
            self.updateDebugMenu()

    # ----- Mouse Controls -------------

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
        # TODO: Figure out some way to style close Menu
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
                
                # self.detailPane.move(20,20)
                self.detailPane.setMinimumHeight(600)
                self.detailPane.detailsCloseSgl.connect(self.toggleDetailPane)

            self.detailPane.show()
            if isinstance(self.readable, Volume):
                content = self.readable.getCurrentChapter(self.currPageIdx)[0]
                self.detailPane.setReadable(content)
            else:
                self.detailPane.setReadable(self.readable)

            if self.detailPaneFocusEl:
                self.detailPaneFocusEl.setFocus(Qt.FocusReason.PopupFocusReason)
        else:
            self.detailPaneFocusEl = self.detailPane.focusWidget()
            self.detailPane.hide()
            self.setFocus()
        
        self.shiftPageContent()

    def toggleQuickTag(self):
        "Show or hide QuickTag Pane"

        if not self.quickTag:
            sgtWidget = GLOBAL_REF_OBJECT.ISW_WIDGET
            self.quickTag = QuickTagPanel(sgtWidget, self.readable, self)

            # self.quickTag.move(20,30)
            self.quickTag.panelCloseSgl.connect(self.toggleQuickTag)
            self.quickTag.tagsTextBox.ignoreKeyCombinations = [
                QKeyCombination(Qt.Modifier.CTRL | Qt.Key.Key_Down),
                QKeyCombination(Qt.Modifier.CTRL | Qt.Key.Key_Up),
                QKeyCombination(Qt.Modifier.CTRL | Qt.Key.Key_K),
                QKeyCombination(Qt.Modifier.CTRL | Qt.Key.Key_M),
            ]
            self.quickTag.tagsTextBox.ignoreKeys = [
                # Qt.Key.Key_Home, # for some reason, cant ignore this
                # Qt.Key.Key_End,
                Qt.Key.Key_PageUp,
                Qt.Key.Key_PageDown
            ]
            self.closePanel = QShortcut(Qt.Key.Key_Escape, self.quickTag)
            self.closePanel.activated.connect(self.toggleQuickTag)

        if not self.quickTag.isVisible():
            self.quickTag.show()
            self.quickTag.setFocus(Qt.FocusReason.PopupFocusReason)
            self.quickTag.tagsTextBox.setFocus(Qt.FocusReason.PopupFocusReason)
            # If Volume, update to chapter
            if isinstance(self.readable, Volume):
                self.quickTag.setReadable(self.readable.getCurrentChapter(self.currPageIdx)[0])
            self.quickTag.refreshReadableTagList()
        else:
            self.quickTag.hide()
            self.setFocus()

        self.shiftPageContent()

    def shiftPageContent(self):
        "Shift page content to the right if DetailPane/QuickTag are open"

        if (self.quickTag and self.quickTag.isVisible()) or \
            (self.detailPane and self.detailPane.isVisible()):
            self.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        else:
            self.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)

    def closeAllPanels(self):
        "Close all open panels, does not trigger saves"
        if self.quickTag and self.quickTag.isVisible():
            self.quickTag.hide()
        
        if self.detailPane and self.detailPane.isVisible():
            self.detailPane.hide()

    # ----------- Page resizing & changing ------------------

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
        
        # Reload/resize current page
        self.resizeQPage(self.currPageWidgetNode.val, self.readable.getPage(self.currPageIdx))
        
        for wgt in self.pageWidgets:
            if wgt.val != self.currPageWidgetNode.val:
                self.resizeQueue.add(wgt.val)

        self.resizeTimer.start(250) # start for 250ms

    def resizeQueueResolver(self) -> None:
        """
        Resize all pages (except displayed page) based on delayed QTimer from the resizeEvent
        Assume all pages are loaded during the resize but ResizePage will ignore unloaded pages
        """
        pageRange = self.getPageRange()
        # self.logger.debug(f"Timeout on resizeTimer: resizing unviewedPages to {self.size()}")

        # FIXME: Possible for user to resize then change currPageIdx before this resolves

        if self.resizeQueue:
            qlabel:QLabel = self.resizeQueue.pop()
            
            page_idx:int = None # Find page Widget & page_idx
            for page_idx in pageRange:
                currPageOffset = page_idx - self.currPageIdx
                if self.currPageWidgetNode[currPageOffset].val == qlabel:
            # for idx in range(len(self.pageWidgets)):
            #     if self.pageWidgets[idx].val == qlabel:
            #         page_idx = pageRange[idx]
                    self.logger.log(logging.NOTSET, f"Resize resolver on qlabel {page_idx}")
                    break

            qmovie:QMovie = qlabel.movie() # Check for Movie
            self.resizeQPage(qlabel, qmovie if qmovie else self.readable.getPage(page_idx))

            if self.resizeQueue: # Restart if queue isnt empty
                self.resizeTimer.start(50)
            else:
                self.logger.debug(f"Completed resize resolution for pageRange {list(pageRange)}")

    # -------- Page resizing/loading ----

    def loadPageFromReadable(self, qlabel:QLabel, page_idx:int, hardLoad:bool=False, lazyCallback:bool=False, skipResize:bool=False) -> None:
        """
        Load a page (either lazy or hard), then display/resize it into the qlabel
        If hardLoad, load the page synchronously and resize/display it
        If not, send to scheduler then call back as if hard-loaded
        lazyCallback is a system variable, simply changes logs and acts like hardload
        skipDisplay should be used to skip displaying the image (i.e if the ComicReader is expecting a resize)
        """

        try: # HACK: Calls C++ function to verify C++ object still exists, if error occurs, exit.
            self.parent()
        except RuntimeError as re:
            self.logger.warn("ComicReader C++ object appears to have been destroyed. Ignoring page handler.")
            return

        preText = ternaryIfIfElse(hardLoad, lazyCallback, 'Hard↓', "Lazy↺", "Lazy⏱")
        self.logger.debug(f"{preText} load page_idx {page_idx} for {self.readable.details.title}")
        if hardLoad or lazyCallback:
            qobj = self.readable.getPage(page_idx, cacheOnly=False) # hardload if forced
        else: # Send to scheduler and lazy load
            
            # Change the pixmap to show that the qlabel is being loaded
            if not self.readable.hasPage(page_idx):
                qpix:QPixmap = qlabel.pixmap()
                if qpix.rect().isValid():
                    paintbrush:QPainter = QPainter(qpix)
                    paintbrush.fillRect(qpix.rect(), QBrush(Qt.GlobalColor.black, Qt.BrushStyle.Dense2Pattern))
                    paintbrush.end()
                    qlabel.setPixmap(qpix)
            
            # NOTE: There's STILL some race issue where the callback occurs before the paintbrush draw- 
            #   So yeah you win- gonna blame the Qt 
            GLOBAL_REF_OBJECT.schedulePageLoad(self.readable, page_idx,
                partial(self.loadPageFromReadable, qlabel, page_idx, hardLoad=False, lazyCallback=True, skipResize=skipResize))
            
            return

        # TODO: On lazyCallback, make sure the correct qlabel is being used
        # self.logger.debug(f"Beginning to display page {page_idx}")

        if not skipResize:
            self.resizeQPage(qlabel, qobj)


    def resizeQPage(self, qlabel:QLabel, qobj:QObject):
        """
        Helper func to resize the page, whether QImage or QMovie
        """
        if isinstance(qobj, QImage):
            self.resizeImage(qlabel, qobj)

        # elif isinstance(qobj, QPixmap):
        #     self.logger.warning(f"Running {self.readable} with pixmap!!")
        #     # TODO: Pixmap shouldn't overwrite, use it properly
        #     qimg = qobj.toImage()
        #     self.resizeImage(qlabel, qimg)

        elif isinstance(qobj, GIF_Reference):
            qmovie:QMovie = qobj.getQMovie()
            self.resizeMovie(qlabel, qmovie)

        elif isinstance(qobj, QMovie):
            qmovie:QMovie = qobj
            self.resizeMovie(qlabel, qmovie)

    def resizeImage(self, qlabel:QLabel, qimg:QImage):
        """
        Called when image is loaded & displayed.  (and on RESIZE (but maybe scale pixmap instead of redrawing?))
        If the image is vertical or square, make QImage max width the current viewbox. (image is already centered)
        If horizontal, allow image to scale horizontally relative to previous img ratio
        """

        if not qimg or not qimg.rect().isValid(): # Do not resize/display, ignore resize request
            # TODO: Get qlabel ref so I know which one is not available, also further defer that resize
            self.logger.warning(f"Image is not available, resize was ignored")
            return

        resizePagePT = PerfTimer()
        img_ratio:float = qimg.width() / qimg.height()
        scrollAreaSize:QSize = self.size()
        stackedPageWidget:QStackedWidget = qlabel.parentWidget() # self.stackPagesWidget is parentWidget
        self.logger.log(logging.NOTSET, f"ComicReader Page resize: {img_ratio}, container:{stackedPageWidget.size()}, SA size:{scrollAreaSize}")

        if img_ratio < Image_Framing.SQUARE:
            width:int = int(scrollAreaSize.width()) # Remove scrollbar width
            width = min(ComicReader.PAGE_V_MAX_WIDTH, width) # Max width but doesn't center
            qlabel.setFixedWidth(width)
            
            setPixmapPT = PerfTimer()
            qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)))
            self.logger.log(logging.NOTSET, f"Set pixmap took {setPixmapPT.readHStr()}")

            height = int(width / img_ratio) # Rounds down
            qlabel.setFixedHeight(height)
        
        else:   # NOTE: Might be better to set pageSpread manually.
            # NOTE: True horizontal
            if True: # or imgRatioAvg * 1.9 > img_ratio: # Page is not a spread of page average, max width
                # self.logger.info(f"Displaying horizontal page as max_width {img_ratio} vs {[float(f'{n:.2f}') for n in self.imgRatioAvg]}")
                self.logger.debug(f"Displaying horizontal page as max_width {img_ratio:.2f}")
                width = scrollAreaSize.width()
                # qlabel.setFixedWidth(width)
                height = int(width / img_ratio) # Rounds down
                # qlabel.setFixedHeight(height)
                qlabel.setFixedSize(width, height)

                setPixmapPT = PerfTimer()
                qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)))
                self.logger.log(logging.NOTSET, f"Set pixmap took {setPixmapPT.readHStr()}")


            # else: # DISABLED This is a spread, use the same height as other vertical pages
            #     self.logger.log(logging.NOTSET, f"Displaying horizontal page as spread {img_ratio} vs {self.imgRatioAvg}")
            #     v_ratio = [img_r for img_r in self.imgRatioAvg if img_r < Image_Framing.SQUARE]
            #     height = scrollAreaSize.width() / v_ratio[0] # r = w/h so h = w/r
            #     qlabel.setFixedHeight(height)
            #     width = img_ratio / height # r=w/h so w=r/h
            #     qlabel.setFixedWidth(width)
            #     # NOTE: If qlabel causes a resize, SA will resize and force all other pages to resize
            #     # Need a flag to disable this to prevent this recursion and act as normal?

            #     self.timing.startWatch('setpixmap')
            #     qlabel.setPixmap(QPixmap.fromImage(qimg.scaledToWidth(height, Qt.TransformationMode.SmoothTransformation)))
            #     self.logger.log(logging.NOTSET, f"Set pixmap took {self.timing.stopWatchMs('setpixmap')}ms")
        
        if (qlabel == self.currPageWidgetNode.val):
            self.logger.debug(f"Resizing the ComicReader stackedWidget")
            self.resizeStackedWidget(height=True, width=True)

        self.logger.log(logging.NOTSET, f"ResizePage took {resizePagePT.readHStr()}")

    def resizeMovie(self, qlabel:QLabel, qmovie:QMovie):
        """
        Called when QMovie is loaded or being resized. 
        QMovie is started by changePage so do nothing here
        """

        if not qmovie:
            self.logger.warning(f"QMovie doesn't exist, ignoring")
            return

        self.logger.debug(f"Resizing a QMovie here {self.readable} {qlabel}")

        if qmovie.currentFrameNumber() == -1:
            qmovie.jumpToFrame(0)
        qimageCheck:QRect = qmovie.frameRect()
        img_ratio:float = qimageCheck.width() / qimageCheck.height()
        scrollAreaSize:QSize = self.size()
        stackedPageWidget:QStackedWidget = qlabel.parentWidget() # self.stackPagesWidget is parentWidget
        self.logger.log(logging.NOTSET, f"ComicReader Page resize: {img_ratio}, container:{stackedPageWidget.size()}, SA size:{scrollAreaSize}")
        
        if True or img_ratio < Image_Framing.SQUARE: # FIXME: Support double pages later
            width:int = scrollAreaSize.width() # Remove scrollbar width
            width = min(ComicReader.PAGE_V_MAX_WIDTH, width) # Max width but doesn't center
            qlabel.setStyleSheet("background:yellow")
            # qlabel.setFixedWidth(width)
            height:int = int(width / img_ratio)
            # qlabel.setFixedHeight(height)
            qlabel.setFixedSize(width, height)
            
            pt = PerfTimer('setQMovie')
            qmovie.setScaledSize(QSize(width, height))
            if qlabel.movie() != qmovie:
                qlabel.setMovie(qmovie)
            
            self.logger.log(logging.NOTSET, f"{pt.readStr()}")

        if (qlabel == self.currPageWidgetNode.val):
            self.logger.debug(f"Resizing the ComicReader stackedWidget")
            self.resizeStackedWidget(height=True, width=True)

        if qlabel == self.currPageWidgetNode[0].val: # If resizing on visible page, ensure GIF is playing
            self.styleMovie()

    def styleMovie(self, startFromBegin:bool=False):
        """
        Helper function to init / start stuff for the visible page
        Currently only used to ensure that GIFs play on the first page
        """

        # TODO: Draw/Add widget for GIF visibility? Or etc
        qmovie:QMovie = self.currPageWidgetNode.val.movie()
        
        if qmovie:
            if startFromBegin:
                qmovie.jumpToFrame(0)
            if qmovie.state() == QMovie.MovieState.NotRunning:
                self.logger.debug("Started movie")
                qmovie.setSpeed(114) # NOTE: Not sure but timing doesn't match Windows
                # qmovie.start()
                self.playMovieSgl.emit(qmovie)
                

    def startQMovieTimer(self, qmovie:QMovie):
        # qmovie:QMovie = self.currPageWidgetNode.val.movie()
        self.logger.debug("Delayed start movie")
        qmovie.start()

    def visualRefreshPage(self):
        """
        Helper function to reset page when first swapped/displayed
        """
        self.stackPagesWidget.setCurrentWidget(self.currPageWidgetNode.val)
        self.resizeStackedWidget(height=True, width=True)
        self.verticalScrollBar().setValue(0) # reset to top of page
        self.styleMovie(startFromBegin=True) # Start playing GIF
        QApplication.processEvents() # display page before continuing

    def resizeStackedWidget(self, height:bool=True, width:bool=False):
        "Only resize stackedWidget to the current displayed image. Helper function"

        currQLabel:QLabel = self.currPageWidgetNode.val
        if height: # Vertical pages will resize height
            self.stackPagesWidget.setFixedHeight(currQLabel.height())
        if width:  # Horizontal pages will resize width
            self.stackPagesWidget.setFixedWidth(currQLabel.width())

    # ================ Page Transition =============================


    def changePage(self, forwards:bool=True):
        """
        Visually change page (by one), then preload  the next page
        """

        dir:int = 1 if forwards else -1
        displayPageIdx:int = self.currPageIdx + dir

        if displayPageIdx < 0 or displayPageIdx >= self.readable.pageCount:
            self.logger.debug(f"Page {displayPageIdx} out of range")
            return
        else:
            self.logger.log(logging.NOTSET, f"Change page: {self.currPageIdx} {'->' if forwards else '-<'} {displayPageIdx}. ")
        
        self.currPageWidgetNode = self.currPageWidgetNode[dir]
        self.currPageIdx += dir # Change page number

        self.visualRefreshPage() # Style current page and display

        # Preload and resize next page in that direction, odd number so use n-1/2 in same direction
        preloadOffset:int = dir*(self.prefetchPageCount//2)
        preloadPageIdx:int = self.currPageIdx + preloadOffset
        
        if preloadPageIdx >= 0 and preloadPageIdx < self.readable.pageCount and preloadPageIdx not in list(self.getPageRange(self.currPageIdx-dir)):
            self.logger.log(logging.NOTSET, f"Preloading page {preloadPageIdx}")
            lastPageWidget = self.currPageWidgetNode[preloadOffset]
            self.loadPageFromReadable(lastPageWidget.val, preloadPageIdx, hardLoad=False)
            
            if self.debug: # NOTE: Clean up-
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

    def changeOnePage(self, forwards:bool):
        "Helper function to check bounds before changing pages with goToPage"

        dir:int = 1 if forwards else -1
        displayPageIdx:int = self.currPageIdx + dir

        if displayPageIdx < 0 or displayPageIdx >= self.readable.pageCount:
            self.logger.debug(f"Page {displayPageIdx} out of range")
            return
        else:
            self.logger.log(logging.NOTSET, f"Change page: {self.currPageIdx} {'->' if forwards else '-<'} {displayPageIdx}. ")

        self.goToPage(displayPageIdx)

    def goToPage(self, page_idx:int):
        """
        Load page_idx, then load other pages in the background
        """
        if page_idx == self.currPageIdx: # Do nothing
            return

        oldPageRange:List[int] = list(self.getPageRange())
        pageRange:List[int] = list(self.getPageRange(page_idx))

        overLapSet:Set[int] = set(oldPageRange) & set(pageRange)
        loadPageSet:Set[int] = set(pageRange) - overLapSet
        
        if overLapSet:
            c_idx = oldPageRange.index(self.currPageIdx)
            if page_idx in overLapSet:
                # Page was already loaded, set that to current
                o_offset = oldPageRange.index(page_idx)
                offset = o_offset - c_idx
                
                self.currPageWidgetNode = self.currPageWidgetNode[offset]
                self.visualRefreshPage()
            else: # Page not loaded but some pages in pageRange are loaded
                ref_page_idx = overLapSet.pop()
                old_ref_idx:int = oldPageRange.index(ref_page_idx)
                n_ref_page_idx:int = pageRange.index(ref_page_idx)
                want_page_idx:int = pageRange.index(page_idx)
                # Calc offset between page_idx & ref_page_idx
                n_offset = (want_page_idx - n_ref_page_idx)
                ref_offset = old_ref_idx - c_idx
                offset = ref_offset + n_offset
                
                self.currPageWidgetNode = self.currPageWidgetNode[offset]
        # Else there exist no overlaps, display page in currPage
        oldCurrPageIdx = self.currPageIdx
        self.currPageIdx = page_idx

        # Load remaining pages
        for l_page_idx in loadPageSet:
            currPageOffset:int = l_page_idx - self.currPageIdx
            self.loadPageFromReadable(self.currPageWidgetNode[currPageOffset].val, l_page_idx, 
                hardLoad=(l_page_idx == page_idx), 
                skipResize=False)
            if l_page_idx == page_idx:
                self.visualRefreshPage()

        # NOTE: This messes up pageWidget sequential order, keep in mind not to compare them
        if self.debug:
            self.debugPageRange = list(pageRange)
            self.updateDebugMenu()

        if isinstance(self.readable, Volume):
            new_chp_bool, curr_content = self.readable.enteredNewChapter(page_idx, oldCurrPageIdx)
            # curr_content, _idx = self.readable.getCurrentChapter(page_idx)
            if new_chp_bool:
                if self.detailPane:
                    self.detailPane.setReadable(curr_content)
                if self.quickTag:
                    self.quickTag.setReadable(curr_content)
                    self.quickTag.refreshReadableTagList()

    def goToChapter(self, forwards:bool=True):
        if isinstance(self.readable, Volume):
            # TODO: Show some UI when I switch Chapters
            move_dir:int = 1 if forwards else 0
            currChapter, chp_idx = self.readable.getCurrentChapter(self.currPageIdx)
            chp_list = self.readable.getChapterList()
            # If on the start page of the chapter, go backwards 1
            if move_dir == 0 and chp_list[chp_idx][1] == self.currPageIdx:
                move_dir = -1
            
            moveToChp:int = max(0, chp_idx + move_dir)
            finalPage:int = chp_list[moveToChp][1] if moveToChp < len(chp_list) \
                else self.readable.pageCount-1
            self.goToPage(finalPage)

    def getPageRange(self, currPageIdx:int=None) -> Iterator:
        """
        Helper function to return a generator for the current page display range
        """
        currPageIdx:int = self.currPageIdx if currPageIdx == None else currPageIdx

        if (currPageIdx - self.prefetchPageCount//2) < 0:
            return range(0, min(self.prefetchPageCount, self.readable.pageCount))
        elif (currPageIdx + self.prefetchPageCount//2) >= self.readable.pageCount:
            return range(self.readable.pageCount - self.prefetchPageCount, self.readable.pageCount) # FIXME: wrong, first one is unbounded
        else:
            return range(currPageIdx-self.prefetchPageCount//2, currPageIdx + self.prefetchPageCount//2+1)

    # ============== Tooltip ===================

    def setTabToolTip(self, tabBarTab:QTabBar, index:int):
        "Set location for tabbar to update the tooltip"

        # TODO: Make sure this is fast and redone per page change event
        self.tabBarTab:QTabBar = tabBarTab
        self.tabIndex = index
        # TODO: Throw into a thread
        self.refreshTabToolTip()

    def refreshTabToolTip(self):
        "Set tab tooltip to current tab"
        # Implementation stolen from StackOverflow
        # self.logger.debug("Creating comicReader tooltip")
        toolTipTimer = PerfTimer()
        # TODO: This should not use the gen
        # self.readable.getInternalCoverThumbnail()
        # img:QImage = ComicFile.getQImg(self.readable.getPage(self.currPageIdx, False))
        img:QImage = self.readable.genCoverThumbnail()
        img = img.scaled(200, 200, aspectRatioMode=Qt.AspectRatioMode.KeepAspectRatio,
            transformMode=Qt.TransformationMode.SmoothTransformation)
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        img.save(buffer, "PNG", 70)
        image_bytes = bytes(buffer.data().toBase64()).decode()
        self.tabBarTab.setTabToolTip(self.tabIndex, f'<img src="data:image/png;base64, {image_bytes}>')
        self.logger.info(f"Created comicReader tooltip in {toolTipTimer.readHStr()}")

    def destroy(self) -> None:
        "Due to memory limits, book resources should be destroyed after tabs are closed."
        # NOTE: Let Doujinsee unload the readable based on number of pages for now
        # self.readable.unloadAllPages()
        self.readable._antenna.deletedDiskSgl.disconnect(self.deleteConn)
        pass
          

# TODO: Maybe move this, widget file is getting large
class PageEditor(QListWidget):
    """
    This is an editor to allow for editing the PageMapping of a Readable
    It's a horizontal list that allows drag/drop of pages, hidden & multi-select
    """

    bgColour = "lightgray"
    bgHighlightColour = "blue"
    bgHoverColour = "green"

    # stColor = 0xFF000000
    # edColor = 0xFFFFFFFF
    stColor = 'darkred'

    def __init__(self, readable:Readable=None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.setStyleSheet(f"""
            QListView {{
                background:{PageEditor.bgColour};
                color: {SuggestionWidget.fontColour};
                font-weight: 800;
            }}
            
            QListView::item:selected:hover, QListView::item:selected {{ 
                background-color: {PageEditor.bgHighlightColour}; 
                color: yellow;
            }}
            QListView::item:hover {{
                background-color: "{PageEditor.bgHoverColour}";
            }}
        """)

        self.logger:logging.Logger = logging.getLogger('PageEditor')
        self.readable = readable
        self.updatePages()

        # self.setDragEnabled(True)
        # self.setMovement(QListView.Movement.Free)
        # self.setMouseTracking(True)
        self.setFlow(QListView.Flow.LeftToRight)
        self.setSelectionMode(QListView.SelectionMode.ContiguousSelection)
        self.setDragDropMode(QListView.DragDropMode.InternalMove)
        self.setFixedHeight(100)
        # self.setContentsMargins(3, 40, 3, 3)
        self.setViewportMargins(7, 3, 7, 3)

        self.selectArea:QRubberBand = None
        self.m_pos:QPoint = None
        # self.setSizeHint()

    ########################################################
    # Rubber band
    ########################################################

    # def mousePressEvent(self, e: QMouseEvent) -> None:
    #     self.m_pos = e.pos()
    #     if not self.selectArea:
    #         self.selectArea = QRubberBand(QRubberBand.Shape.Line, parent=self)
    #     self.selectArea.setGeometry(QRect(self.m_pos, QSize()))
    #     self.selectArea.show()
    #     return super().mousePressEvent(e)

    # def mouseMoveEvent(self, e: QMouseEvent) -> None:
    #     if self.selectArea:
    #         self.selectArea.setGeometry(QRect(self.m_pos, e.pos()).normalized())
    #     return super().mouseMoveEvent(e)
    
    # def mouseReleaseEvent(self, e: QMouseEvent) -> None:
    #     self.selectArea.hide()
    #     # NOTE: Do selection
    #     return super().mouseReleaseEvent(e)

    def dragMoveEvent(self, e: QDragMoveEvent) -> None:
        m_pos:QPoint = e.position().toPoint()
        item:QListWidgetItem = self.itemAt(m_pos)

        viewportRect = self.visibleRegion().boundingRect()

        # TODO: Can't scroll less than 1 pixel, need a Qtimer to scroll since drag only works on move
        h_max_size:int = self.horizontalScrollBar().maximum() * 0.1
        # h_max_size = 1

        if m_pos.x() < viewportRect.width() * 0.1:
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - h_max_size)
        elif m_pos.x() > viewportRect.width() * 0.9:
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() + h_max_size)
        
        selectedIdxs:List[int] = [idx.row() for idx in self.selectedIndexes()]

        rect:QRect = self.visualItemRect(item)
        leftRect:QRect = rect.adjusted(0, 0, int(-rect.width()/2), 0)
        # rightRect:QRect = rect.adjusted(rect.width()/2, 0, rect.width()/2, 0)
        inLeftSide:bool = leftRect.contains(m_pos)
            
        # self.logger.debug(f"Point is in {rect.contains(e.position().toPoint())}")
        # self.logger.info(f"Over {m_pos}, item {item.text()} rect {rect}; in {'left' if inLeftSide else 'right'}")

        # Swap item to this location
        newItemLoc:int = self.row(item) + (0 if inLeftSide else 1)
        
        if newItemLoc in selectedIdxs:
            return # do nothing
        else:
            selectedIdxs.sort(reverse=False)
            fst_idx:int = selectedIdxs[0]
            
            if newItemLoc > fst_idx:
                newItemLoc -= len(selectedIdxs)

            if newItemLoc == fst_idx:
                return  # do nothing
            
            movedItems:List[QListWidgetItem] = [self.takeItem(fst_idx) for item in selectedIdxs]

            # self.logger.info(f"Item order {[item.text() for item in movedItems]} ")
            # self.logger.info(f"Moved from {selectedIdxs} to {newItemLoc}")

            movedItems.reverse() # add in reverse order
            for m_items in movedItems:
                # swap_item = self.takeItem(fst_idx)
                self.insertItem(newItemLoc, m_items)
                m_items.setSelected(True)
                # self.insertItem(newItemLoc, self.item(item_idx.row()))
                # self.logger.info(f"Moved from {fst_idx} to {newItemLoc}")
        
    
    def dropEvent(self, event: QDropEvent) -> None:
        # event.accept()
        # self.logger.debug("drop complete")
        # return super().dropEvent(event)

        # Disabling this so drop does nothing, since dragMove already does the swap
        pass
    
    def focusOutEvent(self, e: QFocusEvent) -> None:
        for item in self.selectedItems(): # Hope nothing weird happens when running this
            item.setSelected(False)
        return super().focusOutEvent(e)

    def updatePages(self, readable:Readable=None):
        """
        Update the pages and colour them
        """
        
        if readable:
            self.readable = readable
        
        if not self.readable:
            return

        while self.count() < self.readable.pageCount:
            self.addItem(QListWidgetItem())
        while self.count() > self.readable.pageCount:
            self.takeItem(0)

        fileList = self.readable.getAbsoluteFileList()
        
        for idx in range(self.readable.pageCount):
            item = self.item(idx)
            # item.setSizeHint(QSize(20, 30))
            item.setText(f"000{idx}")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setToolTip(fileList[idx])
            # item.dragMoveEvent
            # color = int(PageEditor.stColor + ((PageEditor.edColor - PageEditor.stColor)/self.readable.pageCount * idx))
            color = QColor(PageEditor.stColor).lighter(int(100 + 200*idx/self.readable.pageCount))
            self.logger.debug(f"Setting idx [{idx}] to color {hex(color.rgb())}")
            item.setBackground(QColor(color))