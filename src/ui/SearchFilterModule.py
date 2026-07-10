from functools import partial
from pathlib import Path
from PyQt6.QtWidgets import (QFrame, QVBoxLayout, QToolButton,
                             QHBoxLayout, QWidget, QLabel, QPushButton,
                             QScrollArea)
from PyQt6.QtGui import QFont, QColor, QIcon
from PyQt6.QtCore import QAbstractListModel, QModelIndex, QObject, QUrl, pyqtSignal, pyqtSlot, Qt
from PyQt6.QtQuickWidgets import QQuickWidget
import logging
from typing import Any, List, Optional


from data.AppSettings import AppPalette, IconLibrary
from dds_utils import getDataFile
from ui.UIUtilityModule import CreateFrameWidget, getUIIcon, updateLayoutWithTags
from ui.UIWidgets import QCustomTextEdit, SearchWidget, TagWidget
from util.SearchExpModule import SearchExp


class SearchFilter(object):
    """
    Save a searchExpChain to be used for filtering the main library
    """

    def __init__(self, name:str, searchChain:SearchExp.Chain, color:str=''):
        self.name:str = name
        self.searchChain = searchChain
        self.color:str = color
        self.notSaved = False

    def toJSON(self) -> Any:
        "To JSON"
        return {
            'name': self.name,
            'searchChain': self.searchChain,
            'color': self.color
        }
    
    @staticmethod
    def fromJSON(json_obj):
        return SearchFilter(json_obj['name'], 
                            SearchExp.Chain.fromJSON(json_obj['searchChain']), 
                            json_obj['color'])


class SearchFilterListModel(QAbstractListModel):
    """
    Model used by the QML selector view.
    Keeps the authoritative SearchFilter objects on the Python side.
    """

    NAME_ROLE = Qt.ItemDataRole.UserRole + 1
    COLOR_ROLE = Qt.ItemDataRole.UserRole + 2
    OUTLINED_ROLE = Qt.ItemDataRole.UserRole + 3
    MATCHED_ROLE = Qt.ItemDataRole.UserRole + 4

    def __init__(self, parent:QObject=None):
        super().__init__(parent)
        self.filters:List[SearchFilter] = []
        self._matched_rows:List[bool] = []
        self.search_text = ""

    def roleNames(self):
        return {
            self.NAME_ROLE: b"name",
            self.COLOR_ROLE: b"color",
            self.OUTLINED_ROLE: b"outlined",
            self.MATCHED_ROLE: b"matched",
        }

    def rowCount(self, parent:QModelIndex=QModelIndex()):
        if parent.isValid():
            return 0
        return len(self.filters)

    def data(self, index:QModelIndex, role:int=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self.filters)):
            return None

        filter_obj = self.filters[index.row()]
        if role in [Qt.ItemDataRole.DisplayRole, self.NAME_ROLE]:
            return filter_obj.name
        if role == self.COLOR_ROLE:
            return filter_obj.color
        if role == self.OUTLINED_ROLE:
            return filter_obj.searchChain == None
        if role == self.MATCHED_ROLE:
            return self._matched_rows[index.row()]
        return None

    def updateFilters(self, filters:List[SearchFilter]):
        self.beginResetModel()
        self.filters = list(filters)
        self._matched_rows = self.buildMatchList(self.search_text)
        self.endResetModel()

    def getFilter(self, row:int) -> Optional[SearchFilter]:
        if 0 <= row < len(self.filters):
            return self.filters[row]
        return None

    def filterByText(self, filter_text:str):
        normalized_text = filter_text.strip().casefold()
        # If already calculated, return
        if normalized_text == self.search_text and self._matched_rows:
            return

        self.search_text = normalized_text
        updated_matches = self.buildMatchList(normalized_text)
        if updated_matches == self._matched_rows:
            return

        self._matched_rows = updated_matches
        if not self.filters:
            return

        top_left = self.index(0, 0)
        bottom_right = self.index(len(self.filters)-1, 0)
        self.dataChanged.emit(top_left, bottom_right, [self.MATCHED_ROLE])

    def buildMatchList(self, normalized_text:str) -> List[bool]:
        if not normalized_text:
            return [True for _filter in self.filters]
        return [normalized_text in filter_obj.name.casefold() 
                for filter_obj in self.filters]


