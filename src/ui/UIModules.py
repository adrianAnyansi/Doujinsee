# UI Modules
# Main window UI

import logging
from typing import List, Dict, Optional
from functools import partial

from PyQt6.QtWidgets import QScrollArea, QVBoxLayout, QWidget, QLabel, QComboBox, \
    QListWidget, QMenu, QPushButton, QFileDialog, QCheckBox, QSizePolicy, QToolButton, \
        QFontComboBox, QFrame
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QFont, QColor, QContextMenuEvent, QIcon, QAction

from data.DatabaseModules import DB_Manager
from data.AppSettings import AppSettings, AppPalette
from dds_utils import getDataFile


class MainSideBar(QFrame):
    """
    Main Left Side bar for the Doujinsee program
    Some buttons/widgets maybe hidden
    """

    WIDTH = 110

    def __init__(self, parent: Optional['QWidget'] = None) -> None:
        super().__init__(parent)

        self.vLayout:QVBoxLayout = QVBoxLayout()
        self.setStyleSheet("""
            QWidget {
                background-color: %(bg_color)s; 
                color: %(font_color)s;
                font-family: %(font)s;
            }
            QPushButton, QToolButton {
                border: 0px;
                padding: 4px;
                font-size: 14px;
            }
            QPushButton:disabled, QToolButton:disabled {
                background-color: %(disabled)s;
                color: %(disabled_color)s;
            }
            QPushButton:hover, QToolButton:hover {
                background-color: %(hover)s;
            }
            QPushButton:pressed, QToolButton:pressed {
                background-color: %(pressed)s;
            }
        """ % {
            "font": AppPalette.font_name,
            "disabled": AppPalette.widgetBG_disabled_color,
            "disabled_color": AppPalette.font_disabled_color,
            "hover": AppPalette.widgetBG_hover_color,
            "font_color": AppPalette.font_color,
            "bg_color": AppPalette.widgetBG_dark_color,
            "pressed": AppPalette.widgetBG_pressed_color
        })

        self.setFixedWidth(MainSideBar.WIDTH)
        self.setContentsMargins(0,0,0,0)
        self.vLayout.setSpacing(10)
        self.vLayout.setContentsMargins(10,0,10,0)

        font = QFont("Candara", 10, QFont.Weight.Bold)

        self.libraryBtn = QPushButton("Library")
        self.libraryBtn.setIcon(QIcon(str(getDataFile("open-book.png", extra_path="icons").absolute())))
        self.libraryBtn.setFont(font)
        # self.libraryBtn.setFlat(True)
        # self.libraryBtn.clicked.connect(self.openLibraryTab)

        self.shelfBtn = QPushButton("Shelves")
        self.shelfBtn.setIcon(QIcon(str(getDataFile("books.png", extra_path="icons").absolute())))
        self.shelfBtn.setDisabled(True) # NOTE: Disabled until Shelves become a thing
        # self.shelfBtn.setFlat(True)
        # TODO: This should be a collapseable widget

        self.db_viewerBtn = QPushButton("DB Manager")
        # self.db_viewerBtn.setIcon(QIcon(str(getDataFile("books.png", extra_path="icons").absolute())))
        # self.db_viewerBtn.setFlat(True)
        # self.db_viewerBtn.clicked.connect(partial(self.addTabToMain, tabClass=DatabaseView, tabName="Database"))

        self.optionBtn = QPushButton("Options")
        self.optionBtn.setIcon(QIcon(str(getDataFile("setting.png", extra_path="icons").absolute())))
        # self.optionBtn.setFlat(True)
        # self.optionBtn.clicked.connect(partial(self.addTabToMain, tabClass=OptionsTab, tabName="Options"))

        self.newComicBtn = QToolButton()
        self.newComicBtn.setText('Add New...')
        self.newComicBtn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        # self.newComicBtn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.newComicBtn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        # self.newComicBtn.setFixedWidth(90)
        # self.newComicBtn.setArrowType(Qt.ArrowType.RightArrow)
        # self.newComicBtn.setAutoRaise(False)

        for btn in [self.libraryBtn, self.db_viewerBtn, self.optionBtn, self.newComicBtn]:
            btn.setFont(font)
            btn.setCursor(Qt.CursorShape.ArrowCursor)
        
        
        self.newMenuPopup = QMenu()
        self.newComicAction = QAction("Comic")
        self.newVolumeAction = QAction("Volume")
        self.newShelfAction = QAction("Shelf")
        

        self.newMenuPopup.addActions([self.newComicAction, self.newVolumeAction, self.newShelfAction])
        self.newComicBtn.setMenu(self.newMenuPopup)
        self.newMenuPopup.setStyleSheet(
            AppPalette.qmenu_stylesheet
        )

        self.comicTotalLabel = QLabel("Total: #") # NOTE: Used for the whole system*
        self.comicTotalLabel.setContentsMargins(10, 0, 0, 10)
        
        self.vLayout.addSpacing(20) # NOTE: Might add something (icon) here instead
        for elem in [self.libraryBtn, self.shelfBtn, 
            self.db_viewerBtn, self.optionBtn, self.newComicBtn, self.comicTotalLabel]:
            self.vLayout.addWidget(elem, alignment=Qt.AlignmentFlag.AlignTop)

        # Add space between sections
        self.vLayout.addStretch(1)
        # self.leftSidebarLayout.setSpacing(20)
        
        # TabPanel section
        self.tabPanel = QFrame()
        self.tabPanel.setObjectName("sidebarTabPanel")
        self.tabPanel.setStyleSheet("""
            QFrame#sidebarTabPanel {
                background-color: %(bg_color)s;
                border-top: 1px solid lightgray;
            }
        """ % {"bg_color": AppPalette.widgetBG_dark_color})
        # self.tabPanel.setContentsMargins(0,0,0,0)
        
        self.vLayout.addWidget(self.tabPanel, 0)
        self.setLayout(self.vLayout)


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