from PyQt6.QtWidgets import QApplication, QWidget, QMainWindow, \
    QPushButton, QGraphicsItem, QLabel, QDockWidget, QMenu, QGridLayout, \
        QVBoxLayout, QTabWidget, QScrollArea, QSizePolicy, QFrame, QStyle
from PyQt6.QtGui import QImage, QPixmap, QAction, QIcon, QKeyEvent, QResizeEvent, QKeySequence
from PyQt6.QtCore import QRect, Qt, pyqtSignal, pyqtSlot, QObject, QThread

from random import randint
from datetime import datetime

import sys, time
from os import scandir
from functools import partial
from dds_utils import File_Formats, getFileExtension
from UIModules import ComicPanel, ComicReader
from DatabaseModules import ComicFile

app = QApplication(sys.argv)

# TODO: Use path objects instead of string concat
dir = r"C:\Users\Tobe\Videos\Doujinsee\cover_pages"
example_comics_dir = r"C:\Users\Tobe\Videos\Doujinsee\example_comics"

# example_comics_dir = r"D:\Torrents"

# img_list = os.listdir(dir)

class AppTiming(object):
    def __init__(self):
        self.startup_st = None
        self.startup_ed = None

    @property
    def startupTime(self):
        return self.startup_ed - self.startup_st

