# UI Data View
# Contains UI for maintaining data (will be split)
# Attempting to split up UI views as UIModules is nearing too many lines

from random import randint
import logging
from typing import List, Dict, Optional, Union, Set

from PyQt6.QtWidgets import QScrollArea, QWidget, QVBoxLayout, QLabel, \
    QTableView, QTableWidget, QListWidget, QListView, QListWidgetItem, \
        QTableWidgetItem, QHeaderView, QMenu, QPushButton, QCheckBox, QFrame, \
        QTreeWidget, QTreeWidgetItem, QSizePolicy, QTextEdit, QDialog, QSpinBox, \
            QComboBox, QHBoxLayout, QToolButton
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QMargins, QModelIndex, QSortFilterProxyModel
from PyQt6.QtGui import QContextMenuEvent, QAction, QMouseEvent, QResizeEvent, QColorConstants, \
        QBrush, QColor, QKeyEvent, QShortcut, QPalette, QIcon

from data.DatabaseModules import DB_Manager, DB_Map
from data.ComicFileSystem import ComicFile
from data.ReadableModule import Comic, Volume
from dds_utils import bytesToUnits, boolDipole, GLOBAL_REF_OBJECT, getDataFile
from functools import partial
from data.AppSettings import AppPalette
from ui.UIWidgets import TransparentScrollBar, SettingsProperty, QCustomTextEdit, SuggestionWidget


class CollapsableWidget(QFrame):

    collapseStateChanged:pyqtSignal = pyqtSignal(bool) # Emit when collapse state changed. bool is current collapse state

    def __init__(self, header:QWidget, content:QWidget, collapsed:bool=False,
        parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.collapsed:bool = collapsed
        self.header:QWidget = header
        self.content:QWidget = content
        self.setStyleSheet("""
            background-color: purple;
        """)
        # self.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Preferred)
        
        self.logger = logging.getLogger('CollapseableWidget')

        self.vblayout:QVBoxLayout = QVBoxLayout()
        self.setLayout(self.vblayout)
        if header:
            self.vblayout.addWidget(header, 0, Qt.AlignmentFlag.AlignTop)
        
        if content:
            self.vblayout.addWidget(content, 1)

        
        self.header.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Maximum)
        # self.content.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Expanding)
        
        self.setContentsMargins(0,0,0,0)
        # self.setLineWidth(0)
        self.setFrameStyle(QFrame.Shape.NoFrame)
        self.layout().setSpacing(0)
        self.layout().setContentsMargins(0,0,0,0)
        
        header.mousePressEvent = self.collapseContent
        self.collapseContent(None, True)

    def collapseContent(self, m0:QMouseEvent, suppressFlip:bool=False):
        "Collapse content when header is clicked"
        
        if not suppressFlip:
            self.collapsed = not self.collapsed

        header_sh:QSize = self.header.sizeHint()
        content_sh:QSize = self.content.sizeHint()
        self_margin:int = self.contentsMargins().top() + self.contentsMargins().bottom()
        if (self.collapsed):
            self.content.setMaximumHeight(0)
            self.setFixedHeight(header_sh.height()+self_margin)
        else:
            self.content.setMaximumHeight(content_sh.height())
            self.setFixedHeight(header_sh.height() + content_sh.height())
        
        self.collapseStateChanged.emit(self.collapsed)

    def resizeEvent(self, a0: QResizeEvent) -> None:
        self.logger.debug(f"resize {a0.oldSize()} -> {a0.size()}")
        return super().resizeEvent(a0)

    def sizeHint(self) -> QSize:
        if self.collapsed:
            return self.header.sizeHint().grownBy(QMargins(*self.vblayout.getContentsMargins()))
        else:
            return super().sizeHint()

