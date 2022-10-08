# UI Widgets

import logging
from shutil import SameFileError
from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *
from typing import Optional, List, Dict, Tuple, Any
from DatabaseModules import DB_Manager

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
    highlightColour = "#2268c9"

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
        self.setStyleSheet(f"""
            background:{IndexSuggestionWidget.bgColour}; 
            color: {IndexSuggestionWidget.fontColour};
            font-weight: 800; """)
        self.setVerticalScrollBar(TransparentScrollBar(autoHide=False, parent=self))
        self.updateOptList(optionList)

        self.logger = logging.getLogger("Stuff")

        # self.activated.connect(self.handleItemSelection)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.currentRowChanged.connect(self.handleItemIdxSelection)
        # self.itemSelectionChanged.connect(self.handleItemSelection)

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
            fuzzyResult:FuzzyMatch.FuzzyResult = FuzzyMatch.fuzzyMatcherWordRestricted(query_str, text)
            self.highlightItemText(self.item(i), fuzzyResult.target_str, fuzzyResult.ltMatchTuple)

    def filterOptionList(self, query_str:str) -> None:
        """
        Given a string, parse with fuzzyMatch and sort
        Gonna make a caching function to manage results
        """

        scoredResults = [FuzzyMatch.fuzzyMatcherWordRestricted(query_str, target_str) 
            for target_str in self.optionList]
        # NOTE: Im using dict ref cause Im lazy and I want results to be independent of string
        # quickItemRef = {scoredResults[i]:self.optionList[i] for i in range(len(scoredResults))}
        scoredResults.sort(key=lambda sResult: sResult.score, reverse=True)

        # TODO: Lower stuff should be hidden
        for item_idx in range(len(scoredResults)):
            sResult:FuzzyMatch.FuzzyResult = scoredResults[item_idx]
            self.highlightItemText(self.item(item_idx), sResult.target_str, sResult.ltMatchTuple)

        # print(f"scoredResults is {len(scoredResults)} and count is {self.count()}")

    def highlightItemText(self, itemWidget:QListWidgetItem, text_str:str, ltMatchTuple:Tuple[bool]):
        """
        Structure the html text based on tuple. Change text instead of trying to match last location
        """

        startSpan = f'<span style="color:{IndexSuggestionWidget.highlightColour}">'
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
        
        if spanState:
            htmlArr.extend([startSpan, text_str[lastIdx:], endSpan])
        else:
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

        mappedPos = self.parent().mapFromGlobal(best_global_pos)

        rect = {'x':0, 'y':0, 'h':parent_sz.height() - self_sz.height(), 'w':parent_sz.width() - self_sz.width()}
        point = {'x':mappedPos.x(), 'y':mappedPos.y()}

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

    def handleItemSelection(self, item:QListWidgetItem) -> None:
        
        # item:QListWidgetItem = self.itemFromIndex(item_idx)
        self.listObjSelected.emit(item.text())

    def handleItemIdxSelection(self, item_idx:int) -> None:
        
        item:QListWidgetItem = self.item(item_idx)
        self.listObjSelected.emit(item.text())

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

    def __init__(self, parent:Optional[QWidget]=None, suggestWidget:IndexSuggestionWidget=None, 
            DB:DB_Manager=None):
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
        self.searchTextEdit.focusOutEvent = self.blurWidgetEvent

        # NOTE: For some reason, suggestWidget evals to false. Not sure why but 
        self.suggestWidget:IndexSuggestionWidget = suggestWidget
        self.suggestWidgetConnection = None
        # self.logger.info(f"suggestwidget = {bool(self.suggestWidget)} {bool(self.searchTextEdit)}")
        self.DB_ref = DB
        # self.optionList = optionList
        # self.suggestionSignal.connect(self.suggestWidget.filterOptionList)
        
    def focusWidgetEvent(self, focusEvent):
        "Focus in via mouse. Refresh the suggestion box"

        self.logger.info(f"Focus on search widget")

        if self.suggestWidget != None:
            self.suggestWidget.hide() # take control of the suggestionWidget
        # self.suggestWidget.updateOptList(self.optionList)

    def blurWidgetEvent(self, focusEvent):
        "Blur widget"

        self.logger.info(f"Blur search widget") 

        if self.suggestWidget != None and self.suggestWidget.isVisible():
            # return
            self.suggestWidget.hide()
            if self.suggestWidgetConnection:
                self.suggestWidget.listObjSelected.disconnect(self.suggestWidgetConnection)
                self.suggestWidgetConnection = None

    def addSuggestText(self, suggestText:str):
        "Callback when text is selected from Suggestion Widget"

        self.logger.info(f"Got string {suggestText} from suggestWidget")
        if self.suggestWidgetConnection:
            self.suggestWidget.listObjSelected.disconnect(self.suggestWidgetConnection)
            self.suggestWidgetConnection = None
        # disconnect, update text 
        self.suggestWidget.hide()

    def highlightSearchString(self, search_string:str):
        "Highlight search string using TextChar to highlight text"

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
        """
        Handle text changed: 
        Syntax highlighting of text when changed
        """

        # self.logger.info('text got changed')

        viewPortCursorPos = self.searchTextEdit.cursorRect().bottomRight()
        cursorPos = self.searchTextEdit.viewport().mapToGlobal(viewPortCursorPos)

        text_str = self.searchTextEdit.toPlainText()
        searchArr, textHintArr = parseSearchString(text_str)
        
        if searchArr and not searchArr[0].compareOp: # If no compare operator
            # General search, if at end of string give suggestion
            if self.suggestWidget != None:
                if not self.suggestWidgetConnection:
                    self.suggestWidgetConnection = self.suggestWidget.listObjSelected.connect(
                        self.addSuggestText, type=Qt.ConnectionType.UniqueConnection)

                indexList = list(indexTerm.true_str for indexTerm in self.DB_ref.fullIndexDict.keys()) + list(self.DB_ref.bookByTitle.keys())
                self.suggestWidget.updateOptList(indexList)
                self.suggestWidget.filterOptionList(text_str)
                self.suggestWidget.resize(self.suggestWidget.sizeHint())
                self.suggestWidget.showAt(cursorPos)
                self.suggestWidget.scrollToTop()
        else:
            self.highlightSearchString(text_str)

        self.cursorChangedBool = False # reset

    def handleCursorPosChange(self):
        """
        Handle text suggestions and etc when cursor position gets changed
        NOTE: this happens before textChange
        """
        # cursorPosition = self.searchTextEdit.textCursor().position()
        
        self.cursorChangedBool = True
        # Text changed handles the suggestion box & highlighting


    def handleSearchKeyPress(self, keyEvent:QKeyEvent):
        "Do any special handling on keys for searching"

        # self.logger.info(f'key {keyEvent.key()}')
        if keyEvent.key() == Qt.Key.Key_Return:
            # TODO: Emit event to do things
            # self.logger.info('ignoring enter press')
            pass
        else:
            self.searchTextEdit.superKeyPressEvent(keyEvent)

