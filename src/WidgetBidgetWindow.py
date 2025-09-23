from PyQt6.QtWidgets import *
from PyQt6.QtCore import *

import logging
import sys

from ui.SearchFilterModule import SearchFilter, SearchFilterSelect
from ui.ShelfModule import *
from ui.ReadableEditModule import *
from ui.UIWidgets import *

from pathlib import Path
from random import choice

class WidgetBidgetWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.logger = logging.getLogger('WidgetBidget')
        self.logger.info("Starting Widget Bidget")

        self.setWindowTitle(f"WidgetBidget")
        self.setMinimumSize(1280, 800)

        self.centerWidget = QWidget()
        self.setCentralWidget(self.centerWidget)
        self.setContentsMargins(0,0,0,0)

        # testPath = Path("./test/widgetbidget_settings/doujinsee.dds")
        # testPath = Path("./test/settings/doujinsee.dds")
        # testPath = Path("./test/test_app_settings/doujinsee.dds")
        testRootPath = Path("./test/test_app_settings/")
        AppSettings.ROOT_LOC = testRootPath.absolute()
        AppSettings.readConfigFile()
        # Override updateStatusText func as we don't have a status bar but
        # DB_Manager will try and output to it anyway
        DB_Manager.updateStatusText = lambda len, msg: None
        loadDBRet = DB_Manager.loadRootDatabase()
        # print(f"Load DB result {loadDBRet}")

        self.addSearchFilterTest()
        # self.addTagTestUI()

    def addTagTestUI(self):
        """
        Tag testing
        """

        # Add bidget
        self.tag1 = TagWidget(parent=self.centerWidget, text="textHere")
        self.tag1.move(200, 200)

        self.tag2 = TagWidget(parent=self.centerWidget, text="Really long tag omg why is this so long", background_color="blue")
        self.tag2.move(000, 100)
        self.tag2.closeTagSgl.connect(lambda: self.tag2.deleteLater())

        self.tag1 = TagWidget(parent=self.centerWidget, text="Texty text", showCloseBtn=False)
        self.tag1.move(100, 400)

    def addSearchFilterTest(self):

        exp_filters = [SearchFilter('Short', SearchExp.Parse('pg <= 20'), 'blue'),
                   SearchFilter('Example2', SearchExp.Parse('tg = []'), 'orange'),
                   SearchFilter('>User:Gen', None, 'transparent'),
                   SearchFilter('>User:Gen', None, 'transparent'),
                   SearchFilter('>User:Gen', None, 'transparent'),
                   SearchFilter('>User:Gen', None, 'transparent'),
                   SearchFilter('>User:Gen', None, 'transparent'),
                   SearchFilter('>User:Gen', None, 'transparent'),
                   SearchFilter('>User:Gen', None, 'transparent'),
                   SearchFilter('>User:Gen', None, 'transparent'),
                   SearchFilter('>User:Gen', None, 'transparent'),
                   SearchFilter('>User:Gen', None, 'transparent'),
                   SearchFilter('>User:Gen', None, 'red'),
                   ]

        self.searchFilterSelect = SearchFilterSelect(parent=self.centerWidget, 
                                                     filterList=exp_filters)
        self.searchFilterSelect.move(100, 100)
        
        self.tag1 = TagWidget(parent=self.centerWidget, text="Texty text", showCloseBtn=False)
        self.tag1.move(100, 400)

    def addQuickTag(self):

        optionList=['tag1', 'tag2', 'tag3', 'tag4']

        self.gblSuggest = SuggestionWidget(parent=self, optionList=optionList)
        self.gblSuggest.hide()
        
        # randomReadable = choice(DB_Manager.comicObjList)
        randomReadable = DB_Manager.bookByTitle["Shaman King"]

        self.quickTag = QuickTagPanel(gblSuggestWidget=self.gblSuggest, readable=randomReadable,
                                      parent=self.centerWidget)
        
        # self.detail = DetailsPane(gblSuggestWidget=self.gblSuggest, parent=self.centerWidget)
        # self.detail.setReadable(randomReadable)

    def addPageEditor(self):

        # randomReadable = DB_Manager.bookByTitle["Shaman King"]
        # randomReadable = DB_Manager.bookByTitle["Jujutsu Kaisen"]
        randomReadable = DB_Manager.bookByTitle["DS 2"]

        # randomReadable = choice(DB_Manager.comicObjList)
        
        # randomReadable = DB_Manager.volumeObjList[1]

        self.pge = PageEditorAdv(readable=randomReadable,
                                      parent=self.centerWidget)
        
        self.pge.panelCloseSgl.connect(
            lambda: DB_Manager.writeRootDatabase()
        )

        
window = None
app = None

if __name__ == "__main__":
# =============================================
# Build window and show
    
    app = QApplication(sys.argv)
    window = WidgetBidgetWindow()

    window.show()

    consoleHandler = logging.StreamHandler(sys.stderr) # Std error by default
    consoleHandler.setLevel(logging.INFO)

    rootLogger = logging.getLogger()
    rootLogger.setLevel(logging.DEBUG)
    rootLogger.addHandler(consoleHandler)

    window.logger.info("Widget Bidget open")


    sys.exit(app.exec())