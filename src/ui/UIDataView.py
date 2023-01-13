# Attempting to split up UI views as UIModules is nearing too many lines

from PyQt6.QtWidgets import QScrollArea, QWidget, QVBoxLayout, QLabel, \
    QTableView, QTableWidget, QListWidget, QListView, QListWidgetItem, \
        QTableWidgetItem, QHeaderView, QMenu, QPushButton, QCheckBox, QFrame, \
        QTreeWidget, QTreeWidgetItem, QSizePolicy
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QContextMenuEvent, QAction, QMouseEvent, QResizeEvent

from typing import List, Dict, Optional, Union, Set
from data.DatabaseModules import DB_Manager, DB_Map
from data.ComicFileSystem import ComicFile
from data.ReadableModule import Comic, Volume
from dds_utils import bytesToUnits, boolDipole
from functools import partial

import logging

class CollapsableWidget(QFrame):

    def __init__(self, header:QWidget, content:QWidget, collapsed:bool=False,
        parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        # header -> child 
        self.collapsed:bool = collapsed
        self.header:QWidget = header
        self.content:QWidget = content
        # self.collapseIdc = QPushButton("+")
        # self.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.MinimumExpanding)

        self.setLayout(QVBoxLayout())
        self.layout().addWidget(header)
        # self.layout().addWidget(self.collapseIdc)
        self.layout().addWidget(content)

        self.setMinimumSize(self.header.sizeHint())
        self.content.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.MinimumExpanding)
        
        header.mousePressEvent = self.collapseContent

    def collapseContent(self, m0:QMouseEvent):
        "Collapse content when header is clicked"
        
        self.collapsed = not self.collapsed
        if (self.collapsed):
            self.content.setMaximumHeight(0)
        else:
            self.content.setMaximumHeight(self.content.sizeHint().height())

    # def resizeEvent(self, a0: QResizeEvent) -> None:
    #     return super().resizeEvent(a0)


