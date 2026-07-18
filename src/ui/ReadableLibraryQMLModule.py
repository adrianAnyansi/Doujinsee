import logging
from dataclasses import dataclass, field
from datetime import datetime
from functools import partial
from pathlib import Path
from random import randint, shuffle
from threading import Lock
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QAbstractListModel, QModelIndex, QObject, QTimer, QUrl, Qt, QSize, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QAction, QColor, QIcon, QImageReader, QKeySequence
from PyQt6.QtQuickWidgets import QQuickWidget
from PyQt6.QtWidgets import QApplication, QCheckBox, QFrame, QGridLayout, QLabel, QProgressBar, QToolButton, QVBoxLayout, QWidget

from data.AppSettings import AppPalette, AppSettings
from data.DatabaseModules import DB_Manager
from data.ReadableModule import Readable, Volume
from dds_utils import GLOBAL_REF_OBJECT, Image_Framing, PerfTimer, getDataFile, ternaryIfIfElse
from ui.SearchFilterModule import SearchFilter
from ui.ShelfModule import ComicPanel
from ui.ReadableEditModule import DetailsPane
from ui.UIWidgets import SearchWidget, SuggestionWidget
from util.SearchExpModule import SearchExp


@dataclass
class ReadablePanelState(object):
    readable: Readable
    visible: bool = True
    cover_loading: bool = False
    preferred_width: int = ComicPanel.COVER_PAGE_H_WIDTH
    cover_width: int = ComicPanel.COVER_PAGE_V_WIDTH
    badge_colors: List[str] = field(default_factory=list)
    corner_color: str = "transparent"