class QCustomTextEdit(QTextEdit):
    """
    Custom TextEdit to handle the majority of cases I have
    Along with fixed styling rules
    """

    def __init__(self, parent=None):
        super().__init__(parent)

    # TODO: Use custom cursor as default cursor disappears on gray background
    # TODO: Single line, no word wrap option
    # TODO:

    def paintEvent(self, event): # Thanks to Scheff's Cat from SO for a brilliant explanation
        # use paintEvent() of base class to do the main work
        QTextEdit.paintEvent(self, event)
        # draw cursor (if widget has focus)
        if self.hasFocus():
            rect = self.cursorRect(self.textCursor())
            rect.setWidth(2)
            painter = QPainter(self.viewport())
            # painter.fillRect(rect, self.textColor())
            painter.fillRect(rect, QColor('red'))

class SettingsProperty(QWidget):
    """
    Intermediate widget to create+display settings properties quicker
    Should support a multitude of different 'editable' objects

    """


    def __init__(self, title:str, desc:str, type:Any, value:Any, parent: Optional['QWidget'] = None, flags: Qt.WindowType = Qt.WindowType.Widget) -> None:
        super().__init__(parent, flags)

        self.vLayout = QVBoxLayout()
        self.setLayout(self.vLayout)
        self.vLayout.setSpacing(0)
        
        self.layout().setContentsMargins(0, 10, 0, 10)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        
        self.title_str = title
        self.titleLabel:QLabel = QLabel(title)
        self.titleLabel.setFont(QFont("Consolas", 14, QFont.Weight.Bold))
        self.titleLabel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.titleLabel.setStyleSheet('background:red')
        self.vLayout.addWidget(self.titleLabel)

        self.desc_str = desc
        self.descLabel = QLabel(desc)
        self.descLabel.setFont(QFont("Consolas", 10))
        self.descLabel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.descLabel.setStyleSheet('background:blue')
        self.descLabel.setContentsMargins(0, 0, 0, 0)
        self.vLayout.addWidget(self.descLabel)

        self.textBox = QCustomTextEdit(value)
        self.textBox.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.textBox.setStyleSheet("""
            background-color: #9158e3; 
            border: none
        """)
        self.vLayout.addWidget(self.textBox)

        