class SearchFilterSelectBridge(QObject):
    """
    Bridge QML interactions back to the QWidget-owned selector.
    """

    def __init__(self, selector:"SearchFilterSelect", filter_model:SearchFilterListModel, parent:QObject=None):
        super().__init__(parent)
        self.selector = selector
        self.filter_model = filter_model

    @pyqtSlot(int)
    def activateFilter(self, row:int):
        self.selector.emitFilterByIndex(row)

    @pyqtSlot(str)
    def setSearchQuery(self, query_text:str):
        self.filter_model.filterByText(query_text)
        

class SearchFilterDisplayPanel(QFrame):
    """
    Create a SearchFilterPanel to be displayed on the sidebar
    This module has buttons to add, update & change filters
    """

    MAX_HEIGHT = 400
    updateActiveFilters = pyqtSignal(list)
    removeFilterSgl = pyqtSignal(SearchFilter)
    ICON_SIZE = 24

    def __init__(self, parent:QWidget=None, filters:List[SearchFilter]=None):
        super(SearchFilterDisplayPanel, self).__init__(parent=parent)

        self.logger:logging.Logger = logging.getLogger("SearchFilter")
        # self.filters:List[SearchFilter] = filters or []
        

        fullLayout = QVBoxLayout()
        fullLayout.setContentsMargins(0, 0, 0, 4)
        self.setLayout(fullLayout)
        self.setMinimumWidth(50)

        # header part
        self.headerFrame = QFrame()
        self.headerFrame.setLayout(QHBoxLayout())
        # self.headerFrame.setContentsMargins(0, 0, 0, 0)
        self.headerFrame.layout().setContentsMargins(0,0,0,0)
        fullLayout.addWidget(self.headerFrame)
        # title
        title = QLabel("⧩ Filters") # TODO: Add filter icon # 
        title.setFont(QFont(AppPalette.font_name, 10, QFont.Weight.Bold))
        # title.setContentsMargins(0,0,0,0)
        self.headerFrame.layout().addWidget(title)
        # filter number
        self.filter_num = QLabel("X") # Used to show all stacked filters
        self.filter_num.setFont(QFont(AppPalette.font_name, 10, QFont.Weight.Bold))
        self.filter_num.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
        self.filter_num.setStyleSheet("""
                                    background-color: green;
                                      border-radius: 2px
                                      """)
        self.filter_num.setMaximumWidth(24)
        self.headerFrame.layout().addWidget(self.filter_num)

        self.filterPanel = CreateFrameWidget(useVLayout=True, qwgts=[])
        self.filterPanel.layout().setContentsMargins(0,0,0,4)
        self.filterPanel.setObjectName("Filter")
        self.filterPanel.setStyleSheet(
            """
                QFrame#Filter {
                    border-bottom: 2px dashed white;
                }
            """
        )
        fullLayout.addWidget(self.filterPanel)
        
        # add footer take
        self.show_add_filter_btn = QPushButton()
        self.show_add_filter_btn.setCheckable(True)
        self.show_add_filter_btn.setIcon(
            QIcon(str(getDataFile(IconLibrary.plus, extra_path='icons').absolute())))
        self.show_add_filter_btn.setFixedWidth(self.ICON_SIZE)
        # setup this button correctly
        self.show_add_filter_btn.setFlat(True)

        self.save_single_btn = QPushButton("S")
        self.save_single_btn.setFixedWidth(self.ICON_SIZE)
        self.save_single_btn.setFlat(True)

        self.save_multi_btn = QPushButton("M")
        self.save_multi_btn.setFixedWidth(self.ICON_SIZE)
        self.save_multi_btn.setFlat(True)

        self.footerFrame = CreateFrameWidget(
            [self.show_add_filter_btn, self.save_single_btn, self.save_multi_btn],
            useVLayout=False)
        self.footerFrame.layout().setContentsMargins(0,0,0,4)

        fullLayout.layout().addWidget(self.footerFrame)

        self.setObjectName('SearchFilterDisplayPanel')
        self.setStyleSheet(
            f"""
            QFrame#SearchFilterDisplayPanel {{
                color: snow;
                border-bottom: 1px solid white;
            }}
            """
        )
        self.filters = []
        self.updateFilterList(filters or [])

    def updateFilterList(self, filters:List[SearchFilter]):
        "Update internal filter list. Should be ordered"

        self.filters = filters
        self.filter_num.setText(str(len(self.filters)))

        updateLayoutWithTags(self.filterPanel.layout(),
                             self.filters, 
                             lambda tag, idx: tag.setTag(self.filters[idx].name,
                                 self.filters[idx].color),
                            tagCreate=partial(self.defaultTag))
        return

        # TODO: Add spacer if needed
        # tagLayout.addItem(self.spacer)
    
    def removeFilter(self, filter:SearchFilter):

        if filter in self.filters:
            self.filters.remove(filter)
            self.updateFilterList(self.filters)

    def addFilter(self, filter:SearchFilter):

        if filter not in self.filters:
            self.filters.append(filter)
            self.updateFilterList(self.filters)

    # NOTE: Naive name comparison check
    def emitFilterByName(self, filterName:str):
        filtersMatched = [filter for filter in self.filters if filter.name == filterName]
        self.removeFilterSgl.emit(filtersMatched[0])
        return filtersMatched[0]

    def defaultTag(self):
        "Create Tag"
        tag = TagWidget(icon=IconLibrary.minus)
        tag.closeTagSgl.connect(lambda: self.emitFilterByName(tag.getTag()))
        return tag


