# UI Modules
# Main window UI

import logging
from typing import List, Dict, Optional
from functools import partial

from PyQt6.QtWidgets import QScrollArea, QVBoxLayout, QWidget, QLabel, QComboBox, \
    QListWidget, QMenu, QPushButton, QFileDialog, QCheckBox, QSizePolicy, QToolButton, \
        QFontComboBox, QFrame, QBoxLayout, QHBoxLayout, QProgressBar
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QFont, QColor, QContextMenuEvent, QIcon, QAction, QPainter, QPen

from data.DatabaseModules import DB_Manager
from data.AppSettings import AppSettings, AppPalette
from dds_utils import getDataFile, is_release
from ui.SearchFilterModule import SearchFilter, SearchFilterDisplayPanel
from util.SearchExpModule import SearchExp


class OutlinedLabel(QLabel):
    """Simple stroked text label for high-visibility badges."""

    def __init__(self, text: str, parent: Optional['QWidget'] = None) -> None:
        super().__init__(text, parent)
        self.fillColor = QColor("#d32323")
        self.outlineColor = QColor("#ffffff")
        self.outlineWidth = 2

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        painter.setFont(self.font())

        text = self.text()
        rect = self.contentsRect()
        flags = int(self.alignment()) | int(Qt.TextFlag.TextSingleLine)

        # Draw a circular stroke around glyphs for a text outline effect.
        painter.setPen(QPen(self.outlineColor))
        for dx in range(-self.outlineWidth, self.outlineWidth + 1):
            for dy in range(-self.outlineWidth, self.outlineWidth + 1):
                if dx == 0 and dy == 0:
                    continue
                if dx * dx + dy * dy <= self.outlineWidth * self.outlineWidth:
                    painter.drawText(rect.translated(dx, dy), flags, text)

        painter.setPen(QPen(self.fillColor))
        painter.drawText(rect, flags, text)


class ReadableLibraryLoadingWidget(QWidget):
    """Shared loading status + progress bar widget for ReadableLibrary views."""

    def __init__(self, statusText: str = "Loading Library...", parent: Optional['QWidget'] = None) -> None:
        super().__init__(parent)
        self._baseStatusText = statusText

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.setLayout(layout)

        self.statusLabel = QLabel(self._baseStatusText)
        self.statusLabel.setStyleSheet("font-weight: 700;")

        self.progressBar = QProgressBar()
        self.progressBar.setTextVisible(True)
        self.progressBar.setFormat("%p%")
        self.progressBar.setMinimum(0)
        self.progressBar.setMaximum(0)
        self.progressBar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid {AppPalette.widgetBG_disabled_color};
                text-align: center;
                background-color: {AppPalette.widgetBG_dark_color};
            }}
            QProgressBar::chunk {{
                background-color: {AppPalette.popup_hover_color};
            }}
        """)

        self.layout().addWidget(self.statusLabel)
        self.layout().addWidget(self.progressBar)

    def setProgress(self, processed: int, queued: int) -> None:
        effectiveQueued = max(0, max(queued, processed))
        effectiveProcessed = min(max(0, processed), effectiveQueued)

        if effectiveQueued <= 0:
            self.statusLabel.setText(self._baseStatusText)
            self.progressBar.setMinimum(0)
            self.progressBar.setMaximum(0)
            self.progressBar.setValue(0)
            return

        self.progressBar.setMinimum(0)
        self.progressBar.setMaximum(effectiveQueued)
        self.progressBar.setValue(effectiveProcessed)
        self.statusLabel.setText(f"{self._baseStatusText} {effectiveProcessed}/{effectiveQueued}")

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

        # Setup buttons
        btn_list = self.CreateButtons()

        self.filterPane = SearchFilterDisplayPanel(filters=[])

        self.comicTotalLabel = QLabel("Total: #") # NOTE: Used for the whole system*
        self.comicTotalLabel.setContentsMargins(10, 0, 0, 10)

        self.debugLabel = OutlinedLabel("⊘ DEBUG")
        self.debugLabel.setContentsMargins(0, 8, 0, 0)
        self.debugLabel.setFont(QFont("Candara", 18, QFont.Weight.Black))
        self.debugLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.debugLabel.setVisible(not is_release())
        
        self.vLayout.addWidget(self.debugLabel, alignment=Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        self.vLayout.addSpacing(20) # NOTE: Might add something (icon) here instead
        for elem in [self.libraryBtn, 
            self.db_viewerBtn, self.optionBtn, self.newComicBtn, self.comicTotalLabel]:
            self.vLayout.addWidget(elem, alignment=Qt.AlignmentFlag.AlignTop)
            
        self.vLayout.addWidget(self.filterPane)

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

    def CreateButtons(self):
        """ Add main buttons """

        font = QFont("Candara", 10, QFont.Weight.Bold)
        btn_list = []

        def makeBtn(name:str, icon:str=None):
            btn = QPushButton(name)
            if icon:
                btn.setIcon(QIcon(str(
                    getDataFile(icon, extra_path="icons").absolute())))
            btn.setFont(font)
            btn.setCursor(Qt.CursorShape.ArrowCursor)
            btn_list.append(btn)
            return btn


        self.libraryBtn = makeBtn('Library', "open-book.png")
        self.db_viewerBtn = makeBtn('DB Manager')
        self.optionBtn = makeBtn('Options', "setting.png")
        # makeBtn('Library', "open-book.png")

        self.newComicBtn = QToolButton()
        self.newComicBtn.setText('Add New...')
        self.newComicBtn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        # self.newComicBtn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.newComicBtn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.newComicBtn.setFont(font)
        self.newComicBtn.setCursor(Qt.CursorShape.ArrowCursor)
        # self.newComicBtn.setFixedWidth(90)
        # self.newComicBtn.setArrowType(Qt.ArrowType.RightArrow)
        # self.newComicBtn.setAutoRaise(False)


        # Create actions for new menu
        self.newMenuPopup = QMenu()
        self.newComicAction = QAction("Comic")
        self.newVolumeAction = QAction("Volume")

        self.newMenuPopup.addActions([self.newComicAction, self.newVolumeAction, 
                                      ])
        self.newComicBtn.setMenu(self.newMenuPopup)
        self.newMenuPopup.setStyleSheet(
            AppPalette.qmenu_stylesheet
        )

        return [self.libraryBtn, self.db_viewerBtn, self.optionBtn, self.newComicBtn]
    

    def CreateStatsBar(self):
        "Create the bar showing the displayed Readables"

        self.comicTotalLabel = QLabel("Total: #") # NOTE: Used for the whole system*

        self.comicTotalStat = DBFilterStat("Total")
        # self.comicTotalLabel.setContentsMargins(10, 0, 0, 10)

class DBFilterStat(QFrame):
    "container for db stats"
    def __init__(self, name):
        self.name = name
        # self.pct:float = None
        # self.amount:str = None

        # self.frame = QFrame()
        self.setLayout(QHBoxLayout())
        self.layout().setContentsMargins(0,0,0,0)
        self.titleLabel = QLabel(name)
        self.amountLbl = QLabel()
        self.pctLbl = QLabel()

        self.layout().addWidget(self.titleLabel)
        self.layout().addWidget(self.amountLbl)
        self.layout().addWidget(self.pctLbl)

    def setStat(self, nom, denom):
        "set amount and percentage"

        self.amountLbl.setText(f"{nom}/{denom}")
        self.pctLbl.setText(f"{nom/denom:.1f}%")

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