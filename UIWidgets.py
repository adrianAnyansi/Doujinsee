# UI Widgets

from cgitb import html
from enum import auto
from fnmatch import translate
import logging
from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *
from typing import Optional, List, Dict, Tuple

from dds_utils import FuzzyMatch, parseSearchString, SearchExp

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

    bgColour = "#202020"
    fontColour = "#DFDFDF"

    class HTMLDelegate(QStyledItemDelegate):
        
        def __init__(self, parent = None) -> None:
            super().__init__(parent)
            self.doc = QTextDocument(self)

        def paint(self, painter, option, index):
            painter.save()
            optionViewItem:QStyleOptionViewItem = QStyleOptionViewItem(option)
            self.initStyleOption(optionViewItem, index)
            self.doc.setHtml(optionViewItem.text)
            optionViewItem.text = ""
            style = QApplication.style() if optionViewItem.widget is None \
                 else optionViewItem.widget.style()
            style.drawControl(QStyle.ControlElement.CE_ItemViewItem, optionViewItem, painter)

            ctx = QAbstractTextDocumentLayout.PaintContext()
            if option.state & QStyle.StateFlag.State_Selected:
                ctx.palette.setColor(QPalette.ColorRole.Text, 
                    option.palette.color(QPalette.ColorGroup.Active, QPalette.ColorRole.HighlightedText))
            else:
                ctx.palette.setColor(QPalette.ColorRole.Text, 
                    option.palette.color(QPalette.ColorGroup.Active, QPalette.ColorRole.Text))
            
            textRect = style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, optionViewItem, None)
            if index.column() != 0:
                textRect.adjust(5,0,0,0)
            constant = 4
            margin = (option.rect.height() - optionViewItem.fontMetrics.height()) // 2
            margin = margin - constant
            textRect.setTop(textRect.top() + margin)

            painter.translate(textRect.topLeft())
            painter.setClipRect(textRect.translated(-textRect.topLeft()))
            self.doc.documentLayout().draw(painter, ctx)
            painter.restore()

        def sizeHint(self, option: 'QStyleOptionViewItem', index: QModelIndex) -> QSize:
            return super().sizeHint(option, index)

    # TODO: Don't understand ... notation here, seems like an any object, replaced with None
    def __init__(self, parent: Optional['QWidget'] = None, optionList:List[str]=[]) -> None:
        super().__init__(parent)

        delegate = IndexSuggestionWidget.HTMLDelegate(self)
        self.setItemDelegate(delegate)
        self.setStyleSheet(f"background:{IndexSuggestionWidget.bgColour}; color: {IndexSuggestionWidget.fontColour}")
        self.updateOptList(optionList)

    def updateOptList(self, optionList:List[str]) -> None:
        "Update the option list"

        self.optionList = optionList
        idx = 0

        while self.count() < len(optionList):
            self.addItem(QListWidgetItem(f'blank {self.count()}'))

        for idx in range(self.count()):
            if idx < len(optionList):
                self.item(idx).setText(optionList[idx])
                self.item(idx).setHidden(False)
            else:
                self.item(idx).setHidden(True)

        query_str = 'drunk girl'
        for i, text in enumerate(optionList):
            score, ltMatchTuple = FuzzyMatch.fuzzyMatcherWordRestricted(query_str, text)
            self.highlightItemText(self.item(i), text, ltMatchTuple)

    def filterOptionList(self, query_str:str) -> None:
        """
        Given a string, parse with fuzzyMatch and sort
        Gonna make a caching function to manage results
        """

        scoredResults = [FuzzyMatch.fuzzyMatcherWordRestricted(query_str, target_str) 
            for target_str in self.optionList]
        # NOTE: Im using dict ref cause Im lazy and I want results to be independent of string
        quickItemRef = {scoredResults[i]:self.optionList[i] for i in range(len(scoredResults))}
        scoredResults.sort(key=lambda sResult: sResult[0], reverse=True)

        # TODO: Lower stuff should be hidden
        for item_idx in range(len(scoredResults)):
            sResult = scoredResults[item_idx]
            self.highlightItemText(self.item(item_idx), quickItemRef[sResult], sResult)

    def highlightItemText(self, itemWidget:QListWidgetItem, text_str:str, ltMatchTuple:Tuple[bool]):
        """
        Structure the html text based on tuple. Change text instead of trying to match last location
        """

        startSpan = '<span style="color:blue">'
        endSpan = '</span>'
        htmlArr = []

        spanState = False
        lastIdx = 0
        for idx, b_val in enumerate(ltMatchTuple):
            if not spanState and b_val:
                htmlArr.append(text_str[lastIdx:idx])
                spanState = True
                lastIdx = idx
            elif spanState and not b_val:
                htmlArr.extend([startSpan, text_str[lastIdx:idx], endSpan])
                spanState = False
                lastIdx = idx
        
        htmlArr.append(text_str[lastIdx:])

        itemWidget.setText(''.join(htmlArr))

    def showSuggestion(self, text_str:str) -> None:
        self.show()
        # filter the current list 

    def showAt(self, best_global_pos:QPoint, verticalOffset:int=0):
        """
        Attempt to show the box in the parent without overflow.
        If it doesn't fit vertically, flip the thing upwards
        The parent is assumed to be global/Main Window
        """

        parent_sz:QSize = self.parent().size()
        self_sz:QSize = self.size()

        rect = {'x':0, 'y':0, 'h':parent_sz.height() - self_sz.height(), 'w':parent_sz.width() - self_sz.width()}
        point = {'x':best_global_pos.x(), 'y':best_global_pos.y()}

        if point['x'] >= rect['w']:
            point['x'] = rect['w']
        
        if point['y'] >= rect['h']:
            point['y'] = rect['h'] - verticalOffset

        self.show()
        self.move(point['x'], point['y'])
        
    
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

    suggestionSignal = pyqtSignal(str) # Set suggestion string 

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

    def __init__(self, parent:Optional[QWidget]=None, suggestWidget:IndexSuggestionWidget=None, optionList:List[str]=[]):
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
        height = self.searchTextEdit.fontMetrics().boundingRect('Generic Text').height()
        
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

        self.searchTextEdit.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.searchTextEdit.focusInEvent = self.focusWidgetEvent

        self.suggestWidget:IndexSuggestionWidget = suggestWidget
        self.optionList = optionList
        # self.suggestionSignal.connect(self.suggestWidget.filterOptionList)
        
    def focusWidgetEvent(self, event):
        "Focus in via mouse. Refresh the suggestion box"

        self.suggestWidget.hide()
        self.suggestWidget.updateOptList(self.optionList)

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