class SearchFilterSelect(QFrame):
    """
    Select Frame for all filters to add
    """
    addFilterSgl = pyqtSignal(SearchFilter)

    def __init__(self, parent=None, filterList:List[SearchFilter]=None):
        super(SearchFilterSelect, self).__init__(parent=parent)
        self.logger:logging.Logger = logging.getLogger("SearchFilterSelect")

        
        self.setMinimumWidth(200)
        self.setMinimumHeight(200)
        self.allFilters:List[SearchFilter] = []

        self.filterModel = SearchFilterListModel(parent=self)
        self.selectorBridge = SearchFilterSelectBridge(self, self.filterModel, parent=self)
        self.quickWidget = QQuickWidget(parent=self)
        self.quickWidget.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.quickWidget.setClearColor(QColor(AppPalette.popup_bg_color))

        qml_context = self.quickWidget.rootContext()
        qml_context.setContextProperty("filterModel", self.filterModel)
        qml_context.setContextProperty("filterBridge", self.selectorBridge)
        qml_context.setContextProperty("popupBgColor", AppPalette.popup_bg_color)
        qml_context.setContextProperty("popupAltColor", AppPalette.popup_alt_color)
        qml_context.setContextProperty("fontColor", AppPalette.font_color)
        qml_context.setContextProperty("fontName", AppPalette.font_name)
        qml_context.setContextProperty("visibleIconSource", QUrl.fromLocalFile(
            str(getDataFile('visible_icon.png', extra_path='icons').absolute())))
        qml_context.setContextProperty("plusIconSource", QUrl.fromLocalFile(
            str(getDataFile(IconLibrary.plus, extra_path='icons').absolute())))

        qml_path = getDataFile("SearchFilterSelect.qml", extra_path="ui/qml")
        self.quickWidget.setSource(QUrl.fromLocalFile(str(qml_path.absolute())))
        if self.quickWidget.status() == QQuickWidget.Status.Error:
            for error in self.quickWidget.errors():
                self.logger.error(error.toString())

        self.setLayout(QVBoxLayout())
        self.layout().setContentsMargins(0, 0, 0, 0)
        self.layout().addWidget(self.quickWidget)

        self.updateAllFilters(filterList or [])
        
    def updateAllFilters(self, filters:List[SearchFilter]):
        "Update available filters"

        self.allFilters = list(filters)
        self.filterModel.updateFilters(self.allFilters)

    def emitFilterByIndex(self, row:int):
        filter_obj = self.filterModel.getFilter(row)
        if not filter_obj:
            return None
        self.addFilterSgl.emit(filter_obj)
        return filter_obj

    def emitFilterByName(self, filterName:str):
        filtersMatched = [filter for filter in self.allFilters if filter.name == filterName]
        if not filtersMatched:
            return None
        self.addFilterSgl.emit(filtersMatched[0])
        return filtersMatched[0]