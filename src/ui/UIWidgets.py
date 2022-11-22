# UI Widgets

from datetime import datetime
import logging, sys
from pathlib import Path
from random import randint
from typing import Optional, List, Dict, Tuple, Any, Iterable, Union, Callable
from threading import Lock

from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

from data.IndexModule import IndexSet, IndexTerm, IndexTagColor
from dds_utils import AppTiming, boolDipole, parseSearchString, \
        SearchExp, getDataFile, GLOBAL_REF_OBJECT
from util.FuzzyMatchModule import FuzzyMatch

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
        background: %1;
        border: none;
        margin: 0px;
    }
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
        background: none;
    }
    """

    def __init__(self, autoHide=True, parent=None, scrollBarLink=None, bg_color:str=None):
        super(TransparentScrollBar, self).__init__(parent=parent)
        
        # self.parent = parent
        self.logger = logging.getLogger('Transparent Scroll')
        
        default_bg = "transparent"
        if bg_color:
            default_bg = bg_color
        self.setStyleSheet(TransparentScrollBar.scrollBarCSS.replace('%1', default_bg))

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

class SuggestionWidget(QListWidget):
    """
    This widget is a pop-up that appears below/above search/indexEditor with a list of possible suggestions
    Many of its utilities are implmented by QCustomTextEdit so refer to that, its only basic utility here
    Assumptions:
        Parent will show/hide the box at discretion.
        Parent will update/filter the optionList at discretion
        Parent will capture the listObjSelected signal
    """

    listObjSelected = pyqtSignal(str, int)
    # Triggered on click and on textedit->interaction

    bgColour = "#202020"
    bgAlternateColour = "#2c2d2e"
    bgHighlightColour = "#14264a"
    bgHoverColour = "3b4240"

    fontColour = "#DFDFDF"
    highlightTextColour = "#2268c9"

    OPT_IDX_ROLE = Qt.ItemDataRole.UserRole
    OPT_STRING_ROLE = Qt.ItemDataRole.UserRole+1
    OPT_BG_ROLE = Qt.ItemDataRole.UserRole+2
    OPT_FG_ROLE = Qt.ItemDataRole.UserRole+3

    class HTMLDelegate(QStyledItemDelegate):
        
        def __init__(self, parent = None) -> None:
            super().__init__(parent)
            # TODO: Draw text individually instead of html style?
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
                optionViewItem.backgroundBrush = QBrush(QColor(SuggestionWidget.bgAlternateColour))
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

    # class IndexItem(object):
    #     """
    #     Special QtItem that has custom background & foreground colour
    #     """

    #     def __init__(self, string:str, bg_colour:QColor, fg_colour:QColor) -> None:
    #         self.string = string
    #         self.bg_colour = bg_colour
    #         self.fg_colour = fg_colour

    def __bool__(self):
        """Object exists therefore true
        __len__ returns number of widgets which is a problem"""
        return True

    def __init__(self, parent: Optional['QWidget'] = None, optionList:List[Any]=[]) -> None:
        super().__init__(parent)

        delegate = SuggestionWidget.HTMLDelegate(self)
        self.setItemDelegate(delegate)

        # QListWidget doesn't support alternate, so do check during item-delegate paint
        self.setStyleSheet(f"""
            QListView {{
                background:{SuggestionWidget.bgColour}; 
                alternate-background-color: yellow;
                color: {SuggestionWidget.fontColour};
                font-weight: 800;
            }}
            
            QListView::item:selected {{ 
                background-color: {SuggestionWidget.bgHighlightColour}; 
                color: yellow;
            }}
            QListView::item:hover {{
                background-color: "{SuggestionWidget.bgHoverColour}";
            }}
            """)
        
        self.setVerticalScrollBar(TransparentScrollBar(autoHide=False, parent=self))
        
        self.optionList:List[str] = None
        self.logger = logging.getLogger("SuggestWidget")
        self.timing = AppTiming()

        self.sglConn:QMetaObject.Connection = None # current sgl connection to listObj
        self.connectedWidget:QWidget = None # widget holding connection
        self.widgetLock:Lock = Lock()

        self.updateOptList(optionList)

        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.activated.connect(self.handleItemModelIdxSelection)
        self.itemClicked.connect(self.handleItemSelection)
        # self.itemEntered.connect(self.hoverItem)
        # self.currentRowChanged.connect(self.handleItemIdxSelection)
        # self.itemSelectionChanged.connect(self.handleItemSelection)

    def updateOptList(self, optionList:List[str]=[], colorList:List[Iterable[Union[str, str]]] = None) -> None:
        """
        Update the option list for the suggestion widget
        If the optionList is the same, quit
        Simply changes text & make new items if necessary
        ColorList [bg:rgb_str, fg:rgb_str]
        """

        if optionList == None:
            raise ValueError("OptionList should be Empty List, not None")
            
        if optionList == self.optionList:
            return # dont refresh
        self.optionList = optionList
        idx = 0

        while self.count() < len(optionList):
            self.addItem(QListWidgetItem())

        for idx in range(self.count()):
            if idx < len(optionList):
                item = self.item(idx)

                # if isinstance(optionList[idx], IndexSuggestionWidget.IndexItem):
                #     item.setText(optionList[idx].string)
                #     item.setData(IndexSuggestionWidget.OPT_BG_ROLE, optionList[idx].bg_colour)
                #     # item.setData(IndexSuggestionWidget.OPT_FG_COLOUR, optionList[idx][2])
                # else:
                item.setText(str(optionList[idx]))
                item.setData(SuggestionWidget.OPT_IDX_ROLE, idx) # NOTE: User role for data value
                
                item.setData(SuggestionWidget.OPT_BG_ROLE, colorList[idx][0] if colorList else None)
                # item.setData(IndexSuggestionWidget.OPT_STRING_ROLE, optionList[idx]) # NOTE: User role for data value
                # NOTE: I'm not super sure how to use this but working on it
                self.item(idx).setHidden(False)
            else:
                self.item(idx).setHidden(True)

    def filterOptionList(self, query_str:str) -> None:
        """
        Given a string, parse with fuzzyMatch and sort
        Gonna make a caching function to manage results
        """

        # NOTE: NOT SWAPPING ITEMS: 
        # 1) maintain the position of all items after sort so I dont log(n) search prev idx
        # or 2) replace text and data for every item. So unless I hit a perf Im doing 1
        
        self.timing.startWatch('filterOptList')
        scoredResults:List[FuzzyMatch.FuzzyResult, int] = [(FuzzyMatch.fuzzyMatchWordSet(query_str, target_str), idx)
                for idx, target_str in enumerate(self.optionList)]
        scoredResults.sort(key=lambda sResult: sResult[0].score, reverse=True)
        self.logger.debug(f"FuzzyMatchSorted {len(self.optionList)} in {self.timing.readWatchMsStr('filterOptList')}")

        for item_idx in range(len(scoredResults)):
            sResult:FuzzyMatch.FuzzyResult
            sResult, old_idx = scoredResults[item_idx]
            # TODO: Negative scores should be hidden/recoloured
            self.highlightListItemText(item_idx, old_idx, sResult.target_str, sResult.ltMatchTuple)

        self.logger.debug(f"FuzzyMatchDisply {len(self.optionList)} in {self.timing.stopWatchMsStr('filterOptList')}")

    def highlightListItemText(self, newIdx:int, oldIdx:int, text_str:str, ltMatchTuple:Tuple[bool]):
        """
        Structure the html text based on tuple. 
        Change text instead of trying to match last location
        """

        itemWidget = self.item(newIdx)
        backgroundStyle = None
        if itemWidget.data(SuggestionWidget.OPT_BG_ROLE):
            backgroundStyle = f"background:{itemWidget.data(SuggestionWidget.OPT_BG_ROLE)}"
        
        startSpan = f'<span style="color:{SuggestionWidget.highlightTextColour}; font-weight:800;">'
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

        if backgroundStyle:
            htmlArr = [f'<span style="{backgroundStyle}">'] + htmlArr + [endSpan]
        # self.insertItem(newIdx, item)
        itemWidget.setText(''.join(htmlArr))
        itemWidget.setData(SuggestionWidget.OPT_IDX_ROLE, oldIdx)
        # itemWidget.setData(Qt.ItemDataRole.UserRole+1, ltMatchTuple)

    def showAt(self, best_global_pos:QPoint, verticalOffset:int=0):
        """
        Attempt to show the box in the parent without overflow.
        If it doesn't fit vertically, flip the thing upwards
        The parent is assumed to be global/Main Window
        If optionList is empty, ignore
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
        
    def refreshOptionList(self):
        "Helper function to resize & scroll to top optionList"

        self.resize(self.sizeHint())
        self.scrollToTop()
        self.setCurrentRow(0)

    # def keyPressEvent(self, e: QKeyEvent) -> None:
    #     "This shouldn't accept key events but just in case"
    #     if e.key == Qt.Key.Key_Enter or e.key == Qt.Key.Key_Return:
    #         text = self.currentItem().text
    #         self.listObjSelected.emit(text)
    #         self.setHidden(True) # hide the thing

    #     # TODO: Implement list wrap on up/down
    #     else:
    #         return super().keyPressEvent(e)

    def handleItemSelection(self, item:QListWidgetItem) -> None:
        "Triggered on item selection"        
        self.listObjSelected.emit(item.text(), item.data(SuggestionWidget.OPT_IDX_ROLE))

    def handleItemIdxSelection(self, item_idx:int) -> None:
        item:QListWidgetItem = self.item(item_idx)
        self.listObjSelected.emit(item.text(), item.data(SuggestionWidget.OPT_IDX_ROLE))

    def handleItemModelIdxSelection(self, item_model_idx:QModelIndex) -> None:
        item:QListWidgetItem = self.itemFromIndex(item_model_idx)
        self.listObjSelected.emit(item.text(), item.data(SuggestionWidget.OPT_IDX_ROLE))

    def moveSelected(self, down_direction:bool) -> None:
        "Helper function to change selected item by other objects"

        currentItemIdx = self.currentRow()
        mov_direction = +1 if down_direction else -1
        currentItemIdx = (currentItemIdx + mov_direction) % self.count() # loop
        while self.item(currentItemIdx).isHidden():
            currentItemIdx = (currentItemIdx + mov_direction) % self.count() # loop
        self.setCurrentRow(currentItemIdx)
        self.scrollToItem(self.item(currentItemIdx))

    def acquireSuggestWidget(self, parentWidget:QWidget, connFunc:Callable):
        "Using the internal lock, acquire lock and connect function"

        if self.connectedWidget:
            if self.connectedWidget == parentWidget: 
                self.logger.warning(f"This widget already has the lock. Ignoring")
                return
            else:
                self.logger.warning(f"Other widget has lock. Force releasing")
                self.releaseSuggestWidget(self.connectedWidget)

        self.widgetLock.acquire(True)
        self.logger.debug(f"{parentWidget} acquiring")
        self.connectedWidget = parentWidget
        self.sglConn = self.listObjSelected.connect(connFunc)
        self.widgetLock.release()

    def hasSuggestWidget(self, parentWidget:QWidget) -> bool:
        "Return True if suggestWidget is locked to parentWidget"
        return parentWidget == self.connectedWidget
    
    def releaseSuggestWidget(self, parentWidget:QWidget):
        """
        If the parentWidget matches the connectedWidget, release the lock.
        If not, wait 0.1 and release the lock.
        """
        
        if self.connectedWidget and self.connectedWidget == parentWidget:
            self.logger.debug(f"{self.connectedWidget} releasing")
            self.widgetLock.acquire(True)
            self.listObjSelected.disconnect(self.sglConn)
            self.connectedWidget = None
            self.widgetLock.release()
        else:
            self.logger.warning(f"{parentWidget} asking to release but nothing is connected")


class SearchWidget(QFrame):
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

    # suggestionSignal = pyqtSignal(str) # Set suggestion string 
    closeSearchWidgetSgl = pyqtSignal()
    searchTextChangedSgl = pyqtSignal(str)
    searchExpChangedSgl = pyqtSignal(list)

    def setCharFormats(logger:logging.Logger):
        "Set class formats"
        SearchWidget.propFmt = QTextCharFormat()
        SearchWidget.propFmt.setForeground(QBrush(QColor('orange')))

        SearchWidget.objFmt = QTextCharFormat()
        SearchWidget.objFmt.setForeground(QBrush(QColor('darkorange')))
        
        SearchWidget.compareFmt = QTextCharFormat()
        SearchWidget.compareFmt.setForeground(QBrush(QColor('lightblue')))

        SearchWidget.valueFmt = QTextCharFormat()
        SearchWidget.valueFmt.setForeground(QBrush(QColor('teal')))

        SearchWidget.operatorFmt = QTextCharFormat()
        SearchWidget.operatorFmt.setForeground(QBrush(QColor('white')))

        logger.debug("Set char formats for syntax")

    def __init__(self, parent:Optional[QWidget]=None, suggestWidget:SuggestionWidget=None, 
            optionList:List[Any]=[]):
        # Create and set search bar
        super().__init__(parent=parent)
        self.logger = logging.getLogger('SearchWidget')
        if not SearchWidget.propFmt:
            SearchWidget.setCharFormats(self.logger)
        
        self.setLayout(QHBoxLayout())
        self.setObjectName('SearchWidget')
        self.setStyleSheet('''
            QFrame#SearchWidget {
                border: 1px dotted black;
                background: rgba(27, 62, 117, 70%);
                padding: 2px 5px;
            }
            ''')
        self.layout().setContentsMargins(0,0,0,0)

        self.searchTextEdit = QCustomTextEdit(singleLine=True)
        # self.searchTextEdit = QTextEdit()
        # self.searchTextEdit.setPlaceholderText("Search...")
        # self.searchTextEdit.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        # self.searchTextEdit.setCursorWidth(2)
        # self.searchTextEdit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # height = self.searchTextEdit.fontMetrics().boundingRect('Generic Text').height()
        
        # self.searchTextEdit.setFixedHeight(self.searchTextEdit.document().size().height()+3)
        # self.searchTextEdit.setMaximumHeight(30) # Use FontMetrics class for font sizes if necessary
        
        # TODO: Add X button and other options
        self.closeBtn = QPushButton('X')
        self.closeBtn.clicked.connect(lambda x: self.closeSearchWidgetSgl.emit())
        escapeAction =  QAction()
        escapeAction.setShortcut(QKeySequence.StandardKey.Cancel)
        
        self.closeBtn.addAction(escapeAction)
        # self.addAction(escapeAction)
        self.closeBtn.setMouseTracking(True)
        self.closeBtn.setStyleSheet('''
                QPushButton {
                    background-color: transparent; 
                    padding: 2px 4px; 
                    color: snow; 
                    font-weight: bold;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: rgba(112, 47, 49, 50%);
                }
                QPushButton:pressed {
                    background-color: red;
                }
                ''')
        
        self.layout().addWidget(self.searchTextEdit)
        self.layout().addWidget(self.closeBtn)
        self.setFixedWidth(250)
        self.move(self.width()-self.width(), 0) # move this on resize
        
        self.searchTextEdit.setStyleSheet('color: lightgray; background-color: rgba(70,20,20,70%)')
        
        self.searchTextEdit.textChanged.connect(self.handleSearchTextChange)
        # self.searchTextEdit.cursorPositionChanged.connect(self.handleCursorPosChange)
        self.searchTextEdit.keyPressAfterEvent = self.keyCapture
        # self.searchTextEdit.keyPressEvent = self.handleSearchKeyPress

        # self.searchTextEdit.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        # self.searchTextEdit.focusInEvent = self.focusWidgetEvent
        # self.searchTextEdit.focusOutEvent = self.blurWidgetEvent

        self.type = None
        # TODO: This will be an enum so I can say i.e
        # Artist index, Title index, etc

        # self.suggestWidget:IndexSuggestionWidget = suggestWidget
        # self.suggestWidgetConnection = None
        # self.logger.info(f"suggestwidget = {bool(self.suggestWidget)}; parent = {bool(self.searchTextEdit)}")
        # self.DB_ref = DB
        self.optObjList = optionList
        self.searchTextEdit.setSuggestWidget(suggestWidget, optionList)
        
        # self.suggestionSignal.connect(self.suggestWidget.filterOptionList)

    # def setTitleArtistOptList(self):
    #     "Temp function. Setting the list"

    #     self.optObjList = list(indexTerm.true_str for indexTerm in self.DB_ref.fullIndexDict.keys()) + list(self.DB_ref.bookByTitle.keys())        
    #     self.suggestWidget.updateOptList(self.optObjList)

    # def focusWidgetEvent(self, focusEvent:QFocusEvent):
    #     "Focus in via mouse. Refresh & take control the suggestion box"

    #     self.logger.info(f"Focus on search widget")

    #     if self.suggestWidget != None:
    #         self.suggestWidget.hide() # take control of the suggestionWidget
    #         # indexList = list(indexTerm.true_str for indexTerm in self.DB_ref.fullIndexDict.keys()) + list(self.DB_ref.bookByTitle.keys())
    #         self.suggestWidget.updateOptList(self.optObjList)

    # def blurWidgetEvent(self, focusEvent:QFocusEvent):
    #     "Blur widget, release suggestion box"

    #     self.logger.info(f"Blur search widget") 

    #     if self.suggestWidget != None and self.suggestWidget.isVisible():
    #         # return
    #         self.suggestWidget.hide()
    #         if self.suggestWidgetConnection:
    #             self.suggestWidget.listObjSelected.disconnect(self.suggestWidgetConnection)
    #             self.suggestWidgetConnection = None

    def keyCapture(self, keyEvent:QKeyEvent):
        "Capture Esc and other to control search input"

        if keyEvent.key() == Qt.Key.Key_Escape:
            self.searchTextEdit.setText('')
            self.closeSearchWidgetSgl.emit()
            return True

    def setSugtOptList(self, optObjList:List[Any]):
        """
        Set optionlist for suggestion widget
        Generates colorList if Indexes are used
        """

        self.searchTextEdit.setOptOBJList(optObjList)
        self.optObjList:List[Any] = optObjList
        
        # # NOTE: disable suggestWidget focus/blur if not optionList 
        # if optObjList and isinstance(optObjList[0], IndexTerm):
        #     self.searchTextEdit.colorList = [(IndexTagColor.calcColor(indexTerm).name(), None) for indexTerm in optObjList]
        # else:
        #     self.searchTextEdit.colorList = None

        # self.searchTextEdit.optionList = [str(opt) for opt in optObjList]

    def addSuggestText(self, suggestText:str, item_idx:int):
        "Callback when text is selected from Suggestion Widget"

        self.logger.info(f"Got string {suggestText} from suggestWidget")
        
        # if self.suggestWidgetConnection:
        #     self.suggestWidget.listObjSelected.disconnect(self.suggestWidgetConnection)
        #     self.suggestWidgetConnection = None
        
        # disconnect, update text
        self.searchTextEdit.insertPlainText(str(self.optObjList[item_idx])) 
        # self.searchTextEdit.disconnect()
        self.searchTextEdit.suggestWidget.hide()


    def highlightSearchExprs(self, search_string:str):
        "Highlight search string using TextChar to highlight text"

        searchArr, textHintArr = parseSearchString(search_string)
        hint_pt = 0

        cursorPos:int = self.searchTextEdit.textCursor().position()
        currCursor:QTextCursor = self.searchTextEdit.textCursor()

        propFmt = QTextCharFormat()
        propFmt.setForeground(QBrush(QColor('orange')))
        hint_pt = 0
        linkFmt = {
            'obj': SearchWidget.operatorFmt,
            'prop': SearchWidget.propFmt,
            'value': SearchWidget.valueFmt,
            'compareOp': SearchWidget.compareFmt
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
                currCursor.setCharFormat(SearchWidget.operatorFmt)
                hint_pt += 1
        
        currCursor.setPosition(cursorPos, QTextCursor.MoveMode.MoveAnchor)

        self.searchTextEdit.setTextCursor(currCursor)
        self.searchTextEdit.blockSignals(False)

    def handleSearchTextChange(self):
        """
        Handle text changed: 
        Syntax highlighting of text when changed
        """

        # self.logger.info('text got changed')

        # Get pre-cursor locations and etc
        # viewPortCursorPos = self.searchTextEdit.cursorRect().bottomRight()
        # cursorPos = self.searchTextEdit.viewport().mapToGlobal(viewPortCursorPos)

        
        text_str = self.searchTextEdit.toPlainText()
        if text_str == "" and self.searchTextEdit.suggestWidget:
            self.searchTextChangedSgl.emit(text_str)
            self.searchTextEdit.suggestWidget.hide()
            return
        
        # Else parse current text into searchString
        searchArr, textHintArr = parseSearchString(text_str)
        
        # TODO: Finish iterating
        if searchArr and not searchArr[0].compareOp: # If no compare operator
            # General search, if at end of string give suggestion

            if self.searchTextEdit.suggestWidget and self.searchTextEdit.suggestWidget.optionList:
                self.searchTextEdit.connectSuggestWidget(self.addSuggestText)
            # if self.suggestWidget != None:
            #     if not self.suggestWidgetConnection:
            #         self.suggestWidgetConnection = self.suggestWidget.listObjSelected.connect(
            #             self.addSuggestText, type=Qt.ConnectionType.UniqueConnection)

                # indexList = list(indexTerm.true_str for indexTerm in self.DB_ref.fullIndexDict.keys()) + list(self.DB_ref.bookByTitle.keys())
                # self.suggestWidget.updateOptList(self.optionList) # update list
                self.searchTextEdit.suggestWidget.filterOptionList(text_str) # filter list
                self.searchTextEdit.suggestWidget.refreshOptionList()
                self.searchTextEdit.showSuggestBelowCursor()
                
                # self.suggestWidget.scrollToTop()
                # self.suggestWidget.setCurrentRow(0)
                # self.suggestWidget.showAt(cursorPos)

            self.searchTextChangedSgl.emit(text_str)
        else:
            # Handle highlighting Search Exp
            self.highlightSearchExprs(text_str)

        # TODO: Emit search signal
        # self.cursorChangedBool = False # reset

    # def handleSearchKeyPress(self, keyEvent:QKeyEvent):
    #     "Do any special handling on keys for searching"

    #     # self.logger.info(f'key {keyEvent.key()}')
    #     if keyEvent.key() == Qt.Key.Key_Return:
    #         # TODO: Emit event to do things
    #         # self.logger.info('ignoring enter press')
    #         pass
    #     elif keyEvent.key() == Qt.Key.Key_Tab:
    #         if self.suggestWidget:
                
    #             itemIdxes = self.suggestWidget.selectedIndexes()
    #             self.suggestWidget.handleItemModelIdxSelection(itemIdxes[0])

    #     elif keyEvent.key() == Qt.Key.Key_Down:
    #         if self.suggestWidget:
    #             self.suggestWidget.moveSelected(down_direction=True)
    #     elif keyEvent.key() == Qt.Key.Key_Up:
    #         if self.suggestWidget:
    #             self.suggestWidget.moveSelected(down_direction=False)
    #     else:
    #         self.searchTextEdit.superKeyPressEvent(keyEvent)

# ====================================================================================

# class IndexTagColor(object):

#     PUNC_WHITESPACE = ' '

#     ARTIST = QColor("#20248a") # dark blue
#     GROUP = QColor("#8a206a") # Purplish
#     TAG = QColor("#298a20") # ForestGreen

#     NEW_INDEX = QColor("#2b2e33")
#     DEFAULT = QColor("#fa6a2d")
    
#     dict = {
#         IndexTerm.Flag.ARTIST: ARTIST,
#         IndexTerm.Flag.GROUP: GROUP,
#         IndexTerm.Flag.TAG: TAG
#     }

#     def calcColor(indexTerm:IndexTerm=None, flag:IndexTerm.Flag=None) -> QColor:
#         if indexTerm and isinstance(indexTerm, IndexTerm):
#             tagColor = IndexTagColor.dict.get(indexTerm.flag, IndexTagColor.NEW_INDEX)
        
#             if indexTerm.flag != IndexTerm.Flag.TAG:
#                 true_str = indexTerm.true_str
#                 index_hash_num = hash(true_str)/2**sys.hash_info.width *15/15 * 70 + 70
#                 tagColor = tagColor.darker(index_hash_num)
#         elif flag:
#             tagColor = IndexTagColor.dict.get(flag, IndexTagColor.NEW_INDEX)
#         else: # return default
#             tagColor = IndexTagColor.DEFAULT
        
#         return tagColor



class QCustomTextEdit(QTextEdit):
    """
    Custom TextEdit to handle the majority of cases I have
    Handles read-only text add & modify
    Along with fixed styling rules*
    See suggestWidget for suggestion implementation
    NOTE: Even if suggestWidget is set, the parent is expected to handle the listObjSelected signal,
          and what text is submitted to the SuggestWdg
    """

    # TODO: Implement this
    # class ReadOnlyRef(object):
    #     "Helper class for read-only objects"

    readOnlyChangeSgl = pyqtSignal(str, bool) # read-only-text, added

    def __init__(self, parent=None, singleLine=True):
        super().__init__(parent)

        self.singleLine = singleLine
        if singleLine:
            fontMetrics = self.fontMetrics()
            height = fontMetrics.height()
            self.setMaximumHeight(height+self.document().documentMargin()*2)
            self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            # Disable enter/return
        else:
            fontMetrics = self.fontMetrics()
            height = fontMetrics.height()
            # NOTE: Set 2 lines as default, should be expandable
            self.setMaximumHeight(height*2+self.document().documentMargin()*2)

        self.readOnlyList:List[List[int, str]] = [] # in start_idx, string format
        self.lastCursorIdx:int = 0 # tracking cursor location
        self.cursorTimer = None
        self.cursorOn = False
        self.lastText:str = ""
        self.logger:logging.Logger = logging.getLogger('CustomText')

        self.suggestWidget = None
        self.suggestWidgetConn = None
        self.optionList:List[str] = [] # NOTE: Simply a string list required for filtering and sent to the suggestwidget
        self.colorList:List[str,str] = None # List[bg, fg] also sent to suggest widget

        # TODO: Make the cursor select with mouse input
        # self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByKeyboard | 
        #     Qt.TextInteractionFlag.TextEditable)

        self.document().contentsChange.connect(self.handleContentsChange)
        self.cursorPositionChanged.connect(self.handleCursorChange)
        # self.selectionChanged.connect(self.handleSelectionChanged) # NOTE Occurs after contentChange

    def clearReadOnlyText(self):
        "Clear all read-only values"
        self.readOnlyList = []
        # TODO: Finish, also unformat everything after the fact(?)

    def setReadOnlyText(self, text_str:str=None, st_idx:int=None, end_idx:int=None, 
            BG_color:QColor=None, FG_color:QColor=None):
        """
        Set read-only text based on text. Highlight text by blue currently
        Decide if exceptions should be raised*
        """
        
        currText = self.toPlainText()
        if st_idx != None and end_idx != None:
            raise NotImplemented('not now') # TODO: finish this
        elif text_str:
            st_idx = currText.find(text_str)
            if st_idx < 0:
                return False
            
        currTextFormat = self.currentCharFormat() # Hope this is a copy
        if FG_color:
            currTextFormat.setForeground(FG_color)
        currTextFormat.setBackground(BG_color or 
            QBrush(IndexTagColor.NEW_INDEX, Qt.BrushStyle.Dense3Pattern))
        # currTextFormat.setFontUnderline(True)
        # currTextFormat.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline)

        self.readOnlyList.append([st_idx, text_str])
        self.readOnlyChangeSgl.emit(text_str, True)
        self.highlightText(start_idx=st_idx, end_idx=st_idx+len(text_str), fmt=currTextFormat)
    
    def recalcReadOnlyList(self):
        "Calculate the read-only by going through the whole string"
        
        currText = self.toPlainText()
        unFoundROIdxs = set(list(range(self.readOnlyList)))
        lt_pt = 0
        while lt_pt < len(currText):
            lt = currText[lt_pt]
            if not unFoundROIdxs:
                break
            for ro_idx in unFoundROIdxs:
                st_idx, ro_str = self.readOnlyList[ro_idx]
                if lt == ro_str[st_idx] and currText[lt_pt:lt_pt+len(ro_str)] == ro_str:
                    self.readOnlyList[ro_idx][0] = lt_pt
                    lt_pt += len(ro_str)-1
                    unFoundROIdxs.remove(ro_idx)
                    break
            lt_pt += 1
        
        # delete unFoundROIdxs
        for ro_idx in unFoundROIdxs:
            del self.readOnlyList[ro_idx]

    def getEditablePlainText(self):
        "Return only the editable text in this textBox"
        # TODO: Allow st & end limits
        text_str = self.toPlainText()
        # Create arr of read-only text
        edit_text_arr = []
        lt_pt = 0
        for st_idx, ro_str in self.readOnlyList:
            edit_text_arr.append(text_str[lt_pt:st_idx])
            lt_pt = st_idx+len(ro_str)
        edit_text_arr.append(text_str[lt_pt:])

        return ''.join(edit_text_arr)

    def paintEvent(self, event:QPaintEvent): # Thanks to Scheff's Cat from SO for a brilliant explanation
        "Exists for custom Cursor color"
        QTextEdit.paintEvent(self, event) # use paintEvent() of base class to do the main work
        
        if self.hasFocus(): # draw cursor (if widget has focus)
            rect = self.cursorRect(self.textCursor())
            rect.setWidth(2)
            painter = QPainter(self.viewport())
            # painter.fillRect(rect, self.textColor())
            self.cursorOn = not self.cursorOn
            if self.cursorOn:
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
        self.document().blockSignals(True)

        currCursor.setPosition(start_idx, QTextCursor.MoveMode.MoveAnchor)
        currCursor.setPosition(end_idx, QTextCursor.MoveMode.KeepAnchor)
        currCursor.setCharFormat(newFmt)

        # Go back to original position & format
        if returnAnchor:
            currCursor.setPosition(origCursorPos, QTextCursor.MoveMode.MoveAnchor)
            currCursor.setCharFormat(origFmt)
        self.blockSignals(False)
        self.document().blockSignals(False)


    def handleContentsChange(self, from_:int, charsRemoved:int, charsAdded:int):
        """
        Manage deleting read-only text & tracking idx locations
        """
        # self.logger.debug(f"ContentsChange {from_, charsRemoved, charsAdded}")
        
        # If removed == added, this could be a selected event
        # replacePossibleBool = charsRemoved == charsAdded
        # plainTxt = self.toPlainText()
        # if replacePossibleBool:
        #     self.logger.info(f"{charsAdded} were replaced*")
            # replacingText = self.toPlainText()[from_:from_+charsAdded]

        # Determine new locations of read-only strings
        deleteList = []
        for idx, readOnlyObj in enumerate(self.readOnlyList):
            st_idx, ro_string = readOnlyObj
            if from_ <= st_idx and from_+charsRemoved >= st_idx+len(ro_string):
                # if replacePossibleBool and ro_string == plainTxt[st_idx:st_idx+len(ro_string)]:
                #     continue # ro_string replaced by identical value
                deleteList.append(idx) # ro was deleted, remove from list
            elif from_ <= st_idx: # string before cursor change, upd location
                readOnlyObj[0] = st_idx + charsAdded - charsRemoved
            elif from_ > st_idx + len(ro_string): # string after content change, ignore
                # Have to do a pass here, or set the QFormat
                pass
            elif st_idx < from_ and st_idx+len(ro_string) > from_: # string was edited somehow*
                self.logger.warning(f"Read-only string {ro_string} was edited!?")
                # throw exception probably

        deleteList.sort(reverse=True)
        for idx in deleteList:
            del_ro_obj = self.readOnlyList[idx]
            self.logger.info(f"Deleted RO_string @ {self.readOnlyList[idx]}")
            del self.readOnlyList[idx]
            self.readOnlyChangeSgl.emit(del_ro_obj[1], False)
            

    def handleCursorChange(self):
        "Pass over read-only indexes if intersecting"

        # Determine edited string
        # self.logger.info("Cursor Change")

        currCursor = self.textCursor()
        cursorIdx:int = self.textCursor().position()
        cursorDir:int = boolDipole((cursorIdx - self.lastCursorIdx) > 0)
        
        for st_idx, ro_string in self.readOnlyList:
            if cursorIdx > st_idx and cursorIdx < st_idx + len(ro_string): # within string, push out
                cursorIdx = [st_idx, st_idx+len(ro_string)][cursorDir]
                self.logger.debug(f"Moved cursor to position {cursorIdx}")
                self.blockSignals(True)
                
                if Qt.KeyboardModifier.ShiftModifier in QGuiApplication.queryKeyboardModifiers():
                    currCursor.setPosition(cursorIdx, QTextCursor.MoveMode.KeepAnchor)
                else:
                    currCursor.setPosition(cursorIdx, QTextCursor.MoveMode.MoveAnchor)
                self.setTextCursor(currCursor)
                self.blockSignals(False)
                break # Should not overlap with another RO_str due to cursor

        # NOTE: if selecting, dont reset format as it causes cursor to redraw highlighted info
        if not currCursor.hasSelection():
            currCursor.setCharFormat(QTextCharFormat())
        self.setTextCursor(currCursor)

        self.lastCursorIdx = cursorIdx

    def keyPressEvent(self, keyEvent: QKeyEvent) -> None:
        "Handle basic keyEvents"
        # self.logger.info("Key on the custom text edit")

        if self.singleLine and (keyEvent.key() in [Qt.Key.Key_Enter, Qt.Key.Key_Return]):
            pass # Ignore new-line events

        elif self.suggestWidget and self.suggestWidget.isVisible() and \
            keyEvent.key() == Qt.Key.Key_Tab:
                items = self.suggestWidget.selectedItems()
                self.suggestWidget.handleItemSelection(items[0])
        
        elif self.suggestWidget and self.suggestWidget.isVisible() and \
            keyEvent.key() in [Qt.Key.Key_Down, Qt.Key.Key_Up]:

                dir_bool = Qt.Key.Key_Down == keyEvent.key()
                self.suggestWidget.moveSelected(down_direction=dir_bool)
        
        elif keyEvent.key() == Qt.Key.Key_Delete or keyEvent.key() == Qt.Key.Key_Backspace \
            and not self.textCursor().hasSelection():
            cursorIdx = self.textCursor().position()
            
            # Check if cursorIdx is deleting a readOnly
            # TODO: Can move to contents changed, but might double input
            cursorDelIdx = cursorIdx - boolDipole(keyEvent.key() == Qt.Key.Key_Backspace, incl_negative=True)

            for st_idx, text_str in self.readOnlyList:
                if cursorDelIdx > st_idx and cursorDelIdx < st_idx+len(text_str):
                    newCursor = self.textCursor()
                    self.blockSignals(True)
                    newCursor.setPosition(st_idx, QTextCursor.MoveMode.MoveAnchor)
                    newCursor.setPosition(st_idx+len(text_str), QTextCursor.MoveMode.KeepAnchor)
                    self.setTextCursor(newCursor)
                    self.blockSignals(False)
                    self.logger.info("highlighted readonly text*")
                    break
            super().keyPressEvent(keyEvent) # Continue with delete action
        else:
            if not self.keyPressAfterEvent(keyEvent): # if after returns False
                super().keyPressEvent(keyEvent)
        keyEvent.accept()

    def keyPressAfterEvent(self, keyEvent:QKeyEvent) -> bool:
        "Can be overloaded to perform actions after regular key presses. Must return True if handled"
        pass

    def setSuggestWidget(self, suggestWidget:SuggestionWidget,
        optList:List[str]=[], colorList:List[Union[str, str]]=None):
        """
        Only set ref to suggestWidget & enable events focus/blur events
        NOTE: OptionList[str] is saved to the textbox
        """

        self.suggestWidget = suggestWidget
        self.suggestWidgetConn = None

        self.setOptionColorList(optList, colorList)

        # self.setFocusPolicy(Qt.FocusPolicy.ClickFocus) # NOTE: Check why this is here
        
        self.focusInEvent = self.focusTextEdit
        self.focusOutEvent = self.blurTextEdit

    def setOptOBJList(self, optObjList:List[Any]):
        """
        Using an Object list (or str) set the optionList
        Generates colorList if Indexes are used
        """
        
        # NOTE: disable suggestWidget focus/blur if not optionList 
        if optObjList and isinstance(optObjList[0], IndexTerm):
            self.colorList = [(IndexTagColor.calcColor(indexTerm).name(), None) for indexTerm in optObjList]
        else:
            self.colorList = None

        self.optionList = [str(opt) for opt in optObjList]

    def setOptionColorList(self, optList:List[str]=[], colorList:List[Union[str, str]]=None):
        "Set self optionList/colorList for the focus event"

        self.optionList = optList
        self.colorList = colorList

    def showSuggestBelowCursor(self):
        """
        Helper function to show SuggestionWidget under cursor
        """
        viewPortCursorPos = self.cursorRect().bottomRight()
        globalCursorPos = self.viewport().mapToGlobal(viewPortCursorPos)
        self.suggestWidget.showAt(globalCursorPos)

    def connectSuggestWidget(self, func):
        "Helper function, connects if not connected"
        
        # if GLOBAL_REF_OBJECT.widgetConn:
        #     self.suggestWidget.listObjSelected.disconnect(GLOBAL_REF_OBJECT.widgetConn)
        #     GLOBAL_REF_OBJECT.widgetConn = None
        
        # TODO: Circular dependancy here
        if not GLOBAL_REF_OBJECT.ISW_WIDGET.hasSuggestWidget(self):
            GLOBAL_REF_OBJECT.ISW_WIDGET.acquireSuggestWidget(self, func)

        # if not self.suggestWidgetConn:
        #     # self.logger.info(f"Connect suggest widget {self.suggestWidgetConn}")
        #     # if GLOBAL_REF_OBJECT.widgetLock.acquire():
        #     self.suggestWidgetConn = self.suggestWidget.listObjSelected.connect(
        #             func, type=Qt.ConnectionType.UniqueConnection)

    def disconnectSuggestWidget(self):
        "Helper function, disconnects if connected"

        GLOBAL_REF_OBJECT.ISW_WIDGET.releaseSuggestWidget(self)

        # if self.suggestWidgetConn:
        #     # TODO: Signal/slot is not synchronous, causes a race-condition*
        #     # self.logger.info(f"Disconnect suggest widget {self.suggestWidgetConn}")
        #     self.suggestWidget.listObjSelected.disconnect(self.suggestWidgetConn)
        #     self.suggestWidgetConn = None

    def focusTextEdit(self, focusEvent:QFocusEvent):
        "Focus in by mouse/other. If suggestWidget, refresh & take control of suggestion box"
        if focusEvent.reason() == Qt.FocusReason.MouseFocusReason:
            # reset timer
            pass

        self.cursorTimer = self.startTimer(QApplication.cursorFlashTime()/2)
        self.cursorOn = True
        self.timerEvent = lambda x: self.update()
        # TODO: Use a force flag to ensure cursor is drawn after textChanged
        
        if self.suggestWidget != None :
            self.logger.debug(f"Custom suggestWidget Focus")
            if self.suggestWidget.isVisible():
                self.suggestWidget.hide()
            self.suggestWidget.updateOptList(self.optionList, self.colorList)

    
    # def reImplPaintEvent(self, te):
    #     "Reimlpement blinking cursor when focus is overridden"
    #     # self.logger.info("Reimpl paint event")
    #     self.cursorOn = not self.cursorOn
    #     self.update()

    def blurTextEdit(self, focusEvent:QFocusEvent):
        "Blur widget, release suggestion box"
        if self.cursorTimer:
            self.killTimer(self.cursorTimer)
            self.cursorTimer = None
            
            if self.cursorOn:
                # self.startTimer(QApplication.cursorFlashTime()/2)
                self.update()

        if self.suggestWidget != None:
            self.logger.debug(f"Custom suggestWidget Blur")
            self.suggestWidget.hide()
            if self.suggestWidget.hasSuggestWidget(self):
                self.disconnectSuggestWidget()




# ========================================================================================

class SettingsType(object):
    STRING = 'SettingsString'
    INDEX = 'INDEX'

class SettingsProperty(QWidget):
    """
    Intermediate widget to create+display settings properties quicker
    Should support a multitude of different 'editable' objects

    """

    isValueDiffSgl = pyqtSignal(QWidget, bool)

    def __init__(self, title:str, desc:str, value:Any, 
        type:SettingsType=SettingsType.STRING, suggestWidget:SuggestionWidget=None,
        parent: Optional['QWidget'] = None, 
        flags: Qt.WindowType = Qt.WindowType.Widget) -> None:
        
        super().__init__(parent, flags)

        self.logger = logging.getLogger("SettingsProperty")
        self.isChangingReadOnly = False

        self.vLayout = QVBoxLayout()
        self.setLayout(self.vLayout)
        self.vLayout.setSpacing(0)
        
        self.layout().setContentsMargins(0, 10, 0, 10)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        
        self.titleHLayout = QHBoxLayout()
        self.titleHLayout.setSpacing(0)
        self.titleHLayout.setContentsMargins(0,0,0,0)
        self.titleCtnWidget = QWidget()
        self.titleCtnWidget.setLayout(self.titleHLayout)

        self.title_str = title
        self.titleLabel:QLabel = QLabel(title)
        self.titleLabel.setFont(QFont("Consolas", 12, QFont.Weight.Bold))
        self.titleLabel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        # self.titleLabel.setStyleSheet('background:red')
        self.titleLabel.setToolTip(desc)
        
        self.titleHLayout.addWidget(self.titleLabel)
        # self.vLayout.addWidget(self.titleLabel)

        self.dirtyFlagLabel = QPushButton()
        self.dirtyFlagLabel.setFlat(True)
        self.dirtyFlagLabel.setIcon(QIcon(str(getDataFile('black-flag-icon.webp', extra_path='icons').absolute())))
        self.dirtyFlagLabel.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        self.dirtyFlagLabel.hide()

        self.titleHLayout.addWidget(self.dirtyFlagLabel)
        # self.vLayout.addWidget(self.dirtyFlagLabel)
        self.vLayout.addWidget(self.titleCtnWidget, alignment=Qt.AlignmentFlag.AlignTop)

        self.type:SettingsType = type
        self.lastCursorPos = -1
        # self.indexRefList:List[List[int, int, str]] = None
        self.indexList:IndexSet = None
        self.optObjList:List[Any] = None
        self.value:str = None

        # TODO: Set editable widget based on the SettingType
        if self.type == SettingsType.STRING:
            self.textBox = QCustomTextEdit()
            self.textBox.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
            self.textBox.setStyleSheet("""
                background-color: #9158e3; 
                border: none;
                font-weight: bold;
            """)
            # self.textBox.document().setDefaultFont(QFont('Gadugi', pointSize=10, weight=600))
            self.textBox.setFont(QFont('Segoe UI', pointSize=10, weight=600))
            self.vLayout.addWidget(self.textBox, alignment=Qt.AlignmentFlag.AlignTop)
            self.textBox.textChanged.connect(self.manageTextChangeEvent)

        elif self.type == SettingsType.INDEX:
            # Might not be created with an index set
            self.textBox = QCustomTextEdit(singleLine=False)
            self.textBox.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
            self.textBox.setStyleSheet("""
                background-color: #9458e3; 
                border: none
            """)
            baseFont = QFont('Segoe UI', pointSize=10, weight=600)
            baseFont.setWordSpacing(2)
            self.textBox.setFont(baseFont)
            self.textBox.document().setDefaultFont(baseFont)
            
            if suggestWidget:
                self.textBox.setSuggestWidget(suggestWidget)
                self.textBox.textChanged.connect(self.manageIndexTextChangeEvent)
                self.textBox.keyPressAfterEvent = self.handleKeyAfterEvent
            
            self.textBox.readOnlyChangeSgl.connect(
                lambda: self.handleDirtyFlagChange(self.isIndexValueDiff()))
            
            self.vLayout.addWidget(self.textBox, alignment=Qt.AlignmentFlag.AlignTop)
            
        else:
            raise Exception('Where you at? Where you at?')

        # self.vLayout.addStretch(1)

    def setValue(self, value:str):
        """
        Set the value of the current text object (or other object)
        Still deciding what types to add to this
        """

        self.value = value
        self.indexList = None
        self.textBox.setText(value)

    def setIndexValue(self, value:IndexSet, optObjList:List[IndexTerm]=[]):
        """
        Set an indexlist as the value and update the option list
        Currently optionlist will not be dynamically updated
        """
        self.indexList:IndexSet = value
        self.value = None

        self.textBox.clearReadOnlyText()
        self.textBox.setText('')
        
        for indexTerm in self.indexList:
            tagColor = IndexTagColor.calcColor(indexTerm)
            self.addPaddedIndexStr(indexTerm.true_str, bg_color=tagColor)
        
        if self.textBox.suggestWidget:
            self.textBox.suggestWidget.hide()
        
        self.setIndexOptList(optObjList)

    def getValue(self):
        """
        Convert value to expected type by parent.
        NOTE: Indexes will return as a list of strings
        """

        if self.type == SettingsType.STRING:
            return self.textBox.toPlainText()
        elif self.type == SettingsType.INDEX:
            return [ro_str[1:-1] for i,ro_str in self.textBox.readOnlyList] 
            # return IndexSet(self.optObjList[0].flag, 
            #     [ro_str[1:-1] for i,ro_str in self.textBox.readOnlyList])

    def setIndexOptList(self, optionList:List[Any]):
        """
        Set optionlist for suggestion widget
        Generates colorList if Indexes are used
        """
        self.optObjList:List[Any] = optionList
        # if not optionList:
        #     return
        
        # NOTE: disable suggestWidget focus/blur if not optionList 
        if optionList and isinstance(optionList[0], IndexTerm):
            self.textBox.colorList = [(IndexTagColor.calcColor(indexTerm).name(), None) for indexTerm in optionList]
        else:
            self.textBox.colorList = None

        self.textBox.optionList = [str(opt) for opt in optionList]

    def manageIndexTextChangeEvent(self):
        """
        Handle textChanged for INDEX type
        NOTE: Triggers on addition, deletion and formatting changes*
        When text changes, calc the suggestion widget options and display
        """
        
        # self.logger.info("Handling index text change")
        if self.isChangingReadOnly: # Flag for disabling event when updating read-only
            return
        
        edit_text_str:str = self.textBox.getEditablePlainText().strip() # filter-read-only
        
        if self.textBox.suggestWidget != None:
            if edit_text_str == "" or not self.optObjList:
                self.textBox.suggestWidget.hide()
            else:
                
                self.textBox.connectSuggestWidget(self.addIndexToText)
                self.textBox.suggestWidget.filterOptionList(edit_text_str)
                self.textBox.suggestWidget.refreshOptionList()
                self.textBox.showSuggestBelowCursor()
        
        # self.isValueDiffSgl.emit(self, self.isIndexValueChanged())
        

    def manageTextChangeEvent(self):
        """
        Handle textChanged for regular STRING type
        """
        # self.isValueDiffSgl.emit(self, self.textBox.toPlainText() != self.value)
        self.handleDirtyFlagChange(self.textBox.toPlainText() != self.value)

    def handleKeyAfterEvent(self, keyEvent:QKeyEvent):
        "Add new indexes if Enter is pressed"

        if keyEvent.key() in [Qt.Key.Key_Return] and self.type == SettingsType.INDEX:
            # Add raw text as a new index with null background
            edit_str = self.textBox.getEditablePlainText().strip()
            if edit_str == "": # ignore empty string
                return False
            if self.textBox.suggestWidget.isVisible():
                itemIdxes = self.textBox.suggestWidget.selectedIndexes()
                if not itemIdxes:
                    return
                item_idx = self.textBox.suggestWidget.itemFromIndex(itemIdxes[0]).data(SuggestionWidget.OPT_IDX_ROLE)
            
                if edit_str.lower() == str(self.optObjList[item_idx]).lower():
                    self.addIndexToText(actual_text=edit_str, item_idx=item_idx, new_index_bool=False)
                    keyEvent.accept()
                    return True
            
            self.addIndexToText(actual_text=edit_str, new_index_bool=True)
            keyEvent.accept()
            return True

        return False
            

    def addPaddedIndexStr(self, ro_text:str, bg_color:QColor=None):
        "Helper func to add read-only text"
        # padIndexStr = f' {ro_text} '
        padIndexStr = IndexTerm.convertToDisplayStr(ro_text)
        # with QSignalBlocker(self.textBox):
        self.textBox.textChanged.disconnect(self.manageIndexTextChangeEvent)
        self.textBox.insertPlainText(padIndexStr)
        self.textBox.setReadOnlyText(text_str=padIndexStr, BG_color=bg_color)
        self.textBox.textChanged.connect(self.manageIndexTextChangeEvent)
        # self.textBox.moveCursor(QTextCursor.MoveOperation.NoMove) # Simulate move so 
        # self.handleDirtyFlagChange(self.isIndexValueDiff())
    
    def addIndexToText(self, actual_text:str, item_idx:int=None, new_index_bool:bool=False):
        """
        Remove editable text from the text and add new index
        """
        if item_idx != None:
            new_index = str(self.optObjList[item_idx])
        else:
            new_index = actual_text

        for s_i, ro_str in self.textBox.readOnlyList:
            if IndexTerm.convertToDisplayStr(new_index) == ro_str:
                return

        # Manipulate cursor to delete editable text
        # TODO: Add 1 whitespace value inbetween everything
        self.textBox.blockSignals(True)
        currText = self.textBox.toPlainText()
        lt_pt = 0
        for st_idx, ro_str in self.textBox.readOnlyList+[(len(currText),'')]:
            diff = st_idx - lt_pt
            if diff > 0:
                tempCursor = self.textBox.textCursor()
                tempCursor.setPosition(lt_pt, QTextCursor.MoveMode.MoveAnchor)
                for i in range(diff):
                    tempCursor.deleteChar()
            lt_pt += len(ro_str)
        
        # Set cursor to the end of the line
        currCursor = self.textBox.textCursor()
        currCursor.movePosition(QTextCursor.MoveOperation.End)
        self.textBox.setTextCursor(currCursor)
        self.textBox.blockSignals(False)
        
        if not new_index_bool and self.indexList:
            bg_color = IndexTagColor.calcColor(self.optObjList[item_idx])
        else:
            bg_color = None
        self.addPaddedIndexStr(new_index, bg_color=bg_color)
        
        if self.textBox.suggestWidget:
            # self.textBox.disconnectSuggestWidget()
            self.textBox.suggestWidget.hide()

    
    def isIndexValueDiff(self):
        "Return True if read-only & indexList differ"
        
        duplSet = [str(itm) for itm in self.indexList.int_indexSet]
        for i, ro_str in self.textBox.readOnlyList:
            ro_index = ro_str[1:-1]
            try:
                duplSet.remove(ro_index)
            except:
                return True
        
        return len(duplSet) > 0

    def handleDirtyFlagChange(self, isValueDiff):
        "Show/hide dirty flag based on value"

        if isValueDiff:
            self.dirtyFlagLabel.show()
        else:
            self.dirtyFlagLabel.hide()
        self.isValueDiffSgl.emit(self, isValueDiff)
