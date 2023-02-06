# Separate Scripting* from functions

import logging
from time import sleep as time_sleep
from typing import List, Set, Tuple, Callable
from queue import Queue, Empty
from concurrent.futures import ThreadPoolExecutor
from os import scandir
from os.path import exists
from pathlib import Path
from functools import partial

from PyQt6.QtGui import QImage, QImageReader, QPixmap
from PyQt6.QtCore import QRunnable, pyqtSignal, QObject, QThreadPool

from data.DatabaseModules import ComicFile, DB_Manager, Readable, Comic
from dds_utils import fuzz
# NOTE: To use signals, QRunnable is neccessary, but I need a generic thread thats 
# used for changing readable objects. That might be a python func and not a runnable

# Maybe create a decorator that wraps functions into QRunnables, but then how would I get the 
# QT signal??

# Find .dd_db directory and read the comicFile

class QThreadSignals(QObject):
    finishedThread = pyqtSignal()
    loadedComic = pyqtSignal()
    loadedPage = pyqtSignal(int) # int is request_id

class ChainRunnable(QObject):
    "Helper class to make chain runnables easier"

    def __init__(self, *args:QRunnable):
        pass

    def series(*runList:Tuple[QRunnable], finalSlot):
        "Runs these threads on the ThreadPool in series"

        # TODO: Allow for intermediate functions as well with the runnable as an arg

        for idx in range(len(runList)-1):
            run:QRunnable = runList[idx]
            after_run:QRunnable = runList[idx+1]
            run.signals.finishedThread.connect(partial(
                lambda f_run: QThreadPool.globalInstance().start(f_run), f_run=after_run))

        runList[-1].signals.finishedThread.connect(finalSlot)
        QThreadPool.globalInstance().start(runList[0])

    # def funcSeries(funcList:Tuple[Callable], finalSlot:Callable):
    #     "Run these functions and "
    #     for idx in range(len(runList)-1):
            
    #         run:QRunnable = runList[idx]
    #         next_run:QRunnable = runList[idx+1]

class TestRunnable(QRunnable):

    def __init__(self, name):
        super().__init__()
        self.signals = QThreadSignals()
        self.name = name

    def run(self):
        logging.getLogger(f"TestRunnable:{self.name}").info(" has ran!")

        self.signals.finishedThread.emit()




class QR_LoadRootDatabase(QRunnable):
    """
    Load the root database from the root directory
    """
    def __init__(self, db_path:Path=None) -> None:
        super().__init__()
        # self.DB:DB_Manager = DB
        self.db_path = db_path
        self.signals = QThreadSignals()
        self.logger:logging.Logger = logging.getLogger("LoadRootDB")

    def run(self):
        "Why is this a thread again"
        loadDBRet = DB_Manager.loadRootDatabase(self.db_path)
        if loadDBRet and not loadDBRet['load']:
            self.logger.info("Root database failed to load")
            pass

        self.signals.finishedThread.emit()


class QR_LoadMonitoredFolder(QRunnable):
    """
    Given a directory, find the db directory and load CF & Comic data from it
    Intended to be run once per directory
    """

    def __init__(self, DB, dir_path) -> None:
        super().__init__()
        self.DB:DB_Manager = DB
        self.dir_path:Path = Path(dir_path)
        self.signals = QThreadSignals()
        self.logger:logging.Logger = logging.getLogger("LoadDirDBThread")

    def run(self):
        "Intended to be run once per directory"
        # self.logger.info("WHERE") # NOTE: Used to not be debuggable, but might have been a temp issue
        comicFileSet = self.DB.ingestDirectoryDatabase(self.dir_path)
        # TODO: directory items should be its own thread
        self.DB.ingestDirectoryItems(self.dir_path, ignoreCFSet=comicFileSet)

        self.signals.finishedThread.emit()
                

class ComicDirectoryIngestor(QRunnable):
    "Load all ComicFiles in a directory"

    def __init__(self, DB:DB_Manager, settings, directory:Path):
        "init variables"
        super().__init__()
        self.DB_Manager = DB
        self.directory = directory
        self.signals = QThreadSignals()

    def run(self):
        DB:DB_Manager = self.DB_Manager
        directory:Path = self.directory

        # TODO: Read db file from this directory using importDatabase

        self.logger = logging.getLogger("ComicDirectory:File")
        self.logger.debug(f"Running worker to gather comicFiles from {directory}")

        comicFileSet = set()
        for comicFileEntry in scandir(directory):
            comicFile:ComicFile = ComicFile.Create(comicFileEntry.path, 0)
            if not comicFile:
                self.logger.debug(f"Filename {comicFileEntry.path} was unparsable")
                continue
            elif comicFile.pageCount == 0:
                self.logger.debug(f"Filename {comicFileEntry.path} has no valid pages")
                continue
            DB.addComicFile(comicFile)
            comicFileSet.add(comicFile)
        self.logger.debug(f"All comicFiles from {directory} loaded")

        # TODO: If auto-import, create dummy comics
        self.logger = logging.getLogger("ComicDirectory:Comic")
        self.logger.debug(f"Ingesting {len(comicFileSet)} comicFiles and creating comic objs")

        for comicFile in comicFileSet:
            # comic_details = parseDoujinshiFileName(comicFile.filename)
            comic = Comic(DB.getComicId(), comicFile, comic_details=comic_details)
            DB.addComic(comic)

        self.signals.finishedThread.emit() # Emit finished here

