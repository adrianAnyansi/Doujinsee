
from PyQt6.QtWidgets import (QFrame, QVBoxLayout, QBoxLayout, 
                             QHBoxLayout, QWidget, QLabel, QPushButton)
from PyQt6.QtGui import QFont, QColor, QIcon
from typing import Any, Callable, List

from dds_utils import getDataFile
from ui.UIWidgets import TagWidget

def CreateFrameWidget(qwgts:List[QWidget], useVLayout:QBoxLayout=True):
    "Create a QFrame with HBox"

    frame = QFrame()
    layout = QVBoxLayout() if useVLayout else QHBoxLayout()
    frame.setLayout(layout)

    for wgt in qwgts:
        layout.addWidget(wgt)
    return frame

def getUIIcon(icon:str, ext:str='png'):
    return QIcon(str(
                    getDataFile(f"{icon}.{ext}", extra_path="icons").absolute()))


def updateLayoutWithTags(layout:QBoxLayout, tagList:List[Any], 
            tagCallable:Callable[[TagWidget, int], None],
            tagCreate:Callable[[], None]=None):
    """
    Update any layout with the right number of tags and responses
    """

    while layout.count() < len(tagList):
        new_tag = tagCreate() if tagCreate else TagWidget()
        layout.addWidget(new_tag)

    for idx in range(layout.count()):
        item = layout.itemAt(idx)
        tag_wgt:TagWidget = item.widget()
        showWgt = idx < len(tagList)
        
        tag_wgt.setHidden(not showWgt)
        if showWgt:
            tagCallable(tag_wgt, idx)