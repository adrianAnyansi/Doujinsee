# UI Widgets

from enum import auto
import logging
from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *
from typing import Optional, List, Dict, Tuple

from dds_utils import parseSearchString, SearchExp

class TransparentScrollBar(QScrollBar):

    scrollBarCSS = """
    QScrollBar::add-line {
        height: 0px;
        width: 0px;
    }
    QScrollBar::sub-line {
        height: 0px;
        width: 0px;
    }
    QScrollBar::handle {
        background: pink;
    }
    QScrollBar:vertical, QScrollBar:horizontal
    {
        background: transparent;
        border: none;
        margin: 0px;
    }
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
        background: none;
    }
    """

    def __init__(self, autoHide=True, parent=None, scrollBarLink=None):
        super(TransparentScrollBar, self).__init__(parent=parent)
        
        # self.parent = parent
        self.logger = logging.getLogger('Transparent Scroll')
        self.setStyleSheet(TransparentScrollBar.scrollBarCSS)

        self.scrollBarLink = scrollBarLink

        self.opacityEFX:QGraphicsOpacityEffect = QGraphicsOpacityEffect()
        self.setGraphicsEffect(self.opacityEFX)

        if scrollBarLink:
            self.valueChanged.connect(self.updateSliderValue)
        
        # set up animation
        self.autoHide = autoHide
        if autoHide:
            self.hoverFade:QPropertyAnimation = QPropertyAnimation(self.opacityEFX, bytes("opacity", 'utf8'))
            # self.hoverFade:QPropertyAnimation = QPropertyAnimation(self, bytes("windowOpacity", 'utf8'))
            self.hoverFade.setDuration(400) # .25s
            self.hoverFade.setStartValue(0.2)
            self.hoverFade.setEndValue(1)
            self.hoverFade.setDirection(QAbstractAnimation.Direction.Backward)
            self.hoverFade.start()
    
    def updateSliderValue(self, value):
        self.blockSignals(True) # I think blocking signals on link prevents ScrollArea update
        self.scrollBarLink.setValue(value)
        self.blockSignals(False)

    def enterEvent(self, event: QEnterEvent) -> None:
        super().enterEvent(event)
        if self.autoHide:
            self.hoverFade.setDirection(QAbstractAnimation.Direction.Forward)
            self.hoverFade.start()

    def leaveEvent(self, event:QEvent) -> None:
        super().leaveEvent(event)
        if self.autoHide:
            self.hoverFade.setDirection(QAbstractAnimation.Direction.Backward)
            self.hoverFade.start()

class IndexSuggestionWidget(QListWidget):
    """
    This widget is a pop-up that appears below search/indexEditor with a list of possible suggestions
    When Enter/Tab is pressed, and event is emitted with the selection and the popup is closed.
    """

    listObjSelected = pyqtSignal(str)
    # Might change this to be a manager that controls both the position of the suggestion box
    # and also handle events/keypresses related to this.

    # TODO: Don't understand ... notation here, seems like an any object
    def __init__(self, parent: Optional['QWidget'] = ..., startList:List[str]=None) -> None:
        super().__init__(parent)

        for obj_num in range(20):
            self.addItem(QListWidgetItem(f'obj {obj_num}'))

        self.item(2).setHidden(True)
        # self.setFixedHeight(100)
        
        # Object has an internal list of strings to suggest. 

    def showSuggestion(self, text_str:str) -> None:
        self.show()
        # filter the current list 
    
    def keyPressEvent(self, e: QKeyEvent) -> None:

        if e.key == Qt.Key.Key_Enter or e.key == Qt.Key.Key_Return:
            text = self.currentItem().text
            self.listObjSelected.emit(text)
            self.setHidden(True) # hide the thing

        # TODO: Implement list wrap on up/down
        else:
            return super().keyPressEvent(e)

