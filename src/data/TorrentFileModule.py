# Quick and dirty torrent parser
from pathlib import Path
from dds_utils import IS_DIGIT

class TorrentFileInfo(object):
    "Small class to parse info from torrentfile for matching"

    FILENAME_HEADER = "e4:name"
    INFO_LEN_HEADER = "d6:lengthi"

    def __init__(self, filepath=None, skipCalc=False):
        
        self.filepath:Path = filepath
        
        self.torrentFileName:str = None
        self.torrentSize:int = None
        self.link:Path = None

        if not skipCalc:
            self.calcValues()

    def calcValues(self):
        """
        Read values from torrent file and update variables
        """

        if not self.filepath:
            return
        
        with open(self.filepath, mode='rt', encoding='utf8', errors='ignore') as file:
            firstLine:str = file.readline()

            nameHeaderIdx:int = firstLine.find(TorrentFileInfo.FILENAME_HEADER)

            # NOTE: Advance until lt is non-digit
            st_lt_idx = nameHeaderIdx+len(TorrentFileInfo.FILENAME_HEADER)
            while IS_DIGIT(firstLine[st_lt_idx]):
                st_lt_idx += 1

            nameLen:int = int(firstLine[nameHeaderIdx+len(TorrentFileInfo.FILENAME_HEADER):st_lt_idx])
            nameStr:str = firstLine[st_lt_idx+1:st_lt_idx+nameLen]


            lenHeaderIdx:int = firstLine.find(TorrentFileInfo.INFO_LEN_HEADER)

            # NOTE: Advance until lt is non-digit
            st_lt_idx = lenHeaderIdx+len(TorrentFileInfo.INFO_LEN_HEADER)
            while IS_DIGIT(firstLine[st_lt_idx]):
                st_lt_idx += 1

            byteLen:int = int(firstLine[lenHeaderIdx+len(TorrentFileInfo.INFO_LEN_HEADER):st_lt_idx])

            self.torrentFileName = nameStr
            self.torrentSize = byteLen