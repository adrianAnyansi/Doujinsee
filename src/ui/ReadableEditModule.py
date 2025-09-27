# Contains UI that edits Readable content

from functools import partial
import logging
from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

from data.ReadableModule import Readable, ComicFile, Comic, Volume
from ui.UIDataView import VolumeComicListEditor
from ui.UIWidgets import SearchWidget, SuggestionWidget, SettingsProperty, \
     TransparentScrollBar, SettingsProperty, QCustomTextEdit, TagWidget

from data.DatabaseModules import DB_Manager
from data.IndexModule import IndexSet, IndexTerm, IndexTagColor
from data.AppSettings import AppPalette, IconLibrary
from typing import List, Set, Tuple, Dict, Union
from dds_utils import bytesToUnits, getDataFile, trunString

class QuickTagPanel(QFrame):
    """
    Panel showing all tags of a Readable 
    Designed to be a faster way of adding & removing tags

    Auto focuses to textedit when opened
    """

    MAX_HEIGHT = 800

    panelCloseSgl = pyqtSignal()

    def __init__(self, gblSuggestWidget, readable:Readable, parent:QWidget = None) -> None:
        "Create Quick Tag"
        super(QuickTagPanel, self).__init__(parent=parent)
    
        self.readable:Readable = readable
        self.logger:logging.Logger = logging.getLogger("QuickTagPanel")
        self.gblSuggestWdg:SuggestionWidget = gblSuggestWidget
        self.rdbTagSet:IndexSet = readable.details.tags
        # self.allTagsList =  # all tags
        self.currTagList = list(DB_Manager.tagMasterIndexSet) #TODO: grab ref to all tags, store set and use list in objlist func
        self.undoQueue:List[Tuple[str, bool]] = [] # Keep track of all actions and allow for undo

        self.setObjectName("QuickTagPanel")
        self.setStyleSheet(
            f"""
            QWidget {{
                background: {AppPalette.popup_bg_color};
                color: {AppPalette.font_color};
            }}
            """
        )

        self.setMinimumSize(400, 450)
        centerLayout = QVBoxLayout()
        self.setLayout(centerLayout)

        self.titleFrame = QFrame()
        self.titleFrame.setLayout(QHBoxLayout())
        title = QLabel("QuickTag")
        title.setFont(QFont("Candara", 18, QFont.Weight.Bold))
        self.titleFrame.layout().addWidget(title)
        
        self.comicDetail = QLabel(trunString(readable.details.title, 23))
        self.comicDetail.setFont(QFont("Candara", 10))
        self.titleFrame.layout().addWidget(self.comicDetail)
        centerLayout.addWidget(self.titleFrame)

        # Now there's a scrollarea for all tags that fills the middle
        self.tagScrollArea = QScrollArea()
        self.tagFrame = QFrame()
        # self.tagFrame.setFixedWidth(800)
        # self.tagFrame.setFixedSize(800, 800)
        # self.tagFrame.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Minimum)
        self.tagLayout = QVBoxLayout()
        self.tagFrame.setLayout(self.tagLayout)
        # NOTE: If I add multiple widgets, it shrinks horizontally for some reason on 2-3 letter tags
        # Need to insert a stretch at the bottom and manage it
        # self.tagFrame.layout().setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        # self.tagFrame.layout().setAlignment(Qt.AlignmentFlag.AlignVCenter)
        # self.tagFrame.layout().setSpacing(2)
        self.tagLayout.insertStretch(-1, 0)
        self.spacer = self.tagLayout.itemAt(0)
        self.tagScrollArea.setWidget(self.tagFrame)
        self.tagScrollArea.setWidgetResizable(True)

        centerLayout.addWidget(self.tagScrollArea)
        # Update tag list
        self.refreshReadableTagList()

        lowerbox = QFrame()
        lowerbox.setLayout(QHBoxLayout())
        lowerbox.layout().setContentsMargins(0,0,0,0)

        self.addRemoveTagToggleBtn = QToolButton()
        # TODO: Use icons instead of text
        self.addRemoveTagToggleBtn.setCheckable(True)
        self.addRemoveTagToggleBtn.setToolTip("Click to toggle removing/adding tag to readable.\nUse Ctrl+Shift+Z to undo any action.")
        self.minusIcon = QIcon(str(getDataFile(IconLibrary.minus, extra_path="icons")))
        self.plusIcon = QIcon(str(getDataFile(IconLibrary.plus, extra_path="icons")))
        # self.removeToggleBtn.setflat(True)
        self.addRemoveTagToggleBtn.toggled.connect(self.handleRemoveChanged)
        # self.removeToggleBtn.setIcon(self.plusIcon)
        # NOTE: The checked button has some gradient/dithering on it
        self.addRemoveTagToggleBtn.setStyleSheet("""
            QToolButton::checked { background-color: red}
            QToolButton {background-color: green; border: 0px}
                                           """)
        # centerLayout.addWidget(self.removeCheckbox)

        self.tagsTextBox = QCustomTextEdit(singleLine=True)
        self.tagsTextBox.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.tagsTextBox.setStyleSheet("""
                background-color: %s; 
                border: none
            """ % AppPalette.popup_editable)
        baseFont = QFont('Segoe UI', pointSize=10, weight=600)
        # baseFont.setWordSpacing(2)
        self.tagsTextBox.setFont(baseFont)
        self.tagsTextBox.document().setDefaultFont(baseFont)
        if gblSuggestWidget:
            self.tagsTextBox.setSuggestWidget(gblSuggestWidget)
            self.tagsTextBox.textChanged.connect(self.manageTextChangeEvent)
            self.tagsTextBox.updOptOBJList(self.currTagList)
        
        self.tagsTextBox.keyPressAfterEvent = self.handleKeyAfterEvent

        lowerbox.layout().addWidget(self.addRemoveTagToggleBtn)
        lowerbox.layout().addWidget(self.tagsTextBox)
        centerLayout.addWidget(lowerbox)

        # Setting the toggle alone doesnt trigger this, so manually calling once
        self.addRemoveTagToggleBtn.setChecked(False)
        self.handleRemoveChanged(self.addRemoveTagToggleBtn.isChecked())

        # Setup undo action
        # QKeySequence.StandardKey.Undo
        self.undoShortcut = QShortcut(QKeySequence(Qt.Modifier.CTRL | Qt.Modifier.SHIFT | Qt.Key.Key_X), self)
        self.undoShortcut.activated.connect(self.processUndo)


    # ===============================================================

    def processUndo(self):
        """
        Pop last element from undoQueue and replay the action in reverse
        """

        if len(self.undoQueue) == 0:
            return
        
        lastAction = self.undoQueue.pop()
        # Flip the removeTag from lastAction
        reverseAction = (lastAction[0], not lastAction[1])
        self.updateReadableTagList(*reverseAction)
        self.undoQueue.pop() # pop the change just made 
        # NOTE: Better to not add in first place but lazy
        

    def handleRemoveChanged(self, isChecked:bool):
        "Update the suggest widget based on adding/removing tag state"
        # self.logger.info("changed remove state")
        
        if isChecked: # switch to removed
            self.currTagList = list(self.rdbTagSet)
            # self.addRemoveTagToggleBtn.setText('-')
            self.addRemoveTagToggleBtn.setIcon(self.minusIcon)
        else:
            self.currTagList = list(DB_Manager.tagMasterIndexSet)
            # self.addRemoveTagToggleBtn.setText('+')
            self.addRemoveTagToggleBtn.setIcon(self.plusIcon)

        self.tagsTextBox.updOptOBJList(self.currTagList, forceUpdate=True)
        
    def manageTextChangeEvent(self):
        """
        Handle textChanged event from textEdit
        Show suggestWidget based on text
        """

        edit_text_str:str = self.tagsTextBox.getEditablePlainText().strip()

        if self.tagsTextBox.suggestWidget != None:
            if edit_text_str == "" or not self.currTagList:
                # Hide suggestWidget
                self.tagsTextBox.suggestWidget.hide()
            else:
                # show suggest widget with updated filter options
                self.tagsTextBox.connectSuggestWidget(self.selectFromSuggest)
                self.tagsTextBox.suggestWidget.filterOptionList(edit_text_str)
                self.tagsTextBox.suggestWidget.repaintSuggestWidget()
                self.tagsTextBox.showSuggestBelowCursor()

    def selectFromSuggest(self, suggest_text:str, item_idx:int=None):
        """
        Add index from Suggest Widget
        """
        
        new_index_text = str(self.currTagList[item_idx])
        self.updateReadableTagList(new_index_text, self.addRemoveTagToggleBtn.isChecked())

        if self.tagsTextBox.suggestWidget:
            self.tagsTextBox.suggestWidget.hide()

    def handleKeyAfterEvent(self, keyEvent:QKeyEvent):
        """
        Add index to IndexList if Enter is pressed.
        Als toggle the remove checkbox if -, + or = is pressed in empty string
        """

        if keyEvent.key() in [Qt.Key.Key_Minus, Qt.Key.Key_Plus, Qt.Key.Key_Equal] and \
            self.tagsTextBox.getEditablePlainText().strip() == "":
            # Textbox is empty and - key is pressed, toggle remove checkbox
            minus_key = keyEvent.key() == Qt.Key.Key_Minus
            self.addRemoveTagToggleBtn.setChecked(minus_key)
            # keyEvent is handled, do not put in textbox
            keyEvent.accept()
            return True

        if keyEvent.key() in [Qt.Key.Key_Return]:
            # Add the current text as a new index
            edit_str = self.tagsTextBox.getEditablePlainText().strip()
            if edit_str == "": # ignore empty string
                return False
            
            self.updateReadableTagList(edit_str, self.addRemoveTagToggleBtn.isChecked())
            keyEvent.accept()

            if self.tagsTextBox.suggestWidget:
                self.tagsTextBox.suggestWidget.hide()
            return True
        
    def updateReadableTagList(self, modified_tag:str, removeTag:bool):
        """
        Update the indexList in the readable
        """

        # removeTag = self.removeToggleBtn.isChecked()
        
        if (removeTag and modified_tag in self.rdbTagSet.strList):
            # check if in indexList, and remove if so
            self.logger.info(f"Removing tag {modified_tag}")
            removeIndexSet = set([IndexTerm(modified_tag, IndexTerm.Flag.TAG)])
            DB_Manager.updateReadableProperty(self.readable,
                    DB_Manager.tagIndexBook.indexPropName, remove_prop=removeIndexSet)
            self.undoQueue.append((modified_tag, removeTag))
        elif not removeTag and modified_tag not in self.rdbTagSet.strList:
            # Add tag to readable
            self.logger.info(f"Adding tag {modified_tag}")
            addIndexSet = set([IndexTerm(modified_tag, IndexTerm.Flag.TAG)])
            DB_Manager.updateReadableProperty(self.readable,
                    DB_Manager.tagIndexBook.indexPropName, add_prop=addIndexSet)
            self.undoQueue.append((modified_tag, removeTag))
        
        # Clear the text box
        self.tagsTextBox.blockSignals(True)
        self.tagsTextBox.clear()
        self.tagsTextBox.blockSignals(False)

        self.refreshReadableTagList()
        # NOTE: Calling this to update the tags
        self.handleRemoveChanged(self.addRemoveTagToggleBtn.isChecked())

    def setReadable(self, readable):
        "Helper function to set readable"

        self.readable = readable
        self.rdbTagSet = self.readable.details.tags
        self.comicDetail.setText(trunString(self.readable.details.title, 23))
            
    def refreshReadableTagList(self):
        "Show tags in scrollbar"
        
        # Get tag frame, sort tags alphabetatically
        sortedTagList = list(self.rdbTagSet.int_indexSet)
        sortedTagList.sort(key= lambda idxTerm: idxTerm.displayStr)
        tagLayout = self.tagFrame.layout()

        # Have to remove the spacer
        tagLayout.removeItem(self.spacer)

        while tagLayout.count() < len(sortedTagList):
            new_tag = TagWidget()
            new_tag.closeTagSgl.connect(lambda: self.updateReadableTagList(new_tag.getTag(), True))
            tagLayout.addWidget(new_tag)
            # tagLayout.setAlignment(new_tag, Qt.AlignmentFlag.AlignTop)

        for idx in range(tagLayout.count()):
            item = tagLayout.itemAt(idx)
            tagWgt:TagWidget = item.widget()
            if idx < len(sortedTagList):
                tagWgt.setTag(str(sortedTagList[idx]),
                              IndexTagColor.calcColor(sortedTagList[idx]).name())
                # set background and stuff
                tagWgt.setHidden(False)
            else:
                tagWgt.setHidden(True)

        tagLayout.addItem(self.spacer)