# FIXME: Moving this for cleanup, finish testing
class IndexSearchWidget(QWidget):
    """
    The search widget for searching readables in a library, shelf or etc.
    It mimics the Ctrl+F finder of visual studio code.
    Up to the parent to position it.
    """
    propFmt:QTextCharFormat = None
    objFmt:QTextCharFormat = None
    compareFmt:QTextCharFormat = None
    valueFmt:QTextCharFormat = None
    operatorFmt:QTextCharFormat = None

    def setCharFormats(logger:logging.Logger):
        "Set class formats"
        IndexSearchWidget.propFmt = QTextCharFormat()
        IndexSearchWidget.propFmt.setForeground(QBrush(QColor('orange')))

        IndexSearchWidget.objFmt = QTextCharFormat()
        IndexSearchWidget.objFmt.setForeground(QBrush(QColor('darkorange')))
        
        IndexSearchWidget.compareFmt = QTextCharFormat()
        IndexSearchWidget.compareFmt.setForeground(QBrush(QColor('lightblue')))

        IndexSearchWidget.valueFmt = QTextCharFormat()
        IndexSearchWidget.valueFmt.setForeground(QBrush(QColor('teal')))

        IndexSearchWidget.operatorFmt = QTextCharFormat()
        IndexSearchWidget.operatorFmt.setForeground(QBrush(QColor('white')))

        logger.info("Set char formats for syntax")

    def __init__(self, parent:Optional[QWidget]=...):
        # Create and set search bar
        super().__init__(parent=parent)
        # self.searchWidget = QWidget(parent=self)
        self.logger = logging.getLogger('IndexSearchWidget')
        IndexSearchWidget.setCharFormats(self.logger)
        self.setLayout(QVBoxLayout())
        self.searchTextEdit = QTextEdit()

        self.searchTextEdit.setPlaceholderText("Search...")
        self.searchTextEdit.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.searchTextEdit.setCursorWidth(2)
        self.searchTextEdit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        height = self.searchTextEdit.fontMetrics().height()
        
        self.searchTextEdit.setFixedHeight(self.searchTextEdit.document().size().height()+3)
        # self.searchTextEdit.setMaximumHeight(30) # Use FontMetrics class for font sizes if necessary
        # TODO: Add X button
        self.setStyleSheet('color: snow; background-color: rgba(20,20,20,70%); font-weight: 800; white-space: pre')
        self.layout().addWidget(self.searchTextEdit)
        self.setFixedWidth(250)
        self.move(self.width()-self.width(), 0) # move this on resize
        
        self.searchTextEdit.setStyleSheet('color: lightgray; background-color: rgba(70,20,20,70%)')
        self.searchTextEdit.textChanged.connect(self.handleSearchTextStr)
        self.searchTextEdit.cursorPositionChanged.connect(self.handleCursorPosChange)
        self.searchTextEdit.superKeyPressEvent = self.searchTextEdit.keyPressEvent
        self.searchTextEdit.keyPressEvent = self.handleSearchKeyPress

    def highlightSearchString(self, search_string:str):
        "Highlight search string by encasing html within text"

        # TODO: Use QTextCharFormat for highlighting instead of HTML

        searchArr, textHintArr = parseSearchString(search_string)
        hint_pt = 0

        cursorPos:int = self.searchTextEdit.textCursor().position()
        currCursor:QTextCursor = self.searchTextEdit.textCursor()

        propFmt = QTextCharFormat()
        propFmt.setForeground(QBrush(QColor('orange')))
        hint_pt = 0
        linkFmt = {
            'obj': IndexSearchWidget.operatorFmt,
            'prop': IndexSearchWidget.propFmt,
            'value': IndexSearchWidget.valueFmt,
            'compareOp': IndexSearchWidget.compareFmt
        }

        # self.logger.info(f'string text is {search_string}')

        self.searchTextEdit.blockSignals(True)

        for searchTerm in searchArr:
            if isinstance(searchTerm, SearchExp):
                for attr in SearchExp.attrStrings:
                    if getattr(searchTerm, attr, None):
                        textHint = textHintArr[hint_pt]
                        currCursor.setPosition(textHint[0], QTextCursor.MoveMode.MoveAnchor)
                        currCursor.setPosition(textHint[1], QTextCursor.MoveMode.KeepAnchor)
                        currCursor.setCharFormat(linkFmt[attr])
                        hint_pt += 1
            elif isinstance(searchTerm, SearchExp.Term):
                textHint = textHintArr[hint_pt]
                currCursor.setPosition(textHint[0], QTextCursor.MoveMode.MoveAnchor)
                currCursor.setPosition(textHint[1], QTextCursor.MoveMode.KeepAnchor)
                currCursor.setCharFormat(IndexSearchWidget.operatorFmt)
                hint_pt += 1
        
        currCursor.setPosition(cursorPos, QTextCursor.MoveMode.MoveAnchor)

        self.searchTextEdit.setTextCursor(currCursor)
        self.searchTextEdit.blockSignals(False)

    def handleSearchTextStr(self):
        "Handle syntax highlighting of text when changed"

        # self.logger.info('text got changed')

        text_str = self.searchTextEdit.toPlainText()
        
        self.highlightSearchString(text_str)

    def handleCursorPosChange(self):
        """
        Handle text suggestions and etc when cursor position gets changed
        NOTE: this happens before textChange
        """
        # self.logger.info('cursor pos got changed')
        pass
        # NOTE: Triggered when text is inserted/deleted
        # NOTE: Handles index selection when mouse used

        cursorPosition = self.searchTextEdit.textCursor().position()
        # self.logger.info(f"Triggers when text is inserted")

    def handleSearchKeyPress(self, keyEvent:QKeyEvent):
        "Do any special handling on keys for searching"

        # self.logger.info(f'key {keyEvent.key()}')
        if keyEvent.key() == Qt.Key.Key_Return:
            # TODO: Emit event to do things
            # self.logger.info('ignoring enter press')
            pass
        else:
            self.searchTextEdit.superKeyPressEvent(keyEvent)