# TODO: Folder monitoring
# Timed thread that runs every few minutes (and on window focus) to recheck monitored folders

class ComicFileCreator(QRunnable):
    "Load all ComicFiles in a directory"

    def __init__(self, DB, directory):
        "init variables"
        super().__init__()
        self.DB_Manager = DB
        self.directory = directory
        self.signals = QThreadSignals()

    def run(self):
        DB:DB_Manager = self.DB_Manager
        directory = self.directory

        self.logger = logging.getLogger("ComicFileCreator")
        self.logger.debug(f"Running worker to gather comicFiles from {directory}")

        for comicFileEntry in scandir(directory):
            comicObj = ComicFile.Create(comicFileEntry.path, 0)
            if not comicObj:
                self.logger.debug(f"Filename {comicFileEntry.path} was unparsable")
                continue
            elif comicObj.pageCount == 0:
                self.logger.debug(f"Filename {comicFileEntry.path} has no valid pages")
                continue
            
            DB.addComicFile(comicObj)
            # emit per new file or something
        self.logger.debug(f"All comicFiles from {directory} loaded")
        self.signals.finishedThread.emit()


class ComicCreatorRunnable(QRunnable):
    "Takes current comic files and auto creates dummy comic for them"

    def __init__(self, DB) -> None:
        super().__init__()
        self.DB:DB_Manager = DB
        self.signals = QThreadSignals()
    
    def run(self):
        comicFileSet:Set[ComicFile] = self.DB.comicFileSet
        
        self.logger = logging.getLogger("ComicDummyIngester")
        self.logger.debug(f"Ingesting {len(comicFileSet)} comicFiles and creating comic objs")

        for comicFile in comicFileSet:
            # self.logger.debug(f"Parsing {comicFile.filename} for details")
            # comic_details = parseDoujinshiFileName(comicFile.filename)
            # self.logger.debug(f"Retrieved comic_details {comic_details}")
            comic = Comic(self.DB.getComicId(), comicFile, comic_details=comic_details)
            # self.logger.debug(f"Added comic {comic.__dict__}")
            self.DB.addComic(comic)

        self.signals.finishedThread.emit() # Emit finished here


class ComicFileImageLoader(QRunnable):
    """
    Daemon thread to load qImages off the main thread and callback somehow
    NOTE: So high level I want a thread to block during fileio or return a future that calls a callback.
    Because PyQt doesn't support asyncio, promise/future seems impossible
    If I do thread blocking, then I can support pyqtSignal and not worry much about it, but I will constantly create and break threads.
    """

    def __init__(self, DB, imageLoadQueue, priorityQueue) -> None:
        super().__init__()
        self.DB:DB_Manager = DB
        self.signals = QThreadSignals()
        self.imageLoadQueue:Queue = imageLoadQueue # Queue contains [req_id, comic_readable, page_idx]
        self.priorityQueue:Queue = priorityQueue
        self.logger = logging.getLogger("ComicFileImageThread")
        self.stopThread = False

    def run(self):
        "Daemon thread to wait on queue. When loaded, page returns to MainApp callback"

        # NOTE: Readable should include ComicFile subclass*
        def processLoadPageRequest(req_id:int, readable:Readable, page_idx:int):
            "Load page async"
            # self.logger.debug(f"Executor: loading request {req_id}")
            
            # self.logger.info("Wait 4")
            # time_sleep(4)
            # The act of loading here causes slowdown on executor
            
            # self.logger.info("Load")
            readable.loadPageToCache(page_idx)
            
            # for i in range(100):
            #     test_img = r"C:\Users\Tobe\Videos\Doujinsee\test_comics\NEWLY\[InCase] The Invitation (Ongoing - Chapter 2)\10：10.jpg"
            #     f = open(test_img, mode="rb", buffering=0)
            #     img_bytes = f.read()
            #     # qimg = QImage()
            #     # qimg = QImage.fromData(img_bytes)
            #     # qimg.loadFromData(img_bytes)

            #     # qpix = QPixmap()
            #     # qpix.loadFromData(img_bytes)

            #     # qimgr = QImageReader(test_img)
            #     # qimg = qimgr.read()

            #     qimg = ComicFile.createQImageFromReader(img_bytes, "jpg")
            #     self.logger.info(f"qimg size {qimg.sizeInBytes()}")
                # f.close()
            # readable.loadPageToCache(page_idx)

            # readable.getPage(page_idx, True)
            
            # self.logger.info("Wait 3 after")
            # time_sleep(3)

            self.signals.loadedPage.emit(req_id) # Check this
            # self.logger.debug(f"Executor: finished {comic}")

        if False:

            with ThreadPoolExecutor(max_workers=4) as executor:
                while not self.stopThread:
                    try:
                        img_req:Tuple[int, Readable, int] = self.imageLoadQueue.get(block=True, timeout=0.1)
                        # self.logger.debug(f"Processing request {img_req[0]} for Comic {img_req[1]} page {img_req[2]}")
                        executor.submit(processLoadPageRequest, *img_req)
                    except Empty:
                        pass # empty happened, thread keeps running though
        else:
            while not self.stopThread:
                try:
                    img_req:Tuple[int, Readable, int] = self.imageLoadQueue.get(block=True, timeout=0.1)
                    # self.logger.debug(f"Processing request {img_req[0]} for Comic {img_req[1]} page {img_req[2]}")
                    processLoadPageRequest(*img_req)
                except Empty:
                    pass # empty happened, thread keeps running though
        
        self.logger.debug(f"Ending thread")