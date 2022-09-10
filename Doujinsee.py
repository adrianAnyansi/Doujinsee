from PyQt6.QtWidgets import QApplication, QWidget, QMainWindow, \
    QPushButton, QGraphicsItem, QLabel, QDockWidget, QMenu, QGridLayout, \
    QVBoxLayout, QTabWidget, QScrollArea, QSizePolicy, QFrame, QStyle, QHBoxLayout
        
from PyQt6.QtGui import QImage, QPixmap, QAction, QIcon, QKeyEvent, QResizeEvent, QKeySequence
from PyQt6.QtCore import QRect, Qt, pyqtSignal, pyqtSlot, QObject, QThread, QRunnable, QThreadPool

import sys, time, logging

from random import randint
from datetime import datetime
from queue import Empty, Queue
from os import scandir, DirEntry
from typing import List, Set, Tuple
from functools import partial
from concurrent.futures import ThreadPoolExecutor

from dds_utils import File_Formats, getFileExtension, parseDoujinshiFileName, AppTiming
from UIModules import ComicPanel, ComicReader, ReadableLibrary
from DatabaseModules import ComicFile, ComicReadable, DB_Manager, GetComicObject, Comic

# TODO: Use path objects instead of string concat
dir = r"C:\Users\Tobe\Videos\Doujinsee\cover_pages"
example_comics_dir = r"C:\Users\Tobe\Videos\Doujinsee\example_comics"

flash_drive_comics =  r"E:\.bootdrive\bin-trim" # Boot drive test
hdd_comics = r"D:\HGST\bin" # SSD test


class Settings(object):
    cf_prefetch: 21

class QThreadSignals(QObject):
    finishedThread = pyqtSignal()
    loadedPage = pyqtSignal(int)

class ComicFileCreator(QRunnable):
    "Load all ComicFiles in a directory"

    def __init__(self, DB, directory):
        "init variables"
        super().__init__()
        self.DB_Manager = DB
        self.directory = directory
        self.signals = QThreadSignals()

    def run(self):
        DB:DB_Manager = self.DB_Manager
        directory = self.directory

        self.logger = logging.getLogger("ComicFileCreator")
        self.logger.debug(f"Running worker to gather comicFiles from {directory}")

        for comicFileEntry in scandir(directory):
            comicObj = GetComicObject(comicFileEntry.path, 0)
            if not comicObj:
                self.logger.debug(f"Filename {comicFileEntry.path} was unparsable")
                continue
            elif comicObj.pageCount == 0:
                self.logger.debug(f"Filename {comicFileEntry.path} has no valid pages")
                continue
            
            DB.comicFileSet.add(comicObj)
            # emit per new file or something
        self.logger.debug(f"All comicFiles from {directory} loaded")
        self.signals.finishedThread.emit()
        # exit

class ComicCreatorRunnable(QRunnable):
    "Takes current comic files and auto creates dummy comic for them"

    def __init__(self, DB) -> None:
        super().__init__()
        self.DB:DB_Manager = DB
        self.signals = QThreadSignals()
    
    def run(self):
        comicFileSet:Set[ComicFile] = self.DB.comicFileSet
        
        self.logger = logging.getLogger("ComicDummyIngester")
        self.logger.debug(f"Ingesting {len(comicFileSet)} comicFiles and creating comic objs")

        for comicFile in comicFileSet:
            # self.logger.debug(f"Parsing {comicFile.filename} for details")
            comic_details = parseDoujinshiFileName(comicFile.filename)
            # self.logger.debug(f"Retrieved comic_details {comic_details}")
            comic = Comic(self.DB.getComicId(), comicFile, comic_details=comic_details)
            # self.logger.debug(f"Added comic {comic.__dict__}")
            self.DB.addComic(comic)

        self.signals.finishedThread.emit() # Emit finished here

class ComicFileImageLoader(QRunnable):
    """
    Daemon thread to load qImages off the main thread and callback somehow
    NOTE: So high level I want a thread to block during fileio or return a future that calls a callback.
    Because PyQt doesn't support asyncio, promise/future seems impossible
    If I do thread blocking, then I can support pyqtSignal and not worry much about it, but I will constantly create and break threads.
    """

    def __init__(self, DB, imageLoadQueue) -> None:
        super().__init__()
        self.DB:DB_Manager = DB
        self.signals = QThreadSignals()
        self.imageLoadQueue:Queue = imageLoadQueue # Queue contains [req_id, comic_readable, page_idx]
        # self.resolveImageQueue:Queue = Queue()
        self.logger = logging.getLogger("ComicFileImageThread")
        self.stopThread = False

    def run(self):
        "Daemon thread to wait on queue. When loaded, page returns to MainApp callback"

        def processLoadPageRequest(req_id:int, comic:ComicReadable, page_idx):
            "Load page async"
            # fuzz(4)
            # self.logger.debug(f"Executor: loading request {req_id}")
            comic.loadPageToCache(page_idx)
            self.signals.loadedPage.emit(req_id) # Check this
            # self.logger.debug(f"Executor: finished {comic}")

        with ThreadPoolExecutor(max_workers=4) as executor:
            while not self.stopThread:
                try:
                    img_req:Tuple[int, ComicReadable, int] = self.imageLoadQueue.get(block=True, timeout=0.5)
                    # self.logger.debug(f"Processing request {img_req[0]} for Comic {img_req[1]} page {img_req[2]}")
                    executor.submit(processLoadPageRequest, *img_req)
                except Empty:
                    pass # empty happened, thread keeps running though
        
        self.logger.debug(f"Ending thread")
            
