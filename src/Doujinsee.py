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

import sys,  logging, os
import traceback
from logging.handlers import RotatingFileHandler
from random import randint, random
from queue import Empty, Queue
from typing import List, Set, Tuple, Dict
from functools import partial
from threading import Lock
from pathlib import Path
from argparse import ArgumentParser
from datetime import datetime, timedelta

from dds_utils import (is_release, GLOBAL_REF_OBJECT, PerfTimer,
        msToHUnits, VERSION)
from ui.SearchFilterModule import SearchFilter, SearchFilterSelect
from ui.UIModules import OptionsTab, MainSideBar
from ui.ShelfModule import ComicReader, ReadableLibrary, DetailsPane
from ui.ReadableLibraryQMLModule import ReadableLibraryQML
from ui.UIWidgets import SearchWidget, SuggestionWidget, QCustomTextEdit, ComicTabBar
from ui.UIDataView import DatabaseView
from data.DatabaseModules import DB_Manager
from data.AppSettings import AppPalette, AppSettings
from data.ReadableModule import Readable
from Scripting import QR_LoadMonitoredFolder, ComicCreatorRunnable, ComicFileImageLoader, QR_LoadRootDatabase, \
        ChainRunnable, TestRunnable
from util.FuzzyMatchModule import FuzzyMatch
from util.OPDSServer import OPDSServer, OPDSServerThread

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        # TODO: Move UI setup away from variable setups
        self.logger = logging.getLogger('MainWindow')
        self.logger.debug("\n\n") # Spacing for log file
        self.logger.info("Main Application Started")

        self.startupTimer = PerfTimer("Startup")

        self.setWindowTitle(f"Doujinsee {VERSION}{'-debug' if not is_release() else ''}")
        self.setMinimumSize(1280, 800)
        
        # Variables
        self.DB_Manager:DB_Manager = DB_Manager
        self.openedReadables:Dict[Readable] = {}
        self.readableHistory:List[Readable] = []
        # Going to do tab management in MainWindow*
        
        self.buildUI()
        # self.testingTabStuff()
        self.startupDatabaseLoad()
        self.startImgLoadThread()

    def buildUI(self):
        """
        Build widgets/layout for the main window
        """

        # cursor:QCursor = QCursor(Qt.CursorShape.BlankCursor)
        # QApplication.setOverrideCursor(cursor)
        # QApplication.changeOverrideCursor(cursor)


        # Initialize main widgets and add layout for size 
        self.centerTabWidget = QTabWidget()
        self.centerTabWidget.setTabBar(ComicTabBar())
        self.leftSideBar:MainSideBar = MainSideBar()

        # Finalize the layout
        self.mainLayout = QGridLayout() # NOTE: This should be vertical
        self.mainLayout.addWidget(self.leftSideBar, 0, 0)
        self.mainLayout.addWidget(self.centerTabWidget, 0, 1)
        self.mainLayout.setContentsMargins(0,0,0,0)
        self.mainLayout.setColumnStretch(0,0)
        self.mainLayout.setColumnStretch(1,1)

        # Set the central widget of the Window.
        self.mainWindowWidget = QWidget()
        self.mainWindowWidget.setLayout(self.mainLayout)
        self.mainWindowWidget.setStyleSheet(f'''background-color: {AppPalette.doujinsee_bg_color}''')
        self.mainWindowWidget.setContentsMargins(0, 0, 0, 0)
        self.setCentralWidget(self.mainWindowWidget)
        self.setContentsMargins(0,0,0,0)
        
        # self.leftSideBar:MainSideBar = MainSideBar()
        self.leftSideBar.libraryBtn.clicked.connect(self.openLibraryTab)
        self.leftSideBar.db_viewerBtn.clicked.connect(partial(self.addTabToMain, tabClass=DatabaseView, tabName="Database"))
        self.leftSideBar.optionBtn.clicked.connect(partial(self.addTabToMain, tabClass=OptionsTab, tabName="Options"))
        
        self.leftSideBar.newVolumeAction.triggered.connect(partial(self.createNewReadable, volume=True))

        self.leftSideBar.filterPane.show_add_filter_btn.clicked.connect(
            self.showAddFilterPane
        )
        self.leftSideBar.filterPane.removeFilterSgl.connect(
            self.removeSearchFilter
        )
        self.addFilterPane = SearchFilterSelect(filterList=[], parent=self)
        self.addFilterPane.setHidden(True)
        self.addFilterPane.addFilterSgl.connect(self.addSearchFilter)

        # TODO: Change the reference maybe :shrug:
        self.tabPanel:QWidget = self.leftSideBar.tabPanel

        
        # ToolTip/Suggestion
        # -----------------------------------------------------------------------------    
        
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
                border-top: 2px solid %(doujinsee_bg)s;
                border-bottom: 4px solid %(tabbar_bg_selected)s;
                padding: 5px 7px;
                background-color: %(tabbar_bg_inactive)s;
                color: gray;
                font-weight: bold;
                font-family: Candara;
                font-size: 11px;
            }
            QTabBar::tab:selected {
                background-color: %(tabbar_bg_selected)s;
                border-bottom: 4px solid %(tabbar_bg_selected)s;
                border-top: 2px solid %(tabbar_bg_selected)s;
                font-size: 13px;
                color: %(font_color)s;
            }
            """ % {
                "font_color": AppPalette.font_color,
                "tabbar_bg_selected": AppPalette.tabbar_bg_selected_color,
                "tabbar_bg_inactive": AppPalette.tabbar_bg_inactive_color,
                "doujinsee_bg": AppPalette.doujinsee_bg_color
            })
        
        self.centerTabWidget.tabBar().setMovable(True)
        self.centerTabWidget.tabBar().setSelectionBehaviorOnRemove(QTabBar.SelectionBehavior.SelectRightTab)
        self.tabDropDownBtn = QPushButton('v')
        self.tabDropDownBtn.setFixedWidth(30)
        self.tabDropDownBtn.setStyleSheet("color:white; font-weight: bold;")
        self.centerTabWidget.setCornerWidget(self.tabDropDownBtn)
        self.centerTabWidget.currentChanged.connect(self.currentTabChanged)
        # TODO: Update wheel event for tab widget to scroll tab bar?

        self.centerTabWidget.tabBar().tabCloseRequested.connect(
            lambda tab_idx: self.closeTabHandler(tab_idx)
        )
        # self.centerTabWidget.tabBar().setMouseTracking(True)
        # self.centerTabWidget.mouseReleaseEvent = self.overrideTabWidgetMouseEvent
        # self.centerTabWidget.tabBar().mouseReleaseEvent = self.overrideTabWidgetMouseEvent
        # self.centerTabWidget.setUsesScrollButtons(False)


        # TODO: Should be a option or something else
        # Generate home/library tab.
        library_class = ReadableLibraryQML if AppSettings.USE_QML_READABLE_LIBRARY else ReadableLibrary
        self.libraryWidget = library_class(suggestWidget=self.superISW)
        self.libraryWidget.openComicSignal.connect(self.openReadable)
        self.libraryWidget.openAndReadComicSignal.connect(partial(self.openReadable, switchTab=True))
        self.centerTabWidget.addTab(self.libraryWidget, "◆Library")

        self.goToLibrary = QAction("Goto Library")
        self.goToLibrary.setShortcuts([QKeySequence('Ctrl+Q')])
        self.goToLibrary.triggered.connect(self.openLibraryTab)


        # --------- Detail Pane ------- shown when new readable is made
        self.createDetailsPane:DetailsPane = DetailsPane(gblSuggestWidget=GLOBAL_REF_OBJECT.ISW_WIDGET, 
            parent=self)
        self.createDetailsPane.move(200, 50)
        self.createDetailsPane.hide()
        self.createDetailsPane.detailsCloseSgl.connect(lambda: self.createDetailsPane.hide())

        # NOTE: Action needs to be added to self OTHERWISE it destroys itself or something
        # Had the same issue with QThread
        self.closeTabAction = QAction("Close Tab")
        self.closeTabAction.setShortcuts([QKeySequence('Ctrl+W')])
        self.closeTabAction.triggered.connect(partial(self.closeTabHandler, tab_idx=None))

        self.cycleFwdAction = QAction("Go Next Tab")
        self.cycleBackAction = QAction("Go Prev Tab")
        self.cycleFwdAction.setShortcuts([QKeySequence('Ctrl+1'), QKeySequence('Alt+1'), QKeySequence('Alt+Left')])
        self.cycleBackAction.setShortcuts([QKeySequence('Ctrl+2'), QKeySequence('Alt+2'), QKeySequence('Alt+Right')])
        self.cycleFwdAction.triggered.connect(self.cycleTabs)
        self.cycleBackAction.triggered.connect(partial(self.cycleTabs, True))

        self.reopenTabAction = QAction("Reopen Tab")
        self.reopenTabAction.setShortcut(QKeySequence("Ctrl+Shift+T"))
        self.reopenTabAction.triggered.connect(self.reopenTabHandler)
        # TODO: Re-open in order?

        self.centerTabWidget.addActions([self.closeTabAction, self.reopenTabAction,
            self.cycleFwdAction, self.cycleBackAction, self.goToLibrary])

        self.centerTabWidget.keyPressEvent = self.keyPressEvent


        # Status text 1(left) & 2(right) TODO: Prob rename
        self.statusBar().setSizeGripEnabled(False)
        self.statusBarLabel = QLabel("Status Bar")
        self.statusBarLabel2nd = QLabel("Status Bar 2")
        self.autoSaveLabel = QLabel("🖫: #s")
        self.statusBar().addPermanentWidget(self.statusBarLabel, 0)
        self.statusBar().addPermanentWidget(self.autoSaveLabel, 0)
        self.statusBar().addPermanentWidget(QWidget(), 1) # Take up middle space NOTE: Cant use spacer
        self.statusBar().addPermanentWidget(self.statusBarLabel2nd, 0)
        # TODO: Change 
        self.statusBar().setStyleSheet("""
            QStatusBar { 
                background: %(bg_color)s;
                color: %(font_color)s; 
                border-top: 1px solid %(border_color)s;
            } 
            QLabel { 
                color: %(font_color)s;
                font-weight: bold;
            }
        """ % {
            "bg_color": AppPalette.widgetBG_dark_color,
            "font_color": AppPalette.font_disabled_color,
            "border_color": AppPalette.widgetBG_disabled_color
        })

        GLOBAL_REF_OBJECT.status1 = self.statusBarLabel
        GLOBAL_REF_OBJECT.status2 = self.statusBarLabel2nd

        GLOBAL_REF_OBJECT.ISW_WIDGET.raise_()

    def testingTabStuff(self):
        "Testing stuff in here"

        # TODO: Move all testing to its own module/file
        
        if is_release():
            return
        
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


        # self.pageEditor = PageEditor(parent=self.widgetBidget)

        
        # self.tagWidget:QFrame = uic.loadUi("designer_files/TagWidget.ui")
        # self.tagWidget.move(0, 500)
        # self.tagWidget.setStyleSheet(
        #     """background-color: red; color: snow"""
        # )
        # self.tagWidget.tagName.setText("villian intro")
        # self.tagWidget.setParent(self.widgetBidget)

        # self.quickTag:QFrame = uic.loadUi("designer_files/quicktag.ui", None, "designer_files")
        # self.quickTag.move(700, 200)
        # # self.quickTag.inputFrame.layout().removeWidget(self.quickTag.inputFrame.input)
        # # QCustomTextEdit(self.quickTag.inputFrame, True)
        # self.quickTag.setParent(self.widgetBidget)
        # for tagText in [
        #                 'tagA', 'tragB', 'asdfjklasd', 'fdgdfgklj', 'blah2', 'pool', 'kinetic',
        #                 'momentum', 'flower', 'unknown', 'overlapping', 'platonic', 'negative', 'oh no this is a long tag why',
        #                 'electric', 'interesting', 'lovely', 'context', 'kappa', 'common', 'balance',
        #                 'gospel', 'annoying', 'critical', 'networked', 'shill', 'browser', 'mirror'
        # ]:
        #     tag = uic.loadUi("designer_files/TagWidget.ui")
        #     tag.tagName.setText(tagText)
        #     self.quickTag.tagFrame.layout().addWidget(tag)
        # self.quickTag.tagFrame.setMinimumWidth(300)
        # print(self.quickTag.inputFrame.layout().children())
        # self.quickTag.inputFrame.removeWidget(self.quickTag.inputFrame.input)
        
        


    # ===========================================================================================
    #           Slots and Callbacks
    # ===========================================================================================

    def startupDatabaseLoad(self):
        """
        Startup the database loading & etc.
        Want to move everything into 1 func + yield but dunno with these threads
        Kicks off multiple threads until DB is loaded & library/previous tabs are shown.
        """

        # For library, start waiting for the queue
        self.libraryWidget.startComicQueueTimer()
        DB_Manager.setupAutoSave() # Required cause DB has no init

        if AppSettings.READ_DB_ON_LOAD:
            self.startRootDatabaseThread()
        else:
            self.logger.info(f"Skipping Root Database load")
            self.statusBarLabel.setText(f"Skipped Root Database load")
            self.rootDatabaseLoadedSlot()

        # TODO: Move into footerBar class
        if AppSettings.WRITE_DB_ON_EXIT:
            self.autoSaveUITimer = QTimer() 
            self.autoSaveUITimer.timeout.connect(self.updateAutoSaveUI)
            self.autoSaveUITimer.start(1_000)
            self.logger.info("Started auto-save UI timer")
        else:
            self.autoSaveLabel.setText("🖫:Disabled") # NOTE: Update with options
        
    def updateAutoSaveUI(self):
        "Updates the AutoSave UI"
        if DB_Manager.lastAutoSaveDt:
            diff_s:float = (datetime.now() - DB_Manager.lastAutoSaveDt).total_seconds()
            self.autoSaveLabel.setText(f"🖫 {msToHUnits(diff_s*1000, 0)} ago")
        else:
            if DB_Manager.WAIT_FOR_ROOT_READ:
                self.autoSaveLabel.setText(f"🖫:Disabled")
            else:
                self.autoSaveLabel.setText(f"🖫:Wait")

    def startRootDatabaseThread(self):
        """
        Slot to start reading the root database
        If READ_DB_ON_LOAD is false, this function will not run
        """
        path:Path = None
        if AppSettings.ROOT_LOC.joinpath(AppSettings.ROOT_DB).with_suffix('.ddsbk').exists():
            path = AppSettings.ROOT_LOC.joinpath(AppSettings.ROOT_DB).with_suffix('.ddsbk')
            self.logger.info(f"Found backup file at {path}. Loading that instead")

        rootDBLoadThread:QR_LoadRootDatabase = QR_LoadRootDatabase(path)
        rootDBLoadThread.signals.finishedThread.connect(self.rootDatabaseLoadedSlot)
        QThreadPool.globalInstance().start(rootDBLoadThread)
        self.statusBarLabel.setText("Reading Root Database")

    def rootDatabaseLoadedSlot(self):
        """
        Slot/Callback when the root database has been loaded
        Queue up checking and monitoring of folders
        """
        if AppSettings.READ_DB_ON_LOAD:
            self.logger.info(f"Root database ({len(DB_Manager.comicObjList)}) comics loaded in {self.startupTimer.readHStr()}")
            self.statusBarLabel.setText(f"({len(DB_Manager.comicObjList)}) loaded from Root DB")
        
        # If library is open, load root database comics into it
        self.addFilterPane.updateAllFilters(self.DB_Manager.filters)
        # self.libraryWidget.startComicQueueTimer()
        # self.libraryWidget.setReadableList(self.DB_Manager.comicObjList)
        self.logger.info("Set comicPanels")
        self.leftSideBar.comicTotalLabel.setText(self.dbDetailStr())


        # Start up multiple threads to load dir items
        if AppSettings.MONITORED_FOLDER:
            monitoredFolders = list(AppSettings.MONITORED_FOLDER)
            folderRunnables = [QR_LoadMonitoredFolder(self.DB_Manager, folder) for folder in monitoredFolders]
            ChainRunnable.series(*folderRunnables, finalSlot=self.directoriesLoadedSlot)
            self.logger.info(f"Started Directory Ingest thread with {monitoredFolders}")
        else:
            self.directoriesLoadedSlot()
            self.logger.info(f"No monitored folders.")

    def directoriesLoadedSlot(self):
        "Show all the comics in the library"

        self.statusBarLabel.setText(f"({len(DB_Manager.comicObjList)}) loaded from DIRS")
        self.logger.info(f"Finished loading Comics in {self.startupTimer.readHStr()}, displaying {len(self.DB_Manager.comicObjList)} comics")

        self.libraryWidget.loadedPanels.connect(self.mainLibraryLoadedSlot)        
        self.libraryWidget.stopComicQueueTimerWhenComplete() # Not expecting new comics now
        self.leftSideBar.comicTotalLabel.setText(self.dbDetailStr())

        # self.WAIT_FOR_INGEST = False
        DB_Manager.WAIT_FOR_ROOT_READ = False
        
        self.logger.debug("Released database write lock")

        self.startOPDSServerThread() # Start the OPDS server if enabled

        # DB_Manager.ingestTorrentDirectory(list(AppSettings.TORRENT_FOLDER)[0])
        if not is_release():
            self.postDBTestStuff()

        # self.logger.info(f'Comic ingest timer was is {self.timing.stopWatchMsStr("comic_thumbnail_scheduler")}')

    def dbDetailStr(self):
        "Helper function for DB details"
        comicNum = len(self.DB_Manager.comicObjList)
        virtualNum = len([comic for comic in self.DB_Manager.comicObjList if comic.virtualFlag])
        volNum = len(self.DB_Manager.volumeObjList)
        types = [comicNum, volNum]

        return "\n".join([f"Total #{sum(types)}", f"Comics: {comicNum-virtualNum}", f"Virtual: {virtualNum}", f"Volumes: {volNum}"])
    
    def postDBTestStuff(self):
        "This function is only for debug build, running testing/other functions after DB is built"
        
        # NOTE: Testing stuff
        pass
        # self.isw.updateOptList([comic.details.title for comic in self.DB_Manager.comicObjList])
        # self.testSearchWidget.setTitleArtistOptList()
        # self.testSearchWidget.setSugtOptList(list(indexTerm.true_str for indexTerm in IndexValidator.fullIndexDict.keys()) + list(DB_Manager.bookByTitle.keys()))

        # self.nDatabaseViewer = DatabaseView(parent=self.widgetBidget)
        # self.nDatabaseViewer.move(400, 100)

        # self.databaseViewer = DatabaseView()
        # self.centerTabWidget.addTab(self.databaseViewer, "DB_Viewer")
        # self.centerTabWidget.setCurrentIndex(self.centerTabWidget.count()-1)

        
        # self.collapseWgt = CollapsableWidget(
        #     QLabel("Header Here"), QLabel("Content Here"),
        #     parent=self.widgetBidget
        # )
        # self.collapseWgt.move(400, 0)

        
        # volumeDetailPane = DetailsPane(GLOBAL_REF_OBJECT.ISW_WIDGET, self.widgetBidget)
        # dummyVolume = DB_Manager.createEmptyVolume()
        # [idxSet.validateIndexes() for idxSet in dummyVolume.details.indexList]
        # volumeDetailPane.setReadable(dummyVolume)
        # volumeDetailPane.move(200, 200)

        # self.pageEditor.updatePages(DB_Manager.comicObjList[0])
        # self.pageEditor.move(400, 0)

    # ==========================================================================================
    #       Page load specific stuff
    # ==========================================================================================

    # TODO: Move to own object for encapsulation
    def startImgLoadThread(self):
        """
        Permanent thread for loading images at any time.
        """
        
        self.imageLoadQueue = Queue()
        self.priorityImageQueue = Queue()
        self.imageReqCallbackFns = {}
        self.req_id = 0 # Needs to be a lock

        GLOBAL_REF_OBJECT.schedulePageLoad = self.schedulePageLoad

        self.pageLoadThread:ComicFileImageLoader = ComicFileImageLoader(self.DB_Manager, self.imageLoadQueue, self.priorityImageQueue)
        self.pageLoadThread.setAutoDelete(False)
        self.pageLoadThread.signals.loadedPage.connect(self.resolvePageLoad)
        QThreadPool.globalInstance().start(self.pageLoadThread) # start daemon thread
        self.logger.debug("Started up imageLoad Thread")

    def schedulePageLoad(self, comicReadable:Readable, page_idx:int, callbackFn):
        """
        If page in cache, call func immediately with page.
        If page not in cache, load page via thread and then callback
        """

        self.req_id = self.req_id + 1 % 2**16 # 131,072 slots
        self.imageReqCallbackFns[self.req_id] = (callbackFn, comicReadable.id, page_idx) # TODO: Put this into a class so it doesn't suck
        if not comicReadable.hasPage(page_idx):
            self.imageLoadQueue.put((self.req_id, comicReadable, page_idx))
            # self.logger.debug(f"Schedule req {self.req_id} page load {page_idx} for comic {comicReadable}")
        else:
            self.pageLoadThread.signals.loadedPage.emit(self.req_id)
        
        return self.req_id

    def resolvePageLoad(self, req_id):
        "Handler for readable page loading"
        # Find the callbackFn from the list of requests
        callbackFn, comic_id, page_idx = self.imageReqCallbackFns[req_id]
        del self.imageReqCallbackFns[req_id]
        # self.logger.debug(f"Resolving request {req_id} for page load {page_idx}/{comic_id} on mainThread")
        self.statusBarLabel2nd.setText(f"Loaded {comic_id}.{page_idx}")
        if (callbackFn):
            callbackFn()

    # ==================================================================
    #               callbacks for after startup
    # ==================================================================
        
    def mainLibraryLoadedSlot(self):
        "This get called when main library loads all panels"
        self.logger.info(f"Finished adding all comicPanels and thumbnails {self.startupTimer.readHStr()}") 
        # self.logger.info(f"available fonts are: {QFontDatabase.families()}")

    def keyPressEvent(self, a0: QKeyEvent) -> None:
        "Disable key press event"
        # disable tab default key-events
        return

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

    def openReadable(self, comicReadable:Readable, switchTab=False):
        "Open this comic in a new tab"
        # self.logger.info(f"open comic with switchTab={switchTab}")
        # watchTime = self.timing.startWatch(f"comic_tab_open {comicReadable.id}_{randint(1,99)} ") # FIXME: Need unique stuff here 
        watchTime = PerfTimer(f'comic_tab_open {comicReadable.id}')
        newComicTabComicReader = ComicReader(readable=comicReadable, inputSize=self.centerTabWidget.size(), initialPageIdx=0, prefetchAmount=AppSettings.PREFETCH)
        newComicTabComicReader.closeReaderSgl.connect(self.closeTabHandler)
        
        self.openedReadables.setdefault(comicReadable, 0)
        # TODO: Handle option to open multiple readables at one time
        self.openedReadables[comicReadable] += 1

        # TODO: Use proper formatting for title length
        # Also TextElide exists for TabBar
        tabTitle:str = f"{comicReadable.details.title[:25]}..." if len(comicReadable.details.title) > 25 else comicReadable.details.title
        self.centerTabWidget.addTab(newComicTabComicReader, tabTitle)
        if switchTab:
            self.centerTabWidget.setCurrentIndex(self.centerTabWidget.count()-1)
        comicReadable.readHistory.append(datetime.now())
        
        self.statusBarLabel.setText(f'{watchTime.readHStr()}')

        # self.timing.startWatch(f"comic_tab_tooltip {comicReadable.id}") 
        if AppSettings.ENABLE_TAB_PREVIEW:
            newComicTabComicReader.setTabToolTip(self.centerTabWidget.tabBar(), self.centerTabWidget.count()-1)

    def closeTabHandler(self, tab_idx:int=None):
        "Close tab shortcut was called"
        self.logger.debug(f"Close tab triggered {tab_idx}")
        if (tab_idx == None or tab_idx == False):
            tabWidget = self.centerTabWidget.currentWidget()
        else:
            tabWidget = self.centerTabWidget.widget(tab_idx)

        if not tabWidget:
            return

        if isinstance(tabWidget, ComicReader):
            comicReadable = tabWidget.readable
            tabWidget.closeReaderSgl.disconnect(self.closeTabHandler)
            tabWidget.deleteLater()
            self.openedReadables[comicReadable] -= 1 # Simple open counter, might class it
            if self.openedReadables[comicReadable] <= 0:
                self.logger.debug(f"Unloading all pages for readable {comicReadable}")
                self.statusBarLabel2nd.setText(f'Unloaded {comicReadable}')
                comicReadable.unloadAllPages()
                self.readableHistory.append(comicReadable)

        if hasattr(tabWidget, 'unloadSidebar'):
            tabWidget.unloadSidebar()
        
        if tab_idx == None or tab_idx == False:
            tab_idx = self.centerTabWidget.currentIndex()
        self.centerTabWidget.removeTab(tab_idx)
        tabWidget.destroy() # destroys all aspects of the widget
        #TODO: Do details cleanup via overriding
        if (self.centerTabWidget.count() > 1):
            self.centerTabWidget.currentWidget().setFocus()

    def reopenTabHandler(self):
        "Re-open tab shortcut was called"
        self.logger.debug("Re-open tab triggered")
        
        if self.readableHistory:
            self.logger.debug("Reopening tab via handler")
            self.openReadable(self.readableHistory.pop(), switchTab=True)
        else:
            self.logger.debug("No tab available to reopen")


    def cycleTabs(self, forwards=True):
        "Cycle tab shortcut called"
        self.logger.debug(f"Cycle tab forwards {forwards}")
        tab_move_dir = 1 if forwards else -1
        next_idx = (self.centerTabWidget.currentIndex() + tab_move_dir) % self.centerTabWidget.count()
        # TODO: Make new toolbar, allow icon to show for closeable
        self.centerTabWidget.setCurrentIndex(next_idx)

    def currentTabChanged(self, idx:int):
        "Tab has changed and should update the tabPanel"

        # self.tabPanel.layout().deleteLater()
        # I must recreate the layout completely
        if self.tabPanel.layout():
            layout = self.tabPanel.layout()
            for idx in range(0, layout.count()):
                item = layout.takeAt(0)
                widget = item.widget()
                layout.removeWidget(widget)
                widget.deleteLater()
                del widget
                del item
            layout.deleteLater()
            del layout


        if idx != -1:
            tabWidget = self.centerTabWidget.widget(idx)
            if hasattr(tabWidget, 'setSidebar'):
                tabWidget.setSidebar(self.tabPanel)

    def openLibraryTab(self):
        "Open library tab if not open."
        if self.libraryWidget.parentWidget() != self.centerTabWidget:
            self.centerTabWidget.insertTab(0, self.libraryWidget, "◆Library")
            # TODO: Set tab icon, right now just have unicode char
        self.centerTabWidget.setCurrentIndex(0)

    def addTabToMain(self, tabClass, tabName):
        "Open a new tab of this type. Only one can exist at a time"
        self.centerTabWidget.insertTab(0, tabClass(), tabName)
        self.centerTabWidget.setCurrentIndex(0)

    def createNewReadable(self, checked:bool, volume:bool):
        "Show the new Readable interface with an empty Readable added"

        if volume:
            newVolume = DB_Manager.createEmptyVolume()
            self.createDetailsPane.setReadable(newVolume)
            self.createDetailsPane.show()

    # ==================== FILTER LOGIC ==============================
    
    def showAddFilterPane(self, checked:bool):
        "Show the filter add sequence"

        self.logger.debug(f"Show Filter add now {checked}")
        add_crn_pos = self.leftSideBar.filterPane.show_add_filter_btn.geometry().bottomRight()
        rel_pos = self.leftSideBar.filterPane.show_add_filter_btn.mapTo(self, add_crn_pos)
        OFFSET = 7
        self.addFilterPane.move(rel_pos.x()+OFFSET, rel_pos.y()+OFFSET) # find the position on screen

        self.addFilterPane.setHidden(not checked)

    def addSearchFilter(self, filter:SearchFilter):
        "Add filter to Library and FilterPane"
        
        self.logger.info(f"Adding filter {filter}")
        # add to sidebar
        self.leftSideBar.filterPane.addFilter(filter)
        # remove from library
        self.libraryWidget.addSearchFilter(filter)
        # update totals after library

    def removeSearchFilter(self, filter:SearchFilter):
        "Remove filter from Library and FilterPane"

        # remove from sidebar
        self.leftSideBar.filterPane.removeFilter(filter)
        # remove from library
        self.libraryWidget.removeSearchFilter(filter)
        # update totals after library


    # ==================== OPDS SERVER ==========================
    def startOPDSServerThread(self):
        "Start the OPDS server if enabled"
        # if AppSettings.OPDS_ENABLE:
        if True:
            self.opdsServer = OPDSServer(library=self.DB_Manager.comicObjList)
            self.opdsServer.run()
            # self.opdsServerThread = OPDSServerThread(library=self.DB_Manager.comicObjList)
            # self.logger.info(f"Starting OPDS server")
            # QThreadPool.globalInstance().start(self.opdsServerThread)
        else:
            self.logger.info(f"OPDS server disabled")

    # ===================== QUIT =================================
    
    def quitApplicationHandler(self):
        "Main Window is closing, save database and other cleanup"
        # NOTE: set debug flag to stop all threads and other stuff
        self.pageLoadThread.stopThread = True
        DB_Manager.stopThread = True
        QThreadPool.globalInstance().clear() # Removes runnables that have not started
        self.logger.info(f"Closing window, waiting for threads to complete.")
        
        if AppSettings.WRITE_DB_ON_EXIT and not DB_Manager.WAIT_FOR_ROOT_READ:
            AppSettings.writeConfigFile()
            DB_Manager.writeRootDatabase()
            self.logger.info("Wrote database to file")

        if AppSettings.ROOT_LOC.joinpath(AppSettings.ROOT_DB).with_suffix('.ddsbk').exists():
            AppSettings.ROOT_LOC.joinpath(AppSettings.ROOT_DB).with_suffix('.ddsbk').unlink() # this deletes

        # self.opdsServerThread.stopThread = True
        self.opdsServer.stop()

        while not QThreadPool.globalInstance().waitForDone(10):
            pass
        self.logger.info("Quitting app")
        self.logger.debug("\n\n") # Spacing for log file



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
    # extra_dict = {
    #     'level':logLevel,
    #     'lineno':context.line,
    #     'func': context.function,
    #     'msg': message
    # }

    # NOTE: Override this "warning"
    if message == 'libpng warning: iCCP: known incorrect sRGB profile':
        logLevel = logging.NOTSET

    logging.getLogger(f'{context.category}').log(logLevel, message)


# ==============================================================================

window = None
app = None

if __name__ == "__main__":
# ==============================================================================
    
    # multiprocessing is handled by Pyinstaller >= 3.3

    parser:ArgumentParser = ArgumentParser()
    parser.add_argument('--root', '-r', action='store', help='Change the root setting location')
    parser.add_argument('--no-log', action='store_true', help='Do not log to file at all')
    parser.add_argument('--low-log', action='store_true', help='Log NOTSET to file')
    sys_args = parser.parse_args()

    # NOTE: Change root location & import config 
    if sys_args.root:
        AppSettings.ROOT_LOC = Path(sys_args.root).absolute()
    AppSettings.readConfigFile()

    # ==================================================
    # Set up logging
    # ==================================================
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
    elif sys_args.low_log in sys.argv:
        logLevel = logging.NOTSET
    else:
        logLevel = logging.DEBUG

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
    os.environ['QT_IMAGEIO_MAXALLOC'] = "275" if is_release() else "220"
    # QImageReader.setAllocationLimit(0)
    
    if is_release():
        FuzzyMatch.Scoring.DEBUG_FLAG = False

    # NOTE: Start the program
    # ===========================================
    app = QApplication(sys.argv)
    window = MainWindow()
    window.setUnifiedTitleAndToolBarOnMac(True) # Dont think this does anything on Win?? Also no toolbar
    app.aboutToQuit.connect(window.quitApplicationHandler)

    def pyqt_global_excepthook(exc_type, exc_value, exc_tb):
        "Python System Wide Exception Handler"

        global window, app
        tracebackStr = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))

        logger = logging.getLogger(__name__)
        logger.critical("You done fucked up now")
        logger.critical(tracebackStr)
        
        # TODO: Output program encountered a fatal error and has to close

        QThreadPool.globalInstance().clear()
        if window != None:
            window.pageLoadThread.stopThread = True
            app.aboutToQuit.disconnect(window.quitApplicationHandler)
            DB_Manager.stopThread = True
            window = None
        
        QApplication.exit(1)
        # sys.exit(1)
        # app.quit(1)
    
    if True:
    # if is_release():  # Only enable on release
        sys.excepthook = pyqt_global_excepthook # Catch errors that crash the app and log them

    window.show()
    logger.info(f'{"Release" if is_release() else "Debug"} build {VERSION} is running')
    logger.info("Application show")

    sys.exit(app.exec())