class ReadableRowModel(QAbstractListModel):
    ITEMS_ROLE = Qt.ItemDataRole.UserRole + 1
    ROW_HEIGHT_ROLE = Qt.ItemDataRole.UserRole + 2
    ROW_INSET_ROLE = Qt.ItemDataRole.UserRole + 3
    ROW_SPACING_ROLE = Qt.ItemDataRole.UserRole + 4

    CARD_HEIGHT = ComicPanel.COVER_PAGE_H_HEIGHT + ComicPanel.BOTTOM_HEIGHT + 36
    BASE_SPACING = 8
    MIN_SIDE_PADDING = 4
    SCROLLBAR_WIDTH = 14

    def __init__(self, parent: QObject = None):
        super().__init__(parent)
        self.logger = logging.getLogger("ReadableRowModel")
        self.viewport_width = 1100
        self.entries: List[ReadablePanelState] = []
        self.rows: List[Dict[str, Any]] = []

    def roleNames(self):
        return {
            self.ITEMS_ROLE: b"items",
            self.ROW_HEIGHT_ROLE: b"rowHeight",
            self.ROW_INSET_ROLE: b"rowInset",
            self.ROW_SPACING_ROLE: b"rowSpacing",
        }

    def rowCount(self, parent: QModelIndex = QModelIndex()):
        if parent.isValid():
            return 0
        return len(self.rows)

    @pyqtSlot(result=int)
    def defaultRowHeight(self):
        return self.CARD_HEIGHT

    @pyqtSlot(int, result=int)
    def rowHeightAt(self, row_idx: int):
        if 0 <= row_idx < len(self.rows):
            return self.rows[row_idx]["rowHeight"]
        return self.CARD_HEIGHT

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self.rows)):
            return None

        row = self.rows[index.row()]
        if role == self.ITEMS_ROLE:
            return row["items"]
        if role == self.ROW_HEIGHT_ROLE:
            return row["rowHeight"]
        if role == self.ROW_INSET_ROLE:
            return row["rowInset"]
        if role == self.ROW_SPACING_ROLE:
            return row["rowSpacing"]
        return None

    def setViewportWidth(self, width: int):
        width = max(width, ComicPanel.COVER_PAGE_H_WIDTH + 40)
        if width == self.viewport_width:
            return
        self.viewport_width = width
        self.rebuildRows()

    def getVisibleReadables(self) -> List[Readable]:
        return [entry.readable for entry in self.entries if entry.visible]

    def hasReadable(self, readable: Readable) -> bool:
        return any(entry.readable == readable for entry in self.entries)

    def findEntry(self, readable_id: str) -> Optional[ReadablePanelState]:
        return next((entry for entry in self.entries if entry.readable.id == readable_id), None)

    def addReadables(self, readables: List[Readable]):
        changed = False
        existing_ids = {entry.readable.id for entry in self.entries}
        for readable in readables:
            if readable.id in existing_ids:
                continue
            entry = ReadablePanelState(readable=readable)
            self._refreshEntryDecor(entry)
            self._refreshEntrySizing(entry)
            self.entries.append(entry)
            existing_ids.add(readable.id)
            self._connectReadableSignals(readable)
            changed = True
        if changed:
            self.rebuildRows()

    def removeReadable(self, readable: Readable):
        original_len = len(self.entries)
        self.entries = [entry for entry in self.entries if entry.readable != readable]
        if len(self.entries) != original_len:
            self.rebuildRows()

    def sortEntries(self, key_fn, reverse: bool = False):
        self.entries.sort(key=key_fn, reverse=reverse)
        self.rebuildRows()

    def shuffleEntries(self):
        shuffle(self.entries)
        self.rebuildRows()

    def applyFiltering(self, search_txt: str, merged_filter: SearchExp.Chain, virtual_filter_bool: bool) -> int:
        normalized_search = (search_txt or "").strip()
        passed = 0
        for entry in self.entries:
            readable = entry.readable
            static_pass = ((virtual_filter_bool or not readable.isVirtual) and readable.matchSearchChain(merged_filter))
            text_pass = True if not normalized_search else readable.matchGenericText(normalized_search)
            entry.visible = static_pass and text_pass
            if entry.visible:
                passed += 1
        self.rebuildRows()
        return passed

    def refreshReadableById(self, readable_id: str):
        entry = self.findEntry(readable_id)
        if not entry:
            return
        entry.cover_loading = False
        self._refreshEntryDecor(entry)
        self._refreshEntrySizing(entry)
        self.rebuildRows()

    def ensureCoversForRows(self, first_row: int, last_row: int):
        if not self.rows:
            return
        first_row = max(first_row, 0)
        last_row = min(last_row, len(self.rows) - 1)
        for row in self.rows[first_row:last_row + 1]:
            for item in row["items"]:
                entry = self.findEntry(item["readableId"])
                if not entry:
                    continue
                cover_path = entry.readable.coverImageFileName
                if cover_path and Path(cover_path).exists():
                    continue
                if entry.cover_loading:
                    continue
                entry.cover_loading = True
                from PyQt6.QtCore import QThreadPool
                QThreadPool.globalInstance().start(ComicPanel.LoadCreateCoverImage(entry.readable))

    def ensureCoversForVisibleRange(self, first_row: int, last_row: int):
        self.ensureCoversForRows(first_row, last_row)

    def rebuildRows(self):
        visible_entries = [entry for entry in self.entries if entry.visible]
        rows: List[Dict[str, Any]] = []
        available_width = max(self.viewport_width - 24 - self.SCROLLBAR_WIDTH, ComicPanel.COVER_PAGE_H_WIDTH)

        current_row: List[ReadablePanelState] = []
        current_width = 0
        for entry in visible_entries:
            width = entry.preferred_width
            next_width = width if not current_row else current_width + self.BASE_SPACING + width
            if current_row and next_width > available_width:
                rows.append(self._buildRow(current_row, available_width))
                current_row = [entry]
                current_width = width
            else:
                current_row.append(entry)
                current_width = next_width

        if current_row:
            rows.append(self._buildRow(current_row, available_width))

        self.beginResetModel()
        self.rows = rows
        self.endResetModel()

    def _buildRow(self, row_entries: List[ReadablePanelState], available_width: int) -> Dict[str, Any]:
        total_size = sum(entry.preferred_width for entry in row_entries)
        avail_spacing = max(0, available_width - total_size)
        if len(row_entries) <= 1:
            row_inset = max(self.MIN_SIDE_PADDING, int(avail_spacing / 2))
            row_spacing = 0
        else:
            ratio = (avail_spacing / available_width) if available_width else 0
            std_space = (avail_spacing / (len(row_entries) * 2)) if ratio < 0.5 else self.BASE_SPACING
            row_inset = max(self.MIN_SIDE_PADDING, int(std_space))
            row_spacing = int(std_space * 2)

        return {
            "items": [self._buildItemMap(entry) for entry in row_entries],
            "rowHeight": self.CARD_HEIGHT,
            "rowInset": row_inset,
            "rowSpacing": row_spacing,
        }

    def _buildItemMap(self, entry: ReadablePanelState) -> Dict[str, Any]:
        readable = entry.readable
        cover_source = ""
        if readable.coverImageFileName and Path(readable.coverImageFileName).exists():
            cover_source = QUrl.fromLocalFile(str(Path(readable.coverImageFileName).absolute())).toString()

        if isinstance(readable, Volume):
            page_text = f"{len(readable.contentList)}/{readable.pageCount}"
        else:
            page_text = str(readable.pageCount)

        return {
            "readableId": readable.id,
            "title": readable.details.title,
            "artistText": ", ".join(readable.details.artists.strList),
            "pageText": page_text,
            "pageColor": "green" if readable.isComic else "purple",
            "coverSource": cover_source,
            "cornerColor": entry.corner_color,
            "badgeColors": list(entry.badge_colors),
            "orphaned": readable.orphaned,
            "cardWidth": entry.preferred_width,
            "cardHeight": self.CARD_HEIGHT,
            "coverWidth": entry.cover_width,
            "coverHeight": ComicPanel.COVER_PAGE_H_HEIGHT,
            "hoverColor": AppPalette.comic_panel_highlight,
            "titleBg": "rgba(74, 2, 64, 150)",
        }

    def _refreshEntrySizing(self, entry: ReadablePanelState):
        """Compute cover/card width using fixed cover height and image aspect ratio."""
        cover_width = ComicPanel.COVER_PAGE_V_WIDTH
        cover_file = entry.readable.coverImageFileName

        if cover_file and Path(cover_file).exists():
            img_size = QImageReader(str(cover_file)).size()
            if img_size.isValid() and img_size.height() > 0:
                ratio = img_size.width() / img_size.height()
                cover_width = max(1, int(ratio * ComicPanel.COVER_PAGE_H_HEIGHT))

        entry.cover_width = cover_width
        # Keep preferred width image-driven; panel padding is applied in QML.
        entry.preferred_width = entry.cover_width

    def _refreshEntryDecor(self, entry: ReadablePanelState):
        readable = entry.readable
        entry.badge_colors = []
        entry.corner_color = "transparent"

        if readable.orphaned:
            entry.corner_color = "magenta"
        elif readable.isVolume:
            entry.corner_color = "#5D3FD3"
        elif readable.isVirtual:
            entry.corner_color = "cyan"
        elif readable.hasAnimated:
            entry.corner_color = "yellow"

        if len(readable.details.tags) == 0 or "untagged" in readable.details.tags.strList:
            entry.badge_colors.append("#00c800")
        if "delete" in readable.details.tags.strList:
            entry.badge_colors.append("red")
        if "volume" in readable.details.tags.strList:
            entry.badge_colors.append("purple")

    def _connectReadableSignals(self, readable: Readable):
        readable._antenna.detailChangedSgl.connect(lambda readable_id=readable.id: self.refreshReadableById(readable_id))
        readable._antenna.coverInvalidatedSgl.connect(lambda readable_id=readable.id: self.refreshReadableById(readable_id))
        readable._antenna.madeNewCoverImgSgl.connect(lambda _img, readable_id=readable.id: self.refreshReadableById(readable_id))


