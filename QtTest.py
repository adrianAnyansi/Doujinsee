from PyQt6.QtWidgets import QApplication, QWidget, QMainWindow, \
    QPushButton, QGraphicsItem, QLabel, QDockWidget, QMenu, QGridLayout, \
        QVBoxLayout, QTabWidget, QScrollArea, QSizePolicy, QFrame, QStyle
from PyQt6.QtGui import QImage, QPixmap, QAction, QIcon, QKeyEvent
from PyQt6.QtCore import QRect, Qt, pyqtSignal, pyqtSlot

from random import randint
from datetime import datetime

import sys, os
from dds_utils import Image_Formats, getFileExtension
from UIModules import ComicPanel, ComicReader
from DatabaseModules import ComicFile

app = QApplication(sys.argv)

# TODO: Use path objects instead of string concat
dir = r"C:\Users\Tobe\Videos\Doujinsee\cover_pages"
example_comics_dir = r"C:\Users\Tobe\Videos\Doujinsee\example_comics"

# example_comics_dir = r"D:\Torrents"

img_list = os.listdir(dir)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        st = datetime.now()
        self.setWindowTitle("Image Viewer Test")
        # button = QPushButton("Press Me!")
        
        # Left sidebar
        self.leftSideBar = QWidget()
        leftSidebarLayout:QVBoxLayout = QVBoxLayout()
        homeBtn = QPushButton("Home")
        listCollapse = QPushButton("List v")
        statusLabel = QLabel("Open: #")
        leftSidebarLayout.addWidget(homeBtn)
        leftSidebarLayout.addWidget(listCollapse)
        leftSidebarLayout.addWidget(statusLabel)
        
        self.leftSideBar.setLayout(leftSidebarLayout)

        
        ComicPanel.MAIN_WINDOW_REF = self

        # Center panel
        # Generate home/library tab. TODO: Change to flow layout
        self.centerTabWidget = QTabWidget()
        # self.libraryTab = QWidget()
        libraryScrollArea = QScrollArea()
        libraryGridLayout = QGridLayout()

        self.cellCount = 0
        self.columnCount = 5

        # for i in range(1):
        #     for img_filename in img_list:
        #         title = "This is a really long name that is an example of a title that goes too far and should wrap/be cut off"
        #         comic_panel = ComicPanel(img_filename, QImage(f"{dir}\{img_filename}"), randint(4,240), title)
        #         panel_row_span = 1 if comic_panel.verticalPanel else 2
        #         libraryGridLayout.addWidget(comic_panel, *self.placeCell(panel_row_span), 1, panel_row_span)

        for i in range(self.columnCount):
            libraryGridLayout.setColumnStretch(i, 1)

        for i in range(libraryGridLayout.rowCount()):
            libraryGridLayout.setRowStretch(i, 1)

        # Load from comics
        comic_list = os.listdir(example_comics_dir)
        self.comic_objs = []
        for comic_filename in comic_list:
            # print(f"Parsing filename: {comic_filename}")
            comic_obj = ComicFile.GetComicObject(f"{example_comics_dir}\{comic_filename}")
            if comic_obj == None:
                print(f"Filename {comic_filename} was unable to be parsed")
                continue
            self.comic_objs.append(comic_obj)
            comic_qimg =  comic_obj.getPage(0)

            comic_panel = ComicPanel(comic_obj, comic_qimg, comic_obj.pageCount, comic_filename)
            panel_row_span = 1 if comic_panel.verticalPanel else 2
            libraryGridLayout.addWidget(comic_panel, *self.placeCell(panel_row_span), 1, panel_row_span)

        # libraryScrollArea.setGeometry(QRect(0,0,1000,300))
        # libraryScrollArea.setVerticalScrollBar()
        libContainerWidget = QWidget()
        libContainerWidget.setLayout(libraryGridLayout)
        libraryScrollArea.setWidget(libContainerWidget)
        libContainerWidget.setStyleSheet('QWidget { background-color: darkgray }')
        self.centerTabWidget.addTab(libraryScrollArea, "Home")
        
        # label = QLabel("hi")
        # label.setGeometry(QRect(0,0,300,1000))    
        # sndScrollBar = QScrollArea()
        # sndScrollBar.setWidget(label)    
        # # self.centerTabWidget.addTab(sndScrollBar, "Label test")

        ComicTab = ComicReader( (self.comic_objs[0],), "Test Title", 0)
        self.centerTabWidget.addTab(ComicTab, "Comic 1")

        # Right sidebar
        
        # Finalize the layout
        self.mainLayout = QGridLayout()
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

        print(f"Startup took {datetime.now()-st}s, {len(self.comic_objs)} were parsed.")

        self.setMinimumSize(1280, 720)

    # def keyPressEvent(self, event:QKeyEvent):
    #     "Handle key press events"

    #     if event.key() == Qt.Key.Key_Tab:
    #         self.cycleTabs()

    #     elif event.modifiers() & Qt.KeyboardModifier.ControlModifier:
    #         if event.key() == Qt.Key.Key_Tab:
    #             self.cycleTabs(False)

    def comicPanelSelection(self, comicFile):
        "Open this comic in a new tab"
        newComicTab = ComicReader( (comicFile,), "Boring Title", 0)
        self.centerTabWidget.addTab(newComicTab, comicFile.filename)
                

    def cycleTabs(self, forwards=True):
        dir = 1 if forwards else -1
        next_idx = (self.centerTabWidget.currentIndex() + dir) % self.centerTabWidget.count()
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