class ComicFileLoader(QObject):
    addNew = pyqtSignal([ComicFile, QImage])
    finished = pyqtSignal()

    def run(self, mainWindowRef):
        "Load all comicFiles here for now"

        # self.addNew.connect(mainWindowRef.loadComicFileHandler)
        print("Running worker")
        ComicFile.PREFETCH_DEFAULT = 3 # NOTE: Prefetch causes no difference in startup

        for comic_filename in mainWindowRef.comic_list:
            # print(f"Parsing filename: {comic_filename}")
            comic_obj = ComicFile.GetComicObject(f"{example_comics_dir}\{comic_filename}")
            if comic_obj == None:
                print(f"Filename {comic_filename} was unable to be parsed")
                continue
            mainWindowRef.comic_objs.append(comic_obj) # NOTE: Probably an race condition here
            try:
                comic_qimg =  comic_obj.getPage(0, noPrefetch=False) # dont preload for comicPanels

                # comic_panel = ComicPanel(comic_obj, comic_qimg, comic_obj.pageCount, comic_filename)
                # panel_row_span = 1 if comic_panel.verticalPanel else 2
                # self.libraryGridLayout.addWidget(comic_panel, *self.placeCell(panel_row_span), 1, panel_row_span)
            except Exception as e:
                print(f"Error occurred getting the first page of {comic_filename}\n {e}")

            # NOTE: fill buffer before emitting
            time.sleep(0.05) # NOTE: Likely too short but enough to not overload the GUI
            self.addNew.emit(comic_obj, comic_qimg)
        
        print("Worker completed")
        self.finished.emit()
            

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.timing = AppTiming()
        self.timing.startup_st = datetime.now()
        self.setWindowTitle("Doujinsee")

        self.setMinimumSize(1280, 720)
        
        # Left sidebar
        self.leftSideBar = QWidget()
        leftSidebarLayout:QVBoxLayout = QVBoxLayout()
        homeBtn = QPushButton("Home")
        listCollapse = QPushButton("List v")
        self.statusLabel = QLabel("Open: #")
        leftSidebarLayout.addWidget(homeBtn)
        leftSidebarLayout.addWidget(listCollapse)
        leftSidebarLayout.addWidget(self.statusLabel)
        
        self.leftSideBar.setLayout(leftSidebarLayout)

        
        ComicPanel.MAIN_WINDOW_REF = self

        # Center panel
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

        # NOTE: Loading thread
        self.comicFileThread = QThread()
        self.comicFileWorker = ComicFileLoader()
        print("moving to thread")
        self.comicFileWorker.moveToThread(self.comicFileThread)
        print("Going to run thread")

        # This thread startup is needlessly complicated
        self.comicFileWorker.addNew.connect(self.loadComicFileHandler)
        self.comicFileThread.started.connect(partial(self.comicFileWorker.run, self)) # need to send the worker a reference
        # Quit thread when worker completed
        self.comicFileWorker.finished.connect(self.finishedComicFileHandler)
        # self.comicFileThread.finished.connect(self.finishedComicFileHandler)
        # Deletelater on both worker and thread when complete
        self.comicFileThread.start()
        print("Started thread")

        # for comic_filename in comic_list:
        #     # print(f"Parsing filename: {comic_filename}")
        #     comic_obj = ComicFile.GetComicObject(f"{example_comics_dir}\{comic_filename}")
        #     if comic_obj == None:
        #         print(f"Filename {comic_filename} was unable to be parsed")
        #         continue
        #     self.comic_objs.append(comic_obj)
        #     try:
        #         comic_qimg =  comic_obj.getPage(0)

        #         comic_panel = ComicPanel(comic_obj, comic_qimg, comic_obj.pageCount, comic_filename)
        #         panel_row_span = 1 if comic_panel.verticalPanel else 2
        #         self.libraryGridLayout.addWidget(comic_panel, *self.placeCell(panel_row_span), 1, panel_row_span)
        #     except Exception as e:
        #         print(f"Error occurred getting the first page of {comic_filename}")
        #         print(f"{e}")

        # self.libraryScrollArea.setGeometry(QRect(0,0,1000,300))
        # self.libraryScrollArea.setVerticalScrollBar()
        # Grid -> Container -> ScrollArea -> centerTab
        libContainerWidget = QWidget()
        libContainerWidget.setLayout(self.libraryGridLayout)
        self.libraryScrollArea.setWidget(libContainerWidget)
        libContainerWidget.setStyleSheet('QWidget { background-color: darkgray }')
        self.libraryScrollArea.setStyleSheet('QScrollArea { background-color: gray } ')
        self.centerTabWidget.addTab(self.libraryScrollArea, "Home")
        self.centerTabWidget.setStyleSheet('QWidget { background-color: blue }')

        # libContainerWidget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        # parentWidgetSize = self.centerTabWidget.size()
        # print(f"resize to {parentWidgetSize}")
        libContainerWidget.resize(50, 10000) # TODO: Need to force the widget height

        def centralWidgetResizeHandler(resizeEvent:QResizeEvent):
            "Resize handler"
            newSize = resizeEvent.size()
            print(f"centralTab resize @ {newSize}")
            # Go through all the tabs and resize widgets in scrollareas. 
            for idx in range(self.centerTabWidget.count()):
                internalTabWidget = self.centerTabWidget.widget(idx)
                scrollAreaWidget:QScrollArea = None
                if internalTabWidget.inherits("QScrollArea"):
                    scrollAreaWidget = internalTabWidget
                    internalTabWidget = internalTabWidget.widget()

                # NOTE: Put margin on right side
                # If h larger than scrollarea.height, use width - verticalScroll
                intrl_width = scrollAreaWidget.width()
                if scrollAreaWidget and internalTabWidget.height() > scrollAreaWidget.height():
                    intrl_width -= scrollAreaWidget.verticalScrollBar().width() + 2 # 2 pixels seems to be the sweetspot
                internalTabWidget.resize(intrl_width, internalTabWidget.height())

        self.centerTabWidget.resizeEvent = centralWidgetResizeHandler

        # NOTE: Action needs to be added to self OTHERWISE it destroys itself or something
        # Had the same issue with QThread
        self.closeTabAction = QAction("Close")
        self.closeTabAction.setShortcuts([QKeySequence('Ctrl+W'), QKeySequence.StandardKey.Cancel, Qt.Key.Key_N])
        # self.closeTabAction.setShortcut(Qt.Key.Key_N)
        self.closeTabAction.triggered.connect(self.closeTabHandler)
        self.centerTabWidget.addAction(self.closeTabAction)
        self.addAction(self.closeTabAction)
        self.centerTabWidget.widget(0).addAction(self.closeTabAction)

        # Right sidebar
        # TODO: Add details bar in a drawer here

        
        # Finalize the layout
        self.mainLayout = QGridLayout() # NOTE: This should be vertical
        self.mainLayout.addWidget(self.leftSideBar, 0, 0)
        self.mainLayout.addWidget(self.centerTabWidget, 0, 1)

        # Set the central widget of the Window.
        self.mainWindowWidget = QWidget()
        self.mainWindowWidget.setLayout(self.mainLayout)
        self.setCentralWidget(self.mainWindowWidget)

        # nextImageAction = QAction("next", self)
        # nextImageAction.triggered.connect(self.changeImage)
        # filemenu = self.menuBar().addMenu("Actions")
        # filemenu.addAction(nextImageAction)
        # filemenu.exec()
        # self.addDockWidget()

        # time.sleep(10)

    def closeTabHandler(self):
        print("Close tab triggered")
        t_idx = self.centerTabWidget.currentIndex()
        tabWidget = self.centerTabWidget.currentWidget()
        self.centerTabWidget.removeTab(t_idx)
        tabWidget.destroy() # destroys all aspects of the widget
        #TODO: Do details cleanup via overriding

    def loadComicFileHandler(self, comic_obj, comic_qimg):
        "Add panel whenever a comicFile is loaded"
        # print(f"Loaded {comic_obj.filename} {comic_qimg}")
        # comic_qimg = comic_obj.getPage(0)
        comic_panel = ComicPanel(comic_obj, comic_qimg, comic_obj.pageCount, comic_obj.filename)
        panel_row_span = 1 if comic_panel.verticalPanel else 2
        print(f"Count: {self.libraryGridLayout.count()} @ {self.cellCount}")
        self.libraryGridLayout.addWidget(comic_panel, *self.placeCell(panel_row_span), 1, panel_row_span)
        self.libraryGridLayout.update()
        # self.libraryScrollArea.widget().update()
        self.libraryScrollArea.update()

    def finishedComicFileHandler(self):
        "Handle thread completetion for comicFile entry"
        
        self.timing.startup_ed = datetime.now()
        print(f"Startup took {self.timing.startupTime}s, {len(self.comic_objs)} were parsed.")
        self.statusLabel.setText(f"Open {len(self.comic_objs)}")
        self.comicFileThread.terminate()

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
        newComicTab = ComicReader( (comicFile,), temp_comic_name, 0)
        self.centerTabWidget.addTab(newComicTab, temp_comic_name)
                

    def cycleTabs(self, forwards=True):
        dir = 1 if forwards else -1
        next_idx = (self.centerTabWidget.currentIndex() + dir) % self.centerTabWidget.count()
        # NOTE: Have to manually set closeable for each
        # self.centerTabWidget.currentWidget().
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

window = MainWindow()
window.show()

app.exec()