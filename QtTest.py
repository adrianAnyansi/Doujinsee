from PyQt6.QtWidgets import QApplication, QWidget, QMainWindow, \
    QPushButton, QGraphicsItem, QLabel, QDockWidget, QMenu, QGridLayout, \
        QVBoxLayout, QTabWidget, QScrollArea, QSizePolicy, QFrame, QStyle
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

from dds_utils import File_Formats, getFileExtension, parseDoujinshiFileName
from UIModules import ComicPanel, ComicReader
from DatabaseModules import ComicFile, ComicReadable, DB_Manager, GetComicObject, Comic

# TODO: Use path objects instead of string concat
dir = r"C:\Users\Tobe\Videos\Doujinsee\cover_pages"
example_comics_dir = r"C:\Users\Tobe\Videos\Doujinsee\example_comics"

# example_comics_dir =  r"E:\.bootdrive\bin-trim" # Boot drive test
# example_comics_dir = r"D:\HGST\bin" # SSD test


class AppTiming(object):
    def __init__(self):
        self.startup_st = None
        self.startup_ed = None

    @property
    def startupTime(self):
        return self.startup_ed - self.startup_st

class Settings(object):
    cf_prefetch: 21

class ComicFileLoader(QObject):
    addNew = pyqtSignal([ComicFile, QImage])
    finished = pyqtSignal()

    def run(self, mainWindowRef):
        "Load all comicFiles here for now"

        self.logger = logging.getLogger("ComicFileLoader")

        self.logger.debug("Running worker")
        # Settings.cf_prefetch = 10 # NOTE: Prefetch causes no difference in startup

        for comic_filename in mainWindowRef.comic_list:
            # self.logger.debug(f"Parsing filename: {comic_filename}")
            comic_obj = GetComicObject(f"{example_comics_dir}\{comic_filename}", prefetch=Settings.cf_prefetch)
            if comic_obj == None:
                self.logger.debug(f"Filename {comic_filename} was unable to be parsed")
                continue
            elif comic_obj.pageCount == 0:
                self.logger.debug(f"File/folder {comic_filename} has no valid pages")
                continue
            mainWindowRef.comic_objs.append(comic_obj) # NOTE: Probably an race condition here
            try:
                comic_qimg =  comic_obj.getPage(0, noPrefetch=True) # dont preload for comicPanels

                # comic_panel = ComicPanel(comic_obj, comic_qimg, comic_obj.pageCount, comic_filename)
                # panel_row_span = 1 if comic_panel.verticalPanel else 2
                # self.libraryGridLayout.addWidget(comic_panel, *self.placeCell(panel_row_span), 1, panel_row_span)
            except Exception as e:
                self.logger.debug(f"Error occurred getting the first page of {comic_filename}\n {e}")

            # NOTE: fill a buffer before emitting
            time.sleep(0.01) # NOTE: Likely too short but enough to not overload the GUI
            self.addNew.emit(comic_obj, comic_qimg)
        
        self.logger.debug("Worker completed")
        self.finished.emit()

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