class PageEditorAdv(QFrame):
    """
    Allows editing of Readable.pageMapping, changing coverImage & hiding pages.
    Also supports adding Volume Chapters if readable is a volume
    """

    panelCloseSgl = pyqtSignal() # Closing PageEditor

    FILENAME_COL = 0
    VISIBLE_COL = 1
    COVER_COL = 2
    CHAPTER_COL = 3

    IMG_PREVIEW_HEIGHT = 300

    CF_ROLE = Qt.ItemDataRole.UserRole
    COMIC_ROLE = Qt.ItemDataRole.UserRole + 1
    CF_FILE_IDX_ROLE = Qt.ItemDataRole.UserRole + 1
    PAGE_HIDDEN_ROLE = Qt.ItemDataRole.UserRole + 2
    COVER_IMG_ROLE = Qt.ItemDataRole.UserRole + 3

    def __init__(self, readable:Readable, parent:QWidget = None) -> None:
        "Create PageEditor"
        super(PageEditorAdv, self).__init__(parent=parent)

        self.readable:Readable = readable
        self.logger:logging.Logger = logging.getLogger("PageEditorAdv")

        # Variables
        self.volumeMode = self.readable.isVolume

        # self.pageList = self.readable.pageMapping

        self.setLayout(QVBoxLayout())

        self.setStyleSheet("""
            QFrame {
                background-color: %(bg_color)s;
                color: %(font_color)s;
                }
            """ % {
                "bg_color": AppPalette.popup_bg_color,
                "font_color": AppPalette.font_color
            })

        headerFrame = QFrame()
        headerLayout = QHBoxLayout()
        headerFrame.setLayout(headerLayout)

        title = QLabel("Page Editor")
        title.setFont(QFont("Candara", 18, QFont.Weight.Bold))
        headerLayout.addWidget(title)

        redoPageMappingBtn = QPushButton("Reset Page Mapping")
        redoPageMappingBtn.setFont(QFont("Candara", 12, QFont.Weight.Bold))
        redoPageMappingBtn.clicked.connect(self.resetPageMapping)
        redoPageMappingBtn.setStyleSheet(f'background: {AppPalette.context_menu_highlight}; color: {AppPalette.font_color}')
        headerLayout.addWidget(redoPageMappingBtn)

        exitBtn = QPushButton("Exit")
        exitBtn.setFont(QFont("Candara", 12, QFont.Weight.Bold))
        exitBtn.setStyleSheet(f'background: {AppPalette.exit_color}; color: {AppPalette.font_color}')
        headerLayout.addWidget(exitBtn)
        exitBtn.clicked.connect(lambda: self.panelCloseSgl.emit())

        coverBtn = QPushButton("Set Cover Image")
        coverBtn.setFont(QFont("Candara", 12, QFont.Weight.Bold))
        coverBtn.clicked.connect(self.setCoverImage)
        coverBtn.setStyleSheet(f'background: {AppPalette.blue_color}; color: {AppPalette.font_color}')
        headerLayout.addWidget(coverBtn)

        # Content section
        contentFrame = QFrame()
        mainGridLayout = QGridLayout()
        contentFrame.setLayout(mainGridLayout)

        self.volumeMode:bool = self.readable.isVolume
        self.columnNum = 4 if self.readable.isVolume else 3

        headers = ["File Name", "Visible", "Cover"]
        if self.volumeMode:
            headers.append("Chapter")

        self.pageTblWidget = QTableWidget(0, len(headers), parent=None)
        self.pageTblWidget.setMinimumWidth(500)
        self.pageTblWidget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.pageTblWidget.setHorizontalHeaderLabels(headers)
        self.pageTblWidget.setAlternatingRowColors(True)

        self.pageTblWidget.setStyleSheet("""
            QTableWidget {
                background-color: %(bg_color)s;
                color: %(font_color)s;
                alternate-background-color: %(bg_alt_color)s;
                selection-background-color: %(bg_select_color)s;
            }
            QTableWidget::item:selected {
                background-color: %(bg_select_color)s;
            }
            QTableWidget::item.hidden {
                background-color: black;                             
            }
            QHeaderView::section {
                border-top: 0px solid %(header_color)s;
                border-bottom: 1px solid %(header_color)s;
                border-right: 1px solid %(header_color)s;
                background: %(header_color)s;
                color: %(font_color)s;
            }
            QTableCornerButton::section {
                background-color: %(header_color)s;
            }
            """ % {
                "font_color": AppPalette.font_color,
                "bg_color": AppPalette.popup_editable,
                "bg_alt_color": AppPalette.popup_alt_color,
                "bg_select_color": AppPalette.popup_select_color,
                "header_color": AppPalette.popup_dark_bg_color,
            })

        self.setTableFromFullPageMapping()

        # Set constants & etc
        self.pageTblWidget.cellClicked.connect(self.sngClickedCell)
        self.pageTblWidget.currentCellChanged.connect(self.cellChanged)
        self.pageTblWidget.setDragDropMode(QTableView.DragDropMode.InternalMove)
        self.pageTblWidget.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.pageTblWidget.setDragDropOverwriteMode(False)
        self.pageTblWidget.setDropIndicatorShown(True)
        self.pageTblWidget.setShowGrid(False)
        self.pageTblWidget.dropEvent = self.tableDropEvent

        # self.pageTblWidget.item(1,1).setFlags(Qt.ItemFlag.ItemIsSelectable)
        # self.pageListWidget.rowMoved.connect(lambda: print("moved row"))

        # NOTE: Resize cells
        self.pageTblWidget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for idx in range(1, self.pageTblWidget.horizontalHeader().count()):
            self.pageTblWidget.horizontalHeader().setSectionResizeMode(idx, QHeaderView.ResizeMode.ResizeToContents)

        mainGridLayout.addWidget(self.pageTblWidget, 0, 0, 4, 2)
        
        # Add right image sidebar
        mainGridLayout.addWidget(QLabel('Image Preview'), 0, 3)
        self.imgPreview = QLabel()
        # TODO: Set the page for image preview? (forgot actual note)
        # page = self.readable.getPage(len(self.readable.pageMapping)//2, cacheOnly=False)
        # self.imgPreview.setPixmap(QPixmap.fromImage(page.scaledToHeight(PageEditorAdv.IMG_PREVIEW_WIDTH), Qt.ImageConversionFlag.AutoDither))
        self.imgPreview.setFixedHeight(PageEditorAdv.IMG_PREVIEW_HEIGHT)
        mainGridLayout.addWidget(self.imgPreview, 1, 3)
        saveBtn = QPushButton("Save")
        mainGridLayout.addWidget(saveBtn, 2, 3)
        saveBtn.clicked.connect(self.saveFullMapping)
        saveBtn.setStyleSheet(f"background: {AppPalette.confirm_color}; color: {AppPalette.font_color}")

        self.cellChanged(0, 0, None, None) # force set page preview

        # Set actions
        self.hideKBAction = QAction(self)
        self.hideKBAction.setShortcut(Qt.Key.Key_H)
        self.hideKBAction.triggered.connect(self.triggerHide)
        self.addAction(self.hideKBAction)

        self.layout().addWidget(headerFrame)
        self.layout().addWidget(contentFrame)
        
    def tableDropEvent(self, dropEvent:QDropEvent):
        """
        Handle dropping rows correctly in the QTableWidget.
        Used the commit https://codereview.qt-project.org/c/qt/qtbase/+/581090
        for reference but mostly self implemented
        """

        if (dropEvent.source() != self.pageTblWidget or 
            (dropEvent.dropAction() != Qt.DropAction.MoveAction and 
                self.pageTblWidget.dragDropMode() != QTableView.DragDropMode.InternalMove)):
            QTableView.dropEvent(self, dropEvent)

        if (not dropEvent.isAccepted()): 
            
            selIdxList:List[QModelIndex] = self.pageTblWidget.selectedIndexes()
            # selItems = self.pageListWidget.selectedItems()

            selRowList:List[Tuple[QModelIndex]] = []
            row_idx = -1
            lastRow = -1
            currRow = None
            
            while len(selIdxList) > 0:
                item = selIdxList.pop(-1) # reverse iteration for proper insertion
                row_idx = item.row()
                
                if lastRow != row_idx:
                    if currRow:
                        selRowList.append(tuple(currRow))
                    currRow = []
                    lastRow = row_idx
                currRow.append(item)
            # Add final currRow
            selRowList.append(tuple(currRow))

            # Right now lets use above cursor
            indexUnderCursor = self.pageTblWidget.indexAt(dropEvent.position().toPoint())
            row_idx = indexUnderCursor.row()
            # visualRect = self.pageListWidget.visualRect(indexUnderCursor)
            indcPos = self.pageTblWidget.dropIndicatorPosition()
            drop_row_idx = row_idx + (0 if indcPos == QTableView.DropIndicatorPosition.AboveItem else +1)
            COL_NUM = self.pageTblWidget.columnCount()

            # FIXME: For multiple rows, need to keep track of position
            # Seems that the table doesn't update indexes until next frame
            # so row_indexes must be shifted on insert/remove
            selRowIdxs = [row[0].row() for row in selRowList]
            # selRowList.sort(key=lambda row: -row[0].row())
            for i, sel_row_idx in enumerate(selRowIdxs):
                self.logger.info(f"Moving sel row {sel_row_idx} -> {drop_row_idx}")
                rowItems = [self.pageTblWidget.takeItem(sel_row_idx,n) for n in range(0,COL_NUM)]
                self.pageTblWidget.removeRow(sel_row_idx)
                if (drop_row_idx > sel_row_idx):
                    drop_row_idx -= 1
                self.pageTblWidget.insertRow(drop_row_idx)
                [self.pageTblWidget.setItem(drop_row_idx, n, item) for n,item in enumerate(rowItems)]
                for nxt_idx in range(i, len(selRowIdxs)):
                    if (selRowIdxs[nxt_idx] > drop_row_idx):
                        selRowIdxs[nxt_idx] += 1
                
            # print("swapped")
            dropEvent.accept()
            # NOTE: If I try and select at this time, the inserted row is deleted
            # I have no clue why, this is why I dislike systems that mess around with data arbitarily
            # self.pageTblWidget.selectRow(6)
            return

        # Use default behaviour
        if (not dropEvent.isAccepted()):
            QAbstractItemView.dropEvent(self, dropEvent)

    def addPageToTable(self, fullPage:Volume.FullVolumePage, row_idx:int):
        """
        Create a list of TableWidgetItems from a full page
        """
        # only for VolumeMode, has a special locked version
        if isinstance(fullPage, Comic):
            comic:Comic = fullPage
            page_widget = QTableWidgetItem(f'{comic.details.title} ({comic.pageCount} pages)')
            page_widget.setData(PageEditorAdv.COVER_IMG_ROLE, comic.coverImageFileName)
            # page_widget.setData(Qt.ItemDataRole.UserRole, comic.coverImageCF_PgIdx)
            c_index = self.readable.contentList.index(comic)
            page_widget.setData(PageEditorAdv.COMIC_ROLE, c_index)
            # page_widget.setData(PageEditorAdv.CF_ROLE, comic)
            page_widget.setBackground(Qt.GlobalColor.darkMagenta)
            
            
            self.pageTblWidget.setItem(row_idx, PageEditorAdv.FILENAME_COL, page_widget)
            return

        # Either FullReadableMapping or FullVolumeMapping
        comicFile:ComicFile = fullPage[0]
        directoryList = comicFile.getDirectoryList()
        file_idx:int = fullPage[1]
        visible:bool = fullPage[2]
        if self.volumeMode:
            chapterFlag:bool = fullPage[3]

        # cf_index = self.readable.getAllComicFiles().index(comicFile)

        page_widget = QTableWidgetItem(directoryList[file_idx])
        page_widget.setData(PageEditorAdv.CF_FILE_IDX_ROLE, file_idx)
        page_widget.setData(PageEditorAdv.CF_ROLE, comicFile) # TODO: Account for volume
        page_widget.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
        self.pageTblWidget.setItem(row_idx, PageEditorAdv.FILENAME_COL, page_widget)

        visibleCheckbox = QTableWidgetItem()
        visibleCheckbox.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
        visibleCheckbox.setTextAlignment(Qt.AlignmentFlag.AlignHCenter)
        visibleCheckbox.setData(Qt.ItemDataRole.UserRole, visible)
        self.pageTblWidget.setItem(row_idx, PageEditorAdv.VISIBLE_COL, visibleCheckbox)
        self.setCellDisplay(row_idx, PageEditorAdv.VISIBLE_COL)

        # TODO: Do this better
        coverText = "nope"
        coverItem = QTableWidgetItem(coverText)
        self.pageTblWidget.setItem(row_idx, PageEditorAdv.COVER_COL, coverItem)
        
        retItems = [page_widget, visibleCheckbox, coverItem]

        # TODO: Also do this better
        if self.volumeMode:
            chpCheckbox = QTableWidgetItem()
            chpCheckbox.setData(Qt.ItemDataRole.CheckStateRole, chapterFlag)
            chpCheckbox.setCheckState(Qt.CheckState.Checked if chapterFlag else Qt.CheckState.Unchecked)
            retItems.append(chpCheckbox)
            self.pageTblWidget.setItem(row_idx, PageEditorAdv.CHAPTER_COL, chpCheckbox)

        # self.pageTblWidget.
        return retItems

    def setTableFromFullPageMapping(self):
        "Set table contents and settings from readable fullPageMapping"

        self.pageTblWidget.clearContents()
        if isinstance(self.readable, Volume):
            fullPageMapping = self.readable.getFullContentMapping()
        else:
            fullPageMapping = self.readable.getFullPageMapping()
            
        self.pageTblWidget.setRowCount(len(fullPageMapping))

        for row_idx, page in enumerate(fullPageMapping):
            self.addPageToTable(page, row_idx)

    def sngClickedCell(self, row_idx:int, col_idx:int):
        "Handles specific toggles of cells when double-clicked"

        if (col_idx == PageEditorAdv.VISIBLE_COL):
            # toggle hidden/chapter flag
            editItem = self.pageTblWidget.item(row_idx, col_idx)
            
            editItem.setData(Qt.ItemDataRole.UserRole, 
                             not editItem.data(Qt.ItemDataRole.UserRole))
            
            self.setCellDisplay(row_idx, col_idx)
        
    def setCellDisplay(self, row_idx:int, col_idx:int):
        "Change display of cell based on page content"

        editItem = self.pageTblWidget.item(row_idx, col_idx)

        if (col_idx == PageEditorAdv.VISIBLE_COL):
            visible = editItem.data(Qt.ItemDataRole.UserRole)
            icon_path = str(getDataFile("visible_icon.png", extra_path="icons")) if visible else \
                str(getDataFile("hidden_icon.png", extra_path="icons"))
            editItem.setIcon(QIcon(icon_path))
            
            for curr_col in range(self.pageTblWidget.columnCount()):
                item = self.pageTblWidget.item(row_idx, curr_col)
                if item:
                    item.setBackground(Qt.GlobalColor.gray if not visible else Qt.GlobalColor.transparent)
                # editItem.setBackground(Qt.GlobalColor.gray)
            # editItem.setData(Qt.ItemDataRole.UserRole, checked)

    def cellChanged(self, row_idx:int, col_idx:int, prev_row_idx:int, prev_col_idx:int):
        "Only used to track & update the img preview page. Other selections are ignored"

        if (col_idx != PageEditorAdv.FILENAME_COL):
            return

        filename_item = self.pageTblWidget.item(row_idx, PageEditorAdv.FILENAME_COL)

        cover_filename = filename_item.data(PageEditorAdv.COVER_IMG_ROLE)
        if (cover_filename):
            page = ComicFile.createQImageFromReaderFN(str(cover_filename))
        else:
            file_idx:int = filename_item.data(PageEditorAdv.CF_FILE_IDX_ROLE)
            # comicfile_idx:int = filename_item.data(PageEditorAdv.CF_ROLE)
            comicFile:ComicFile = filename_item.data(PageEditorAdv.CF_ROLE)

            # page = self.readable.getAllComicFiles()[comicfile_idx].getPage(file_idx)
            page = comicFile.getPage(file_idx)
        
        self.imgPreview.setPixmap(
            QPixmap.fromImage(
                page.scaledToHeight(PageEditorAdv.IMG_PREVIEW_HEIGHT, Qt.TransformationMode.SmoothTransformation), 
            Qt.ImageConversionFlag.AutoDither))
        
    def setCoverImage(self):
        "Change the cover image based on button click"

        # TODO: Disable button if no row is selected
        selItems = self.pageTblWidget.selectedItems()
        if not selItems:
            return
        cf:ComicFile = selItems[0].data(PageEditorAdv.CF_ROLE)
        file_idx:int = selItems[0].data(PageEditorAdv.CF_FILE_IDX_ROLE)

        # NOTE: Slightly roundabout method since page_idx might not exist
        # Get image with internal program, then set again
        # Might be better 
        self.readable.coverImageCF_PgIdx = (cf, file_idx)
        qimg = self.readable.getInternalCoverThumbnail()
        self.readable.setCoverThumbnail(directQImg=qimg)
        self.readable.coverImageCF_PgIdx = (cf, file_idx)

    def resetPageMapping(self):
        """
        Reset page mapping for readable. 
        """

        if isinstance(self.readable, Volume):
            #NOTE: Regenerate the fullPageMapping from Volume, don't change content
            self.setTableFromFullPageMapping()
            return
        
        if isinstance(self.readable, Comic):
            # TODO: Don't edit the underlying Comic, need to pull the pageFnBreakSort into static
            # self.readable.comicFile.calcDirectoryList() # NOTE: Should already be calced
            # naturalSortIdxes:List[int] = Comic.pageFnBreakSort(self.comicFile.directoryList, idxesOnly=True)
            self.readable.setDefaultPageMapping()
            self.setTableFromFullPageMapping()

    def genFullPageMapping(self) -> Union[Readable.PageMapping, Volume.ContentMapping]:
        """
        Generate full Page Mapping based on table contents 
        and saves to readable
        The return value depends on the Readable type
        """

        # Iterate through every row and output fullPageMapping
        if isinstance(self.readable, Comic):
            fullMapping:List[Tuple[int, bool]] = []
            # Get file_idx & hidden
            for row_idx in range(self.pageTblWidget.rowCount()):
                fnItem = self.pageTblWidget.item(row_idx, PageEditorAdv.FILENAME_COL)
                file_idx = fnItem.data(PageEditorAdv.CF_FILE_IDX_ROLE)
                hiddenItem = self.pageTblWidget.item(row_idx, PageEditorAdv.VISIBLE_COL)
                visibleBool = hiddenItem.data(Qt.ItemDataRole.UserRole)
                fullMapping.append((self.readable.comicFile, file_idx, visibleBool))
            
            return fullMapping

        else: # is Volume

            # Keep track of CF pages to generate the full mapping at once
            cf_dictToVComic:Dict[ComicFile, List[Readable.FullPageMapping]] = {}
            
            # Chapter must cover all active pages, or PageEditor will not allow a save
            # TODO: Move that check & raise exception
            currComicFile:ComicFile = None
            currVComicPgMap:Readable.FullPageMapping = None
            contentListWPages:List[Tuple[ComicFile, int, Readable.FullPageMapping] | Comic] = []
            # allComicFiles = self.readable.getAllComicFiles()
            # Edge case where ComicFile starts with hiddenPages, so the chapter should be ignored?
            hiddenChp:List[Volume.ContentMapping] = []

            for row_idx in range(self.pageTblWidget.rowCount()):
                fnItem = self.pageTblWidget.item(row_idx, PageEditorAdv.FILENAME_COL)
                if fnItem.data(PageEditorAdv.COVER_IMG_ROLE):
                    # Only locked Comic rows have this
                    # comic = self.readable.contentList[fnItem.data(PageEditorAdv.CF_ROLE)]
                    comic = self.readable.contentList[fnItem.data(PageEditorAdv.COMIC_ROLE)]
                    contentListWPages.append(comic) # TODO: Get the comic via contentList and add here
                    currComicFile = None
                    continue
                
                file_idx = fnItem.data(PageEditorAdv.CF_FILE_IDX_ROLE)
                # cf = allComicFiles[fnItem.data(PageEditorAdv.CF_ROLE)]
                cf = fnItem.data(PageEditorAdv.CF_ROLE)
                chpItem = self.pageTblWidget.item(row_idx, PageEditorAdv.CHAPTER_COL)
                isChapterPage = chpItem.checkState() == Qt.CheckState.Checked
                
                if currComicFile is not cf or isChapterPage:
                    # TODO: Do chapter & chp consistency check here
                    currVComicPgMap:Volume.ContentMapping = []
                    currComicFile = cf
                    # Get 1st CF-v_comic and add all pages as hidden
                    if cf_dictToVComic.get(cf):
                        for pg_cf, i_file_idx, _pgMap in cf_dictToVComic[cf][0]:
                            currVComicPgMap.append((pg_cf, i_file_idx, False)) # backfill other pages
                    if isChapterPage:
                        contentListWPages.append((currComicFile, file_idx, currVComicPgMap))
                    cf_dictToVComic.setdefault(cf, []).append(currVComicPgMap)

                hiddenItem = self.pageTblWidget.item(row_idx, PageEditorAdv.VISIBLE_COL)
                visibleBool = hiddenItem.data(Qt.ItemDataRole.UserRole)

                for v_comic_pgmap in cf_dictToVComic[cf]:
                    # Hide pages not in this chapter
                    visiblePageBool = visibleBool if v_comic_pgmap is currVComicPgMap else False
                    v_comic_pgmap.append((cf, file_idx, visiblePageBool))

            return contentListWPages
        
    def saveFullMapping(self):
        """
        Save updated page mapping into Readable and emit close signal
        """

        if isinstance(self.readable, Volume):
            fullContentMapping = self.genFullPageMapping()
            DB_Manager.updateContentMappingFromFullMapping(self.readable, fullContentMapping)
        elif isinstance(self.readable, Comic):
            fullPageMapping = self.genFullPageMapping()
            self.readable.setFullPageMapping(fullPageMapping)

        self.panelCloseSgl.emit()

    def triggerHide(self):
        "Hide selection"

        selIdxList:List[QModelIndex] = self.pageTblWidget.selectedIndexes()
        selRows = {midx.row() for midx in selIdxList}

        for row in selRows:
            self.sngClickedCell(row, PageEditorAdv.VISIBLE_COL)


