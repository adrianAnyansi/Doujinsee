from PyQt6.QtWidgets import (QFrame, QVBoxLayout, 
                             QHBoxLayout, QWidget, QLabel, QPushButton)
from PyQt6.QtGui import QFont, QColor, QIcon
from PyQt6.QtCore import pyqtSignal, Qt
import logging
from typing import List


from data.AppSettings import AppPalette, IconLibrary
from dds_utils import getDataFile
from ui.UIUtilityModule import CreateFrameWidget
from ui.UIWidgets import TagWidget
from util.SearchExpModule import SearchExp


class SearchFilter(object):
    """
    Save a searchExpChain to be used for filtering the main library
    """

    def __init__(self, name:str, searchChain:SearchExp.Chain, color:str=''):
        self.name:str = name
        self.searchChain = searchChain
        self.color = color
        self.notSaved = False

    def __repr__(self):
        "Get text representation of this"
        return ""

class SearchFilterDisplayPanel(QFrame):
    """
    Create a SearchFilterPanel to be displayed on the sidebar
    This module has buttons to add, update & change filters
    """

    MAX_HEIGHT = 400
    updateActiveFilters = pyqtSignal(list)
    # closeTagSgl = pyqtSignal()
    # ICON_SIZE = 12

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
        self.headerFrame.layout().addWidget(self.filter_num)
        # add 
        self.add_filter_btn = QPushButton()
        self.add_filter_btn.setIcon(
            QIcon(str(getDataFile(IconLibrary.plus, extra_path='icons').absolute())))
        self.add_filter_btn.setFixedWidth(15)
        # setup this button correctly
        self.add_filter_btn.setFlat(True)
        fullLayout.layout().addWidget(self.add_filter_btn)

        self.filterPanel = CreateFrameWidget(useVLayout=True, qwgts=[])
        self.filterPanel.layout().setContentsMargins(0,0,0,4)
        self.filterPanel.setObjectName("Filter")
        self.filterPanel.setStyleSheet(
            """
                QFrame#Filter {
                    border-bottom: 1px solid white;
                }
            """
        )
        fullLayout.addWidget(self.filterPanel)

        # TODO: save single, save whole stack buttons at bottom
        self.setObjectName('SearchFilterDisplayPanel')
        self.setStyleSheet(
            f"""
            QFrame#SearchFilterDisplayPanel {{
                color: snow;
                border-bottom: 1px solid white;
            }}
            """
        )
        self.updateFilterList(filters or [])

    def updateFilterList(self, filters=List[SearchFilter]):
        "Update internal filter list. Should be ordered"

        self.filters = filters
        self.filter_num.setText(str(len(self.filters)))

        # Put this filters in order
        filterLayout = self.filterPanel.layout()
        
        # Have to remove the spacer
        # filterLayout.removeItem(self.spacer)

        while filterLayout.count() < len(self.filters):
            new_filter = TagWidget(rounded=False, outline=True)
            # new_filter.closeTagSgl.connect() # TODO: Impl
            filterLayout.addWidget(new_filter)

        for idx in range(filterLayout.count()):
            item = filterLayout.itemAt(idx)
            filterWgt:TagWidget = item.widget()
            showWgt = idx < len(self.filters)
            filterWgt.setHidden(False)
            if showWgt:
                filterWgt.setTag(self.filters[idx].name,
                                 self.filters[idx].color)

        # TODO: Add spacer if needed
        # tagLayout.addItem(self.spacer)

    def updateAllFiltersList(self, allFilters=List[SearchFilter]):
        "Update all filters for the addFilter pane"

        self.allFilters= allFilters
