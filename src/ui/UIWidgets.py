# UI Widgets
# Contains smaller widgets to be used in other larger widgets

from datetime import datetime
import logging, sys
from pathlib import Path
from random import randint
from typing import Optional, List, Dict, Tuple, Any, Iterable, Union, Callable
from threading import Lock
from math import ceil
from functools import partial

from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *
from PyQt6.QtWidgets import QWidget

from data.IndexModule import IndexSet, IndexTerm, IndexTagColor
from dds_utils import AppTiming, boolDipole, \
        getDataFile, GLOBAL_REF_OBJECT
from util.FuzzyMatchModule import FuzzyMatch
from util.SearchExpModule import SearchExp
from data.AppSettings import AppPalette, IconLibrary

UIWidgetLogger = logging.getLogger('UIWidget')

class TransparentScrollBar(QScrollBar):

    DEFAULT_BG = "transparent"
    DEFAULT_FG = "pink"

    # add/sub-line is the arrow keys in the scrollbar
    # handle is the part you hold and scroll
    # vertical/horizontal is the overall scrollbar at least
    
    scrollBarCSS = """
    QScrollBar::add-line {{
        height: 0px;
        width: 0px;
    }}
    QScrollBar::sub-line {{
        height: 0px;
        width: 0px;
    }}
    QScrollBar::handle {{
        background: {fg_color};
    }}
    QScrollBar::handle:vertical {{
        min-height: 10px;
    }}
    QScrollBar::handle:horizontal {{
        min-width: 10px;
    }}
    QScrollBar:vertical {{
        background: {bg_color};
        border: none;
        margin: 0px;
    }}
    QScrollBar:vertical {{
        width: {width}px;
    }}
    QScrollBar:horizontal {{
        height: {width}px;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: none;
    }}
    """

    def __init__(self, autoHide=True, parent=None, scrollBarLink=None, bg_color:str=None, 
            fg_color:str=None, widthPx:int=10):
        super(TransparentScrollBar, self).__init__(parent=parent)
        
        # self.parent = parent
        self.logger = logging.getLogger('Transparent Scroll')
        
        # TODO: Use palette? 
        bg_color = bg_color or TransparentScrollBar.DEFAULT_BG
        fg_color = fg_color or TransparentScrollBar.DEFAULT_FG

        stylesheet = TransparentScrollBar.scrollBarCSS.format(bg_color=bg_color, 
            fg_color=fg_color, width=widthPx)
        # stylesheet = stylesheet.replace('%2', fg_color)
        self.setStyleSheet(stylesheet)

        self.opacityEFX:QGraphicsOpacityEffect = QGraphicsOpacityEffect()
        self.setGraphicsEffect(self.opacityEFX)

        self.scrollBarLink = scrollBarLink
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
    bgHoverColour = "#3b4240"

    fontColour = "#DFDFDF"
    highlightTextColour = "#0F0F0F" # "#3F70CA"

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
        
        self.optionList:List[str] = None # Internal optionlist used for sorting
        self.colorList:List[Iterable[str]] = None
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
        Updates text list & make new items if necessary
        ColorList [bg:rgb_str, fg:rgb_str]
        """

        if optionList == None:
            raise ValueError("OptionList should be Empty List, not None")
        if optionList == self.optionList:
            return # dont refresh
        
        self.optionList = optionList
        self.colorList = colorList
        idx = 0

        while self.count() < len(optionList):
            self.addItem(QListWidgetItem())

        for idx in range(self.count()):
            if idx < len(optionList):
                item = self.item(idx)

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
        wordResults = FuzzyMatch.Eval(query_str, self.optionList)
        # self.logger.debug(f"FuzzyMatchEval {len(self.optionList)} in {self.timing.readWatchMsStr('filterOptList')}")
        scoredResults = [(result, idx) for idx, result in enumerate(wordResults)]
        # scoredResults:List[Tuple[FuzzyMatch.Result, int]] = [(FuzzyMatch.EvalSingle(query_str, target_str), idx)
        #         for idx, target_str in enumerate(self.optionList)]
        scoredResults.sort(key=lambda sResult: sResult[0].score, reverse=True)
        self.logger.debug(f"FuzzyMatchSorted {len(self.optionList)} in {self.timing.readWatchMsStr('filterOptList')}")

        for item_idx in range(len(scoredResults)):
            sResult, old_idx = scoredResults[item_idx]
            # TODO: Negative scores should be hidden/recoloured
            self.highlightListItemText(item_idx, old_idx, sResult.target_str, sResult.lt_iter)

        self.logger.debug(f"FuzzyMatchDisply {len(self.optionList)} in {self.timing.stopWatchMsStr('filterOptList')}")

    def highlightListItemText(self, newIdx:int, oldIdx:int, text_str:str, ltMatchTuple:Tuple[bool]):
        """
        Structure the html text based on tuple. 
        Change text instead of trying to match last location
        """

        itemWidget = self.item(newIdx)
        # NOTE: Background color is 
        backgroundColor = self.colorList[oldIdx][0] if self.colorList else None
        # if itemWidget.data(SuggestionWidget.OPT_BG_ROLE):
        #     backgroundColor = f"background:{itemWidget.data(SuggestionWidget.OPT_BG_ROLE)}"
        
        startSpan:str = f'<span style="color:{SuggestionWidget.highlightTextColour}; font-weight:800;">'
        endSpan:str = '</span>'
        htmlArr:List[str] = []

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

        if backgroundColor:
            htmlArr = [f'<span style="background:{backgroundColor}">'] + htmlArr + [endSpan]
        # self.insertItem(newIdx, item)
        itemWidget.setText(''.join(htmlArr))
        itemWidget.setData(SuggestionWidget.OPT_IDX_ROLE, oldIdx)
        itemWidget.setData(SuggestionWidget.OPT_BG_ROLE, backgroundColor)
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
        
    def repaintSuggestWidget(self):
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
        """
        Using the internal lock, acquire lock and connect function
        The connFunc will be called once an object is selected, returning the params
        Func (item_raw_text, item_idx)
        """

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

    # TODO: Move color to searchExpModule and use color instead of format
    def setCharFormats(logger:logging.Logger):
        "Set class formats"
        SearchWidget.propFmt = QTextCharFormat()
        SearchWidget.propFmt.setForeground(QBrush(QColor('orange')))

        SearchWidget.objFmt = QTextCharFormat()
        SearchWidget.objFmt.setForeground(QBrush(QColor('darkorange')))
        
        SearchWidget.compareFmt = QTextCharFormat()
        SearchWidget.compareFmt.setForeground(QBrush(QColor('lightblue')))

        SearchWidget.valueFmt = QTextCharFormat()
        SearchWidget.valueFmt.setForeground(QBrush(QColor('DarkTurquoise')))

        SearchWidget.operatorFmt = QTextCharFormat()
        SearchWidget.operatorFmt.setForeground(QBrush(QColor('white')))

        logger.debug("Set char formats for syntax")

    def __init__(self, parent:Optional[QWidget]=None, suggestWidget:Optional[SuggestionWidget]=None, 
            optionList:List[Any]=[]):
        # Create and set search bar
        super().__init__(parent=parent)
        self.logger:logging.Logger = logging.getLogger('SearchWidget')
        if not SearchWidget.propFmt:
            SearchWidget.setCharFormats(self.logger)
        
        self.setLayout(QHBoxLayout())
        self.setObjectName('SearchWidget')
        #border: 1px dotted lightgray;
        self.setStyleSheet('''
            QFrame#SearchWidget {
                background: %(search_wgt_bg_color)s;
                padding: 2px 5px;
                border-bottom: 1px solid snow;
                border-left: 1px solid snow;
            }
            ''' % {
                "search_wgt_bg_color": AppPalette.search_wgt_blue_trans
            })
        self.layout().setContentsMargins(0,0,0,0)

        self.searchTextEdit:QCustomTextEdit = QCustomTextEdit(singleLine=True)
        
        # TODO: Add X button and other options
        self.closeBtn = QPushButton()
        self.closeBtn.setIcon(QIcon(str(getDataFile(IconLibrary.exit, extra_path='icons').absolute())))
        # self.closeBtn.setFlat(True)
        self.closeBtn.clicked.connect(self.closeSearchWidget)
        # escapeAction =  QAction()
        # escapeAction.setShortcut(QKeySequence.StandardKey.Cancel)
        # self.closeBtn.addAction(escapeAction)
        
        # self.addAction(escapeAction)
        self.closeBtn.setMouseTracking(True)
        self.closeBtn.setStyleSheet('''
                QPushButton {
                    background-color: transparent; 
                    padding: 2px 4px; 
                    color: snow; 
                    font-weight: bold;
                    font-size: 12px;
                    border: 2px solid transparent;
                }
                QPushButton:hover {
                    background-color: %(btn_hover)s;
                }
                QPushButton:pressed {
                    background-color: %(btn_pressed)s;
                }
                ''' % {
                    "btn_hover": AppPalette.widgetBG_hover_color,
                    "btn_pressed": AppPalette.widgetBG_pressed_color
                })
        
        self.layout().addWidget(self.searchTextEdit)
        self.layout().addWidget(self.closeBtn)
        self.setFixedWidth(250)
        self.move(self.width()-self.width(), 0) # move this on resize
        # fullRegion = QRegion(QRect(50, 0, 50, 100))
        # self.setMask(fullRegion)
        
        self.searchTextEdit.setStyleSheet(
            '''color: snow; 
            background-color: %(search_bg)s;
            font-family: Arial;
            font-weight: bold;
            font-size: 12px;
            '''
            % {"search_bg": AppPalette.scroll_pink_color_trans})
        
        self.searchTextEdit.textChanged.connect(self.handleSearchTextChange)
        # self.searchTextEdit.cursorPositionChanged.connect(self.handleCursorPosChange)
        self.searchTextEdit.keyPressAfterEvent = self.keyCapture
        # self.searchTextEdit.keyPressEvent = self.handleSearchKeyPress
        # self.searchTextEdit.setFixedHeight(26)

        self.type = None
        self.optObjList:List[Any] = optionList
        self.searchTextEdit.setSuggestWidget(suggestWidget, optionList)


    def keyCapture(self, keyEvent:QKeyEvent):
        "Capture Esc and other to control search input"

        if keyEvent.key() == Qt.Key.Key_Escape:
            self.searchTextEdit.setText('')
            self.closeSearchWidgetSgl.emit()
            return True

    def closeSearchWidget(self, clear=True):
        self.searchTextEdit.setText('')
        self.closeSearchWidgetSgl.emit()

    def setSugtOptList(self, optObjList:List[Any]):
        """
        Set optionlist for suggestion widget
        Generates colorList if Indexes are used
        """

        self.searchTextEdit.updOptOBJList(optObjList)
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

        searchChain, textHintArr = SearchExp.Parse(search_string, includeTypeHint=True)
        hint_pt = 0

        cursorPos:int = self.searchTextEdit.textCursor().position()
        currCursor:QTextCursor = self.searchTextEdit.textCursor()

        propFmt = QTextCharFormat()
        propFmt.setForeground(QBrush(QColor('orange')))
        hint_pt = 0
        # linkFmt = {
        #     'obj': SearchWidget.operatorFmt,
        #     'prop': SearchWidget.propFmt,
        #     'value': SearchWidget.valueFmt,
        #     'compareOp': SearchWidget.compareFmt
        # }

        # self.logger.info(f'string text is {search_string}')

        self.searchTextEdit.blockSignals(True)

        currChain = searchChain
        while currChain:
            if currChain.isSearchExp():
                for attr in SearchExp.attrStrings:
                    if not getattr(currChain.searchExp, attr, None): continue
                    if hint_pt >= len(textHintArr):
                        break
                    textHint = textHintArr[hint_pt]
                    currCursor.setPosition(textHint[0], QTextCursor.MoveMode.MoveAnchor)
                    currCursor.setPosition(textHint[1], QTextCursor.MoveMode.KeepAnchor)
                    currCursor.setCharFormat(getattr(SearchExp.TextFormat, attr.upper()))
                    hint_pt += 1
            else:
                textHint = textHintArr[hint_pt]
                currCursor.setPosition(textHint[0], QTextCursor.MoveMode.MoveAnchor)
                currCursor.setPosition(textHint[1], QTextCursor.MoveMode.KeepAnchor)
                currCursor.setCharFormat(SearchExp.TextFormat.OPERATOR)
                hint_pt += 1
            
            currChain = currChain.next

        # for searchTerm in searchChain:
        #     if isinstance(searchTerm, SearchExp):
        #         for attr in SearchExp.attrStrings:
        #             if getattr(searchTerm, attr, None):
        #                 textHint = textHintArr[hint_pt]
        #                 currCursor.setPosition(textHint[0], QTextCursor.MoveMode.MoveAnchor)
        #                 currCursor.setPosition(textHint[1], QTextCursor.MoveMode.KeepAnchor)
        #                 currCursor.setCharFormat(linkFmt[attr])
        #                 hint_pt += 1
        #     elif isinstance(searchTerm, SearchExp.Term):
        #         textHint = textHintArr[hint_pt]
        #         currCursor.setPosition(textHint[0], QTextCursor.MoveMode.MoveAnchor)
        #         currCursor.setPosition(textHint[1], QTextCursor.MoveMode.KeepAnchor)
        #         currCursor.setCharFormat(SearchWidget.operatorFmt)
        #         hint_pt += 1
        
        currCursor.setPosition(cursorPos, QTextCursor.MoveMode.MoveAnchor)

        self.searchTextEdit.setTextCursor(currCursor)
        self.searchTextEdit.blockSignals(False)

    def handleSearchTextChange(self):
        """
        Handle text changed: 
        Syntax highlighting of text when changed
        """

        # self.logger.info('text got changed')
        
        text_str = self.searchTextEdit.toPlainText()
        if text_str == "" and self.searchTextEdit.suggestWidget:
            self.searchTextChangedSgl.emit(text_str)
            self.searchTextEdit.suggestWidget.hide()
            return
        
        # Else parse current text into searchString
        searchChain, _ = SearchExp.Parse(text_str, includeTypeHint=False)
        
        # TODO: Finish iterating
        if searchChain and not searchChain.isValid(): # NOTE: If invalid, try showing the titles
            # General search, if at end of string give suggestion
            pass
            # TODO: Need to review this completely, haven't tested in a while
            # if self.searchTextEdit.suggestWidget and self.searchTextEdit.suggestWidget.optionList:
                
            #     self.searchTextEdit.connectSuggestWidget(self.addSuggestText)

            #     self.searchTextEdit.suggestWidget.filterOptionList(text_str) # filter list
            #     self.searchTextEdit.suggestWidget.repaintSuggestWidget()
            #     self.searchTextEdit.showSuggestBelowCursor()
                

        else:
            # Handle highlighting Search Exp
            self.highlightSearchExprs(text_str)

        # TODO: Emit search signal
        self.searchTextChangedSgl.emit(text_str)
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

    readOnlyChangeSgl:pyqtSignal = pyqtSignal(str, bool) # read-only-text, added
    focusNextSgl:pyqtSignal = pyqtSignal()
    focusPrevSgl:pyqtSignal = pyqtSignal()

    # class NoCursorStyle(QProxyStyle):
    #     def pixelMetric(self, metric: QStyle.PixelMetric, option: Optional['QStyleOption'] = None, widget: Optional[QWidget] = None) -> int:
    #         if metric == QStyle.PixelMetric.PM_TextCursorWidth:
    #             return 5
    #         return super().pixelMetric(metric, option, widget)

    def __init__(self, parent=None, singleLine=True, allowRichText=False):
        super().__init__(parent)

        # TODO: Change to insertFromMimeData to override?
        self.setAcceptRichText(allowRichText)

        self.singleLine = singleLine
        fontMetrics = self.fontMetrics()
        if singleLine:
            height:int = fontMetrics.height()
            self.minHeight:int = ceil(height+self.document().documentMargin()*2)
            # self.setMaximumHeight(self.minHeight)
            self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            # Disable enter/return
        else:
            # fontMetrics = self.fontMetrics()
            height:int = fontMetrics.height()
            # NOTE: Set 2 lines as default, should be expandable
            self.minHeight = ceil(height*2+self.document().documentMargin()*2)
        
        self.setMaximumHeight(self.minHeight)

        self.readOnlyList:List[List[int, str]] = [] # in start_idx, string format
        self.lastCursorIdx:int = 0 # tracking cursor location

        self.cursorTimer:QTimer = None
        self.cursorOn:bool = False
        self.cursorFlipTime:datetime = None
        self.cursorFlipIntervalMs:float = QApplication.cursorFlashTime()/2
        # NOTE: On my laptop screen, I CANNOT get rid of this cursor
        self.setCursorWidth(0) # Reject this cursor, and substitute it with my own!!
        self.update() # Required for the cursor to actually disappear!
        # self.viewport().setCursor(Qt.CursorShape.ArrowCursor)
        # self.setStyle(QCustomTextEdit.NoCursorStyle())

        self.lastText:str = ""
        self.logger:logging.Logger = logging.getLogger('CustomText')

        self.suggestWidget = None
        self.suggestWidgetConn = None
        self.optionList:List[str] = [] # NOTE: Simply a string list required for filtering and sent to the suggestwidget
        self.colorList:List[str,str] = None # List[bg, fg] also sent to suggest widget

        self.document().contentsChange.connect(self.handleContentsChange)
        self.cursorPositionChanged.connect(self.handleCursorChange)
        self.textChanged.connect(self.resizeToTextHeight) # NOTE Occurs after contentChange

    def clearReadOnlyText(self):
        "Clear all read-only values"
        self.readOnlyList = []
        # TODO: Finish, also unformat everything after the fact(?)

    def setReadOnlyText(self, text_str:str=None, st_idx:int=None, end_idx:int=None, 
            BG_color:QColor=None, FG_color:QColor=None, BrushPattern:Qt.BrushStyle=Qt.BrushStyle.SolidPattern):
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

        if not BG_color:
            BG_color = IndexTagColor.NEW_INDEX.baseColor
        
        BG_brush = QBrush(BG_color, BrushPattern)
        currTextFormat.setBackground(BG_brush)
        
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
            rect:QRect = self.cursorRect(self.textCursor())
            rect.setWidth(2)
            painter = QPainter(self.viewport())
            # painter.fillRect(rect, self.textColor())
            
            timeSinceFlip:float = 0
            if self.cursorFlipTime:
                timeSinceFlip:float = (datetime.now() - self.cursorFlipTime).total_seconds()*1000
            self.cursorOn = (timeSinceFlip % (self.cursorFlipIntervalMs * 2)) < self.cursorFlipIntervalMs
            # self.logger.warning(f"set {self.cursorOn}, {timeSinceFlip}ms for time {self.cursorFlipIntervalMs}")
            # self.cursorOn = not self.cursorOn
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

        # Reset cursorTimer when changes are made
        self.restartCursorTimer()
        # if self.cursorTimer:
        #     self.killTimer(self.cursorTimer)
        # self.cursorTimer = self.startTimer(QApplication.cursorFlashTime()/2)
        # self.cursorOn = False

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
            self.logger.debug(f"Deleted RO_string @ {self.readOnlyList[idx]}")
            del self.readOnlyList[idx]
            self.readOnlyChangeSgl.emit(del_ro_obj[1], False)

        # NOTE: Finally, ensure textbox fits text
        # self.document().documentLayout()
        # self.resizeToTextHeight()
        

    def resizeToTextHeight(self):
        "Change the minimum height to fit the contents"
        # lineCount = self.document().lineCount()
        # self.logger.info(f"Block count {self.document().blockCount()} lineCount {lineCount}")
        textHeight:int = max(int(self.document().size().height()), self.minHeight)
        # self.document().blockCount()
        self.setMinimumHeight(textHeight)
            
    def handleCursorChange(self):
        "Pass over read-only indexes if intersecting"

        # Determine edited string
        # self.logger.info("Cursor Change")

        currCursor:QTextCursor = self.textCursor()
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

        # if keyEvent.keyCombination() == QKeyCombination(Qt.Modifier.CTRL | Qt.Modifier.SHIFT, Qt.Key.Key_T):
        #     self.logger.info("combination was pressed")
        #     return

        if self.singleLine and (keyEvent.key() in [Qt.Key.Key_Enter, Qt.Key.Key_Return]):
            self.keyPressAfterEvent(keyEvent)
            pass # Ignore new-line events

        elif Qt.KeyboardModifier.ControlModifier in QGuiApplication.queryKeyboardModifiers() and \
            (keyEvent.key() in [Qt.Key.Key_Down, Qt.Key.Key_Up]): # or \
                # keyEvent.key() == Qt.Key.Key_Tab): # Disabling Tab
                # Emit signal to focus next possible field
                if keyEvent.key() == Qt.Key.Key_Down:
                    self.focusNextSgl.emit()
                else:
                    self.focusPrevSgl.emit()

        elif self.suggestWidget and self.suggestWidget.isVisible() and \
            keyEvent.key() == Qt.Key.Key_Tab:
            # Select item from suggestWidget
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

    
    def setOptionColorList(self, optList:List[str]=[], colorList:List[Union[str, str]]=None):
        "Set self optionList/colorList for the focus event"

        self.optionList = optList
        self.colorList = colorList

    def updOptOBJList(self, optObjList:List[Any], forceUpdate:bool=False):
        """
        Using an Object list (or str) set the optionList
        Currently only generates colorList if Indexes are used
        Anything else is stringified (and undefined)
        """
        
        # NOTE: disable suggestWidget focus/blur if not optionList 
        if optObjList and isinstance(optObjList[0], IndexTerm):
            self.colorList = [(IndexTagColor.calcColor(indexTerm).name(), None) for indexTerm in optObjList]
        else:
            self.colorList = None

        self.optionList = [str(opt) for opt in optObjList]

        if forceUpdate:
            self.suggestWidget.updateOptList(self.optionList, self.colorList)
        
    def useSimpleSuggestHandler(self):
        "Use the simple suggest handler where text is sent to the textbox"
        self.textChanged.connect(self.simpleSuggestHandler)

    def simpleSuggestHandler(self):
        "Show & Filter suggest widget based on current text"

        edit_text_str:str = self.getEditablePlainText().strip()
        if self.suggestWidget != None:
            if edit_text_str == "" or not self.optionList:
                self.suggestWidget.hide()
            else:
                self.connectSuggestWidget(self.simpleSuggestAdd)
                # TODO: Long queries will still freeze the program
                QTimer.singleShot(10, lambda:
                    self.suggestWidget.filterOptionList(edit_text_str[:30]))
                self.suggestWidget.repaintSuggestWidget()
                self.showSuggestBelowCursor()

    def simpleSuggestAdd(self, actual_text:str, item_idx:int=None, new_index_bool:bool=False):
        "Add text to textbox"
        if item_idx != None:
            n_text:str = str(self.optionList[item_idx])
        else:
            n_text:str = actual_text
        
        # self.blockSignals(True) # Do not throw another textChange signal for this
        self.setText(n_text)
        # self.blockSignals(False)
        if self.suggestWidget:
            self.suggestWidget.hide()

    def customSimpleSuggest(self, func):
        """
        Simple to simple suggest, shows & filters widget.
        But allows custom callback function on selection
        """
        self.textChanged.connect(partial(self.customSimpleSuggestHandler, func))
    
    def customSimpleSuggestHandler(self, customFunc):
        "Show & Filter suggest widget based on current text"

        edit_text_str:str = self.getEditablePlainText().strip()
        if self.suggestWidget != None:
            if edit_text_str == "" or not self.optionList:
                self.suggestWidget.hide()
            else:
                self.connectSuggestWidget(customFunc)
                # TODO: Long queries will still freeze the program
                QTimer.singleShot(10, lambda:
                    self.suggestWidget.filterOptionList(edit_text_str[:30]))
                self.suggestWidget.repaintSuggestWidget()
                self.showSuggestBelowCursor()

    def showSuggestBelowCursor(self):
        """
        Helper function to show SuggestionWidget under cursor
        """
        viewPortCursorPos = self.cursorRect().bottomRight()
        globalCursorPos = self.viewport().mapToGlobal(viewPortCursorPos)
        self.suggestWidget.showAt(globalCursorPos)

    def connectSuggestWidget(self, func):
        "Helper function, connects if not connected. Func handles item being selected"
        
        if self.suggestWidget and not self.suggestWidget.hasSuggestWidget(self):
            self.suggestWidget.acquireSuggestWidget(self, func)
        # TODO: Circular dependancy here
        # if not GLOBAL_REF_OBJECT.ISW_WIDGET.hasSuggestWidget(self):
        #     GLOBAL_REF_OBJECT.ISW_WIDGET.acquireSuggestWidget(self, func)


    def focusTextEdit(self, focusEvent:QFocusEvent):
        "Focus in by mouse/other. If suggestWidget, refresh & take control of suggestion box"
        # if focusEvent.reason() == Qt.FocusReason.MouseFocusReason:
        #     # reset timer
        #     pass
        
        self.restartCursorTimer()
        
        if self.suggestWidget != None :
            self.logger.debug(f"Custom suggestWidget Focus")
            if self.suggestWidget.isVisible():
                self.suggestWidget.hide()
            self.suggestWidget.updateOptList(self.optionList, self.colorList)

    def blurTextEdit(self, focusEvent:QFocusEvent):
        "Blur widget, release suggestion box"
        
        if self.cursorTimer:
            self.killTimer(self.cursorTimer)
            self.cursorTimer = None
            
            # if self.cursorOn:
            #     # self.startTimer(QApplication.cursorFlashTime()/2)
            #     self.update()

        if self.suggestWidget != None:
            self.logger.debug(f"Custom suggestWidget Blur")
            self.suggestWidget.hide()
            if self.suggestWidget.hasSuggestWidget(self):
                self.suggestWidget.releaseSuggestWidget(self)
                # GLOBAL_REF_OBJECT.ISW_WIDGET.releaseSuggestWidget(self)
        
        self.repaint()

    def restartCursorTimer(self):
        "Helper function to restart cursor timer/state to ON"

        if self.cursorTimer:
            self.killTimer(self.cursorTimer)
        self.cursorTimer = self.startTimer(QApplication.cursorFlashTime()//10) # TODO: Use human detection interval
        self.cursorFlipIntervalMs:float = QApplication.cursorFlashTime()/2
        self.cursorOn = True
        self.cursorFlipTime = datetime.now()
        self.timerEvent = lambda te: self.update()


# ========================================================================================

class SettingsProperty(QWidget):
    """
    Intermediate widget to create+display settings properties quicker
    Should support a multitude of different 'editable' objects

    """

    class Type(object):
        STRING = 'SettingsString'
        INDEX = 'INDEX'

    isValueDiffSgl = pyqtSignal(QWidget, bool)

    def __init__(self, title:str, desc:str, value:Any, 
        type:Type=Type.STRING, suggestWidget:SuggestionWidget=None,
        parent: Optional['QWidget'] = None, 
        flags: Qt.WindowType = Qt.WindowType.Widget) -> None:
        
        super().__init__(parent, flags)

        self.logger = logging.getLogger("SettingsProperty")
        self.isChangingReadOnly = False

        self.vLayout = QVBoxLayout()
        self.setLayout(self.vLayout)
        self.vLayout.setSpacing(0)
        
        self.layout().setContentsMargins(0, 5, 0, 5)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        
        self.titleHLayout = QHBoxLayout()
        self.titleHLayout.setSpacing(0)
        self.titleHLayout.setContentsMargins(0,0,0,0)
        self.titleCtnWidget = QWidget()
        self.titleCtnWidget.setLayout(self.titleHLayout)

        self.title_str = title
        self.titleLabel:QLabel = QLabel(title)
        self.titleLabel.setFont(QFont("Candara", 9))
        self.titleLabel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.titleLabel.setStyleSheet('color: lightgray')
        self.titleLabel.setToolTip(desc)
        
        self.titleHLayout.addWidget(self.titleLabel)
        self.titleInnerBox = QWidget()
        self.titleInnerLayout = QHBoxLayout() # Add inner layout for extra buttons/text
        self.titleInnerBox.setLayout(self.titleInnerLayout)
        self.titleHLayout.addWidget(self.titleInnerBox)
        # self.vLayout.addWidget(self.titleLabel)

        self.dirtyFlagLabel = QPushButton()
        self.dirtyFlagLabel.setFlat(True)
        self.dirtyFlagLabel.setIcon(QIcon(str(getDataFile(IconLibrary.flag, extra_path='icons').absolute())))
        self.dirtyFlagLabel.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        self.dirtyFlagLabel.hide()

        self.titleHLayout.addWidget(self.dirtyFlagLabel)
        # self.vLayout.addWidget(self.dirtyFlagLabel)
        self.vLayout.addWidget(self.titleCtnWidget, alignment=Qt.AlignmentFlag.AlignTop)

        self.type:SettingsProperty.Type = type
        self.lastCursorPos = -1
        # self.indexRefList:List[List[int, int, str]] = None
        self.indexList:IndexSet = None
        self.optObjList:List[Any] = None
        self.value:str = None

        # TODO: Set editable widget based on the SettingType
        if self.type == SettingsProperty.Type.STRING:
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

        elif self.type == SettingsProperty.Type.INDEX:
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
            tagColor:QColor = IndexTagColor.calcColor(indexTerm)
            self.addPaddedIndexStr(indexTerm.true_str, bg_color=tagColor)
        
        if self.textBox.suggestWidget:
            self.textBox.suggestWidget.hide()

        # If set to nothing, dirty is not updated
        if not self.indexList.int_indexSet:
            self.handleDirtyFlagChange(self.isIndexValueDiff())
        
        hasFocus = self.textBox.hasFocus()
        diffOptObjList = (optObjList != self.optObjList)
        
        # self.logger.info(f"Setting objList {optObjList} with force {hasWidgetCurrently} & {diffOptObjList}")
        # self.logger.info(f"Widget conn is {self.textBox.suggestWidget.connectedWidget}")
        self.setIndexOptList(optObjList, force=(diffOptObjList and hasFocus))

    def getValue(self):
        """
        Convert value to expected type by parent.
        NOTE: Indexes will return as a list of strings
        """

        if self.type == SettingsProperty.Type.STRING:
            return self.textBox.toPlainText()
        elif self.type == SettingsProperty.Type.INDEX:
            return [ro_str[1:-1] for i,ro_str in self.textBox.readOnlyList] 
            # return IndexSet(self.optObjList[0].flag, 
            #     [ro_str[1:-1] for i,ro_str in self.textBox.readOnlyList])

    def setIndexOptList(self, optObjList:List[Any], force=False):
        """
        Set optionlist for suggestion widget
        Generates colorList if Indexes are used
        """
        self.optObjList:List[Any] = optObjList

        # Set option & colorList
        self.textBox.updOptOBJList(optObjList, forceUpdate=force)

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
                # NOTE: Force connection but discard content
                # currently updating optList depends on being connected.
                # self.textBox.connectSuggestWidget(lambda x: True)
                self.textBox.suggestWidget.hide()
            else:
                self.textBox.connectSuggestWidget(self.addIndexToText)
                QTimer.singleShot(0, lambda:
                    self.textBox.suggestWidget.filterOptionList(edit_text_str))
                self.textBox.suggestWidget.repaintSuggestWidget()
                self.textBox.showSuggestBelowCursor()

    def manageTextChangeEvent(self):
        """
        Handle textChanged for regular STRING type
        """
        # self.isValueDiffSgl.emit(self, self.textBox.toPlainText() != self.value)
        self.handleDirtyFlagChange(self.textBox.toPlainText() != self.value)

    def handleKeyAfterEvent(self, keyEvent:QKeyEvent):
        "Add new indexes if Enter is pressed"

        if keyEvent.key() in [Qt.Key.Key_Return] and self.type == SettingsProperty.Type.INDEX:
            # Add raw text as a new index with null background
            edit_str = self.textBox.getEditablePlainText().strip()
            if edit_str == "": # ignore empty string
                return False
            elif self.textBox.suggestWidget.isVisible():
                # Check that the "new" index isnt the same as an existing index
                itemIdxes = self.textBox.suggestWidget.selectedIndexes()
                if not itemIdxes:
                    return
                item_idx = self.textBox.suggestWidget.itemFromIndex(itemIdxes[0]).data(SuggestionWidget.OPT_IDX_ROLE)
            
                if edit_str.lower() == str(self.optObjList[item_idx]).lower():
                    self.addIndexToText(actual_text=edit_str, item_idx=item_idx, new_index_bool=False)
                    keyEvent.accept()
                    return True
            
            # Else add string
            indexTermList = IndexTerm.splitTerms(edit_str)
            for indexStr in indexTermList:
                self.addIndexToText(actual_text=indexStr, new_index_bool=True)
            keyEvent.accept()
            return True

        return False
            

    def addPaddedIndexStr(self, ro_text:str, bg_color:QColor=None, new_index_bool:bool=False):
        "Helper func to add read-only text"
        padIndexStr = IndexTerm.toDisplayStr(ro_text)
        # padIndexStrExr = IndexTerm.HALF_WHITESPACE+padIndexStr+IndexTerm.HALF_WHITESPACE
        # with QSignalBlocker(self.textBox):
        self.textBox.textChanged.disconnect(self.manageIndexTextChangeEvent)
        self.textBox.insertPlainText(padIndexStr)
        # self.textBox.insertPlainText(padIndexStrExr)
        brush:Qt.BrushStyle = Qt.BrushStyle.Dense3Pattern if new_index_bool else Qt.BrushStyle.SolidPattern
        self.textBox.setReadOnlyText(text_str=padIndexStr, BG_color=bg_color, BrushPattern=brush)
        # self.textBox.setReadOnlyText(text_str=padIndexStr)
        # st_idx = self.textBox.toPlainText().find(padIndexStr)
        # self.textBox.highlightText(st_idx+1, st_idx+len(padIndexStr)-1, back=bg_color)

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

        # Manipulate cursor to delete editable text
        # TODO: Add 1 whitespace value inbetween everything?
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


        # NOTE: Only skip adding index if index was already included
        # TODO: Might play audio/etc to alert user
        alreadyAddedIndex:bool = False
        for s_i, ro_str in self.textBox.readOnlyList:
            if IndexTerm.toDisplayStr(new_index) == ro_str:
                alreadyAddedIndex = True
                break
        
        if not alreadyAddedIndex:
            # TODO: Use different brush when adding to tags?
            if item_idx != None and self.indexList:
                # bg_color = IndexTagColor.calcColor(self.optObjList[item_idx])
                bg_color = IndexTagColor.calcColor(self.optObjList[item_idx])
            elif new_index_bool and self.indexList:
                bg_color = IndexTagColor.calcColor(flag=self.indexList.indexFlag)
            else:
                bg_color = None
        
            self.addPaddedIndexStr(new_index, bg_color=bg_color, new_index_bool=new_index_bool)
        
        if self.textBox.suggestWidget:
            self.textBox.suggestWidget.hide()

    
    def isIndexValueDiff(self):
        "Return True if read-only & indexList differ"
        
        # self.logger.info(f"org: {self.indexList.int_indexSet} val: {self.textBox.readOnlyList}")
        duplSet = [str(itm) for itm in self.indexList.int_indexSet]
        for i, ro_str in self.textBox.readOnlyList:
            ro_index = ro_str[1:-1] # remove the brackets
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

    def getSelectedText(self) -> Tuple[str, Tuple[int, int]]:
        "Helper function to get current text selection"
        idxes = (self.textBox.textCursor().selectionStart(), self.textBox.textCursor().selectionEnd())
        return (self.textBox.textCursor().selectedText(), idxes)
    
    def addHeaderButton(self, buttonWidget:QWidget):
        """Add widget to button of this SettingProperty.
        Be careful not to keep a reference after freeing """
        self.titleInnerLayout.addWidget(buttonWidget)

class ComicTabBar(QTabBar):

    # Set some defaults

    def __init__(self, parent=None):
        super(ComicTabBar, self).__init__(parent=parent)

        self.logger = logging.getLogger("ComicTabBar")

        # stylesheet prob
        # TODO: Enter events for each tab to show hover

    def mousePressEvent(self, event:QMouseEvent) -> None:
        self.logger.debug("tab_bar mouse press event")
        if event.button() == Qt.MouseButton.MiddleButton:
            tabIdx = self.tabAt(event.pos())
            if (tabIdx != -1):
                self.tabCloseRequested.emit(tabIdx)
                self.logger.debug(f"closing {tabIdx} pls")
        
        # TODO: Context menu for right-click maybe?
        else:
            super().mousePressEvent(event)

class TagWidget(QFrame):
    """
    Create a tagWidget that can be interacted with the mouse
    """

    closeTagSgl = pyqtSignal()
    ICON_SIZE = 12

    def __init__(self, parent=None, closeBtn=True, text="<empty-tag>", background_color="red"):
        super(TagWidget, self).__init__(parent=parent)


        self.tagLayout = QHBoxLayout()
        self.tagLayout.setContentsMargins(10, 0, 0, 0)
        self.setLayout(self.tagLayout)
        # self.layout().setContentsMargins(0,0,0,0)

        self.setStyleSheet(
            """
            QFrame {
                background-color: %(bg)s;
                color: snow;
                border-radius: 5px;
            }
            """ % {
                "bg": background_color
            }
        )

        self.textWidget = QLabel(text)
        self.tagLayout.addWidget(self.textWidget)
        
        if closeBtn:
            self.closeBtn = QPushButton()
            self.closeBtn.setIcon(QIcon(str(getDataFile(IconLibrary.exit, extra_path='icons').absolute())))
            self.closeBtn.setIconSize(QSize(TagWidget.ICON_SIZE, TagWidget.ICON_SIZE))
            self.closeBtn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.closeBtn.setFixedWidth(30)
            self.closeBtn.setStyleSheet(
                """
                QPushButton {
                    color: snow;
                }
                QPushButton:pressed {
                    background-color: gray;
                    border-top-right-radius: 5px; 
                    border-bottom-right-radius: 5px;
                }
                """
            )
            self.closeBtn.setFlat(True)
            self.tagLayout.addWidget(self.closeBtn)
            self.closeBtn.clicked.connect(lambda: self.closeTagSgl.emit())
        else:
            self.setContentsMargins(10, 0, 10, 0)
        
        self.setFixedHeight(24)
        self.setMinimumSize(50, 18)
        # self.setFixedWidth(280)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Minimum)

    def setTag(self, text="", bg_color="red", color="snow"):
        """
        Set tag text and color
        """

        self.textWidget.setText(text)
        
        self.setStyleSheet(
            """
            QFrame {
                background-color: %(bg)s;
                color: snow;
                border-radius: 5px;
            }
            """ % {
                "bg": bg_color
            }
        )

    def getTag(self):
        "Helper function: Retrieves text from tag"
        return self.textWidget.text()
