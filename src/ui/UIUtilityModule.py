
from PyQt6.QtWidgets import (QFrame, QVBoxLayout, QBoxLayout, 
                             QHBoxLayout, QWidget, QLabel, QPushButton)
from PyQt6.QtGui import QFont, QColor, QIcon
from typing import List

def CreateFrameWidget(qwgts:List[QWidget], useVLayout:QBoxLayout=True):
    "Create a QFrame with HBox"

    frame = QFrame()
    layout = QVBoxLayout() if useVLayout else QHBoxLayout()
    frame.setLayout(layout)

    for wgt in qwgts:
        layout.addWidget(wgt)
    return frame