def fuzz(maxSecs=2):
    """
    I watched the multi-threading Python video
    """
    time.sleep(randint(1, maxSecs*1000)/1000)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        # TODO: Move UI setup away from variable setups
        self.logger = logging.getLogger('MainWindow')
        self.logger.info("Main Application Started")

        self.timing:AppTiming = AppTiming()
        self.timing.startWatch('startup')

        self.setWindowTitle("Doujinsee")
        self.setMinimumSize(1280, 800)

        # Variables
        ComicPanel.MAIN_WINDOW_REF = self
        self.DB_Manager = DB_Manager

        # Initialize main widgets and add layout for size 
        self.centerTabWidget = QTabWidget()
        self.leftSideBar = QWidget()


        # Finalize the layout
        self.mainLayout = QGridLayout() # NOTE: This should be vertical
        self.mainLayout.addWidget(self.leftSideBar, 0, 0)
        self.mainLayout.addWidget(self.centerTabWidget, 0, 1)
        self.mainLayout.setColumnStretch(0,0)
        self.mainLayout.setColumnStretch(1,1)

        # Set the central widget of the Window.
        self.mainWindowWidget = QWidget()
        self.mainWindowWidget.setLayout(self.mainLayout)
        self.mainWindowWidget.setStyleSheet('background-color: #222')
        self.mainWindowWidget.setContentsMargins(0, 10, 0, 0)
        self.setCentralWidget(self.mainWindowWidget)

        
        # Left sidebar
        self.leftSidebarLayout:QVBoxLayout = QVBoxLayout()
        self.leftSideBar.setStyleSheet("background-color: #AAA")
        # Left sidebar content
        homeBtn = QPushButton("Library")
        homeBtn.clicked.connect(self.openLibraryTab)
        listCollapse = QPushButton("List v")
        # self.moveSet = QPushButton("Search")
        self.leftSidebarLayout.addWidget(homeBtn)
        self.leftSidebarLayout.addWidget(listCollapse)
        # self.leftSidebarLayout.addWidget(self.statusLabel)
        self.leftSideBar.setLayout(self.leftSidebarLayout)


        # Center panel
        # TODO: Move all this to the UI class
        self.centerTabWidget.setStyleSheet("""QTabWidget::pane { background-color: #F33 }""")

        # Generate home/library tab. TODO: Change to flow layout
        self.librarySAWidget:ReadableLibrary = ReadableLibrary(self.DB_Manager)

        # self.libraryScrollArea = QScrollArea()
        # self.libraryScrollArea.resizeEvent = LibSAResizeHandler

        # self.libraryGridLayout = QGridLayout()

        # self.cellCount = 0
        # self.columnCount = 5
        # for i in range(self.columnCount):
        #     self.libraryGridLayout.setColumnStretch(i, 0)
        # for i in range(100):
        #     self.libraryGridLayout.setRowStretch(i, 1)

        # Grid -> Container -> ScrollArea -> centerTab
        # self.libContainerWidget = QWidget()
        # self.libContainerWidget.resizeEvent = libraryWidgetResizeHandler
        # self.libContainerWidget.adjustSize()
        # self.libContainerWidget.setLayout(self.libraryGridLayout)
        # self.libraryScrollArea.setWidget(self.libContainerWidget)
        # self.logger.debug(f"Scroll Area policy is {self.libraryScrollArea.sizePolicy().horizontalPolicy(), self.libraryScrollArea.sizePolicy().verticalPolicy()}")

        # self.libContainerWidget.setStyleSheet('QWidget { background-color: purple }')
        # self.libraryScrollArea.setStyleSheet('QScrollArea { background-color: darkgray } ')
        # NOTE: This doesnt work as centerTabWidget has weird sizes
        # self.centerTabWidget.setStyleSheet("""QTabWidget::pane { background-color: #F33 }""")

        # self.libContainerWidget.update()

        # libContainerWidget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        # parentWidgetSize = self.centerTabWidget.size()
        # print(f"resize to {parentWidgetSize}")
        # self.libContainerWidget.resize(800, 10000) # TODO: Need to force the widget height
        
        self.centerTabWidget.addTab(self.librarySAWidget, "Library")

        # self.libContainerWidget.setFixedHeight(10000)
        # parentWidgetSize = self.libraryScrollArea.size()
        # self.logger.debug(f"Current library scrollarea size is {self.libraryScrollArea.size()}")
        # self.libContainerWidget.setMinimumWidth(parentWidgetSize.width())
        # self.libContainerWidget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        # self.libContainerWidget.update()
        # self.libContainerWidget.repaint()

        # NOTE: Action needs to be added to self OTHERWISE it destroys itself or something
        # Had the same issue with QThread
        self.closeTabAction = QAction("Close")
        self.closeTabAction.setShortcuts([QKeySequence('Ctrl+W'), QKeySequence.StandardKey.Cancel])
        self.closeTabAction.triggered.connect(self.closeTabHandler)
        self.centerTabWidget.addAction(self.closeTabAction)
        # self.addAction(self.closeTabAction)

        # Right collapsable sidebar
        # TODO: Add details bar in a drawer here

        # Lower status bar
        self.statusBar().setSizeGripEnabled(False)
        # self.statusBar().setLayout(QHBoxLayout())
        self.statusBarLabel = QLabel("Status Bar")
        self.statusBarLabel2nd = QLabel("Status Bar 2")
        self.statusBar().addPermanentWidget(self.statusBarLabel, 1)
        self.statusBar().addPermanentWidget(self.statusBarLabel2nd, 1)
        # self.statusBar().layout().addWidget(self.statusBarLabel)
        # self.statusBar().layout().addWidget(self.statusBarLabel2nd)
        # self.statusBar().addWidget(self.statusBarLabel)
        self.statusBar().setStyleSheet("QStatusBar { background: darkblue; color: white; } QLabel { color: white; font-weight: bold }")

        # Finalize threads and variables
        comicFileGetThread = ComicFileCreator(self.DB_Manager, example_comics_dir)
        comicFileGetThread.signals.finishedThread.connect(self.comicFilesLoadedSlot)
        QThreadPool.globalInstance().start(comicFileGetThread) # should get auto deleted
        self.logger.info("Started runnable loading thread")

        self.imageLoadQueue = Queue()
        self.imageReqCallbackFns = {}
        self.req_id = 0 # Needs to be a lock

        self.comicPanelTracker = {'dict':{}, 'total':0, 'processed':0}

        self.pageLoadThread = ComicFileImageLoader(self.DB_Manager, self.imageLoadQueue)
        self.pageLoadThread.setAutoDelete(False)
        self.pageLoadThread.signals.loadedPage.connect(self.resolvePageLoad)
        QThreadPool.globalInstance().start(self.pageLoadThread) # start daemon thread
    


    def schedulePageLoad(self, comicReadable:ComicReadable, page_idx:int, callbackFn):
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

        # Yup its complex but its secure
        if req_id in self.comicPanelTracker:
            del self.comicPanelTracker['dict'][req_id]
            self.comicPanelTracker['processed'] += 1
        
        if self.comicPanelTracker['processed'] == self.comicPanelTracker['total']:
            self.logger.info(f"Finished loading all *thumbnails {self.timing.readWatchMs('startup')}")
        
        # QApplication.processEvents()
        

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
            # comic.getPage(0, cacheOnly=False)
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

    def closeTabHandler(self):
        self.logger.debug("Close tab triggered")
        t_idx = self.centerTabWidget.currentIndex()
        tabWidget = self.centerTabWidget.currentWidget()
        self.centerTabWidget.removeTab(t_idx)
        tabWidget.destroy() # destroys all aspects of the widget
        #TODO: Do details cleanup via overriding

    # def loadComicFileHandler(self, comic_obj:ComicFile, comic_qimg:QImage):
    #     "Add panel whenever a comicFile is loaded"
    #     # print(f"Loaded {comic_obj.filename} {comic_qimg}")
    #     # comic_qimg = comic_obj.getPage(0)
    #     try:
    #         comic_panel = ComicPanel(comic_obj, comic_qimg, comic_obj.pageCount, comic_obj.filename)
    #     except Exception as e:
    #         self.logger.error(f"File {comic_obj.filename} failed to create")
    #         return
    #     panel_row_span = 1 if comic_panel.verticalPanel else 2
    #     # self.logger.debug(f"Count: {self.libraryGridLayout.count()} @ {self.cellCount}")
    #     self.libraryGridLayout.addWidget(comic_panel, *self.placeCell(panel_row_span), 1, panel_row_span)
        
    #     self.libContainerWidget.adjustSize()
    #     intrlWidget, scrollAreaWidget = self.libContainerWidget, self.libraryScrollArea
    #     intrl_width = scrollAreaWidget.width()
    #     # if scrollAreaWidget and scrollAreaWidget.verticalScrollBar():
    #     #     intrl_width -= scrollAreaWidget.verticalScrollBar().width() + 2 # 2 pixels seems to be the sweetspot
    #     intrlWidget.resize(intrl_width, intrlWidget.height())

    # def finishedComicFileHandler(self):
    #     "Handle thread completion for comicFile entry"
        
    #     self.timing.startup_ed = datetime.now()
    #     self.logger.info(f"Startup took {self.timing.startupTime}s, {len(self.comic_objs)} were parsed.")
    #     self.statusLabel.setText(f"Open {len(self.comic_objs)}")
    #     self.comicFileThread.terminate()

    # ====================== GUI HANDLERS ========================

    def keyPressEvent(self, event:QKeyEvent):
        "Handle key press events"

        if event.modifiers() & Qt.KeyboardModifier.ControlModifier & Qt.KeyboardModifier.ShiftModifier:
            if event.key() == Qt.Key.Key_Tab:
                self.cycleTabs(False)

        elif event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_Tab:
                self.cycleTabs()

    def openComicFile(self, comicReadable:ComicReadable, switchTab=False):
        "Open this comic in a new tab"
        # TODO: If not readable (movie), do something different
        # self.logger.info(f"open comic with switchTab={switchTab}")
        self.timing.startWatch("comic_tab_open")
        newComicTab = ComicReader(readable=comicReadable, inputSize=self.centerTabWidget.size(), initialPageIdx=0, prefetchAmount=9)
        self.centerTabWidget.addTab(newComicTab, comicReadable.details.title)
        if switchTab:
            self.centerTabWidget.setCurrentIndex(self.centerTabWidget.count()-1)
        self.statusBarLabel.setText(f"Comic Open took {self.timing.stopWatchMs('comic_tab_open'):.3f}ms")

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

    def quitApplicationHandler(self):
        "Do Window cleanup"
        # NOTE: set debug flag to stop all threads and other stuff
        self.pageLoadThread.stopThread = True
        self.logger.info("Closing window")
        while QThreadPool.globalInstance().activeThreadCount() > 0:
            pass
        self.logger.debug("Quitting. \n\n\n")
        # self.logger.debug("\n\n\n\n\n") # for the debug file 
        # Write to database

