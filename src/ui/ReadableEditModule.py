
import logging
from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

from data.ReadableModule import Readable
from ui.UIWidgets import SearchWidget, SuggestionWidget, SettingsProperty, \
     TransparentScrollBar, SettingsProperty, QCustomTextEdit, TagWidget

from data.DatabaseModules import DB_Manager
from data.IndexModule import IndexSet, IndexTerm, IndexTagColor
from data.AppSettings import AppPalette
from typing import List, Tuple

class QuickTagPanel(QFrame):
    """
    Panel showing all tags of a Readable 
    Designed to be a faster way of adding & removing tags

    Auto focuses to textedit when opened
    """

    MAX_HEIGHT = 800

    panelCloseSgl = pyqtSignal()

    def __init__(self, gblSuggestWidget, readable:Readable, parent:QWidget = None) -> None:
        "Create Quick Tag, add Readable later"
        super(QuickTagPanel, self).__init__(parent=parent)
    
        self.readable:Readable = readable
        self.logger:logging.Logger = logging.getLogger("QuickTagPanel")
        self.gblSuggestWdg:SuggestionWidget = gblSuggestWidget
        self.rdbTagList:IndexSet = readable.details.tags
        # self.allTagsList =  # all tags
        self.currTagList = list(DB_Manager.tagMasterIndexSet) # grab ref to all tags
        self.undoQueue:List[Tuple[str, bool]] = [] # Keep track of all actions and allow for undo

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
        
        comicDetail = QLabel(readable.details.title)
        comicDetail.setFont(QFont("Candara", 10))
        self.titleFrame.layout().addWidget(comicDetail)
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

        self.removeToggleBtn = QToolButton()
        # TODO: Use icons instead of text
        self.removeToggleBtn.setCheckable(True)
        self.removeToggleBtn.setToolTip("Click to toggle removing/adding tag to readable.\nUse Ctrl+Shift+Z to undo any action.")
        # self.removeToggleBtn.setflat(True)
        self.removeToggleBtn.toggled.connect(self.handleRemoveChanged)
        # NOTE: The checked button has some gradient/dithering on it
        self.removeToggleBtn.setStyleSheet("""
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

        lowerbox.layout().addWidget(self.removeToggleBtn)
        lowerbox.layout().addWidget(self.tagsTextBox)
        centerLayout.addWidget(lowerbox)

        # Setting the toggle alone doesnt trigger this, so manually calling once
        self.removeToggleBtn.setChecked(False)
        self.handleRemoveChanged(self.removeToggleBtn.isChecked())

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
            self.currTagList = list(self.rdbTagList)
            self.removeToggleBtn.setText('-')
        else:
            self.currTagList = list(DB_Manager.tagMasterIndexSet)
            self.removeToggleBtn.setText('+')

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
        self.updateReadableTagList(new_index_text, self.removeToggleBtn.isChecked())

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
            self.removeToggleBtn.setChecked(minus_key)
            # keyEvent is handled, do not put in textbox
            keyEvent.accept()
            return True

        if keyEvent.key() in [Qt.Key.Key_Return]:
            # Add the current text as a new index
            edit_str = self.tagsTextBox.getEditablePlainText().strip()
            if edit_str == "": # ignore empty string
                return False
            
            self.updateReadableTagList(edit_str, self.removeToggleBtn.isChecked())
            keyEvent.accept()

            if self.tagsTextBox.suggestWidget:
                self.tagsTextBox.suggestWidget.hide()
            return True
        
    def updateReadableTagList(self, modified_tag:str, removeTag:bool):
        """
        Update the indexList in the readable
        """

        # removeTag = self.removeToggleBtn.isChecked()
        
        if (removeTag and modified_tag in self.rdbTagList.strList):
            # check if in indexList, and remove if so
            self.logger.info(f"Removing tag {modified_tag}")
            removeIndexSet = set([IndexTerm(modified_tag, IndexTerm.Flag.TAG)])
            DB_Manager.updateReadableProperty(self.readable,
                    DB_Manager.tagIndexBook.indexPropName, remove_prop=removeIndexSet)
            self.undoQueue.append((modified_tag, removeTag))
        elif not removeTag and modified_tag not in self.rdbTagList.strList:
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
        self.handleRemoveChanged(self.removeToggleBtn.isChecked())
            
    def refreshReadableTagList(self):
        "Show tags in scrollbar"

        # Get tag frame, sort tags

        sortedTagList = list(self.rdbTagList.int_indexSet)
        sortedTagList.sort(key= lambda idxTerm: idxTerm.displayStr)
        tagLayout = self.tagFrame.layout()

        # Have to remove the spacer
        tagLayout.removeItem(self.spacer)

        while tagLayout.count() < len(sortedTagList):
            new_tag = TagWidget()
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