class DatabaseView(QScrollArea):
    # Class for showing all Files within the database with a collapsable format
    
    FAKE_CHECKBOX_CONSTANTS = ["", "❌"] # TODO: Use icons
    CHECKBOX_CONSTANTS = [Qt.CheckState.Unchecked, Qt.CheckState.Checked]


    def __init__(self, parent:Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.DB_MAP:DB_Map = DB_Manager.buildDBMap()

        self.setMinimumSize(600, 600)
        self.containWidget = QFrame()
        self.vLayout = QVBoxLayout()
        self.logger = logging.getLogger('DatabaseView')

        self.containWidget.setStyleSheet("""
            background-color: red;
            alternate-background-color: darkgray;
        """)
        # Shows ComicFiles, Comics and Volumes in different sections
        # self.comicFileCollapsable = QCollapsableWidget()
        # self.comicCollapsable = QCollapsableWidget()
        # self.volumeCollapsable = QCollapsableWidget()
        
        self.comicFileCollapsable:CollapsableWidget
        self.comicCollapsable:CollapsableWidget
        
        self.setupComicFileUI()
        self.resetComicFileTable()
        self.setupComicTableUI()
        self.resetComicTable()
        

        self.vLayout.addWidget(self.comicFileCollapsable)
        self.vLayout.addWidget(self.comicCollapsable)
        # self.vLayout.addWidget(self.volumeCollapsable)

        self.containWidget.setLayout(self.vLayout)
        self.containWidget.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Ignored)
        self.setWidgetResizable(True)
        self.setWidget(self.containWidget)

    def resizeEvent(self, a0: QResizeEvent) -> None:
        "help"
        # print(f"resize {a0.size()} cfc {self.comicFileCollapsable.size()} c {self.comicCollapsable.size()}")
        return super().resizeEvent(a0)

    def setupBaseTableSettings(self, tableWidget:QTableWidget):
        "Setup settings"

        tableWidget.setAlternatingRowColors(True)
        tableWidget.setSortingEnabled(True)
        tableWidget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        
        for idx in range(1, tableWidget.horizontalHeader().count()):
            tableWidget.horizontalHeader().setSectionResizeMode(idx, QHeaderView.ResizeMode.ResizeToContents)

        tableWidget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        tableWidget.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        tableWidget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tableWidget.contextMenuEvent = partial(self.tableContextMenuEvent, tableWidget=tableWidget)


    def setupComicFileUI(self):
        "Setup the ComicFile Table UI "

        # TODO: Need to calculate the ComicFile directory list & info? (if exists)
        # self.comicFileCollapsable = QFrame()
        self.CFTableWidget = QTableWidget(0, 6, parent=None)
        
        self.comicFileCollapsable = CollapsableWidget(QLabel("ComicFile"),
            self.CFTableWidget, parent=self)
        self.comicFileCollapsable.header.setStyleSheet("""
            background-color: lightgreen;
            font-size: 20px;
            """
        )

        self.CFTableWidget.setHorizontalHeaderLabels(
            ['Filename', "PageCount", "Type", "Size", "Missing", "ComicLinks"])
        self.setupBaseTableSettings(self.CFTableWidget)

        # self.comicFileCollapsable.setMinimumSize(800, 800)
        # self.comicFileCollapsable.setLayout(QVBoxLayout())
        # self.comicFileCollapsable.layout().addWidget(QLabel("ComicFile"))
        
        # Set up the ComicFile Table
        # self.CFTableWidget.setAlternatingRowColors(True)

        # self.CFTableWidget.horizontalHeader().setSectionResizeMode(0,
        #     QHeaderView.ResizeMode.Stretch)
        # self.CFTableWidget.horizontalHeader().setSectionResizeMode(1,
        #     QHeaderView.ResizeMode.ResizeToContents)
        # self.CFTableWidget.horizontalHeader().setSectionResizeMode(2,
        #     QHeaderView.ResizeMode.ResizeToContents)
        # self.CFTableWidget.horizontalHeader().setSectionResizeMode(3,
        #     QHeaderView.ResizeMode.ResizeToContents)
        # self.CFTableWidget.horizontalHeader().setSectionResizeMode(4,
        #     QHeaderView.ResizeMode.ResizeToContents)
        
        # self.comicFileCollapsable.layout().addWidget(self.CFTableWidget)

        # self.CFTableWidget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        # self.CFTableWidget.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        # self.CFTableWidget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        # self.CFTableWidget.contextMenuEvent = partial(self.tableContextMenuEvent, tableWidget=self.CFTableWidget)



    def resetComicFileTable(self):
        "Reset comicFile"
        # Col 0 = Filename
        # Col 2 = Page Count
        # Col 1 = Type
        # Col 3 = ByteSize
        # Col 4 = Missing
        self.CFTableWidget.clearContents()
        self.CFTableWidget.setSortingEnabled(False)

        for row_idx, comicFile in enumerate(self.DB_MAP.CF_Comic):
            self.CFTableWidget.insertRow(self.CFTableWidget.rowCount())
            nameWgt:QTableWidgetItem = QTableWidgetItem(comicFile.filename)
            nameWgt.setData(Qt.ItemDataRole.UserRole, comicFile)
            nameWgt.setToolTip(comicFile.filename)
            self.CFTableWidget.setItem(row_idx, 0, nameWgt)
            self.CFTableWidget.setItem(row_idx, 1, QTableWidgetItem(str(comicFile.pageCount)))
            self.CFTableWidget.setItem(row_idx, 2, QTableWidgetItem(comicFile.type))
            self.CFTableWidget.setItem(row_idx, 3, QTableWidgetItem(bytesToUnits(comicFile.byteSize)))
            missingTWI = QTableWidgetItem(DatabaseView.FAKE_CHECKBOX_CONSTANTS[boolDipole(comicFile.missing)])
            self.CFTableWidget.setItem(row_idx, 4, missingTWI)
            self.CFTableWidget.setItem(row_idx, 5, QTableWidgetItem(str(len(self.DB_MAP.CF_Comic[comicFile]))))
            # missingTWI.setText()
        
        self.CFTableWidget.setSortingEnabled(True)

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

    # ==========

    def setupComicTableUI(self):

        self.ComicTableWidget = QTableWidget(0, 4, parent=None)
        self.comicCollapsable = CollapsableWidget(QLabel("Comic"),
            self.ComicTableWidget)
        self.comicCollapsable.header.setStyleSheet("""
            background-color: lightblue;
            font-size: 20px;
            """
        )
        self.setupBaseTableSettings(self.ComicTableWidget)
        self.ComicTableWidget.setHorizontalHeaderLabels(
            ['Title', "PageCount", "Orphaned", "DownloadDate"])

    def resetComicTable(self):
        "Reset comicFile"
        # Col 0 = Title
        # Col 1 = Page Count
        # Col 2 = Orphaned
        # Col 3 = DownloadDate
        self.ComicTableWidget.clearContents()
        self.ComicTableWidget.setSortingEnabled(False)

        for row_idx, comic in enumerate(self.DB_MAP.comic_CF):
            self.ComicTableWidget.insertRow(self.ComicTableWidget.rowCount())
            nameWgt:QTableWidgetItem = QTableWidgetItem(comic.details.title)
            nameWgt.setData(Qt.ItemDataRole.UserRole, comic)
            nameWgt.setToolTip(comic.details.title)
            self.ComicTableWidget.setItem(row_idx, 0, nameWgt)
            self.ComicTableWidget.setItem(row_idx, 1, QTableWidgetItem(str(comic.pageCount)))
            self.ComicTableWidget.setItem(row_idx, 2, QTableWidgetItem(DatabaseView.FAKE_CHECKBOX_CONSTANTS[boolDipole(comic.orphaned)]))
            # self.ComicTableWidget.setItem(row_idx, 3, QTableWidgetItem(comic.downloadDate.isoformat()))
    
        self.ComicTableWidget.setSortingEnabled(True)

    def ComicTableContextMenuEvent(self, ctxme: QContextMenuEvent):
        ""
        item = self.ComicTableWidget.itemAt(ctxme.pos())
        row_idx:int = item.row()
        db_obj = self.ComicTableWidget.item(row_idx, 0).data(Qt.ItemDataRole.UserRole)
        # self.logger.info(f'Got {item}')

        menu = QMenu("ctxMenu", self)
        deleteAction = QAction("Delete...")
        menu.addAction(deleteAction)
        # item
        deleteAction.triggered.connect(partial(
            self.createDeleteDialog, deleteObj=db_obj))

        menu.exec(ctxme.globalPos())

    
    def createDeleteDialog(self, deleteObj):
        "Create a delete dialog for the object"

        self.deleteDialog = DeleteDialog(deleteObj, self.DB_MAP, parent=self)
        self.logger.info("Opened the deleted object dialog")

        self.deleteDialog.show()
        self.deleteDialog.move(0,0)


        

