# from PyQt6.QtWidgets import QApplication, QWidget, QMainWindow, \
#     QPushButton, QGraphicsItem, QLabel, QDockWidget, QMenu, QGridLayout, \
#     QVBoxLayout, QTabWidget, QScrollArea, QSizePolicy, QFrame, QStyle, QHBoxLayout
from PyQt6.QtWidgets import *

# from PyQt6.QtGui import QImage, QPixmap, QAction, QIcon, QKeyEvent, QResizeEvent, QKeySequence
from PyQt6.QtGui import *
# from PyQt6.QtCore import QRect, Qt, pyqtSignal, pyqtSlot, QObject, QThread, QRunnable, \
#         QThreadPool, QMessageLogger, qInstallMessageHandler, qInfo, QtMsgType, QMessageLogContext, \
#             QTimer
from PyQt6.QtCore import *

import sys, time, logging, os
from logging.handlers import RotatingFileHandler

from random import randint, random
from queue import Empty, Queue
from typing import List, Set, Tuple
from functools import partial
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from pathlib import Path
from argparse import ArgumentParser
from datetime import datetime, timedelta

from dds_utils import AppTiming, is_release, GLOBAL_REF_OBJECT
from ui.UIModules import ComicPanel, ComicReader, ReadableLibrary, OptionsTab
from ui.UIWidgets import SearchWidget, SuggestionWidget, QCustomTextEdit
from data.DatabaseModules import DB_Manager, AppSettings
from data.ReadableModule import Readable
from data.IndexModule import IndexValidator
from Scripting import QR_LoadComicDatabase, ComicCreatorRunnable, ComicFileImageLoader, QR_LoadRootDatabase, \
        ChainRunnable