class ReadableGridModel(ReadableRowModel):
    READABLE_ID_ROLE = Qt.ItemDataRole.UserRole + 1
    TITLE_ROLE = Qt.ItemDataRole.UserRole + 2
    ARTIST_TEXT_ROLE = Qt.ItemDataRole.UserRole + 3
    PAGE_TEXT_ROLE = Qt.ItemDataRole.UserRole + 4
    PAGE_COLOR_ROLE = Qt.ItemDataRole.UserRole + 5
    COVER_SOURCE_ROLE = Qt.ItemDataRole.UserRole + 6
    CORNER_COLOR_ROLE = Qt.ItemDataRole.UserRole + 7
    BADGE_COLORS_ROLE = Qt.ItemDataRole.UserRole + 8
    ORPHANED_ROLE = Qt.ItemDataRole.UserRole + 9
    CARD_WIDTH_ROLE = Qt.ItemDataRole.UserRole + 10
    CARD_HEIGHT_ROLE = Qt.ItemDataRole.UserRole + 11
    COVER_WIDTH_ROLE = Qt.ItemDataRole.UserRole + 12
    COVER_HEIGHT_ROLE = Qt.ItemDataRole.UserRole + 13
    HOVER_COLOR_ROLE = Qt.ItemDataRole.UserRole + 14
    TITLE_BG_ROLE = Qt.ItemDataRole.UserRole + 15

    def __init__(self, parent: QObject = None):
        super().__init__(parent)
        self.logger = logging.getLogger("ReadableGridModel")
        self.items: List[Dict[str, Any]] = []
        self.rows = self.items

    def roleNames(self):
        return {
            self.READABLE_ID_ROLE: b"readableId",
            self.TITLE_ROLE: b"title",
            self.ARTIST_TEXT_ROLE: b"artistText",
            self.PAGE_TEXT_ROLE: b"pageText",
            self.PAGE_COLOR_ROLE: b"pageColor",
            self.COVER_SOURCE_ROLE: b"coverSource",
            self.CORNER_COLOR_ROLE: b"cornerColor",
            self.BADGE_COLORS_ROLE: b"badgeColors",
            self.ORPHANED_ROLE: b"orphaned",
            self.CARD_WIDTH_ROLE: b"cardWidth",
            self.CARD_HEIGHT_ROLE: b"cardHeight",
            self.COVER_WIDTH_ROLE: b"coverWidth",
            self.COVER_HEIGHT_ROLE: b"coverHeight",
            self.HOVER_COLOR_ROLE: b"hoverColor",
            self.TITLE_BG_ROLE: b"titleBg",
        }

    def rowCount(self, parent: QModelIndex = QModelIndex()):
        if parent.isValid():
            return 0
        return len(self.items)

    @pyqtSlot(result=int)
    def defaultCellWidth(self):
        if not self.items:
            return ComicPanel.COVER_PAGE_H_WIDTH
        return max(item["cardWidth"] for item in self.items)

    @pyqtSlot(result=int)
    def defaultCellHeight(self):
        return self.CARD_HEIGHT

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self.items)):
            return None

        item = self.items[index.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            return item

        role_key_map = {
            self.READABLE_ID_ROLE: "readableId",
            self.TITLE_ROLE: "title",
            self.ARTIST_TEXT_ROLE: "artistText",
            self.PAGE_TEXT_ROLE: "pageText",
            self.PAGE_COLOR_ROLE: "pageColor",
            self.COVER_SOURCE_ROLE: "coverSource",
            self.CORNER_COLOR_ROLE: "cornerColor",
            self.BADGE_COLORS_ROLE: "badgeColors",
            self.ORPHANED_ROLE: "orphaned",
            self.CARD_WIDTH_ROLE: "cardWidth",
            self.CARD_HEIGHT_ROLE: "cardHeight",
            self.COVER_WIDTH_ROLE: "coverWidth",
            self.COVER_HEIGHT_ROLE: "coverHeight",
            self.HOVER_COLOR_ROLE: "hoverColor",
            self.TITLE_BG_ROLE: "titleBg",
        }
        key = role_key_map.get(role)
        return item.get(key) if key else None

    def setViewportWidth(self, width: int):
        self.viewport_width = max(width, ComicPanel.COVER_PAGE_H_WIDTH + 40)

    def ensureCoversForVisibleRange(self, first_idx: int, last_idx: int):
        if not self.items:
            return
        first_idx = max(first_idx, 0)
        last_idx = min(last_idx, len(self.items) - 1)
        for item in self.items[first_idx:last_idx + 1]:
            entry = self.findEntry(item["readableId"])
            if not entry:
                continue
            cover_path = entry.readable.coverImageFileName
            if cover_path and Path(cover_path).exists():
                continue
            if entry.cover_loading:
                continue
            entry.cover_loading = True
            from PyQt6.QtCore import QThreadPool
            QThreadPool.globalInstance().start(ComicPanel.LoadCreateCoverImage(entry.readable))

    def rebuildRows(self):
        visible_entries = [entry for entry in self.entries if entry.visible]
        self.beginResetModel()
        self.items = [self._buildItemMap(entry) for entry in visible_entries]
        self.rows = self.items
        self.endResetModel()


class ReadableLibraryQMLBridge(QObject):
    def __init__(self, library: "ReadableLibraryQML", row_model: ReadableRowModel, parent: QObject = None):
        super().__init__(parent)
        self.library = library
        self.row_model = row_model

    @pyqtSlot(str)
    def requestOpen(self, readable_id: str):
        self.library.emitOpenById(readable_id)

    @pyqtSlot(str)
    def requestRead(self, readable_id: str):
        self.library.emitReadById(readable_id)

    @pyqtSlot(str)
    def requestEdit(self, readable_id: str):
        self.library.showDetailsPaneById(readable_id)

    @pyqtSlot(int, int)
    def setVisibleRange(self, first_idx: int, last_idx: int):
        self.row_model.ensureCoversForVisibleRange(first_idx, last_idx)

    @pyqtSlot(int, int)
    def setVisibleRowRange(self, first_row: int, last_row: int):
        self.setVisibleRange(first_row, last_row)


class ReadableLibraryQML(QFrame):
    loadedPanels = pyqtSignal()
    openComicSignal = pyqtSignal(Readable, name="open_comic_signal")
    openAndReadComicSignal = pyqtSignal(Readable, name="open_read_comic_signal")

    PANEL_TIME_PER_ITER = 200
    QUEUE_NOCOVER_TIME = 50
    QUEUE_COVER_TIME = PANEL_TIME_PER_ITER // 20
    QUEUE_CHECK_INTERVAL = int(1000 / 10)
    SIDEBAR_ICON_SIZE = QSize(25, 25)

    def __init__(self,
                 suggestWidget: SuggestionWidget,
                 initReadableList: List[Readable] = None,
                 shelfFilter: SearchExp = None):
        super().__init__()

        self.logger = logging.getLogger("ReadableLibraryQML")
        self.displayReadableList: List[Readable] = []
        self.randomComicChosen = [None] * 10
        self.filterId = -1
        self.filterIdLock = Lock()
        self.displayedFilterStatusTxt = "Total:"
        self.shelfFilter = shelfFilter
        self.searchFilters: List[SearchFilter] = []
        self.virtualFilterBool = False
        self.volumeFilterBool = False
        self.loadComicPanelsTimer: Optional[PerfTimer] = None
        self.pauseComicQueueBool = True
        self.lastSearchStr = ""
        self.comicTotalLabel: Optional[QLabel] = None
        self.comicLoadQueue: List[Readable] = []
        self.totalQueuedReadables: int = 0
        self.processedQueuedReadables: int = 0
        self.comicLoadTimer = QTimer()
        self.comicLoadTimer.setInterval(self.QUEUE_CHECK_INTERVAL)
        self.comicLoadTimer.timeout.connect(self.evalComicQueue)

        self.useGridViewLayout = AppSettings.USE_QML_GRIDVIEW_LIBRARY
        self.rowModel = ReadableGridModel(parent=self) if self.useGridViewLayout else ReadableRowModel(parent=self)
        self.bridge = ReadableLibraryQMLBridge(self, self.rowModel, parent=self)

        DB_Manager.DB_ANTENNA.comicAddedSgl.connect(self.queueComic)
        DB_Manager.DB_ANTENNA.volumeAddedSgl.connect(self.queueComic)
        DB_Manager.DB_ANTENNA.comicDeletedSgl.connect(self.removeComic)
        DB_Manager.DB_ANTENNA.volumeDeletedSgl.connect(self.removeComic)

        self.setStyleSheet(f"background-color: {AppPalette.tab_bg_color};")
        self.setLayout(QVBoxLayout())
        self.layout().setContentsMargins(0, 0, 0, 0)

        self.quickWidget = QQuickWidget(parent=self)
        self.quickWidget.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.quickWidget.setClearColor(QColor(AppPalette.tab_bg_color))
        qml_context = self.quickWidget.rootContext()
        qml_context.setContextProperty("rowModel", self.rowModel)
        qml_context.setContextProperty("libraryModel", self.rowModel)
        qml_context.setContextProperty("libraryBridge", self.bridge)
        qml_context.setContextProperty("libraryBgColor", AppPalette.tab_bg_color)
        qml_context.setContextProperty("fontColor", AppPalette.font_color)
        qml_context.setContextProperty("fontName", AppPalette.font_name)
        qml_context.setContextProperty("placeholderBg", AppPalette.widgetBG_disabled_color)
        qml_context.setContextProperty("scrollBarHandleColor", AppPalette.scroll_pink_color)
        qml_context.setContextProperty("scrollBarTrackColor", "transparent")
        qml_file = "ReadableLibraryGridView.qml" if self.useGridViewLayout else "ReadableLibraryView.qml"
        qml_path = getDataFile(qml_file, extra_path="ui/qml")
        self.quickWidget.setSource(QUrl.fromLocalFile(str(qml_path.absolute())))
        if self.quickWidget.status() == QQuickWidget.Status.Error:
            for error in self.quickWidget.errors():
                self.logger.error(error.toString())
        self.layout().addWidget(self.quickWidget)

        self.loadingFrame = QFrame(parent=self)
        self.loadingFrame.setObjectName("ReadableLibraryLoading")
        self.loadingFrame.setStyleSheet(f"""
            QFrame#ReadableLibraryLoading {{
                background-color: {AppPalette.tab_bg_color};
                color: {AppPalette.font_color};
            }}
        """)
        self.loadingFrame.setLayout(QVBoxLayout())
        self.loadingFrame.layout().setContentsMargins(16, 16, 16, 16)
        self.loadingFrame.layout().setSpacing(6)

        self.loadingStatusLabel = QLabel("Loading Library...")
        self.loadingStatusLabel.setStyleSheet("font-weight: 700;")
        self.loadingProgressBar = QProgressBar()
        self.loadingProgressBar.setMinimum(0)
        self.loadingProgressBar.setMaximum(0)
        self.loadingProgressBar.setTextVisible(True)
        self.loadingProgressBar.setFormat("%p%")

        self.loadingFrame.layout().addWidget(self.loadingStatusLabel)
        self.loadingFrame.layout().addWidget(self.loadingProgressBar)
        self.layout().addWidget(self.loadingFrame)

        # Match QWidget library quick-load behavior: defer draw only when QUICK_LOAD is enabled.
        self.deferLibraryDisplay = AppSettings.QUICK_LOAD
        self.deferFilterDuringQueue = AppSettings.QUICK_LOAD
        self._qmlVisibleAfterLoad = False
        if AppSettings.QUICK_LOAD:
            # Hidden quick-load should not be throttled by pseudo-time budgets.
            ReadableLibraryQML.QUEUE_NOCOVER_TIME = 0
            ReadableLibraryQML.QUEUE_COVER_TIME = 0
        if self.deferLibraryDisplay:
            self.quickWidget.setUpdatesEnabled(False)
            self.quickWidget.setVisible(False)
            self.loadingFrame.setVisible(True)
        else:
            self.loadingFrame.setVisible(False)

        self.detailPane = DetailsPane(gblSuggestWidget=suggestWidget, parent=self)
        self.detailPane.move(20, 20)
        self.detailPane.hide()
        self.detailPane.setFixedHeight(500)
        self.detailPane.detailsCloseSgl.connect(self.hideDetailsPane)

        self.searchWidget = SearchWidget(parent=self, suggestWidget=suggestWidget)
        self.searchWidget.searchTextChangedSgl.connect(self.queueFilterThread, type=Qt.ConnectionType.QueuedConnection)
        self.searchWidget.closeSearchWidgetSgl.connect(self.showHideSearch)
        self.searchWidget.hide()

        self.searchAction = QAction("Find/Search")
        self.searchAction.setShortcut(QKeySequence.StandardKey.Find)
        self.searchAction.triggered.connect(self.showHideSearch)
        self.addAction(self.searchAction)

        self.alphaAction = QAction()
        self.alphaAction.setShortcut("Ctrl+A")
        self.alphaAction.triggered.connect(self.alphabetaticalSort)
        self.addAction(self.alphaAction)

        self.hideDetailPaneAction = QAction()
        self.hideDetailPaneAction.setShortcut("Ctrl+D")
        self.hideDetailPaneAction.triggered.connect(self.hideDetailsPane)
        self.addAction(self.hideDetailPaneAction)

        if initReadableList:
            self.rowModel.addReadables(initReadableList)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.rowModel.setViewportWidth(self.width())
        self.searchWidget.move(self.width() - self.searchWidget.width() - 14, 2)

    def setReadableList(self, comicList: List[Readable], format=None):
        if not comicList:
            return
        self.rowModel.entries = []
        self.rowModel.addReadables(comicList)
        self.displayReadableList = [entry.readable for entry in self.rowModel.entries]
        self.filterAllLibrary(self.lastSearchStr, self.filterId)

    def queueComic(self, readable: Readable):
        self.comicLoadQueue.append(readable)
        self.totalQueuedReadables += 1
        self._updateLoadingProgress()
        if not self.comicLoadTimer.isActive():
            self.evalComicQueue()

    def evalComicQueue(self):
        batch: List[Readable] = []

        if self.deferLibraryDisplay:
            # In hidden quick-load mode, drain everything in one pass.
            batch = list(self.comicLoadQueue)
            self.comicLoadQueue.clear()
        else:
            amount = self.PANEL_TIME_PER_ITER
            while amount > 0 and self.comicLoadQueue:
                readable = self.comicLoadQueue.pop(0)
                batch.append(readable)
                minus_amount = self.QUEUE_NOCOVER_TIME
                if readable.coverImageFileName and Path(readable.coverImageFileName).exists():
                    minus_amount = self.QUEUE_COVER_TIME
                amount -= minus_amount

        if batch:
            self.processedQueuedReadables += len(batch)
            self.rowModel.addReadables(batch)
            self.displayReadableList = [entry.readable for entry in self.rowModel.entries]

            # Avoid O(n) filter rebuild per ingest slice during quick hidden loading.
            should_filter_now = not (self.deferFilterDuringQueue and len(self.comicLoadQueue) > 0)
            if should_filter_now:
                self.filterAllLibrary(self.lastSearchStr, self.filterId)
            self._updateLoadingProgress()

        if self.pauseComicQueueBool and not self.comicLoadQueue:
            self.comicLoadTimer.stop()
            if self.loadComicPanelsTimer:
                self.logger.info(f"Finished library rows {self.loadComicPanelsTimer.readHStr()}")
                GLOBAL_REF_OBJECT.status1.setText(f"{self.loadComicPanelsTimer.readHStr()}")
            self.dateSort()
            self._showDeferredLibraryView()
            self.loadedPanels.emit()

    def startComicQueueTimer(self):
        self.loadComicPanelsTimer = PerfTimer("loadComicPanelsQML")
        self.pauseComicQueueBool = False
        self.totalQueuedReadables = 0
        self.processedQueuedReadables = 0
        self._setLoadingUIVisible(self.deferLibraryDisplay)
        self._updateLoadingProgress()
        if not self.comicLoadTimer.isActive():
            self.comicLoadTimer.start()

    def stopComicQueueTimerWhenComplete(self):
        self.pauseComicQueueBool = True
        if not self.comicLoadQueue:
            self.evalComicQueue()

    def removeComic(self, del_readable: Readable):
        self.rowModel.removeReadable(del_readable)
        self.displayReadableList = [entry.readable for entry in self.rowModel.entries]
        self.filterAllLibrary(self.lastSearchStr, self.filterId)

    def emitOpenById(self, readable_id: str):
        readable = self._findReadableById(readable_id)
        if not readable or readable.orphaned:
            if readable:
                GLOBAL_REF_OBJECT.status1.setText(f"Can't open orphaned {readable.id}")
            return
        self.openComicSignal.emit(readable)

    def emitReadById(self, readable_id: str):
        readable = self._findReadableById(readable_id)
        if not readable or readable.orphaned:
            if readable:
                GLOBAL_REF_OBJECT.status1.setText(f"Can't open orphaned {readable.id}")
            return
        self.openAndReadComicSignal.emit(readable)

    def _findReadableById(self, readable_id: str) -> Optional[Readable]:
        entry = self.rowModel.findEntry(readable_id)
        return None if not entry else entry.readable

    def openRandomComic(self):
        ctrl_modifier = (QApplication.queryKeyboardModifiers() | QApplication.keyboardModifiers().ControlModifier) != 0
        curr_display_list = self.rowModel.getVisibleReadables()
        if not curr_display_list:
            return
        len_comics = len(curr_display_list)
        for _i in range(10):
            rand_num = randint(0, len_comics - 1)
            if curr_display_list[rand_num] not in self.randomComicChosen:
                break

        if not ctrl_modifier:
            self.openAndReadComicSignal.emit(curr_display_list[rand_num])
        else:
            self.openComicSignal.emit(curr_display_list[rand_num])

        self.randomComicChosen.append(curr_display_list[rand_num])
        self.randomComicChosen.pop(0)

    def shuffle(self):
        self.rowModel.shuffleEntries()

    def alphabetaticalSort(self):
        self.rowModel.sortEntries(lambda entry: entry.readable.details.title.casefold())

    def artistSort(self):
        self.rowModel.sortEntries(lambda entry: sorted(entry.readable.details.artists.strList))

    def dateSort(self):
        self.rowModel.sortEntries(lambda entry: entry.readable.downloadDate or datetime.min, reverse=True)

    def setupSidebarBtns(self):
        self.sideBarFrame = None

        self.comicTotalLabel = QLabel(self.displayedFilterStatusTxt)
        self.comicTotalLabel.destroyed.connect(lambda: setattr(self, "comicTotalLabel", None))

        self.shuffleBtn = QToolButton()
        self.shuffleBtn.setToolTip("Shuffle order")
        self.shuffleBtn.setIcon(QIcon(str(getDataFile("shuffle_draft.png", "icons").absolute())))
        self.shuffleBtn.setIconSize(self.SIDEBAR_ICON_SIZE)
        self.shuffleBtn.clicked.connect(self.shuffle)

        self.openRandomBtn = QToolButton()
        self.openRandomBtn.setToolTip("Open a random comic")
        self.openRandomBtn.setIcon(QIcon(str(getDataFile("die_draft.png", "icons").absolute())))
        self.openRandomBtn.setIconSize(self.SIDEBAR_ICON_SIZE)
        self.openRandomBtn.clicked.connect(self.openRandomComic)

        self.azSortBtn = QToolButton()
        self.azSortBtn.setToolTip("Sort by Title")
        self.azSortBtn.setIcon(QIcon(str(getDataFile("sort_draft.png", "icons").absolute())))
        self.azSortBtn.setIconSize(self.SIDEBAR_ICON_SIZE)
        self.azSortBtn.clicked.connect(self.alphabetaticalSort)

        self.artstSortBtn = QToolButton()
        self.artstSortBtn.setToolTip("Sort by Artist")
        self.artstSortBtn.setIcon(QIcon(str(getDataFile("artist_sort.png", "icons").absolute())))
        self.artstSortBtn.setIconSize(self.SIDEBAR_ICON_SIZE)
        self.artstSortBtn.clicked.connect(self.artistSort)

        self.virtualCheckbox = QCheckBox("Virtual")
        self.virtualCheckbox.stateChanged.connect(self._updateVirtualFlag)
        self.virtualCheckbox.setStyleSheet(f"{AppPalette.qcheckbox_stylesheet}")

        self.volumeCheckbox = QCheckBox("Volumes")

    def _updateVirtualFlag(self):
        self.virtualFilterBool = self.virtualCheckbox.isChecked()
        self.queueFilterThread(self.searchWidget.searchTextEdit.getEditablePlainText())

    def setSidebar(self, lowerSideBar: QWidget):
        self.setupSidebarBtns()
        gridLayout = QGridLayout()
        lowerSideBar.setLayout(gridLayout)
        gridLayout.addWidget(self.comicTotalLabel, 0, 0, 1, 2)
        gridLayout.addWidget(self.azSortBtn, 1, 0)
        gridLayout.addWidget(self.shuffleBtn, 1, 1)
        gridLayout.addWidget(self.openRandomBtn, 2, 0)
        gridLayout.addWidget(self.artstSortBtn, 2, 1)
        gridLayout.addWidget(self.virtualCheckbox, 3, 0, 1, 2)

    def unloadSidebar(self):
        self.comicTotalLabel = None

    def updateComicDisplayLabel(self, upd_text: str):
        self.displayedFilterStatusTxt = upd_text
        if self.comicTotalLabel:
            self.comicTotalLabel.setText(self.displayedFilterStatusTxt)

    def showHideSearch(self):
        if self.searchWidget.isVisible():
            self.searchWidget.hide()
        else:
            self.searchWidget.show()
            self.searchWidget.searchTextEdit.setFocus()
            self.searchWidget.searchTextEdit.selectAll()

    def addSearchFilter(self, search_filter: SearchFilter):
        if search_filter not in self.searchFilters:
            self.searchFilters.append(search_filter)
            self.queueFilterThread()

    def removeSearchFilter(self, search_filter: SearchFilter):
        if search_filter in self.searchFilters:
            self.searchFilters.remove(search_filter)
            self.queueFilterThread()

    def buildFilterQuery(self) -> SearchExp.Chain:
        return SearchExp.Chain.MergeAll([search_filter.searchChain for search_filter in self.searchFilters])

    def queueFilterThread(self, search_txt: Optional[str] = None):
        with self.filterIdLock:
            self.filterId = (self.filterId + 1) % 999
            currFilterId = self.filterId

        if search_txt is None:
            search_txt = self.searchWidget.getText()
        QTimer.singleShot(10, partial(self.filterAllLibrary, search_txt=search_txt, currFilterId=currFilterId))

    def filterAllLibrary(self, search_txt: str, currFilterId: int = None):
        if currFilterId is not None and currFilterId != self.filterId:
            return

        if self.deferFilterDuringQueue and self.comicLoadQueue:
            # Defer expensive full-model filtering until queue is drained.
            self.lastSearchStr = search_txt
            return

        self.lastSearchStr = search_txt
        mergedFilter = self.buildFilterQuery()
        searchExpChain = SearchExp.ParseText(search_txt)
        useSearchChain = searchExpChain and searchExpChain.isChainAlmostValid()
        validChain = SearchExp.Validate(searchExpChain, getPartial=True)
        if useSearchChain and validChain:
            mergedFilter = SearchExp.Chain.MergeAll([mergedFilter, validChain])

        passedFilter = self.rowModel.applyFiltering(
            search_txt=("" if useSearchChain else search_txt),
            merged_filter=mergedFilter,
            virtual_filter_bool=self.virtualFilterBool,
        )
        searchFilterLt = ternaryIfIfElse(useSearchChain, search_txt == "", "S", "-", "T")
        searchFlag = f"{'M+' if mergedFilter else ''}{searchFilterLt}"
        total_items = max(len(self.rowModel.entries), 1)
        self.updateComicDisplayLabel("\n".join([
            f"{searchFlag}",
            f"{passedFilter} | {(passedFilter / total_items * 100):.1f}%",
            "E: 0"
        ]))
        self.rowModel.ensureCoversForVisibleRange(0, 4)

    def showDetailsPaneById(self, readable_id: str):
        readable = self._findReadableById(readable_id)
        if readable:
            self.showDetailsPane(readable)

    def showDetailsPane(self, readable: Readable):
        self.detailPane.setReadable(readable)
        self.detailPane.show()

    def hideDetailsPane(self):
        self.detailPane.hide()

    def _showDeferredLibraryView(self):
        """Reveal the QML list only once after DB ingest queue is complete."""
        if not self.deferLibraryDisplay or self._qmlVisibleAfterLoad:
            return
        self.quickWidget.setUpdatesEnabled(True)
        self.quickWidget.setVisible(True)
        self._setLoadingUIVisible(False)
        self._qmlVisibleAfterLoad = True

    def _setLoadingUIVisible(self, visible: bool):
        self.loadingFrame.setVisible(visible)

    def _updateLoadingProgress(self):
        if not self.deferLibraryDisplay:
            return

        queued = max(self.totalQueuedReadables, self.processedQueuedReadables)
        processed = min(self.processedQueuedReadables, queued)

        if queued <= 0:
            self.loadingStatusLabel.setText("Loading Library...")
            self.loadingProgressBar.setMinimum(0)
            self.loadingProgressBar.setMaximum(0)
            self.loadingProgressBar.setValue(0)
            return

        self.loadingProgressBar.setMinimum(0)
        self.loadingProgressBar.setMaximum(queued)
        self.loadingProgressBar.setValue(processed)
        self.loadingStatusLabel.setText(f"Loading Library... {processed}/{queued}")