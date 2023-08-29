# Quick and dirty torrent parser
from pathlib import Path
from typing import List, Dict, Tuple
import logging
from re import sub as re_sub
from send2trash import send2trash
# from dds_utils import IS_DIGIT

# Hardcoding this to avoid the relative import nonsense
VALID_UNICODE_DIGITS = set(
    r'0 1 2 3 4 5 6 7 8 9'.split(' ')
    )

def IS_DIGIT(char:str):
    return char in VALID_UNICODE_DIGITS

class TorrentFileInfo(object):
    "Small class to parse info from torrentfile for matching"

    FILENAME_HEADER:bytes = bytes("4:name", encoding='ascii')
    FILENAME_UTF8_HEADER:bytes = bytes("10:name.utf-8", encoding='ascii')
    # NOTE: Some files contain a 10:name-utf-8

    INFO_LEN_HEADER:bytes = bytes("6:lengthi", encoding='ascii') # i of integer is included
    # NOTE: With non-archive files, this is useless

    DEFAULT_BUFFER:int = 2048

    def __init__(self, filepath=None, skipCalc=False, skipLenCheck=False):
        
        self.filepath:Path = filepath
        
        self.torrentFileName:str = None
        self.torrentSize:int = None
        self.link:Path = None

        if not skipCalc:
            self.calcValues(skipLenCheck)

    def calcValues(self, skipLenCheck):
        """
        Read values from torrent file and update variables
        """

        if not self.filepath:
            return
        
        with open(self.filepath, mode='rb', buffering=TorrentFileInfo.DEFAULT_BUFFER) as file:

            firstLineBin:bytes = bytes()
            firstLine:str = None
            
            def readTilFound(search_str:str, findFirst:bool=False):
                nonlocal firstLine
                nonlocal firstLineBin
                retVal:int = -1
                lastCheckIdx:int = 0

                if findFirst:
                    retVal = firstLineBin.find(search_str)

                while (retVal < 0):
                    firstLineBin = firstLineBin + file.read(TorrentFileInfo.DEFAULT_BUFFER)
                    if lastCheckIdx == len(firstLineBin):
                        break
                    retVal = firstLineBin.find(search_str, max(0, lastCheckIdx-len(search_str)))
                    lastCheckIdx = len(firstLineBin)

                return retVal
            
            nameHeaderIdx:int = readTilFound(TorrentFileInfo.FILENAME_HEADER)

            # Once header located, advance letter to find digit length in ascii
            st_lt_idx = nameHeaderIdx+len(TorrentFileInfo.FILENAME_HEADER)
            while IS_DIGIT(chr(firstLineBin[st_lt_idx])): # NOTE: Advance until lt is non-digit
                st_lt_idx += 1
            
            nameLen:int = int(firstLineBin[nameHeaderIdx+len(TorrentFileInfo.FILENAME_HEADER):st_lt_idx].decode('ascii'))
            nameBytes:bytes = firstLineBin[st_lt_idx+1:st_lt_idx+1+nameLen]
            nameStr:str = nameBytes.decode('utf-8', errors='ignore') # Convert to UTF-8
            self.torrentFileName = nameStr
            
            # if firstLineBin.find(TorrentFileInfo.FILENAME_UTF8_HEADER) > 0:
            #     print(self.torrentFileName) 
            # NOTE: UTF8 doesn't seem to be used over the regular name

            if skipLenCheck:
                return

            lenHeaderIdx:int = readTilFound(TorrentFileInfo.INFO_LEN_HEADER, findFirst=True) # Precheck

            # NOTE: Advance until lt is non-digit
            st_lt_idx = lenHeaderIdx+len(TorrentFileInfo.INFO_LEN_HEADER)
            while IS_DIGIT(chr(firstLineBin[st_lt_idx])):
                st_lt_idx += 1

            byteLen:int = int(firstLineBin[lenHeaderIdx+len(TorrentFileInfo.INFO_LEN_HEADER):st_lt_idx].decode('ascii'))
            self.torrentSize = byteLen

    @staticmethod
    def compareDirectories(torrentDirs:List[Path], fileDirs:List[Path], 
            logger:logging.Logger=logging.getLogger("TorrentDiff"), userScript:bool=False) -> Tuple[Dict[str, "TorrentFileInfo"], List[Path]]:
        """
        Compare multiple dirs to ensure torrents are matched by torrent files
        Returns a list of torrent files & files not matched
        """
        torrentList:List[TorrentFileInfo] = []
        for torrentDirPath in torrentDirs:
            torrentList.extend([ TorrentFileInfo(torrentPath) for torrentPath in torrentDirPath.iterdir()])
        
        torrentDict:Dict[str, TorrentFileInfo] = {}
        torrentDuplicates = 0
        for tfi in torrentList:
            if tfi.torrentFileName in torrentDict:
                logger.warning(f"Duplicate torrent:\n1) {tfi.filepath}\n2) {torrentDict[tfi.torrentFileName].filepath}")
                if userScript:
                    userInput = input("Delete 1/2? >")
                    delPath:Path = tfi.filepath if '1' in userInput else torrentDict[tfi.torrentFileName].filepath
                    logger.warning(f'Deleting {delPath}...\n')
                    send2trash(delPath)
                else:
                    # TODO: Remove from processing*
                    torrentDuplicates += 1
            torrentDict[tfi.torrentFileName] = tfi
        logger.info(f"Ingested {len(torrentList)} torrent files")

        # NOTE: Some illegal characters are replaced by torrents, covering this case
        WIN_ILLEGAL_PATH_STR = '[<>:"|/\\?*]'
        TORRENT_REPLACE = '_'
        torrentReplace = 0
        for tfi in torrentList:
            torrentWinFileName = re_sub(WIN_ILLEGAL_PATH_STR, TORRENT_REPLACE, tfi.torrentFileName, 999)
            if torrentWinFileName != tfi.torrentFileName:
                torrentDict.pop(tfi.torrentFileName, None) # Safe remove until duplicates are handled properly
                torrentDict[torrentWinFileName] = tfi
                torrentReplace += 1
        logger.info(f"Added {torrentReplace} for illegal windows chars")
        
        fileList:List[Path] = []
        for fileDirPath in fileDirs:
            fileList.extend([ filePath for filePath in fileDirPath.iterdir()])
        logger.info(f"Ingested {len(fileList)} files")

        fileDNE:List[Path] = []

        for filePath in fileList:
            if not filePath.name in torrentDict: # If file not in dir, remove with dir
                fileDNE.append(filePath)
            else:
                del torrentDict[filePath.name]

        return torrentDict, fileDNE


if __name__ == "__main__":

    logger:logging.Logger = logging.getLogger("TorrentDiffScript")
    logger.setLevel(logging.DEBUG)
    import sys
    logger.addHandler(logging.StreamHandler(sys.stdout))

    torrentDir:str = r"D:/HGST/Licenses"
    fileDir:str = r"D:/HGST/bin"

    logger.info(f"Comparing Torrent Dir {str(torrentDir)} with file Dir {str(fileDir)}")

    torrentDict, fileDNE = TorrentFileInfo.compareDirectories([Path(torrentDir)], [Path(fileDir)], logger=logger, userScript=True)

    logger.info(f"------ OUTPUT ------------\n")
    if torrentDict:
        logger.info(f"--- TORRENT mismatch: {len(torrentDict)} ---")
        for torrentFileName in torrentDict:
            logger.info(f"> Torrent: '{torrentDict[torrentFileName].filepath}'")
    
    if fileDNE:
        logger.info(f"--- FILE mismatch: {len(fileDNE)} ---")
        for filePath in fileDNE:
            logger.info(f"< File: '{filePath}'")