VERSION = '0.0.3'

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        # TODO: Move UI setup away from variable setups
        self.logger = logging.getLogger('MainWindow')
        self.logger.info("Main Application Started")

        self.timing:AppTiming = AppTiming()
        self.timing.startWatch('startup')

        self.setWindowTitle(f"Doujinsee {VERSION}-{'debug' if not is_release() else ''}")
        self.setMinimumSize(1280, 800)
        
        # Variables
        ComicPanel.MAIN_WINDOW_REF = self
        self.DB_Manager = DB_Manager
        self.openedReadables = {}

        # Initialize main widgets and add layout for size 
        self.centerTabWidget = QTabWidget()
        self.leftSideBar = QWidget()
        # self(QFrame.Shape.NoFrame)

        # Finalize the layout
        self.mainLayout = QGridLayout() # NOTE: This should be vertical
        self.mainLayout.addWidget(self.leftSideBar, 0, 0)
        self.mainLayout.addWidget(self.centerTabWidget, 0, 1)
        self.mainLayout.setColumnStretch(0,0)
        self.mainLayout.setColumnStretch(1,1)

        # Set the central widget of the Window.
        self.mainWindowWidget = QWidget()
        self.mainWindowWidget.setLayout(self.mainLayout)
        self.mainWindowWidget.setStyleSheet('background-color: #240a2e')
        self.mainWindowWidget.setContentsMargins(0, 0, 0, 0)
        self.setCentralWidget(self.mainWindowWidget)
        self.setContentsMargins(0,0,0,0)
        
        # Left sidebar
        self.leftSidebarLayout:QVBoxLayout = QVBoxLayout()
        self.leftSideBar.setStyleSheet("""
            QWidget {
            background-color: #441654; 
            color: white;
            }
            QPushButton:disabled {
                background-color: gray
            }
            QPushButton:hover {
                background-color: purple
            }
            """)
        self.leftSideBar.setFixedWidth(100)
        self.leftSideBar.setContentsMargins(0,0,0,0)
        # Left sidebar content
        homeBtn = QPushButton("Library")
        homeBtn.clicked.connect(self.openLibraryTab)
        self.saveConfigBtn = QPushButton("Save \nRoot Database")
        self.saveConfigBtn.setToolTip("Save Root Database")

        def manualSaveConfig():
            DB_Manager.writeRootDatabase()
            logger.info("Manually saved database")
        
        self.saveConfigBtn.setDisabled(True)
        self.saveConfigBtn.clicked.connect(manualSaveConfig)
        listCollapse = QPushButton("List v")
        self.comicTotalLabel = QLabel("Total: #")
        
        # homeBtn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        # self.saveConfigBtn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        

        self.leftSidebarLayout.addWidget(homeBtn, alignment=Qt.AlignmentFlag.AlignTop)
        self.leftSidebarLayout.addWidget(self.saveConfigBtn, alignment=Qt.AlignmentFlag.AlignTop)
        self.leftSidebarLayout.addWidget(listCollapse, alignment=Qt.AlignmentFlag.AlignTop)
        self.leftSidebarLayout.addWidget(self.comicTotalLabel, alignment=Qt.AlignmentFlag.AlignTop)
        self.leftSidebarLayout.addStretch(1)
        self.leftSidebarLayout.setSpacing(20)
        self.leftSideBar.setLayout(self.leftSidebarLayout)

        # ToolTip/Suggestion
        # -----------------------------------------------------------------------------
        
        # def moveSuperISW(event:QMouseEvent):
        #     # self.logger.info("Recieved mouse event")
        #     mouse_pos = event.globalPosition()
        #     # parent_pos = self.mapFromGlobal(mouse_pos)
        #     self.superISW.showAt(mouse_pos)
            
        
        self.superISW = SuggestionWidget(parent=self)
        self.superISW.hide()
        GLOBAL_REF_OBJECT.ISW_WIDGET = self.superISW
        GLOBAL_REF_OBJECT.widgetConn = None
        GLOBAL_REF_OBJECT.widgetLock = Lock()


        # Center panel
        # -----------------------------------------------------------------------------
        # TODO: Move all this to the UI class
        self.centerTabWidget.setStyleSheet("""
            QTabWidget::pane { 
                background-color: blue;
                border: 0;
                border-top: 2px solid black;
            }

            /*QTabWidget::pane > * {
                border-top: 2px solid black;
            }*/

            QTabBar::tab {
                border-left: 5px solid transparent;
                border-bottom: 4px solid #4f1c75  ;
                padding: 2px 5px;
                background-color: #412045;
                color: gray;
                font-weight: bold;
                font: Candara;
                font-size: 10px;
            }
            QTabBar::tab:selected {
                background-color: #4f1c75;
                border-bottom: 4px solid #4f1c75;
                font-size: 11px;
                color: snow;
            }
            """)


        # Generate home/library tab. TODO: Change to flow layout
        self.librarySAWidget:ReadableLibrary = ReadableLibrary(suggestWidget=self.superISW)
        self.librarySAWidget.openComicSignal.connect(self.openComicFile)
        self.librarySAWidget.openAndReadComicSignal.connect(partial(self.openComicFile, switchTab=True))
        self.librarySAWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.centerTabWidget.addTab(self.librarySAWidget, "Library")
        
        # 

        # -----------------------------------------------------------------------------

        # TODO: Move all testing to its own module/file
        
        # self.setMouseTracking(True)
        # self.mouseMoveEvent = moveSuperISW

        # Generate tab for widget testing
        # ----------------------------------------------------------------------------------------
        if not is_release():
            self.widgetBidget = QWidget()
            self.widgetBidget.setStyleSheet("background-color: lightblue")
            self.centerTabWidget.addTab(self.widgetBidget, 'Testy Widgey Bidget')
            
            # self.widgetBidget.setLayout()
            qwidget = QLabel('Hi', parent=self.widgetBidget)
            qwidget.move(10, 0)

            qlabelShadow = QLabel("Text", parent=self.widgetBidget)
            qlabelShadow.move(100, 0)
            qlabelShadow.setStyleSheet("border : 2px solid red; color: red; background: transparent")
            textShadow = QGraphicsDropShadowEffect(qlabelShadow)
            textShadow.setBlurRadius(1)
            textShadow.setOffset(10,10)
            textShadow.setColor(QColor("black"))
            qlabelShadow.setGraphicsEffect(textShadow)

            self.testSearchWidget = SearchWidget(parent=self.widgetBidget, suggestWidget=self.superISW, 
                optionList=list('ABCSDFASDFDFSGO;FGL;JKHD'))
            self.testSearchWidget.move(0,30)

            self.testCustomTextEdit = QCustomTextEdit(parent=self.widgetBidget, singleLine=True)
            self.testCustomTextEdit.setStyleSheet("""
            background-color: black; color: snow""")
            self.testCustomTextEdit.setText('This is not a drill!!!')
            self.testCustomTextEdit.setReadOnlyText("drill", FG_color=QColor('red'))
            self.testCustomTextEdit.move(0,100)
            # self.testSearchWidget.setTitleArtistOptList()
            self.isw = SuggestionWidget(parent=self.widgetBidget)
            self.isw.move(0, 260)


        # Option Tab testing
        # ------------------------------------------------------------------------------
        # self.optionsTab = OptionsTab()
        # self.centerTabWidget.addTab(self.optionsTab, 'Options')

        # if not is_release():
        #     self.centerTabWidget.setCurrentIndex(1)

        # ==========================================

        
        # NOTE: Action needs to be added to self OTHERWISE it destroys itself or something
        # Had the same issue with QThread
        self.closeTabAction = QAction("Close Tab")
        self.closeTabAction.setShortcuts([QKeySequence('Ctrl+W')])
        self.closeTabAction.triggered.connect(self.closeTabHandler)
        self.centerTabWidget.addAction(self.closeTabAction)


        # Lower status bar 1 & 2
        self.statusBar().setSizeGripEnabled(False)
        self.statusBarLabel = QLabel("Status Bar")
        self.statusBarLabel2nd = QLabel("Status Bar 2")
        self.statusBar().addPermanentWidget(self.statusBarLabel, 0)
        self.statusBar().addPermanentWidget(QLabel(), 1) # Equally spaced
        self.statusBar().addPermanentWidget(self.statusBarLabel2nd, 0)
        self.statusBar().setStyleSheet("QStatusBar { background: #16114f; color: white; } QLabel { color: white; font-weight: bold }")


        # ===========================================================================================
        #           Startup, Thread/Database
        # ===========================================================================================

        rootDBLoadThread:QR_LoadRootDatabase = QR_LoadRootDatabase(self.DB_Manager)
        rootDBLoadThread.signals.finishedThread.connect(self.rootDatabaseLoadedSlot)
        QThreadPool.globalInstance().start(rootDBLoadThread)
        
        # comicFileIngestThread:QR_LoadComicDatabase = QR_LoadComicDatabase(self.DB_Manager, example_comics_dir)
        # comicFileIngestThread.signals.finishedThread.connect(self.thumbnailMadeSlot)
        # QThreadPool.globalInstance().start(comicFileIngestThread) # gets auto deleted
        # self.logger.info("Started directory ingest thread")

        self.imageLoadQueue = Queue()
        self.priorityImageQueue = Queue()
        self.imageReqCallbackFns = {}
        self.req_id = 0 # Needs to be a lock

        self.comicPanelTracker = {'dict':{}, 'total':0, 'processed':0}

        self.pageLoadThread:ComicFileImageLoader = ComicFileImageLoader(self.DB_Manager, self.imageLoadQueue, self.priorityImageQueue)
        self.pageLoadThread.setAutoDelete(False)
        self.pageLoadThread.signals.loadedPage.connect(self.resolvePageLoad)
        QThreadPool.globalInstance().start(self.pageLoadThread) # start daemon thread
    
    # ===========================================================================================
    #           Slots and Callbacks
    # ===========================================================================================

    def rootDatabaseLoadedSlot(self):
        """
        Slot/Callback when the root database has been loaded
        Queue up checking and monitoring of folders
        """
        
        self.logger.info(f"Root database ({len(DB_Manager.comicObjList)}) comics loaded in {self.timing.readWatchMsStr('startup')}")
        
        self.librarySAWidget.addReadableList(self.DB_Manager.comicObjList)
        self.comicTotalLabel.setText(f'Total #{len(self.DB_Manager.comicObjList)}')

        DB_Manager.DB_ANTENNA.comicAddedSgl.connect(self.addComicToLibSlot)
        self.showComicLock = Lock()
        self.addComicTimer = datetime.now()

        # Start up multiple threads to load dir items
        if AppSettings.MONITORED_FOLDER:
            monitoredFolders = list(AppSettings.MONITORED_FOLDER)
            # monitoredFolders.reverse()
            folderRunnables = [QR_LoadComicDatabase(self.DB_Manager, folder) for folder in monitoredFolders]
            ChainRunnable.series(*folderRunnables, finalSlot=self.directoriesLoadedSlot)
            self.logger.info(f"Started Directory Ingest thread with {monitoredFolders}")

    def directoriesLoadedSlot(self):
        "Show all the comics in the library"

        self.logger.info(f"Finished loading Comics in {self.timing.readWatchMsStr('startup')}, displaying {len(self.DB_Manager.comicObjList)} comics")

        # NOTE: Tell library to load comics from db
        self.timing.startWatch("comic_thumbnail_scheduler")
        self.librarySAWidget.loadedPanels.connect(self.mainLibraryLoadedSlot)
        
        self.comicTotalLabel.setText(f'Total #{len(self.DB_Manager.comicObjList)}')
        self.comicPanels = []
        self.saveConfigBtn.setDisabled(False)

        # NOTE: Setup is complete here.

        # self.librarySAWidget.addReadableList(self.DB_Manager.comicObjList)

        # self.isw.updateOptList([comic.details.title for comic in self.DB_Manager.comicObjList])
        # self.testSearchWidget.setTitleArtistOptList()
        # self.testSearchWidget.setSugtOptList(list(indexTerm.true_str for indexTerm in IndexValidator.fullIndexDict.keys()) + list(DB_Manager.bookByTitle.keys()))

        self.logger.info(f'Comic scheduler timer was is {self.timing.stopWatchMsStr("comic_thumbnail_scheduler")}')
        # self.logger.info(f"Finished adding all comicPanels and resizing {self.timing.readWatchMs('startup')}")

    def addComicToLibSlot(self, readable, add=False):
        """
        Add readable to library 
        Each readable is delayed by some time so QT is not overloaded
        """
        # NOTE: This should be tweaked for stability vs speed.
        MIN_TIME = 80 # 100 ms seems stable
        
        if not add:
            haveTicket = True
            haveLock = self.showComicLock.acquire(True, 0.02)
            if haveLock:
                self.addComicTimer += timedelta(milliseconds=MIN_TIME)
                if self.addComicTimer < datetime.now():
                    self.addComicTimer = datetime.now()
                scheduleTimeMs = int((self.addComicTimer - datetime.now()).total_seconds() * 1000)
                self.showComicLock.release()
            else:
                scheduleTimeMs = 100
                haveTicket = False
                
            # self.logger.debug(f"Scehdule comicPanel for +{scheduleTimeMs}ms {haveLock}")
            QTimer.singleShot(scheduleTimeMs, partial(self.addComicToLibSlot, readable, haveTicket))
            return
            

        # self.comicPanels.append(readable)
        # self.logger.info(f"Adding readable {readable}")
        self.statusBarLabel2nd.setText(f"Adding readable {readable}")
        self.librarySAWidget.addComicPanel(readable)
        QApplication.processEvents()
    
    # ==========================================================================================
    #       Page load specific stuff
    # ==========================================================================================

    def schedulePageLoad(self, comicReadable:Readable, page_idx:int, callbackFn):
        """
        If page in cache, call func immediately with page.
        If page not in cache, load page via thread and then callback
        """

        if not comicReadable.hasPage(page_idx):
            self.req_id = self.req_id + 1 % 2**16 # 131,072 slots
            self.imageReqCallbackFns[self.req_id] = (callbackFn, comicReadable.id, page_idx) # TODO: Put this into a class so it doesn't suck
            self.imageLoadQueue.put((self.req_id, *comicReadable.mapToComicFileAndFileIdx(page_idx)))
            # self.logger.debug(f"Schedule req {self.req_id} page load {page_idx} for comic {comicReadable}")
        else:
            callbackFn()
        
        return self.req_id

    def resolvePageLoad(self, req_id):
        "Handler for readable page loading"
        # Find the callbackFn from the list of requests
        callbackFn, comic_id, page_idx = self.imageReqCallbackFns[req_id]
        del self.imageReqCallbackFns[req_id]
        # self.logger.debug(f"Resolving request {req_id} for page load {page_idx}/{comic_id} on mainThread")
        self.statusBarLabel2nd.setText(f"Loaded {comic_id}.{page_idx}")
        callbackFn()

    # ==================================================================
    #               callbacks for after startup
    # ==================================================================
        
    def mainLibraryLoadedSlot(self):
        "This get called when main library loads all panels"
        self.logger.info(f"Finished adding all comicPanels and thumbnails {self.timing.readWatchMsStr('startup')}") 
        # self.logger.info(f"available fonts are: {QFontDatabase.families()}")

    def comicFilesLoadedSlot(self):
        "After comicFiles has been loaded, start thread to create comicObjs"

        self.logger.info("Finished loading comicFiles")
        comicMakeThread = ComicCreatorRunnable(self.DB_Manager)
        comicMakeThread.signals.finishedThread.connect(self.comicsMadeSlot)
        QThreadPool.globalInstance().start(comicMakeThread)
        self.logger.info("Started comic maker files")

    def comicsMadeSlot(self):
        "Resolve comicReadables have been added"
        self.logger.info(f"Finished loading and generating {len(self.DB_Manager.comicObjList)} comics")

        # self.librarySAWidget.updateStringList([comic.details.title for comic in self.DB_Manager.comicObjList])
        
        self.timing.startWatch("comic_thumbnail_scheduler")

        # self.timing.startWatch('panelCreation')
        # comicPanels = [ComicPanel(comic) for comic in self.DB_Manager.comicObjList]
        # self.logger.debug(self.timing.stopWatchMsStr('panelCreation'))

        # TODO: Need to play around with different orders to get responsively loading
        self.comicPanelTracker['total'] = len(self.DB_Manager.comicObjList)

        for idx, comic in enumerate(self.DB_Manager.comicObjList):
        # for comicPanel in comicPanels:
            # self.timing.startWatch('panelCreation')
            comicPanel:ComicPanel = ComicPanel(comic)
            # self.logger.debug(self.timing.stopWatchMsStr('panelCreation'))
            self.timing.startWatch('schedulerLoad')
            comic.getPage(0, cacheOnly=False)
            # comicPanel.showImage(0)
            req_id = self.schedulePageLoad(comicPanel.readable, 0, partial(comicPanel.showImage, 0))
            self.comicPanelTracker['dict'][req_id] = True
            self.logger.debug(self.timing.stopWatchMsStr('schedulerLoad'))
            # panel_row_span = 1
            # QApplication.processEvents() # This one prob unnecessary
            # self.librarySAWidget.gLayout.addWidget(comicPanel, *self.librarySAWidget.placeCell(panel_row_span), 1, panel_row_span)
            self.timing.startWatch('panelPlace')
            self.librarySAWidget.placePanel(comicPanel) # Placing the panel takes a lot of time SOMETIMES
            self.logger.debug(self.timing.stopWatchMsStr('panelPlace'))
            # self.librarySAWidget.update()
            # self.timing.startWatch('processEvents')
            QApplication.processEvents() # Slows draw but shows panels as they load
            # self.logger.debug(self.timing.stopWatchMsStr('processEvents'))

        self.logger.info(f'Comic scheduler timer was is {self.timing.stopWatchMs("comic_thumbnail_scheduler"):.3f}ms')

        # for comic in self.DB_Manager.comicObjList:
        #     self.schedulePageLoad(comic, 0, partial(comicPanel.showImage, 0))

        # self.librarySAWidget.update()
        self.logger.info(f"Finished adding all comicPanels and resizing {self.timing.readWatchMs('startup')}")
        # Outputting the indexes for testing
        # self.logger.debug(f"{self.DB_Manager.bookByArtist}")


    # def keyPressEvent(self, event:QKeyEvent):
    #     "Handle key press events"

    #     if event.modifiers() & Qt.KeyboardModifier.ControlModifier & Qt.KeyboardModifier.ShiftModifier:
    #         if event.key() == Qt.Key.Key_Tab:
    #             self.cycleTabs(False)

    #     elif event.modifiers() & Qt.KeyboardModifier.ControlModifier:
    #         if event.key() == Qt.Key.Key_Tab:
    #             self.cycleTabs()


    # ==================================================================
    # ====================== GUI HANDLERS ========================
    # ==================================================================

    def openComicFile(self, comicReadable:Readable, switchTab=False):
        "Open this comic in a new tab"
        # TODO: If not readable (movie), do something different
        # self.logger.info(f"open comic with switchTab={switchTab}")
        self.timing.startWatch("comic_tab_open")
        newComicTab = ComicReader(readable=comicReadable, inputSize=self.centerTabWidget.size(), initialPageIdx=0, prefetchAmount=AppSettings.PREFETCH)
        newComicTab.closeReaderSgl.connect(self.closeTabHandler)
        
        self.openedReadables.setdefault(comicReadable, 0)
        self.openedReadables[comicReadable] += 1

        self.centerTabWidget.addTab(newComicTab, comicReadable.details.title)
        if switchTab:
            self.centerTabWidget.setCurrentIndex(self.centerTabWidget.count()-1)
        self.statusBarLabel.setText(f"Comic Open took {self.timing.stopWatchMsStr('comic_tab_open')}")

    def closeTabHandler(self):
        self.logger.debug("Close tab triggered")
        t_idx = self.centerTabWidget.currentIndex()
        tabWidget = self.centerTabWidget.currentWidget()

        if isinstance(tabWidget, ComicReader):
            comicReadable = tabWidget.readable
            tabWidget.closeReaderSgl.disconnect(self.closeTabHandler)
            tabWidget.deleteLater()
            self.openedReadables[comicReadable] -= 1 # Simple open counter, might class it
            if self.openedReadables[comicReadable] <= 0:
                self.logger.debug(f"Unloading all pages for readable {comicReadable}")
                self.statusBarLabel2nd.setText(f'Unloaded {comicReadable}')
                comicReadable.unloadAllPages()

        self.centerTabWidget.removeTab(t_idx)
        tabWidget.destroy() # destroys all aspects of the widget
        #TODO: Do details cleanup via overriding

    def cycleTabs(self, forwards=True):
        self.logger.debug(f"Cycle tab forwards{forwards}")
        dir = 1 if forwards else -1
        next_idx = (self.centerTabWidget.currentIndex() + dir) % self.centerTabWidget.count()
        # TODO: Make new toolbar, allow icon to show for closeable
        self.centerTabWidget.setTabVisible(next_idx, True)

    def openLibraryTab(self):
        "Open library tab if not open."
        if self.librarySAWidget.parentWidget() != self.centerTabWidget:
            self.centerTabWidget.insertTab(0, self.librarySAWidget, "Library")
        self.centerTabWidget.setCurrentIndex(0)

    def quitApplicationHandler(self):
        "Main Window is closing, save database and other cleanup"
        # NOTE: set debug flag to stop all threads and other stuff
        # TODO: Terminate other threads like ingest
        self.pageLoadThread.stopThread = True
        QThreadPool.globalInstance().clear() # FIXME: How do you kill all threads instantly?
        # allThreadsExited = QThreadPool.globalInstance().waitForDone(10)
        # TODO: There's a "pre" quit I can use for saving
        self.logger.info(f"Closing window, waiting for threads to complete.")
        
        if AppSettings.WRITE_DB_ON_EXIT:
            AppSettings.writeConfigFile()
            DB_Manager.writeRootDatabase()
            self.logger.info("Wrote database to file")

        while not QThreadPool.globalInstance().waitForDone(10):
            #QThreadPool.globalInstance().activeThreadCount() > 0:
            pass
        self.logger.info("Quitting app")
        self.logger.debug("\n\n\n") # Spacing for log file