class DatabaseView(QFrame):
    # Class for showing all Files within the database with a collapsable format

    # TODO: Use TableView instead of this complicated model thingy
    
    FAKE_CHECKBOX_CONSTANTS = ["", "❌"] # TODO: Use icons
    CHECKBOX_CONSTANTS = [Qt.CheckState.Unchecked, Qt.CheckState.Checked]

    TABLE_STRETCH = 1_000

    def __init__(self, parent:Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.DB_MAP:DB_Map = DB_Manager.buildDBMap()

        # TODO: Connect and disconnect from _itrnAutoSaveSgl 

        self.vLayout = QVBoxLayout()
        self.logger = logging.getLogger('DatabaseView')

        self.vLayout.setSpacing(0)

        # TODO: Mute background colors
        self.setStyleSheet(f"""
            QTableWidget {{
                background-color: {AppPalette.widgetBG_color};
                color: white;
                alternate-background-color: {AppPalette.widgetBG_alt_color};
            }}
            {AppPalette.qmenu_stylesheet}
            
            QHeaderView::section {{
                border-top: 0px solid 4181C0;
                border-bottom: 1px solid 4181C0;
                border-right: 1px solid 4181C0;
                background: #461469;
                color: white;
            }}
            QTableCornerButton::section {{
                background-color: #461469;
            }}
        """)
        
        # ComicFile Header+table
        self.CF_Header:QLabel = QLabel(f"ComicFile [{len(self.DB_MAP.CF_Comic)}]")
        self.CFTableWidget:QTableWidget = QTableWidget(0, 7, parent=None)
        # self.CFTableWidget.setVerticalScrollBar(TransparentScrollBar(autoHide=False))
        
        # Comic Header+table
        self.Comic_Header:QLabel = QLabel(f"Comic [{len(self.DB_MAP.comic_CF)}]")
        self.ComicTableWidget:QTableWidget = QTableWidget(0, 4, parent=None)
        # self.ComicTableWidget.setVerticalScrollBar(TransparentScrollBar(autoHide=False))
        
        # Volume Header+Table
        self.Volume_Header:QLabel = QLabel(f"Volume [{len(self.DB_MAP.volume_Comic)}]")
        self.VolumeTableWidget:QTableWidget = QTableWidget(0, 3, parent=None)

        # Setup search bar
        self.setupSearchBar()
        
        # Setup multiple header/tables
        self.setupComicFileUI()
        self.resetComicFileTable()
        self.vLayout.addSpacing(20)

        self.setupComicTableUI()
        self.resetComicTable()
        self.vLayout.addSpacing(20)

        self.setupVolumeTableUI()
        self.resetVolumeTable()

        # TODO: Add stretch and then only enable it when its done
        self.vLayout.addStretch(1)

        # Link the headers & tables
        self.links = {
            self.CF_Header: self.CFTableWidget,
            self.Comic_Header: self.ComicTableWidget
            # TODO: Add volume
        }

        # TODO: Custom sort
        # self.sortModel = QSortFilterProxyModel(self)

        # self.vLayout.addWidget(self.comicFileCollapsable, 1)
        # self.vLayout.addWidget(self.comicCollapsable, 1)
        # self.vLayout.addWidget(QLabel('text'), 1, Qt.AlignmentFlag.AlignTop)
        # self.vLayout.addWidget(self.volumeCollapsable)

        self.setLayout(self.vLayout)
        # self.containWidget.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Ignored)
        # self.setWidgetResizable(True)
        # self.containWidget.setFixedHeight(100_000)
        # self.setWidget(self.containWidget)

    # def resizeEvent(self, a0: QResizeEvent) -> None:
    #     "help"
    #     # print(f"resize {a0.size()} cfc {self.comicFileCollapsable.size()} c {self.comicCollapsable.size()}")
    #     # self.setFixedWidth(a0.size().width())
    #     # return super().resizeEvent(a0)

    def setupSearchBar(self):
        """
        Setup the search bar for database filtering
        """

        self.searchContainer = QWidget()
        self.searchContainer.setLayout(QHBoxLayout())

        self.searchLabel = QLabel('Search?')
        self.searchLabel.setStyleSheet("""
            color:white; font-size:20px;
        """)
        self.searchInput = QCustomTextEdit(None, singleLine=True)
        self.searchInput.setStyleSheet("""
            color:white; background: purple;
        """)

        self.searchContainer.layout().addWidget(self.searchLabel)
        self.searchContainer.layout().addWidget(self.searchInput)

        self.vLayout.addWidget(self.searchContainer)


        self.searchInput.textChanged.connect(self.filterDB)
        
    def filterDB(self):
        """
        Filter text in the string
        """
        search_txt:str = self.searchInput.toPlainText()

        def searchTextInTable(search_txt:str, tblWidget:QTableWidget, validColumns:List[int]=[]):
            for row_idx in range(tblWidget.rowCount()):
                hideRowFlag:bool = True
                for col_idx in range(tblWidget.columnCount()):
                    if not validColumns or col_idx in validColumns:
                        cellText:str = tblWidget.item(row_idx, col_idx).text()
                        cellText = cellText.lower() # TODO: Other stripping/sorting
                        hideRowFlag &= not (search_txt in cellText)
                        if not hideRowFlag: # Cant go from false -> true
                            break
                tblWidget.setRowHidden(row_idx, hideRowFlag)

        if search_txt == "":
            for row_idx in range(self.CFTableWidget.rowCount()):
                self.CFTableWidget.showRow(row_idx)
            for row_idx in range(self.ComicTableWidget.rowCount()):
                self.ComicTableWidget.showRow(row_idx)
            for row_idx in range(self.VolumeTableWidget.rowCount()):
                self.VolumeTableWidget.showRow(row_idx)
            # TODO Add status
        else:
            searchTextInTable(search_txt, self.CFTableWidget)
            searchTextInTable(search_txt, self.ComicTableWidget)
            searchTextInTable(search_txt, self.VolumeTableWidget)

    def collapseContent(self, m0:QMouseEvent, header:QWidget):
        "Header has been clicked, collapse content"

        content = self.links.get(header)
        if content:
            currBool = not content.isVisible()
            content.setVisible(currBool)
            # if currBool: # if opened, collapse all others
            #     for r_header in self.links:
            #         if r_header != header:
            #             self.links[r_header].setVisible(False)
        # get widget, widget -> dict, toggle widget visibilty
        # set the other widgets to collapsed
        pass

    def setupBaseTableSettings(self, tableWidget:QTableWidget):
        "Setup settings"

        tableWidget.setAlternatingRowColors(True)
        # tableWidget.setSortingEnabled(True)
        # tableWidget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        
        # for idx in range(1, tableWidget.horizontalHeader().count()):
        #     tableWidget.horizontalHeader().setSectionResizeMode(idx, QHeaderView.ResizeMode.ResizeToContents)

        tableWidget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        tableWidget.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        tableWidget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tableWidget.contextMenuEvent = partial(self.tableContextMenuEvent, tableWidget=tableWidget)

    def tableContextMenuEvent(self, a0: QContextMenuEvent, tableWidget:QTableWidget) -> None:
        
        # item = tableWidget.itemAt(a0.pos())
        # row_idx:int = item.row()
        db_obj = tableWidget.item(tableWidget.rowAt(a0.pos().y()), 0).data(Qt.ItemDataRole.UserRole)
        # self.logger.info(f'Got {item}')

        menu = QMenu("ctxMenu", self)
        deleteAction = QAction("Delete...")
        menu.addAction(deleteAction)
        # item
        deleteAction.triggered.connect(partial(
            self.createDeleteDialog, deleteObj=db_obj))
        # menu.addAction(QAction("Delete 2"))
        # menu.actions()[1].triggered.connect(lambda x: 'n')

        menu.exec(a0.globalPos())

    def setupComicFileUI(self):
        "Setup the ComicFile Table UI "

        # TODO: Need to calculate the ComicFile directory list & info? (if exists)
        # self.comicFileCollapsable = QFrame()
        # self.CFTableWidget = QTableWidget(0, 7, parent=None)
        self.CF_Header.setStyleSheet("""
            background-color: lightgreen;
            font-size: 20px;
            padding: 0.1em 0.5em;

            """)

        self.vLayout.addWidget(self.CF_Header, 0, Qt.AlignmentFlag.AlignTop)
        self.vLayout.addWidget(self.CFTableWidget, DatabaseView.TABLE_STRETCH)
        self.CF_Header.mousePressEvent = partial(self.collapseContent, header=self.CF_Header)
        
        # self.comicFileCollapsable = CollapsableWidget(QLabel(f"ComicFile [{len(self.DB_MAP.CF_Comic)}]"),
        #     self.CFTableWidget, parent=self)

        self.CFTableWidget.setHorizontalHeaderLabels(
            ['Filename', "Path", "Page Count", "Type", "Size (bytes)", "Missing", "Comics"])
        self.setupBaseTableSettings(self.CFTableWidget)

    def resetComicFileTable(self):
        "Reset comicFile"
        # Columns
        # Filename
        # FilePath
        # PageCount - if calculated
        # Type - (folder,zip,etc)
        # Byte Size : Note 
        # Missing - is file on disk missing
        # ComicLink- how many links to comics
        self.CFTableWidget.clearContents()
        # self.CFTableWidget.setSortingEnabled(False)
        self.disableTableStuff(self.CFTableWidget)

        start_row_count = self.CFTableWidget.rowCount()
        self.CFTableWidget.setColumnCount(7)
        self.CFTableWidget.setRowCount(len(self.DB_MAP.CF_Comic))

        for row_idx, comicFile in enumerate(self.DB_MAP.CF_Comic):
            # added = False
            
            #     added = True
            #     for col_idx in range(self.CFTableWidget.columnCount()):
            #         self.CFTableWidget.setItem(row_idx, col_idx, QTableWidgetItem())
            # FIXME: Must keep track of CF pageCount or calculate it before building

            if not self.CFTableWidget.item(row_idx, 0):
                nameWgt:QTableWidgetItem = QTableWidgetItem(comicFile.filename)
                nameWgt.setData(Qt.ItemDataRole.UserRole, comicFile)
                nameWgt.setToolTip(comicFile.filename)
                self.CFTableWidget.setItem(row_idx, 0, nameWgt)
                self.CFTableWidget.setItem(row_idx, 1, QTableWidgetItem(str(comicFile.filepath.parent)))
                self.CFTableWidget.item(row_idx, 1).setToolTip(str(comicFile.filepath.parent))
                self.CFTableWidget.setItem(row_idx, 2, QTableWidgetItem(str(comicFile.pageCount)))
                self.CFTableWidget.setItem(row_idx, 3, QTableWidgetItem(comicFile.type))
                self.CFTableWidget.setItem(row_idx, 4, QTableWidgetItem(bytesToUnits(comicFile.byteSize)))
                # TODO: Implement a QSortFilerProxyModel (way more complicated)
                # self.CFTableWidget.item(row_idx, 4).setData(comicFile.byteSize, Qt.ItemDataRole.InitialSortOrderRole)
                missingTWI = QTableWidgetItem(DatabaseView.FAKE_CHECKBOX_CONSTANTS[boolDipole(comicFile.missing)])
                self.CFTableWidget.setItem(row_idx, 5, missingTWI)
                self.CFTableWidget.setItem(row_idx, 6, QTableWidgetItem(str(len(self.DB_MAP.CF_Comic[comicFile]))))
            else:
                nameItem = self.CFTableWidget.item(row_idx-1, 0)
                nameItem.setText(comicFile.filename)
                nameItem.setData(Qt.ItemDataRole.UserRole, comicFile)
                nameItem.setToolTip(comicFile.filename)
                self.CFTableWidget.item(row_idx, 1).setText(str(comicFile.filepath.parent))
                self.CFTableWidget.item(row_idx, 2).setText(str(comicFile.pageCount))
                self.CFTableWidget.item(row_idx, 3).setText(comicFile.type)
                self.CFTableWidget.item(row_idx, 4).setText(bytesToUnits(comicFile.byteSize))
                # self.CFTableWidget.item(row_idx, 4).setData(comicFile.byteSize, Qt.ItemDataRole.InitialSortOrderRole)
                self.CFTableWidget.item(row_idx, 5).setText(DatabaseView.FAKE_CHECKBOX_CONSTANTS[boolDipole(comicFile.missing)])
                self.CFTableWidget.item(row_idx, 6).setText(str(len(self.DB_MAP.CF_Comic[comicFile])))
        
        self.enableTableStuff(self.CFTableWidget)

    # ==========

    def setupComicTableUI(self):
        "Setup the Comic Table & Header"

        # self.comicCollapsable = CollapsableWidget(QLabel(f"Comic [{len(self.DB_MAP.comic_CF)}]"),
        #     self.ComicTableWidget)
        self.Comic_Header.setStyleSheet("""
            background-color: lightblue;
            font-size: 20px;
            padding: 0.1em 0.5em;
            """
        )
        
        self.vLayout.addWidget(self.Comic_Header, 0, Qt.AlignmentFlag.AlignTop)
        self.vLayout.addWidget(self.ComicTableWidget, DatabaseView.TABLE_STRETCH)
        self.Comic_Header.mousePressEvent = partial(self.collapseContent, header=self.Comic_Header)

        self.ComicTableWidget.setHorizontalHeaderLabels(
            ['Title', "PageCount", "ComicLink", "DownloadDate"])
        self.setupBaseTableSettings(self.ComicTableWidget)

    def resetComicTable(self):
        "Reset Comic Table"

        self.ComicTableWidget.clearContents()
        # self.ComicTableWidget.setSortingEnabled(False)
        self.disableTableStuff(self.ComicTableWidget)
        self.ComicTableWidget.setRowCount(len(self.DB_MAP.comic_CF))

        for row_idx, comic in enumerate(self.DB_MAP.comic_CF):
            nameWgt:QTableWidgetItem = QTableWidgetItem(comic.details.title)
            nameWgt.setData(Qt.ItemDataRole.UserRole, comic)
            nameWgt.setToolTip(comic.details.title) # TODO: Show comicfile filename
            self.ComicTableWidget.setItem(row_idx, 0, nameWgt)
            self.ComicTableWidget.setItem(row_idx, 1, QTableWidgetItem(str(comic.pageCount)))
            self.ComicTableWidget.setItem(row_idx, 2, QTableWidgetItem(DatabaseView.FAKE_CHECKBOX_CONSTANTS[boolDipole(comic.orphaned)]))
            self.ComicTableWidget.setItem(row_idx, 3, QTableWidgetItem(comic.downloadDate.isoformat()))
    
        self.enableTableStuff(self.ComicTableWidget)
    
    def setupVolumeTableUI(self):
        "Setup the Volume Table & Header"
        self.Volume_Header.setStyleSheet("""
            background-color: pink;
            font-size: 20px;        
            padding: 0.1em 0.5em;
        """)
        self.vLayout.addWidget(self.Volume_Header, 0, Qt.AlignmentFlag.AlignTop)
        self.vLayout.addWidget(self.VolumeTableWidget, DatabaseView.TABLE_STRETCH)
        self.Volume_Header.mousePressEvent = partial(self.collapseContent, header=self.Volume_Header)
        self.VolumeTableWidget.setHorizontalHeaderLabels(
            ['Title', "Num of Content", "Page Count"])
        self.setupBaseTableSettings(self.VolumeTableWidget)

    def resetVolumeTable(self):
        "Reset content in Volume Table"

        self.VolumeTableWidget.clearContents()
        # self.VolumeTableWidget.setSortingEnabled(False)
        self.disableTableStuff(self.VolumeTableWidget)
        self.VolumeTableWidget.setRowCount(len(self.DB_MAP.volume_Comic))

        for row_idx, volume in enumerate(self.DB_MAP.volume_Comic):
            nameWgt:QTableWidgetItem = QTableWidgetItem(volume.details.title)
            nameWgt.setData(Qt.ItemDataRole.UserRole, volume)
            nameWgt.setToolTip(volume.details.title) # TODO: Show comicfile filename
            self.VolumeTableWidget.setItem(row_idx, 0, nameWgt)
            self.VolumeTableWidget.setItem(row_idx, 1, QTableWidgetItem(str(len(volume.contentList))))
            self.VolumeTableWidget.setItem(row_idx, 2, QTableWidgetItem(str(volume.pageCount)))
    
        self.enableTableStuff(self.VolumeTableWidget)


    def createDeleteDialog(self, deleteObj):
        "Create a delete dialog for the object"

        self.deleteDialog = DeleteDialog(deleteObj, self.DB_MAP, parent=self)
        self.logger.info("Opened the deleted object dialog")

        self.deleteDialog.show()
        self.deleteDialog.move(0,0)
        
        # This widget doesn't resize normally
        self.deleteDialog.setFixedSize(self.deleteDialog.sizeHint())


    def resetTables(self):
        "Called when delete dialog is about to be closed"

        self.DB_MAP = DB_Manager.buildDBMap() # rebuild the db_map

        self.resetComicFileTable()
        self.resetComicTable()
        self.resetVolumeTable()

    def disableTableStuff(self, tableWidget:QTableWidget):

        tableWidget.blockSignals(True)
        tableWidget.setSortingEnabled(False)
        tableWidget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        
        for idx in range(1, tableWidget.horizontalHeader().count()):
            tableWidget.horizontalHeader().setSectionResizeMode(idx, QHeaderView.ResizeMode.Interactive)
        
    def enableTableStuff(self, tableWidget:QTableWidget):

        tableWidget.setSortingEnabled(True)
        tableWidget.blockSignals(False)
        tableWidget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        
        for idx in range(1, tableWidget.horizontalHeader().count()):
            tableWidget.horizontalHeader().setSectionResizeMode(idx, QHeaderView.ResizeMode.ResizeToContents)

class DeleteDialog(QFrame):
    """
    Show a dialog that allows deletion of multiple aspects of the DB
    """

    def __init__(self, deleteDB_obj: Union[ComicFile, Comic, Volume], db_map:DB_Map,
        parent: Optional['QWidget'] = None, flags: Qt.WindowType = Qt.WindowType.Widget) -> None:
        
        super().__init__(parent, flags)

        self.setStyleSheet(f"""
            background-color: {AppPalette.popup_bg_color};
            font-weight: bold;
        """)

        # Add multiple checkboxes depending on the type of item
        # TODO: Just use the class instead of String
        self.type = "ComicFile"
        if (isinstance(deleteDB_obj, Comic)):
            self.type = "Comic"
        elif (isinstance(deleteDB_obj, Volume)):
            self.type = "Volume"

        self.setLayout(QVBoxLayout())
        self.title:QLabel = QLabel(f'Delete [{self.type}]')
        self.layout().addWidget(self.title)

        self.db_map:DB_Map = db_map
        self.connMap:DB_Map.ConnMap = db_map.getAllConnections(deleteDB_obj)

        self.treeWgt:QTreeWidget = QTreeWidget()
        self.treeWgt.setColumnCount(1)
        self.treeWgt.setIndentation(15)
        self.treeWgt.header().hide()
        # self.treeWgt.resizeColumnToContents(0) # NOTE: Resizing this
        # self.treeWgt.setColumnWidth(0, 70)
        # self.treeWgt.addTopLevelItem(QTreeWidgetItem("Data"))
        CHECK_STATE = [Qt.CheckState.Unchecked, Qt.CheckState.Checked]

        # Volume section TODO: the thing
        self.volumeWgt:QTreeWidgetItem = QTreeWidgetItem(self.treeWgt, ["Volume [X]"])
        for volume in self.connMap.volumes:
            twi = QTreeWidgetItem(self.volumeWgt, [f"{volume.details.title}"])
            twi.setData(0, Qt.ItemDataRole.UserRole, volume)
            twi.setFlags(Qt.ItemFlag.ItemIsUserCheckable)
            twi.setCheckState(0, CHECK_STATE[boolDipole(volume == deleteDB_obj)])
            twi.setTextAlignment(0, Qt.AlignmentFlag.AlignLeft)
            twi.setFirstColumnSpanned(True)
            if (volume == deleteDB_obj):
                self.volumeWgt.setExpanded(True)

        # TODO: Set item count
        self.volumeWgt.setFirstColumnSpanned(True)

        # Comic section
        self.comicTWgt:QTreeWidgetItem = QTreeWidgetItem(self.treeWgt)
        # self.comicTWgt.setFlags(~Qt.ItemFlag.ItemIsSelectable)
        for comic in self.connMap.comics:
            twi = QTreeWidgetItem(self.comicTWgt, [f"{comic.details.title}"])
            twi.setData(0, Qt.ItemDataRole.UserRole, comic)
            twi.setFlags(Qt.ItemFlag.ItemIsUserCheckable  | Qt.ItemFlag.ItemIsEnabled)
            twi.setCheckState(0, CHECK_STATE[boolDipole(comic == deleteDB_obj)])
            twi.setTextAlignment(0, Qt.AlignmentFlag.AlignLeft)
            twi.setFirstColumnSpanned(True)
            if (comic == deleteDB_obj):
                self.comicTWgt.setExpanded(True)
        
        self.comicTWgt.setText(0, f'Comic [{len(self.connMap.comics)}]')
        self.comicTWgt.setFirstColumnSpanned(True)
        # self.treeWgt.addTopLevelItem(self.comicTWgt)

        # ComicFile section
        self.comicFileTWgt:QTreeWidgetItem = QTreeWidgetItem(self.treeWgt)

        for comicFile in self.connMap.comicFiles:
            twi = QTreeWidgetItem(self.comicFileTWgt, [f"{comicFile.filename}"])
            twi.setData(0, Qt.ItemDataRole.UserRole, comicFile)
            twi.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            # twi.setCheckState(0, CHECK_STATE[boolDipole(False)])
            twi.setToolTip(0, str(comicFile.absPath))
            twi.setCheckState(0, CHECK_STATE[boolDipole(comicFile == deleteDB_obj)])
            

            twi2 = QTreeWidgetItem(twi, ['Delete From Disk'])
            twi2.setCheckState(0, CHECK_STATE[boolDipole(False)])
            twi2.setToolTip(0, "Checking this will delete the ComicFile from Disk")
            
            if (comicFile == deleteDB_obj):
                self.comicFileTWgt.setExpanded(True)
            

        self.comicFileTWgt.setText(0, f"ComicFile [{len(self.connMap.comicFiles)}]")
        self.comicFileTWgt.setFirstColumnSpanned(True)
        # self.treeWgt.addTopLevelItem(self.comicFileTWgt)
        
        # Finishing buttons
        self.cancelBtn = QPushButton("Cancel")
        self.cancelBtn.pressed.connect(self.closeDialog)
        self.deleteCheckBox = QCheckBox("Delete On Disk")
        self.deleteBtn = QPushButton("Delete")
        self.deleteBtn.pressed.connect(self.performDelete)

        self.layout().addWidget(self.treeWgt)
        self.layout().addWidget(self.cancelBtn)
        # self.layout().addWidget(self.deleteCheckBox)
        self.layout().addWidget(self.deleteBtn)

    def closeDialog(self):
        "Close the dialog"
        # self.parentWidget().layout().removeWidget(self)
        self.deleteLater()

    def performDelete(self):
        "Perform deletion based on the selected objects"

        CHECKSTATE_DICT = {
            Qt.CheckState.Checked: True,
            Qt.CheckState.Unchecked: False,
        }

        # First determine which objects are ticked, and put into the delete pile
        deleteVol = []
        deleteComic = []
        deleteComicFile = []

        for v_i in range(0, self.volumeWgt.childCount()):
            vol_item = self.volumeWgt.child(v_i)
            if CHECKSTATE_DICT[vol_item.checkState(0)]:
                vol_obj = vol_item.data(0, Qt.ItemDataRole.UserRole)
                deleteVol.append(vol_obj)

        for c_i in range(0, self.comicTWgt.childCount()):
            c_item = self.comicTWgt.child(c_i)
            if CHECKSTATE_DICT[c_item.checkState(0)]:
                c_obj = c_item.data(0, Qt.ItemDataRole.UserRole)
                deleteComic.append(c_obj)

        for cf_i in range(0, self.comicFileTWgt.childCount()):
            cf_item = self.comicFileTWgt.child(cf_i)
            if CHECKSTATE_DICT[cf_item.checkState(0)]:
                cf_obj = cf_item.data(0, Qt.ItemDataRole.UserRole)
                deleteComicFile.append([cf_obj, 
                    CHECKSTATE_DICT[cf_item.child(0).checkState(0)]]) # Grab the underneath child object
        
        logging.getLogger('DeleteDialog').debug(f"Deleting the following objects:")
        logging.getLogger('DeleteDialog').debug(f"{deleteVol}\n{deleteComic}\n{deleteComicFile}")

        # Then moving downwards, delete all Volume -> Comic -> ComicFile
        # Use the mapping to determining links to destroy

        for vol in deleteVol:
            DB_Manager.deleteVolume(vol)

        for comic in deleteComic:
            DB_Manager.deleteComic(comic, self.db_map.getUpConnections(comic))
        
        for comicFile, deleteDiskBool in deleteComicFile:
            DB_Manager.deleteComicFile(comicFile, self.db_map.getUpConnections(comicFile), 
                deleteOnDisk=deleteDiskBool)

        self.parentWidget().resetTables()
        self.closeDialog()

class VolumeComicListEditor(CollapsableWidget):
    """
    A comic list editor for a Volume.
    Contains
    - ListWidget to sort them (that's proportional to pageSize)
    - A textbox to add new/existing Comics
    """

    isValueDiffSgl:pyqtSignal = pyqtSignal(QWidget, bool) # NOTE: Duplicate from Setting Prop

    def __init__(self, parent: Optional[QWidget] = None, flags:Qt.WindowType = Qt.WindowType.Widget) -> None:

        headerF = QFrame()
        headerF.setLayout(QHBoxLayout())

        self.contentExpanded = QLabel("V")
        self.contentExpanded.setFixedWidth(10)
        headerF.layout().addWidget(self.contentExpanded)
        headerF.layout().addWidget(QLabel("ContentListEditor"))
        self.dirtyFlag = QPushButton()
        self.dirtyFlag.setFlat(True)
        self.dirtyFlag.setIcon(QIcon(str(getDataFile('flag_draft.png', extra_path='icons').absolute())))
        self.dirtyFlag.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        headerF.layout().addWidget(self.dirtyFlag)
        headerF.setStyleSheet(
            """
            QFrame {
                background-color: %s;
            }
            """ % AppPalette.popup_dark_bg_color
        )
        # NOTE: In title, show a tiny version of the arragement

        # CollapsableWidget(QLabel("ComicList Editor"), VolumeComicListEditor(), collapsed=False)
        # self.title = QLabel("Volume ComicList Editor")
        contentF = QFrame()
        self.vLayout = QVBoxLayout()

        self.contentListWidget:QListWidget = QListWidget()
        self.contentListWidget.setEditTriggers(QListWidget.EditTrigger.NoEditTriggers)
        self.contentListWidget.setDragEnabled(True) # NOTE: Set drag enabled
        self.contentListWidget.setAcceptDrops(True)
        self.contentListWidget.setDropIndicatorShown(True)
        self.contentListWidget.setDragDropMode(QListView.DragDropMode.InternalMove)
        self.contentListWidget.setSelectionMode(QListWidget.SelectionMode.ContiguousSelection)

        self.contentListWidget.setStyleSheet(
            """ QListWidget {
                    background-color: %(bg_color)s;
                    margin: 0px;
                }
                
                QListWidget::item {
                    padding: 0.4em 0em;
                }

                QListWidget::item:selected {
                    background-color: %(sel_color)s;
                }

                QListWidget::item:hover {
                    background-color: %(hover_color)s;
                }
                """ % {
                    'bg_color':AppPalette.popup_editable,
                    'sel_color': AppPalette.popup_select_color,
                    'hover_color': AppPalette.popup_hover_color
                })

        self.deleteShortcut = QShortcut(Qt.Key.Key_Delete, self.contentListWidget)
        self.deleteShortcut.activated.connect(self.deleteComicFromVolume)
        # self.deleteAction = QAction("Delete from contentList")
        # self.deleteAction.setShortcut(Qt.Key.Key_Delete)
        # self.deleteAction.triggered.connect(self.deleteItem)
        # self.addAction(self.deleteAction)
        
        # NOTE: Sort is off by default
        # TODO: When drag/drop is used, recheck item order and emit dirty flag for DetailPane

        # TODO: Make HD Icon-ish
        self.contentListWidget.model().rowsMoved.connect(self.rowChanged)
        self.contentListWidget.model().rowsInserted.connect(self.rowChanged)
        self.contentListWidget.model().rowsRemoved.connect(self.rowChanged)
        # self.comicListIdxPointer = QLabel(">", parent=self.comicListWidget)
        # self.comicListIdxPointer.setBackgroundRole(QColorConstants.Transparent)
        # self.comicListIdxPointer.move(10, 20)

        self.comicSearchText:QCustomTextEdit = QCustomTextEdit(None, singleLine=True)
        # self.suggestWidget = SuggestionWidget(parent=contentF)
        self.comicTitleList = [comic.details.title for comic in DB_Manager.comicObjList]
        self.comicSearchText.setSuggestWidget(
            GLOBAL_REF_OBJECT.ISW_WIDGET, [comic.details.title for comic in DB_Manager.comicObjList], None
            # self.suggestWidget, [comic.details.title for comic in DB_Manager.comicObjList], None
        )

        # Override when text is chosen
        self.comicSearchText.customSimpleSuggest(self.selectFromSuggest, False)
        self.comicSearchText.keyPressAfterEvent = self.handleKeyAfterEvent
        self.comicSearchText.setPlaceholderText('Add comic from library')
        pal = self.comicSearchText.palette()
        pal.setColor(QPalette.ColorGroup.All, QPalette.ColorRole.PlaceholderText, QColor("lightgray"))
        self.comicSearchText.setPalette(pal)

        # TODO: This CSS available in 6.5
        #placeholder-text-color: red;
        self.comicSearchText.setStyleSheet(
          "background-color: %s" % AppPalette.popup_editable
        )
        
        # Variables
        self.intn_comicDict:Dict[int,Comic] = {}
        self.intn_id = 0
        self.existingComic:Comic = None
        self.volume:Volume = None
        self.logger:logging.Logger = logging.getLogger('VolumeCLEditor')

        self.vLayout.addWidget(self.contentListWidget)
        self.vLayout.addWidget(self.comicSearchText)
        # self.vLayout.addWidget(self.comicAddBtn)

        # self.setLayout(self.vLayout)
        contentF.setLayout(self.vLayout)
        contentF.setStyleSheet(
            "background-color: %s" % AppPalette.popup_bg_color
        )

        # TODO: Style the textbox as well

        super().__init__(header=headerF, content=contentF, parent=parent)
        
        # TODO: Use icons instead of text
        self.collapseStateChanged.connect(lambda collapsed: 
                                        self.contentExpanded.setText('>' if collapsed else'v'))

        # NOTE: If text matches something in list (damn I have to check that ugh)
    
    def setContentList(self, volume:Volume):
        """
        Set the current order of volume.contentList
        """

        self.volume = volume
        self.contentListWidget.clear() # This delete items
        self.intn_comicDict.clear()
        self.intn_id = 0

        # Need to update the comicList here (perf)
        # self.comicStrDict = {comic.details.title: comic for comic in DB_Manager.comicObjList}
        self.comicSearchText.updOptOBJList([comic.details.title for comic in DB_Manager.comicObjList])

        # NOTE: Can optimize item re-use
        for comic in volume.contentList:
            self.addComicToListWidget(comic)

    def clearValue(self):
        """
        Clears dirty Flag, emitting False for the isValueDiffSgl.
        Purpose is resetting the flag when moving from Volume to non ContentList Readable
        """

        self.volume = None
        self.contentListWidget.clear()
        self.intn_comicDict.clear()

        self.dirtyFlag.hide()
        self.isValueDiffSgl.emit(self, False)

    def addComicToListWidget(self, comic:Comic):
        "Add comic to list widget, can be virtual or comic"
        virtualText = '$' if comic.isVirtual else ''
        ni = QListWidgetItem(f"{virtualText}{comic.details.title} [{comic.pageCount}]")
        ni.setForeground(QColorConstants.White)
        ni.setBackground(QColor(*AppPalette.toRGBInt(AppPalette.detailPane_virtualComic_BG)) 
            if comic.isVirtual else QColor(*AppPalette.toRGBInt(AppPalette.detailPane_comic_BG)))
        # NOTE: If crazy, add icons from the comic cover image*
        # TODO: Size hint or text to show pageCount
        #       Also could make a custom delegate that stacks 2 boxes, left align text and stretch for layout
        # ni.setData(Qt.ItemDataRole.UserRole, comic)
        # listWidgetWidth:int = self.comicListWidget.viewport().width()
        # if comic.pageCount == 0:
        #     sz:QSize = ni.sizeHint()
        #     sz.setWidth(25)
        #     ni.setSizeHint(sz)
        ni.setData(Qt.ItemDataRole.UserRole, self.intn_id)
        self.intn_comicDict[self.intn_id] = comic
        self.intn_id += 1
        # ni.
        self.contentListWidget.addItem(ni)

    def selectFromSuggest(self, suggest_text:str, item_idx:int=None):
        """
        Add index from Suggest Widget
        """
        
        title = str(self.comicSearchText.suggestWidget.optionList[item_idx])
        self.existingComic = DB_Manager.bookByTitle[title]
        self.addNewComicToVolume()

        if self.comicSearchText.suggestWidget:
            self.comicSearchText.suggestWidget.hide()

    def handleKeyAfterEvent(self, keyEvent:QKeyEvent):
        """
        on Key_Return: Grab currently selected option and add automatically
        """

        if self.comicSearchText.suggestWidget.isVisible() and \
            keyEvent.key() == Qt.Key.Key_Return:
                items = self.comicSearchText.suggestWidget.selectedItems()
                self.comicSearchText.suggestWidget.handleItemSelection(items[0])

    def deleteComicFromVolume(self):
        "This is hacky"
        currRow = self.contentListWidget.currentRow()
        if currRow >= 0:
            # self.comicListWidget.takeItem(currRow)
            self.contentListWidget.model().removeRow(currRow)
            self.logger.info(f"Deleted item idx {currRow}")

    def getValue(self):
        """
        Get value for Detail Pane editing stuff
        Return the list of comics
        """

        retVal:List[Comic] = []
        
        # Assumption that the listWidget contains the updated info
        for idx in range(self.contentListWidget.count()):
            comic_idx:int = self.contentListWidget.item(idx).data(Qt.ItemDataRole.UserRole)
            retVal.append(self.intn_comicDict[comic_idx])

        return retVal

    def addNewComicToVolume(self):
        """
        Add a comic to the bottom of volume.contentList
        """

        if self.existingComic:
            # Multiple additions of comic is allowed
            # FIXME: Espeically shouldn't check stale data
            # if self.existingComic in self.volume.contentList:
            #     self.logger.debug(f"Cannot add the same Comic {self.existingComic} twice")
            #     # NOTE: Show error to user*
            # else:
            self.addComicToListWidget(self.existingComic)
        else:
            return # Virtual Comic doesn't exist, need to go through Comic creation for this
        
        self.existingComic = None
        self.comicSearchText.setText("") # empty textbox
        # self.setVolumeData(self.volume)
        # self.volume.volumeComicListChangeSgl.emit()

    def rowChanged(self, sParent:QModelIndex, s_st:int, s_ed:int, dParent:QModelIndex=None, d_row:int=None):
        "When rows get switched, this triggered"

        # self.logger.info(f"Row changed")
        if self.contentListWidget.count() != len(self.volume.contentList):
            self.isValueDiffSgl.emit(self, True)
            # self.dirtyFlag.setText('DIRTY')
            self.dirtyFlag.show()
            return
        
        # Loop through self.volume, if different, emit diff-flag
        for item_idx in range(self.contentListWidget.count()):
            item = self.contentListWidget.item(item_idx)
            itn_id:int = item.data(Qt.ItemDataRole.UserRole)
            if self.intn_comicDict[itn_id] != self.volume.contentList[item_idx]:
                self.isValueDiffSgl.emit(self, True)
                # self.dirtyFlag.setText('DIRTY')
                self.dirtyFlag.show()
                return
            
        # self.dirtyFlag.setText('Clean')
        self.dirtyFlag.hide()
        self.isValueDiffSgl.emit(self, False)
        return 
        