class ComicIngester(QRunnable):
    "Takes current comic files and auto creates dummy comic for them"

    def __init__(self, DB) -> None:
        super().__init__()
        self.DB:DB_Manager = DB
        self.signals = QThreadSignals()
    
    def run(self):
        comicFileSet:Set[ComicFile] = self.DB.comicFileSet
        
        self.logger = logging.getLogger("ComicDummyIngester")
        self.logger.debug(f"Ingesting {len(comicFileSet)} and creating comic objs")

        for comicFile in comicFileSet:
            self.logger.debug(f"Parsing {comicFile.filename} for details")
            comic_details = parseDoujinshiFileName(comicFile.filename)
            self.logger.debug(f"Retrieved comic_details {comic_details}")
            comic = Comic(self.DB.getComicId(), comicFile, comic_details=comic_details)
            # self.logger.debug(f"Added comic {comic.__dict__}")
            self.DB.addComic(comic)

        # Emit finished here
        self.signals.finishedThread.emit()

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
            self.logger.debug(f"Executor: loading request {req_id}")
            comic.loadPageToCache(page_idx)
            self.signals.loadedPage.emit(req_id) # Check this
            # self.logger.debug(f"Executor: finished {comic}")

        with ThreadPoolExecutor(max_workers=4) as executor:
            while not self.stopThread:
                try:
                    img_req:Tuple[int, ComicReadable, int] = self.imageLoadQueue.get(block=True, timeout=2)
                    self.logger.debug(f"Processing request {img_req[0]} for Comic {img_req[1]} page {img_req[2]}")
                    executor.submit(processLoadPageRequest, *img_req)
                except Empty:
                    pass # empty happened
        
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

        self.timing = AppTiming()
        self.timing.startup_st = datetime.now()

        self.setWindowTitle("Doujinsee")
        self.setMinimumSize(1280, 720)
        
        # Left sidebar
        self.leftSideBar = QWidget()
        self.leftSidebarLayout:QVBoxLayout = QVBoxLayout()
        self.leftSideBar.setStyleSheet("QWidget { background-color: #AAA}")
        # Left sidebar content
        homeBtn = QPushButton("Home")
        listCollapse = QPushButton("List v")
        self.statusLabel = QLabel("Open: #")
        self.leftSidebarLayout.addWidget(homeBtn)
        self.leftSidebarLayout.addWidget(listCollapse)
        self.leftSidebarLayout.addWidget(self.statusLabel)
        self.leftSideBar.setLayout(self.leftSidebarLayout)

        
        ComicPanel.MAIN_WINDOW_REF = self

        # Center panel
        # TODO: Move all this to the UI class
        # Generate home/library tab. TODO: Change to flow layout
        self.centerTabWidget = QTabWidget()
        self.libraryScrollArea = QScrollArea()
        self.libraryGridLayout = QGridLayout()

        self.cellCount = 0
        self.columnCount = 5
        for i in range(self.columnCount):
            self.libraryGridLayout.setColumnStretch(i, 0)
        for i in range(100):
            self.libraryGridLayout.setRowStretch(i, 1)

        # Load from comics
        self.comic_list = [comic_entry.name for comic_entry in scandir(example_comics_dir)]
        self.comic_objs = []

        # Grid -> Container -> ScrollArea -> centerTab
        self.libContainerWidget = QWidget()
        # self.libContainerWidget.adjustSize()
        self.libContainerWidget.setLayout(self.libraryGridLayout)
        self.libraryScrollArea.setWidget(self.libContainerWidget)
        

        self.libContainerWidget.setStyleSheet('QWidget { background-color: purple }')
        self.libraryScrollArea.setStyleSheet('QScrollArea { background-color: gray } ')
        self.centerTabWidget.addTab(self.libraryScrollArea, "Library")
        # NOTE: This doesnt work as centerTabWidget has weird sizes
        self.centerTabWidget.setStyleSheet("""
            QTabWidget::pane { background-color: #F33 }
            """)

        
        self.libContainerWidget.setFixedHeight(10000)
        parentWidgetSize = self.centerTabWidget.size()
        self.libContainerWidget.setFixedWidth(parentWidgetSize.width())

        # libContainerWidget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        # parentWidgetSize = self.centerTabWidget.size()
        # print(f"resize to {parentWidgetSize}")
        # self.libContainerWidget.resize(800, 10000) # TODO: Need to force the widget height

        def centralWidgetResizeHandler(resizeEvent:QResizeEvent):
            "Resize handler"

            newSize = resizeEvent.size()
            
            # self.oldHandler(resizeEvent)  # NOTE: Old handler resizes immediate child widget
            # self.centerTabWidget.resize(newSize)
            for idx in range(self.centerTabWidget.count()):
                scrollAreaWidget:QScrollArea = None
                intrlWidget:QWidget = self.centerTabWidget.widget(idx)
                intrlWidget.setMaximumSize(newSize)

                if intrlWidget.inherits("QScrollArea"):
                    scrollAreaWidget = intrlWidget
                    # scrollAreaWidget.setMaximumSize(newSize)
                    intrlWidget = scrollAreaWidget.widget()
                    # self.centerTabWidget.widget(idx).setMaximumSize(newSize)
                    intrl_width = scrollAreaWidget.width()
                    if scrollAreaWidget and intrlWidget.height() > scrollAreaWidget.height():
                        intrl_width -= scrollAreaWidget.verticalScrollBar().width() + 2 # 2 pixels seems to be the sweetspot
                    intrlWidget.resize(intrl_width, intrlWidget.height())
                    self.logger.debug(f"resizing intrl {intrlWidget.objectName()}")
            

        # NOTE: Action needs to be added to self OTHERWISE it destroys itself or something
        # Had the same issue with QThread
        self.closeTabAction = QAction("Close")
        self.closeTabAction.setShortcuts([QKeySequence('Ctrl+W'), QKeySequence.StandardKey.Cancel])
        self.closeTabAction.triggered.connect(self.closeTabHandler)
        self.centerTabWidget.addAction(self.closeTabAction)
        # self.addAction(self.closeTabAction)

        # Right sidebar
        # TODO: Add details bar in a drawer here

        # Lower status bar
        self.statusBar().setSizeGripEnabled(False)
        self.statusBarLabel = QLabel("Status Bar")
        self.statusBar().addWidget(self.statusBarLabel)
        self.statusBar().setStyleSheet("QStatusBar { background: darkblue; color: white; } QLabel { color: white; font-weight: bold }")

        
        # Finalize the layout
        self.mainLayout = QGridLayout() # NOTE: This should be vertical
        self.mainLayout.addWidget(self.leftSideBar, 0, 0)
        self.mainLayout.addWidget(self.centerTabWidget, 0, 1)
        self.mainLayout.setColumnStretch(0,0)
        self.mainLayout.setColumnStretch(1,1)
        # Set the central widget of the Window.
        self.mainWindowWidget = QWidget()
        self.mainWindowWidget.setLayout(self.mainLayout)
        self.mainWindowWidget.setStyleSheet('* {background-color: #222} ')
        self.mainWindowWidget.setContentsMargins(0, 10, 0, 0)
        self.setCentralWidget(self.mainWindowWidget)

        # NOTE: Loading thread- Setting up thread after UI
        # self.comicFileThread = QThread()
        # self.comicFileWorker = ComicFileLoader()
        # # self.logger.info("Moving to thread")
        # self.comicFileWorker.moveToThread(self.comicFileThread)
        # # self.logger.info("Going to run thread")

        # # This thread startup is needlessly complicated
        # self.comicFileWorker.addNew.connect(self.loadComicFileHandler)
        # self.comicFileThread.started.connect(partial(self.comicFileWorker.run, self)) # need to send the worker a reference
        # # Quit thread when worker completed
        # self.comicFileWorker.finished.connect(self.finishedComicFileHandler)
        # self.comicFileThread.finished.connect(self.finishedComicFileHandler)
        
        # Delete later on both worker and thread when complete

        # self.comicFileThread.start()
        # self.logger.info("Started loading thread")

        self.DB_Manager = DB_Manager

        comicFileGetThread = ComicFileCreator(self.DB_Manager, example_comics_dir)
        comicFileGetThread.signals.finishedThread.connect(self.startGenerateComic)
        QThreadPool.globalInstance().start(comicFileGetThread) # should get auto deleted
        self.logger.info("Started runnable loading thread")

        self.imageLoadQueue = Queue()
        self.imageReqCallbackFns = {}
        self.req_id = 0

        self.pageLoadThread = ComicFileImageLoader(self.DB_Manager, self.imageLoadQueue)
        self.pageLoadThread.setAutoDelete(False)
        self.pageLoadThread.signals.loadedPage.connect(self.resolvePageLoad)
        QThreadPool.globalInstance().start(self.pageLoadThread) # start daemon thread
    
    def resolvePageLoad(self, req_id):
        "Handler for page loading"
        # Find the callbackFn from the list of requests

        # return
        callbackFn, comic_id, page_idx = self.imageReqCallbackFns[req_id]
        del self.imageReqCallbackFns[req_id]
        self.logger.debug(f"Resolving request {req_id} for page load {page_idx}/{comic_id} on mainThread")
        callbackFn()
        self.libContainerWidget.update()
        # QApplication.processEvents()
        # self.logger.info(f"Completed callback fn")

    def schedulePageLoad(self, comicReadable:ComicReadable, page_idx:int, callbackFn):
        """
        If page in cache, call func immediately with page.
        If page not in cache, load page via thread and then callback
        """

        if not comicReadable.hasPage(page_idx):
            self.req_id = self.req_id + 1 % 99999999 # Cycle between this numbers
            self.imageReqCallbackFns[self.req_id] = (callbackFn, comicReadable.id, page_idx) # TODO: Put this into a class so it doesn't suck
            self.imageLoadQueue.put((self.req_id, *comicReadable.mapToComicFileAndFileIdx(page_idx)))
            self.logger.debug(f"Schedule req {self.req_id} page load {page_idx} for comic {comicReadable}")
        else:
            callbackFn()

    def startGenerateComic(self):
        "After comicFiles has been loaded, start thread to create comicObjs"

        self.logger.info("Finished loading comicFiles")
        comicMakeThread = ComicIngester(self.DB_Manager)
        comicMakeThread.signals.finishedThread.connect(self.comicsMade)
        QThreadPool.globalInstance().start(comicMakeThread)
        self.logger.info("Started comic maker files")

    def comicsMade(self):
        "Resolve comicReadables have been added"
        self.logger.info(f"Finished loading and generating {len(self.DB_Manager.comicFileSet)} comics")
        
        for comic in self.DB_Manager.comicObjList:
            comicPanel:ComicPanel = ComicPanel(comic)
            self.schedulePageLoad(comic, 0, partial(comicPanel.showImage, 0))
            panel_row_span = 1
            QApplication.processEvents() # This one prob unnecessary
            self.libraryGridLayout.addWidget(comicPanel, *self.placeCell(panel_row_span), 1, panel_row_span)
            QApplication.processEvents()
            self.libContainerWidget.update()

        self.libContainerWidget.update()

        intrlWidget, scrollAreaWidget = self.libContainerWidget, self.libraryScrollArea
        intrl_width = scrollAreaWidget.width()
        intrlWidget.resize(intrl_width, intrlWidget.height())
        self.logger.info(f"Finished adding all comicPanels and resizing")
        # Outputting the indexes for testing
        self.logger.debug(f"{self.DB_Manager.bookByArtist}")

    def closeTabHandler(self):
        self.logger.debug("Close tab triggered")
        t_idx = self.centerTabWidget.currentIndex()
        tabWidget = self.centerTabWidget.currentWidget()
        self.centerTabWidget.removeTab(t_idx)
        tabWidget.destroy() # destroys all aspects of the widget
        #TODO: Do details cleanup via overriding

    def loadComicFileHandler(self, comic_obj:ComicFile, comic_qimg:QImage):
        "Add panel whenever a comicFile is loaded"
        # print(f"Loaded {comic_obj.filename} {comic_qimg}")
        # comic_qimg = comic_obj.getPage(0)
        try:
            comic_panel = ComicPanel(comic_obj, comic_qimg, comic_obj.pageCount, comic_obj.filename)
        except Exception as e:
            self.logger.error(f"File {comic_obj.filename} failed to create")
            return
        panel_row_span = 1 if comic_panel.verticalPanel else 2
        # self.logger.debug(f"Count: {self.libraryGridLayout.count()} @ {self.cellCount}")
        self.libraryGridLayout.addWidget(comic_panel, *self.placeCell(panel_row_span), 1, panel_row_span)
        
        self.libContainerWidget.adjustSize()
        intrlWidget, scrollAreaWidget = self.libContainerWidget, self.libraryScrollArea
        intrl_width = scrollAreaWidget.width()
        # if scrollAreaWidget and scrollAreaWidget.verticalScrollBar():
        #     intrl_width -= scrollAreaWidget.verticalScrollBar().width() + 2 # 2 pixels seems to be the sweetspot
        intrlWidget.resize(intrl_width, intrlWidget.height())

    def finishedComicFileHandler(self):
        "Handle thread completion for comicFile entry"
        
        self.timing.startup_ed = datetime.now()
        self.logger.info(f"Startup took {self.timing.startupTime}s, {len(self.comic_objs)} were parsed.")
        self.statusLabel.setText(f"Open {len(self.comic_objs)}")
        self.comicFileThread.terminate()

    # ====================== GUI HANDLERS ========================

    def keyPressEvent(self, event:QKeyEvent):
        "Handle key press events"

        if event.modifiers() & Qt.KeyboardModifier.ControlModifier & Qt.KeyboardModifier.ShiftModifier:
            if event.key() == Qt.Key.Key_Tab:
                self.cycleTabs(False)

        elif event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_Tab:
                self.cycleTabs()

    def openComicFile(self, comicFile):
        "Open this comic in a new tab"
        if comicFile.type == ComicFile.FOLDER:
            temp_comic_name = comicFile.filename
        else:
            temp_comic_name = ".".join(comicFile.filename.split('.')[:-1]) # exclude file extension
        newComicTab = ComicReader( inputSize=self.libraryScrollArea.size(), comicFileList=(comicFile,), title=temp_comic_name, initialPageIdx=0, prefetchAmount=9)
        self.centerTabWidget.addTab(newComicTab, temp_comic_name)

    def cycleTabs(self, forwards=True):
        dir = 1 if forwards else -1
        next_idx = (self.centerTabWidget.currentIndex() + dir) % self.centerTabWidget.count()
        # TODO: Make new toolbar, allow icon to show for closeable
        self.centerTabWidget.setTabVisible(next_idx, True)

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

    def quitApplicationHandler(self):
        "Do Window cleanup"
        self.logger.info("Closing window")
        # NOTE: set debug flag to stop all threads and other stuff
        # self.comicFileThread.terminate()
        self.pageLoadThread.stopThread = True
        # self.logger.info("Waiting thread to quit")
        # self.comic_objs = [] # delete comicfile refs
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

    if '-e' in sys.argv:
        example_comics_dir = hdd_comics

    app = QApplication(sys.argv)
    window = MainWindow()
    app.aboutToQuit.connect(window.quitApplicationHandler)

    window.show()
    logger.info("Application show")

    app.exec()