class DetailsPane(QScrollArea):
    """
    A panel that's available for editing comic/volume data.
    This shows up in both ComicReader & Library/Shelf objects and can edit the readable details object.
    (this means that I must handle locks for editing the details urgh)
    When opened, this shows a Settings page that the user can edit.
    When the edit is saved, a signal is produced with the new information

    DetailsPanel should be reusable
    """

    backgroundColor = 'rgba(97, 58, 153, 100%)'

    MAX_HEIGHT = 800

    # detailsChanged = pyqtSignal()
    detailsCloseSgl = pyqtSignal()

    def __init__(self, gblSuggestWidget, parent:QWidget = None) -> None:
        "Create DetailsPanel, readable to be added later"
        super().__init__(parent)

        # Variable declare
        self.readable:Readable = None  # readable to be edited
        self.locked:bool = True             # locked editing
        self.dirtyFlags:Set = set()         # ref to dirty values
        self.logger:logging.Logger = logging.getLogger("DetailsPane")
        self.gblSuggestWdg:SuggestionWidget = gblSuggestWidget

        # Internal Widgets and styling
        self.containerWidget = QWidget()
        self.contnLayout = QVBoxLayout()
        self.containerWidget.setLayout(self.contnLayout)
        
        self.setWidget(self.containerWidget)
        self.setVerticalScrollBar(TransparentScrollBar(autoHide=False, bg_color=AppPalette.scroll_pink_color))
        # self.verticalScrollBar()
        # TODO: Size should be editable via style sheet
        # TODO: Disable horizontal, should never be larger than main window
        self.setObjectName("DetailPane")
        self.setStyleSheet(f"""
        QFrame[objectName*="DetailPane"] {{
            border: 1px solid %s;
        }}
        """ % AppPalette.popup_border_color)

        self.resizeEvent = self.resizeHandler # override resize
        # self.containerWidget.resize(450, DetailsPane.MAX_HEIGHT)
        self.setMinimumSize(450, 450)
        self.containerWidget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.MinimumExpanding)

        self.containerWidget.setStyleSheet("""
        QWidget {
            background: %(popup_bg)s;
            color: %(font_color)s;
        }
        QToolTip {
                background-color: %(tooltip_bg)s;
                font: %(tooltip_font)s;
                color: %(font_color)s;
                padding: 1px;
                border: none;
            }
        """ % {
            "popup_bg": AppPalette.popup_bg_color,
            "font_color": AppPalette.font_color,
            "tooltip_font": AppPalette.tooltip_font,
            "tooltip_bg": AppPalette.tooltip_bg,
        }
        )
        # NOTE: There's a bug in PyQt6 that affects tooltip colors. This is a bandaid til that's fixed

        # Header
        self.header = QFrame()
        self.header.setLayout(QHBoxLayout())
        self.header.layout().setAlignment(Qt.AlignmentFlag.AlignBottom)

        # Add editable fields within the container widget.
        # TODO: Make ☰ an icon instead
        self.indpTitle = QLabel("☰Details Pane")
        self.indpTitle.setFont(QFont("Candara", 18, QFont.Weight.Bold))
        self.indpTitle.setStyleSheet("color: white")

        self.virtualCheckbox = QCheckBox("Virtual")
        self.virtualCheckbox.setFont(QFont(AppPalette.font_name, 12, QFont.Weight.Bold))
        self.virtualCheckbox.setStyleSheet(f"""
            {AppPalette.qcheckbox_stylesheet}""")
        self.virtualCheckbox.checkStateChanged.connect(self.updateVirtualState)

        self.header.layout().addWidget(self.indpTitle)
        self.header.layout().addWidget(self.virtualCheckbox)

        self.byteSize = QLabel("Size")
        self.byteSize.setFont(QFont("Candara", 8))
        self.byteSize.setStyleSheet("color: lightgray")

        self.buttonContnr = QWidget()
        self.buttonContnr.setLayout(QHBoxLayout())
        self.dragBtn = QPushButton("Drag")
        self.saveChgBtn = QPushButton("Save")
        self.exitBtn = QPushButton("Exit")

        self.openPageEditor = QPushButton("PageEditor")

        self.dragBtn.setMaximumWidth(100)
        
        self.saveChgBtn.setDisabled(True)
        self.saveChgBtn.setStyleSheet("""
            QPushButton {background: forestgreen}
            QPushButton::disabled {background: gray}""")
        self.saveChgBtn.clicked.connect(self.updateReadableDetails)

        self.exitBtn.setStyleSheet("background: red")
        self.exitBtn.clicked.connect(lambda: self.detailsCloseSgl.emit())

        def openPageEditor(mouseEvent:QMouseEvent):
            pg = PageEditorAdv(self.readable, self.parentWidget())
            pg.show()
            # pg.move(30, 30)
            pg.panelCloseSgl.connect(lambda: pg.deleteLater())

        self.openPageEditor.clicked.connect(openPageEditor)
        # I need variables to tie text -> properties

        # self.buttonContnr.layout().addWidget(self.dragBtn)
        self.buttonContnr.layout().addWidget(self.saveChgBtn)
        self.buttonContnr.layout().addWidget(self.exitBtn) 
        self.buttonContnr.layout().addWidget(self.openPageEditor) 
        # self.buttonContnr.layout().addWidget(self.cursorSplitBtn)
        
        self.header.layout().addWidget(self.dragBtn)
        # self.header.layout().addWidget(self.exitBtn)

        self.comicFileDetails = QLabel("ComicFileDetails")
        self.comicFileDetails.setFont(QFont("Consolas", 9))
        self.comicFileDetails.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        
        # NOTE: Adding variables to display 
        self.titleStng = SettingsProperty(title='Title', 
            desc='Default Readable title, usually in English or Romanji', 
            type=SettingsProperty.Type.STRING, value='title here')
        
        self.cursorSplitBtn = QPushButton("TitleSplit")
        self.cursorSplitBtn.clicked.connect(self.splitTitle)
        # TODO: Would love this btn to be where the dirtyFlag is
        self.titleStng.addHeaderButton(self.cursorSplitBtn)
        
        # TODO: Change icon when text is selected
        def updateCursorSplitIcon():
            text = ("SplitLeftToJpn" 
                    if self.titleStng.textBox.textCursor().selectedText() == '' 
                    else "SplitSelectToJpn")
            self.cursorSplitBtn.setText(text)

        self.titleStng.textBox.selectionChanged.connect(
            updateCursorSplitIcon
        )
        # -------------------------------------------------
        
        self.jpnTitleStng = SettingsProperty(title='JpnTitle',
            desc='Japanese title, Romanji or Kanji', 
            value="jpntitles here:")
        

        # NOTE: Move descriptions into Comic* instead of 
        self.artistStng = SettingsProperty(title="Artists:",
            desc="IndexList of artists that created this work.",
            value=None, type=SettingsProperty.Type.INDEX, suggestWidget=gblSuggestWidget)
            
        self.groupStng = SettingsProperty(title="Groups:",
            desc="IndexList of groups that created this work.",
            value=None, type=SettingsProperty.Type.INDEX, suggestWidget=gblSuggestWidget)

        self.tagsStng = SettingsProperty(title="Tags:",
            desc="IndexList of tags contained in this work",
            value=None, type=SettingsProperty.Type.INDEX, suggestWidget=gblSuggestWidget)
        
        self.volumeEditor = VolumeComicListEditor()

        self.endLabel = QLabel('End') # NOTE: Helper function

        # Group elements and add them to layout
        defaultComicElem:List[QWidget] = [
            self.header, self.comicFileDetails, self.byteSize,
            self.buttonContnr,
            self.volumeEditor, # self.pageEditor,
            self.titleStng, self.jpnTitleStng,
            self.artistStng, self.groupStng, self.tagsStng,
            self.endLabel
        ]

        self.stngs:List[SettingsProperty] = [ # Only for elem focus change
            self.titleStng, self.jpnTitleStng,
            self.artistStng, self.groupStng, self.tagsStng
        ]

        for elem in defaultComicElem:
            # elem:QWidget
            elem.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
            # self.logger.info(f"elem is {elem.sizeHint()}")
            self.contnLayout.addWidget(elem, alignment=Qt.AlignmentFlag.AlignTop)
            if isinstance(elem, SettingsProperty):
                elem.isValueDiffSgl.connect(self.handleValueDiffSgl)
                elem.textBox.focusNextSgl.connect(partial(self.focusNextPrevSetting, checked=None, focusNext=True))
                elem.textBox.focusPrevSgl.connect(partial(self.focusNextPrevSetting, checked=None, focusNext=False))
            if isinstance(elem, VolumeComicListEditor):
                elem.isValueDiffSgl.connect(self.handleValueDiffSgl)
        
        self.volumeEditor.isValueDiffSgl.connect(self.handleValueDiffSgl)
            
        # TODO: Set minimum size to height of parent
        self.contnLayout.addStretch(5)
        self.contnLayout.setSpacing(0)

        # Create prop maps of names TODO: Make static in the class
        self.indexFlagMap:Dict[SettingsProperty, DB_Manager.IndexBook] = {
            self.tagsStng: DB_Manager.tagIndexBook,
            self.artistStng: DB_Manager.artistIndexBook,
            self.groupStng: DB_Manager.groupIndexBook,
        }

        self.propMap:Dict[SettingsProperty, str] = {
            self.titleStng: Readable.Details.Prop.TITLE,
            self.jpnTitleStng: Readable.Details.Prop.JPN_TITLE
        }

        self.saveAction = QAction("Save")
        self.saveAction.setShortcuts([QKeySequence.StandardKey.Save])
        self.saveAction.triggered.connect(self.updateReadableDetails)
        self.saveChgBtn.addAction(self.saveAction)

        self.closeAction = QAction("Close")
        self.closeAction.setShortcuts([QKeySequence(QKeySequence.StandardKey.Cancel)])
        self.closeAction.triggered.connect(lambda: self.detailsCloseSgl.emit())
        self.exitBtn.addAction(self.closeAction)

        self.focusNextAction = QAction("Focus Next")
        self.focusNextAction.setShortcuts([QKeySequence(Qt.Key.Key_Shift, Qt.Key.Key_Down), 
                                            QKeySequence(Qt.Key.Key_PageDown)])
        self.focusNextAction.triggered.connect(self.focusNextPrevSetting)

        self.focusPrevAction = QAction("Focus Prev")
        self.focusPrevAction.setShortcuts([QKeySequence(Qt.Key.Key_Shift + Qt.Key.Key_Up), 
                                            QKeySequence(Qt.Key.Key_PageUp)])
        self.focusPrevAction.triggered.connect(partial(self.focusNextPrevSetting, focusNext=False))
        
        self.addActions([self.focusNextAction, self.focusPrevAction])
        

    def focusNextPrevSetting(self, checked, focusNext=True):
        "Switch focus to the next element"

        # self.logger.info(f"Focusing next? {focusNext}")
        p_dir:int = 1 if focusNext else -1
        focusWidget = self.focusWidget()
        for idx, elem in enumerate(self.stngs):
            if elem.textBox == focusWidget:
                self.stngs[(idx+p_dir) % len(self.stngs)].textBox.setFocus(Qt.FocusReason.MouseFocusReason)
                return

        # not focused on a SettingsProperty, just pick the first one
        self.stngs[0].textBox.setFocus()

        # self.focusNextPrevChild(focusNext)
        # while not isinstance(self.focusWidget(), QCustomTextEdit):
        #     self.logger.info(f"Skip")
        #     self.focusNextPrevChild(focusNext)
        self.logger.info(f"{self.focusWidget()} in DetailPane")

    def setReadable(self, readable:Readable):
        """
        Set values and editable properties to display
        Also shift display depending on volume/comic view
        """
        
        # Disconnect last readable
        if self.readable:
            self.readable._antenna.detailChangedSgl.disconnect(self.refreshReadableDetails)

        self.readable = readable
        self.readable._antenna.detailChangedSgl.connect(self.refreshReadableDetails)

        self.refreshReadableDetails()
        # NOTE: Need to resize the containerWidget here so the scrollbar matches
        #       But sometimes the parent sizeHint is wrong and it breaks
        # self.containerWidget.resize(self.sizeHint().width(), self.containerWidget.sizeHint().height())

    def refreshReadableDetails(self):
        """
        Update readable details & detail fields
        """

        if self.readable.isNotInDB:
            self.saveChgBtn.setText('Create*')

        self.comicFileDetails.setText(','.join([cf.filepath.name for cf in self.readable.getAllComicFiles() if cf]))
        self.comicFileDetails.setToolTip('\n'.join([str(cf.filepath) for cf in self.readable.getAllComicFiles() if cf]))

        totalBytes:int = sum([cf.getByteSize() for cf in self.readable.getAllComicFiles() if cf])
        volumeAt:str = '*' if self.readable.isVolume else ''
        self.byteSize.setText(f'Size: {bytesToUnits(totalBytes)}{volumeAt}')

        self.titleStng.setValue(self.readable.details.title)
        self.jpnTitleStng.setValue(self.readable.details.jpnTitle)

        self.artistStng.setIndexValue(self.readable.details.artists,
            list(DB_Manager.bookByArtist.keys()))

        self.groupStng.setIndexValue(self.readable.details.groups,
            [indexTerm for indexTerm in DB_Manager.bookByGroup.keys()])
        
        self.tagsStng.setIndexValue(self.readable.details.tags, 
            list(DB_Manager.tagMasterIndexSet))

        self.volumeEditor.setVisible(self.readable.isVolume)
        if self.readable.isVolume:
            self.volumeEditor.setContentList(self.readable)
        else:
            self.volumeEditor.clearValue()

        self.virtualCheckbox.setChecked(self.readable.isVirtual)
        self.virtualCheckbox.setEnabled(not self.readable.isVolume)

    def resizeHandler(self, resizeEvent:QResizeEvent):
        " Resize container widget"
        self.logger.debug(f"Detail Pane SA is {resizeEvent.size()} {resizeEvent.oldSize()}")
        # Send resize to lib container widget
        # self.resize(resizeEvent.size().width(), 600)
        # self.containerWidget.resize(resizeEvent.size().width(), DetailsPane.MAX_HEIGHT)
        # rs_size = resizeEvent.size()
        # self.containerWidget.resize(resizeEvent.size().width(), self.containerWidget.sizeHint().height())
        self.containerWidget.resize(resizeEvent.size().width(), max(resizeEvent.size().height(), self.containerWidget.sizeHint().height()))

    def handleValueDiffSgl(self, setWidget, bool_value):
        "Keep a running tab of changed values"

        if bool_value:
            self.dirtyFlags.add(setWidget)
        elif setWidget in self.dirtyFlags:
            self.dirtyFlags.remove(setWidget)

        self.saveChgBtn.setDisabled(not (len(self.dirtyFlags) > 0))

    def updateReadableDetails(self):
        "Detail Pane updates the readable based on current values"

        # Check if Readable is in DB, else add
        if self.readable.isNotInDB:
            # NOTE: Adding Volume updates contentList which will set all props and trigger detail update
            # This causes all data in DetailPane to get overwritten which is not intended
            self.readable._antenna.detailChangedSgl.disconnect(self.refreshReadableDetails)
            DB_Manager.addNewReadableToDB(self.readable)
            self.readable._antenna.detailChangedSgl.connect(self.refreshReadableDetails)
            self.saveChgBtn.setText('Save')

        dirtySettings:Set[SettingsProperty] = self.dirtyFlags.copy()
        # NOTE: Flags will be cleared when the values are reset
        
        for settingProp in dirtySettings:

            if settingProp in self.propMap:
                propName = self.propMap[settingProp]
                old_value = self.readable.details.getProp(propName)

                DB_Manager.modifyReadableProperty(self.readable, propName, settingProp.getValue())
                # settingProp.setValue(self.readable.details.getProp(propName))

                self.logger.info(f"Saved & Updated prop {propName} from {old_value} to {self.readable.details.getProp(propName)}")
            
            elif settingProp in self.indexFlagMap: 
                indexStrList = settingProp.getValue()
                currIndexBook = self.indexFlagMap[settingProp]

                indexFlag = self.indexFlagMap[settingProp].indexFlag
                detailPropName = self.indexFlagMap[settingProp].indexPropName
                newIndexSet = set([IndexTerm(i_str, indexFlag) for i_str in indexStrList])
                
                # NOTE: Inefficient set conversion but can't spend time here
                readableIndexSet:Set[IndexTerm] = self.readable.details.getProp(detailPropName).int_indexSet
                removeDiff:Set[IndexTerm] = readableIndexSet - newIndexSet
                addDiff:Set[IndexTerm] = newIndexSet - readableIndexSet

                oldSet = readableIndexSet.copy()

                DB_Manager.updateReadableProperty(self.readable,
                    currIndexBook.indexPropName, remove_prop=removeDiff, add_prop=addDiff)
                
                # settingProp.setIndexValue(self.readable.details.getProp(detailPropName), 
                #     optObjList=list(currIndexBook.indexMasterSet))
        
                self.logger.info(f"Saved/Updated prop {currIndexBook.indexPropName} from {oldSet} to {newIndexSet}")

            elif settingProp == self.volumeEditor:
                newContentList:List[Readable] = settingProp.getValue()

                DB_Manager.updateReadableProperty(self.readable, Volume.JSONName.CONTENT_LIST, None, newContentList)
                pass
            # elif settingProp == self.pageEditor:
                # pass

        self.readable._antenna.detailChangedSgl.emit()
        # NOTE: If wasNew, close this

    def updateVirtualState(self, checkState:int):
        """
        Change the virtual flag of this Readable. Will be ignored for Volumes
        """

        checkBool = checkState == Qt.CheckState.Checked
        DB_Manager.updateReadableVirtualState(self.readable, checkBool)

    def splitTitle(self):
        """Split the title of the Readable between English & Japanese"""

        title = self.titleStng.value
        jpn_title, [st_idx, _end_idx] = self.titleStng.getSelectedText()

        # if selection is None, right side of cursor is english name
        if (jpn_title == ''):
            cursor_loc = self.titleStng.textBox.textCursor().anchor()
            jpn_title, title = title[:cursor_loc], title[cursor_loc:]
        else:
            title = title[:st_idx]

        self.titleStng.setValue(title.strip(), False)
        self.jpnTitleStng.setValue(jpn_title.strip(), False)
