from functools import partial
from PyQt6.QtWidgets import (QFrame, QVBoxLayout, QToolButton,
                             QHBoxLayout, QWidget, QLabel, QPushButton,
                             QScrollArea)
from PyQt6.QtGui import QFont, QColor, QIcon
from PyQt6.QtCore import pyqtSignal, Qt
import logging
from typing import Any, List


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

        
        self.setMinimumWidth(200)
        self.setMinimumHeight(200)
        # self.setMaximumHeight(10000)

        # Create header stuff
        self.title = QLabel("Add Filter")
        self.title.setFont(QFont(AppPalette.font_name, 12, QFont.Weight.Bold))

        self.searchWidget = QCustomTextEdit(singleLine=True)
        # self.searchWidget.closeBtn.setHidden(True)
        self.searchWidget.setHidden(True)

        self.searchIcon = QToolButton()
        self.searchIcon.setCheckable(True)

        def toggleSearchBox(checked:bool):
            self.searchWidget.setHidden(not checked)
            self.title.setHidden(checked)

        self.searchIcon.toggled.connect(toggleSearchBox)
        self.searchIcon.setIcon(getUIIcon('visible_icon'))
        
        self.headerFrame = CreateFrameWidget(
            [self.searchWidget,  self.title, self.searchIcon],
            useVLayout=False)

        self.filterFrame = CreateFrameWidget([], useVLayout=True)
        self.filterScrollArea = QScrollArea()
        # self.filterFrame.layout().insertStretch(-1, 0)
        self.filterScrollArea.setWidget(self.filterFrame)
        self.filterScrollArea.setWidgetResizable(True)

        self.setLayout(QVBoxLayout())
        self.layout().addWidget(self.headerFrame)
        self.layout().addWidget(self.filterScrollArea)
        # self.layout().addWidget(self.filterFrame)
        # self.layout().addWidget(QLabel('the end'))

        self.allFilters:List[SearchFilter] = []
        self.updateAllFilters(filterList or [])

        self.setStyleSheet(
            f"""
            QFrame {{
                background-color: {AppPalette.popup_bg_color};
                color: {AppPalette.font_color}
            }}
            QWidget#QCustomTextEdit {{
                background-color: {AppPalette.popup_alt_color}
            }}
            
            """
        )
        
    def updateAllFilters(self, filters:List[SearchFilter]):
        "Update available filters"

        self.allFilters = filters

        # Update filter list in scrollarea
        updateLayoutWithTags(self.filterFrame.layout(), 
                             self.allFilters, 
                             tagCallable=self.updateTagContent,
                             tagCreate=partial(self.defaultTag))
        
    def updateTagContent(self, tag:TagWidget, idx:int):
        "Update tag based on filter"
        filter = self.allFilters[idx]
        tag.outline = 'border: 1px dotted white' if filter.searchChain == None else ''
        tag.setTag(filter.name, filter.color)

    def emitFilterByName(self, filterName:str):
        filtersMatched = [filter for filter in self.allFilters if filter.name == filterName]
        self.addFilterSgl.emit(filtersMatched[0])
        return filtersMatched[0]

    def defaultTag(self):
        tag = TagWidget(icon=IconLibrary.plus)
        tag.closeTagSgl.connect(lambda: self.emitFilterByName(tag.getTag()))
        return tag