class DeleteDialog(QFrame):
    """
    Show a dialog that allows deletion of multiple aspects of the DB
    """

    def __init__(self, deleteDB_obj: Union[ComicFile, Comic, Volume], db_map:DB_Map,
        parent: Optional['QWidget'] = None, flags: Qt.WindowType = Qt.WindowType.Widget) -> None:
        
        super().__init__(parent, flags)

        self.setStyleSheet("""
            background-color: lightgray;
        """)

        # Add multiple checkboxes depending on the type of item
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
        # self.treeWgt.header().hide()
        # self.treeWgt.resizeColumnToContents(0) # NOTE: Resizing this
        # self.treeWgt.setColumnWidth(0, 70)
        # self.treeWgt.addTopLevelItem(QTreeWidgetItem("Data"))
        CHECK_STATE = [Qt.CheckState.Unchecked, Qt.CheckState.Checked]

        # Volume section TODO: the thing
        self.volumeWgt:QTreeWidgetItem = QTreeWidgetItem(self.treeWgt, ["Volume [X]"])
        for volume in self.connMap.volumes:
            twi = QTreeWidgetItem(self.comicTWgt, [f"{volume.details.title}"])
            twi.setData(0, Qt.ItemDataRole.UserRole, volume)
            twi.setFlags(Qt.ItemFlag.ItemIsUserCheckable)
            twi.setCheckState(0, CHECK_STATE[boolDipole(volume == deleteDB_obj)])
            twi.setTextAlignment(0, Qt.AlignmentFlag.AlignLeft)
            twi.setFirstColumnSpanned(True)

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
            twi.setCheckState(0, CHECK_STATE[boolDipole(comicFile == deleteDB_obj)])
            

            twi2 = QTreeWidgetItem(twi, ['Delete From Disk'])
            twi2.setCheckState(0, CHECK_STATE[boolDipole(False)])
            twi2.setToolTip(0, "Checking this will delete the ComicFile from Disk")
            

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
                    CHECKSTATE_DICT[cf_item.checkState(1)]])
        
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

        self.closeDialog()

        

