# UI Widgets

from datetime import datetime
import logging
from shutil import SameFileError
from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *
from typing import Optional, List, Dict, Tuple, Any
from DatabaseModules import DB_Manager, IndexSet

from dds_utils import FuzzyMatch, parseSearchString, SearchExp

UIWidgetLogger = logging.getLogger('UIWidget')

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
    This widget is a pop-up that appears below/above search/indexEditor with a list of possible suggestions
    When Enter/Tab/Click is pressed, and event is emitted with the selection and the popup is closed.
    """

    listObjSelected = pyqtSignal(str)
    # Triggered on click and on textedit->interaction

    bgColour = "#202020"
    # bgHighlightColour = "#242424"
    bgAlternateColour = "yellow"
    bgHighlightColour = "purple"
    bgHoverColour = "pink"
    fontColour = "#DFDFDF"
    highlightColour = "#2268c9"
    # highlightColour = 'yellow'

    class HTMLDelegate(QStyledItemDelegate):
        
        def __init__(self, parent = None) -> None:
            super().__init__(parent)
            # TODO: Draw text individually instead of html style
            self.doc = QTextDocument(self)

        def paint(self, painter, option, index):
            painter.save()
            optionViewItem:QStyleOptionViewItem = QStyleOptionViewItem(option)
            self.initStyleOption(optionViewItem, index)
            self.doc.setHtml(optionViewItem.text)
            optionViewItem.text = ""
            
            style = QApplication.style() if optionViewItem.widget is None \
                 else optionViewItem.widget.style()
            
            # adding optional widget fixes background issues
            if index.row() % 2 == 1:
                optionViewItem.backgroundBrush = QBrush(QColor(IndexSuggestionWidget.bgAlternateColour))
            style.drawControl(QStyle.ControlElement.CE_ItemViewItem, optionViewItem, painter, optionViewItem.widget)

            ctx = QAbstractTextDocumentLayout.PaintContext()
            
            if option.state & QStyle.StateFlag.State_Selected:
                ctx.palette.setColor(QPalette.ColorRole.Text, 
                    option.palette.color(QPalette.ColorGroup.Active, QPalette.ColorRole.HighlightedText))
            
            elif option.state & QStyle.StateFlag.State_MouseOver:
                ctx.palette.setColor(QPalette.ColorRole.Text, 
                    option.palette.color(QPalette.ColorGroup.Active, QPalette.ColorRole.HighlightedText))
                
            else: # plain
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

    def __init__(self, parent: Optional['QWidget'] = None, optionList:List[str]=[]) -> None:
        super().__init__(parent)

        delegate = IndexSuggestionWidget.HTMLDelegate(self)
        self.setItemDelegate(delegate)

        # TODO: QListWidget doesn't support alternate, so do check during item-delegate paint
        self.setStyleSheet(f"""
            QListView {{
                background:{IndexSuggestionWidget.bgColour}; 
                alternate-background-color: yellow;
                color: {IndexSuggestionWidget.fontColour};
                font-weight: 800;
            }}
            
            QListView::item:selected {{ 
                background-color: {IndexSuggestionWidget.bgHighlightColour}; 
                color: yellow;
            }}
            QListView::item:hover {{
                background-color: "{IndexSuggestionWidget.bgHoverColour}";
            }}
            """)
        # self.setStyle
        self.setVerticalScrollBar(TransparentScrollBar(autoHide=False, parent=self))
        self.updateOptList(optionList)

        self.logger = logging.getLogger("SuggestWidget")

        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        
        self.activated.connect(self.handleItemSelection)
        self.itemClicked.connect(self.handleItemSelection)
        # self.itemEntered.connect(self.hoverItem)
        # self.currentRowChanged.connect(self.handleItemIdxSelection)
        # self.itemSelectionChanged.connect(self.handleItemSelection)

        self.lastHoverItem:QListWidgetItem = None

    def updateOptList(self, optionList:List[Any]) -> None:
        "Update the option list for the widget"

        # FIXME: OptionList should be able to handle indexes vs text
        self.optionList = optionList
        idx = 0

        while self.count() < len(optionList):
            self.addItem(QListWidgetItem(f'blank {self.count()}'))

        for idx in range(self.count()):
            if idx < len(optionList):
                item = self.item(idx)
                item.setText(str(optionList[idx]))
                item.setData(Qt.ItemDataRole.UserRole, optionList[idx]) # NOTE: User role for data value
                # I'm not super sure how to use this but working on it
                self.item(idx).setHidden(False)
            else:
                self.item(idx).setHidden(True)

        # query_str = 'drunk girl'
        # for i, text in enumerate(optionList):
        #     fuzzyResult:FuzzyMatch.FuzzyResult = FuzzyMatch.fuzzyMatcherWordRestricted(query_str, text)
        #     self.highlightListItemText(self.item(i), fuzzyResult.target_str, fuzzyResult.ltMatchTuple)

    def filterOptionList(self, query_str:str) -> None:
        """
        Given a string, parse with fuzzyMatch and sort
        Gonna make a caching function to manage results
        """

        # FIXME: Order the item locations instead of editing
        # Ok so I either 1) maintain the position of all items when sorted
        # or 2) replace text and data for every item. So unless I hit a perf Im doing 1
        scoredResults = [FuzzyMatch.fuzzyMatcherWordRestricted(query_str, target_str) 
            for target_str in self.optionList]
        scoredResults.sort(key=lambda sResult: sResult.score, reverse=True)

        # TODO: Lower stuff should be hidden
        for item_idx in range(len(scoredResults)):
            sResult:FuzzyMatch.FuzzyResult = scoredResults[item_idx]
            self.highlightListItemText(item_idx, sResult.target_str, sResult.ltMatchTuple)

        # print(f"scoredResults is {len(scoredResults)} and count is {self.count()}")

    # def highlightListItemText(self, itemWidget:QListWidgetItem, text_str:str, ltMatchTuple:Tuple[bool]):
    def highlightListItemText(self, currIdx:int, text_str:str, ltMatchTuple:Tuple[bool]):
        """
        Structure the html text based on tuple. 
        Change text instead of trying to match last location
        """

        startSpan = f'<span style="color:{IndexSuggestionWidget.highlightColour}; font-weight:800;">'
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

        itemWidget = self.item(currIdx)
        # self.insertItem(newIdx, item)
        itemWidget.setText(''.join(htmlArr))
        itemWidget.setData(Qt.ItemDataRole.UserRole, text_str)
        itemWidget.setData(Qt.ItemDataRole.UserRole+1, ltMatchTuple)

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
        "Triggered on item selection"        
        self.listObjSelected.emit(item.text())

    def handleItemIdxSelection(self, item_idx:int) -> None:
        item:QListWidgetItem = self.item(item_idx)
        self.listObjSelected.emit(item.text())

    def handleItemModelIdxSelection(self, item_model_idx:QModelIndex) -> None:
        item:QListWidgetItem = self.itemFromIndex(item_model_idx)
        self.listObjSelected.emit(item.text())

    def moveSelected(self, down_direction:bool) -> None:
        "Helper function to change selected item by other objects"

        currentItemIdx = self.currentRow()
        mov_direction = +1 if down_direction else -1
        currentItemIdx = (currentItemIdx + mov_direction) % self.count() # loop
        self.setCurrentRow(currentItemIdx)
        self.scrollToItem(self.item(currentItemIdx))

    # def hoverItem(self, item:QListWidgetItem) -> None:
    #     "Highlight item when hover"

    #     return
    #     if self.lastHoverItem:
    #         self.lastHoverItem.setBackground(QColor(Qt.GlobalColor.transparent))
    #     item.setBackground(QColor(IndexSuggestionWidget.bgHighlightColour))
    #     # self.lastHoverItem = item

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
        self.logger = logging.getLogger('IndexSearchWidget')
        IndexSearchWidget.setCharFormats(self.logger)
        self.setLayout(QVBoxLayout())
        self.setStyleSheet('color: snow; background-color: rgba(20,20,20,70%); font-weight: 800; white-space: pre')

        self.searchTextEdit = QTextEdit()
        self.searchTextEdit.setPlaceholderText("Search...")
        self.searchTextEdit.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.searchTextEdit.setCursorWidth(2)
        self.searchTextEdit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        height = self.searchTextEdit.fontMetrics().boundingRect('Generic Text').height()
        
        self.searchTextEdit.setFixedHeight(self.searchTextEdit.document().size().height()+3)
        # self.searchTextEdit.setMaximumHeight(30) # Use FontMetrics class for font sizes if necessary
        # TODO: Add X button and other options
        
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
        
    def focusWidgetEvent(self, focusEvent:QFocusEvent):
        "Focus in via mouse. Refresh & take control the suggestion box"

        self.logger.info(f"Focus on search widget")

        if self.suggestWidget != None:
            self.suggestWidget.hide() # take control of the suggestionWidget
        # self.suggestWidget.updateOptList(self.optionList)

    def blurWidgetEvent(self, focusEvent):
        "Blur widget, release suggestion box"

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
        self.searchTextEdit.insertPlainText(suggestText) 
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
        if text_str == "":
            if self.suggestWidget:
                self.suggestWidget.hide()
            return
        
        searchArr, textHintArr = parseSearchString(text_str)
        
        if searchArr and not searchArr[0].compareOp: # If no compare operator
            # General search, if at end of string give suggestion
            if self.suggestWidget != None:
                if not self.suggestWidgetConnection:
                    self.suggestWidgetConnection = self.suggestWidget.listObjSelected.connect(
                        self.addSuggestText, type=Qt.ConnectionType.UniqueConnection)

                indexList = list(indexTerm.true_str for indexTerm in self.DB_ref.fullIndexDict.keys()) + list(self.DB_ref.bookByTitle.keys())
                self.suggestWidget.updateOptList(indexList) # update list
                self.suggestWidget.filterOptionList(text_str) # filter list
                self.suggestWidget.resize(self.suggestWidget.sizeHint())
                
                self.suggestWidget.scrollToTop()
                self.suggestWidget.setCurrentRow(0)
                self.suggestWidget.showAt(cursorPos)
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
        elif keyEvent.key() == Qt.Key.Key_Tab:
            if self.suggestWidget:
                itemIdxes = self.suggestWidget.selectedIndexes()
                itemData = self.suggestWidget.currentItem().data(Qt.ItemDataRole.UserRole)
                if itemIdxes: # only 1 can be selected
                    itemData = itemIdxes[0].data(Qt.ItemDataRole.UserRole)
                
                # TODO: If editing a search expression, only replace that data
                # Otherwise replace everything
                self.searchTextEdit.setPlainText(str(itemData))
                self.searchTextEdit.moveCursor(QTextCursor.MoveOperation.EndOfWord,
                    QTextCursor.MoveMode.MoveAnchor)

        elif keyEvent.key() == Qt.Key.Key_Down:
            if self.suggestWidget:
                self.suggestWidget.moveSelected(down_direction=True)
        elif keyEvent.key() == Qt.Key.Key_Up:
            if self.suggestWidget:
                self.suggestWidget.moveSelected(down_direction=False)
        else:
            self.searchTextEdit.superKeyPressEvent(keyEvent)

class QCustomTextEdit(QTextEdit):
    """
    Custom TextEdit to handle the majority of cases I have
    Along with fixed styling rules
    """

    def __init__(self, parent=None, singleLine=True):
        super().__init__(parent)
        if singleLine:
            fontMetrics = self.fontMetrics()
            height = fontMetrics.height()
            self.setMaximumHeight(height+self.document().documentMargin()*2)
            # Disable enter/return

    # TODO: Use custom cursor as default cursor disappears on gray background
    # TODO: Single line, no word wrap option

    def paintEvent(self, event:QPaintEvent): # Thanks to Scheff's Cat from SO for a brilliant explanation
        # use paintEvent() of base class to do the main work
        QTextEdit.paintEvent(self, event)
        # draw cursor (if widget has focus)
        if self.hasFocus():
            rect = self.cursorRect(self.textCursor())
            rect.setWidth(2)
            painter = QPainter(self.viewport())
            # painter.fillRect(rect, self.textColor())
            if datetime.now().second % 2 != 0: # TODO: Figure out timer for QT and match that
                painter.fillRect(rect, QColor('red'))

    def highlightText(self, start_idx:int, end_idx:int, fore:QColor=None, back:QColor=None, fmt:QTextCharFormat=None, returnAnchor=True):
        """
        Highlight text within index range with multiple options
        Format is overridden by fore/background colours if defined
        """
        
        currCursor:QTextCursor = self.textCursor()
        if returnAnchor:
            origCursorPos:int = currCursor.position()
            origFmt:QTextBlockFormat = currCursor.charFormat()

        # TODO: Handle both options of color & options
        newFmt:QTextCharFormat = fmt or QTextCharFormat()
        if fore:
            newFmt.setForeground(fore)
        if back:
            newFmt.setBackground(back)

        self.blockSignals(True) # To prevent infinite cursorChanged calls

        currCursor.setPosition(start_idx, QTextCursor.MoveMode.MoveAnchor)
        currCursor.setPosition(end_idx, QTextCursor.MoveMode.KeepAnchor)
        currCursor.setCharFormat(newFmt)

        # Go back to original position & format
        if returnAnchor:
            currCursor.setPosition(origCursorPos, QTextCursor.MoveMode.MoveAnchor)
            currCursor.setCharFormat(origFmt)
        self.blockSignals(False)


# ========================================================================================

class SettingsType(object):
    STRING = 'SettingsString'
    INDEX = 'INDEX'

class SettingsProperty(QWidget):
    """
    Intermediate widget to create+display settings properties quicker
    Should support a multitude of different 'editable' objects

    """

    def __init__(self, title:str, desc:str, value:Any, type:SettingsType=SettingsType.STRING, parent: Optional['QWidget'] = None, flags: Qt.WindowType = Qt.WindowType.Widget) -> None:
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
        # self.titleLabel.setStyleSheet('background:red')
        self.vLayout.addWidget(self.titleLabel)

        self.desc_str = desc
        self.descLabel = QLabel(desc)
        self.descLabel.setFont(QFont("Consolas", 10))
        self.descLabel.setStyleSheet("color: lightgray")
        self.descLabel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        # self.descLabel.setStyleSheet('background:blue')
        self.descLabel.setContentsMargins(0, 0, 0, 0)
        self.vLayout.addWidget(self.descLabel)

        self.type:SettingsType = type
        self.lastCursorPos = -1
        self.indexRefList:List[List[int, int, str]] = None
        self.indexList:IndexSet = None

        # TODO: Set editable widget based on the SettingType
        if self.type == SettingsType.STRING:
            self.textBox = QCustomTextEdit(value)
            self.textBox.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
            self.textBox.setStyleSheet("""
                background-color: #9158e3; 
                border: none;
                font-weight: bold;
            """)
            self.vLayout.addWidget(self.textBox)

        elif self.type == SettingsType.INDEX:
            if not isinstance(IndexSet, value):
                raise Exception("Value is not an IndexSet or String")
            self.textBox = QCustomTextEdit(singleLine=False)
            self.textBox.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
            self.textBox.setStyleSheet("""
                background-color: #9458e3; 
                border: none
            """)
            self.indexList:IndexSet = value
            # self.indexRefList:List[List[int, int, str]] = None
            self.textBox.setText(' '.join(self.indexList.strList))
            # TODO: Set cursorChanged event to handle indexes properly
            
        else:
            raise Exception('Where you at?')

    def setValue(self, value:Any):
        """
        Set the value of the current text object (or other object)
        Still deciding what types to add to this
        """

        if self.type == SettingsType.STRING:
            self.textBox.setText(value)
        elif self.type == SettingsType.INDEX:
            self.textBox.setText(' '.join(value.strList))
            self.highlightIndexList()

    def manageCursorChangeEvent(self):
        "Check if cursor is currently within an index, skip over it if so"
        # NOTE: Determine current cursor location
        currCursor = self.textBox.textCursor()
        cursorPos = currCursor.position()
        
        # NOTE: cursor position is between letters, imagine it shifted by -0.5
        # I.E abc is 0|a|1|b|2|c|3 where # is cursorPos. 
        # NOTE: If I track currentPlainText, indexRefList doesn't need recalc 
        indexRefList = self.highlightIndexList(performHighlight=False)
        for indexRef in indexRefList:
            if indexRef[0] < cursorPos and indexRef[1] > cursorPos: # inside an index
                # Inside index, move cursor to opposite end
                moveToIdx = indexRef[1] if (self.lastCursorPos - cursorPos) < 0 else indexRef[0]
                currCursor.setPosition(moveToIdx, QTextCursor.MoveMode.MoveAnchor)

        self.lastCursorPos = cursorPos # update last known cursorPos
        self.indexRefList = indexRefList

    def manageTextChangeEvent(self, event):
        """
        NOTE: Triggers on addition, deletion and formatting changes*
        """
        
        indexRefList = self.indexRefList # Updated from cursorChange
        # Don't re-highlight unless the append is called from the suggestionBox

        # NOTE: Since the cursor cannot be between an index, nothing should be done for now
        

    def highlightIndexList(self, performHighlight=True):
        """
        If using the index type, go through the string and highlight indexes
        Only re-highlight on creation & on new index addition since indexes are immutable
        """
        
        currPlainText = self.textBox.toPlainText()
        # Going to assume the text is unchanged
        indexRefList = [[-1,-1, index] for index in self.indexList.strList]

        idx = 0
        while idx < len(currPlainText):
            # lt = currPlainText[idx]
            for indexRef in indexRefList:
                if indexRef[0] != -1:
                    continue
                indexStr = indexRef[2]
                if currPlainText[idx] == indexStr[0] and currPlainText[idx:idx+len(indexStr)] == indexStr:
                    # Found index
                    indexRef[0] = idx
                    indexRef[1] = idx+len(indexStr)
                    idx += len(indexStr)-1
                    break
            idx += 1

        # Assume all indexes found, highlight each word
        if performHighlight:
            indexCharFormat = self.indexList.indexFlag
            for indexRef in indexRefList:
                self.textBox.highlightText(indexRef[0], indexRef[1], back=QColor('lightblue'))
        
        return indexRefList