# Finally found this :prayge:
def qtMessageHandler(mode:QtMsgType, context:QMessageLogContext, message:str):
    "Qt Log Handler"
    logLevel = logging.NOTSET
    if mode == QtMsgType.QtDebugMsg:
        logLevel = logging.DEBUG
    elif mode == QtMsgType.QtInfoMsg:
        logLevel = logging.INFO
    elif mode == QtMsgType.QtWarningMsg:
        logLevel = logging.WARN
    elif mode == QtMsgType.QtCriticalMsg:
        logLevel = logging.ERROR
    elif mode == QtMsgType.QtFatalMsg:
        logLevel = logging.CRITICAL

    # TODO: Create a special logger that can handle QT params
    extra_dict = {
        'level':logLevel,
        'lineno':context.line,
        'func': context.function,
        'msg': message
    }

    # Override this "warning"
    if message == 'libpng warning: iCCP: known incorrect sRGB profile':
        logLevel = logging.DEBUG

    logging.getLogger(f'{context.category}').log(logLevel, message)

# ==============================================================================

if __name__ == "__main__":
# ==============================================================================
    
    parser = ArgumentParser()
    parser.add_argument('--root', '-r', action='store', help='Change the root setting location')
    parser.add_argument('--no-log', action='store_true', help='Do not log to file at all')
    sys_args = parser.parse_args()

    
    # NOTE: Change root location & import config 
    if sys_args.root:
        AppSettings.ROOT_LOC = Path(sys_args.root).absolute()
    AppSettings.readConfigFile()

    # Set up logging
    if not AppSettings.ROOT_LOC.exists():
        AppSettings.ROOT_LOC.mkdir()
    logPath = AppSettings.ROOT_LOC.joinpath(AppSettings.ROOT_LOG)

    fullLogFormat = logging.Formatter("[{asctime}] [{levelname:^9}]::{origin:<25} > {message}", style='{')
    miniLogFormat = logging.Formatter("[{asctime}.{msecs:=03.0f}] [{levelname:^9}]::{name:25} > {message}", datefmt="%H:%M:%S", style='{')

    # Rotating file handler of ~10MB, backup 1
    fileHandler = RotatingFileHandler(logPath, encoding="utf8", backupCount=1, maxBytes=10*2**20) # File handler
    fileHandler.setLevel(logging.NOTSET)
    fileHandler.setFormatter(fullLogFormat)

    # NOTE: Disable with release build?
    consoleHandler = logging.StreamHandler(sys.stderr) # Std error by default
    consoleHandler.setLevel(logging.INFO)
    consoleHandler.setFormatter(miniLogFormat)

    class CustomLogRecord(logging.LogRecord): # thanks Anakhand on SO
        "Really here just to combine name+lineno"
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.origin = f"{self.name}@{self.lineno}"

    # NOTE: Root logger is set to all, do a debug flag that manages logging params
    # TODO: Is no-log relevant?
    if sys_args.no_log in sys.argv:
        print("All logging disabled")
        logLevel = 1000
    else:
        logLevel = logging.NOTSET

    rootLogger = logging.getLogger()
    logging.setLogRecordFactory(CustomLogRecord)
    rootLogger.setLevel(logLevel)
    rootLogger.addHandler(fileHandler)
    rootLogger.addHandler(consoleHandler)

    logger = logging.getLogger(__name__)

    # stack_lines = traceback.format_stack() # TODO: Show stack trace in QT debugging?
    qInstallMessageHandler(qtMessageHandler) # Add QT logs to debugger
    
    # NOTE: Set up other application configs
    # ================================================

    # https://stackoverflow.com/questions/71458968/pyqt6-how-to-set-allocation-limit-in-qimagereader
    # workaround for QImageReader limit
    os.environ['QT_IMAGEIO_MAXALLOC'] = "250" if is_release() else "175"
    # QImageReader.setAllocationLimit(0)
    

    # NOTE: Start the program
    # ===========================================
    app = QApplication(sys.argv)
    window = MainWindow()
    window.setUnifiedTitleAndToolBarOnMac(True) # Dont think this does anything on Win?? Also no toolbar
    app.aboutToQuit.connect(window.quitApplicationHandler)
    # TODO: There are specific methods when app is suspended/about to exit, should test those

    window.show()
    logger.info(f'{"Release" if is_release() else "Debug"} build {VERSION} is running')
    logger.info("Application show")

    app.exec()