if __name__ == "__main__":
    
    fullLogFormat = logging.Formatter("[{asctime}] [{levelname:^9}]::{origin:<25} > {message}", style='{')
    miniLogFormat = logging.Formatter("[{asctime}.{msecs:=03.0f}] [{levelname:^9}]::{name:25} > {message}", datefmt="%H:%M:%S", style='{')

    fileHandler = logging.FileHandler('test/doujinsee.log', encoding="utf8")
    fileHandler.setLevel(logging.NOTSET)
    fileHandler.setFormatter(fullLogFormat)

    consoleHandler = logging.StreamHandler(sys.stderr) # Std error by default
    consoleHandler.setLevel(logging.INFO)
    consoleHandler.setFormatter(miniLogFormat)

    # libPngFilter = logging.Filter()

    # NOTE: Root logger is set to all, do a debug flag that manages logging params
    if '--no-log' in sys.argv:
        print("No logging")
        logLevel = 1000
    else:
        logLevel = logging.NOTSET

    class CustomLogRecord(logging.LogRecord): # thanks Anakhand on SO
        "Really here just to combine name+lineno"
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.origin = f"{self.name}@{self.lineno}"

    # logging.basicConfig(level=logLevel, handlers=[fileHandler, consoleHandler])
    rootLogger = logging.getLogger()
    logging.setLogRecordFactory(CustomLogRecord)
    rootLogger.setLevel(logLevel)
    rootLogger.addHandler(fileHandler)
    rootLogger.addHandler(consoleHandler)

    # https://eli.thegreenplace.net/2015/redirecting-all-kinds-of-stdout-in-python/ for redirecting stdout

    logger = logging.getLogger(__name__)
    # print(f"current level {logger.level}")
    # print(f"root level {logging.root.level}")
    # sys.exit()

    # redirect_file = tempfile.TemporaryFile(mode='w+b')
    # print(f"{redirect_file.name}")
    # stderr_fd = sys.stderr.fileno()
    # # sys.stderr.close()
    # # print("closed stderr")
    # os.dup2(redirect_file.fileno(), stderr_fd)

    # print("This goes to stdout", file=sys.stdout)
    # print("This goes to stderr", file=sys.stderr)
    # sys.exit()

    if '-d' in sys.argv:
        example_comics_dir = hdd_comics
    elif '-e' in sys.argv:
        example_comics_dir = flash_drive_comics

    app = QApplication(sys.argv)
    window = MainWindow()
    app.aboutToQuit.connect(window.quitApplicationHandler)

    window.show()
    logger.info("Application show")

    app.exec()