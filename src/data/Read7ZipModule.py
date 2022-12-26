# Here's the 7za.exe support to completely remove other stuff

import os
from pathlib import Path
import subprocess
from subprocess import Popen, PIPE, STDOUT, DEVNULL
from typing import List, Tuple
import logging
from dds_utils import getDataFile

# _7ZA_EXE = getDataFile("7za.exe").absolute()
_7ZA_EXE = getDataFile("7za.exe")
_7Z_EXE = getDataFile("7z.exe")

class Read7ZipFile(object):
    """
    ZipFile extracted by 7za; needs to return
        list of the files
        read an individual file
        read all files
    """

    TABLE_START = '--'
    
    TEST_ARGS:List[str] = ('t', '--')
    READ_FILE_ARGS:List[str] = ('e', '-so', '--', )
    READ_ARGS:List[str] = ('e', '-so', '--')

    classLogger = logging.getLogger('Read7ZipFile')


    # -ba is an undocumented flag from 22.15 or something
    LIST_ARGS = ('l', '-ba', '-sccUTF-8', '--')

    def __init__(self, filepath:Path):
        "Create a read-only archive object"

        self.filepath = filepath
        
        # self.testArchive()  # Throw error if not a proper zip file

    def runCommand(args:List[str], encoding=None):
        "Run a 7za.exe command and return output to string"

        run_cmd = (_7Z_EXE, *args)
        popen = None
        try:
            # prop:subprocess.CompletedProcess = subprocess.run(run_cmd, 
            #     capture_output=True, encoding=encoding)
            Read7ZipFile.classLogger.debug("Popen called")
            popen = subprocess.Popen(run_cmd, encoding=encoding,
                stdout=subprocess.PIPE, bufsize=0, stderr=STDOUT, stdin=DEVNULL)
            (stdout, stderr) = popen.communicate()

        except Exception as e:
            Read7ZipFile.classLogger.warning(f"but why tho? {e} {run_cmd}")
        finally:
            if popen:
                popen.terminate()

        return stdout
        # if prop.returncode != 0:
        #     raise subprocess.SubprocessError
        # return prop

    # LIST Command output without headers
    # {date} {time} {attr} {size} {compressed} {name}
    # ... (for every file)

    # attr = Directory | Read-only | Hidden | System | Archive 
    # not all of these could get used, I only care bout directories
    
    def isDirAttr(attr:str):
        return attr[0] == 'D'

    def testArchive(self):
        "Test an archive & the return code"
        args:List[str] = Read7ZipFile.TEST_ARGS + (str(self.filepath.absolute()), )
        return Read7ZipFile.runCommand(args, encoding='utf-8')
    
    def namelist(self, posixPaths=False) -> List[str]:
        "Return the list of files in this archive"

        args:List[str] = Read7ZipFile.LIST_ARGS + (str(self.filepath.absolute()), )
        cmdOutput = Read7ZipFile.runCommand(args)
        
        try:
            cmdTable:str = cmdOutput.decode('utf-8') # get unicode text
        except Exception as e:
            Read7ZipFile.classLogger.warning(f"but why tho? {e} {cmdOutput}")
        
        filenames:List[str] = []
        for line in cmdTable.split('\n'):
            if line == "":
                continue
            tableOutput:List[str] = line.split() # split whitespace
            # date = tableOutput[0]
            # time = tableOutput[1]
            attr:str = tableOutput[2] # ignore directories
            # if Read7ZipFile.isDirAttr(attr):
            #     continue 
            # size = tableOutput[3]
            # compressed = tableOutput[4]

            # names could have spaces in it
            filename_st:int = line.find(tableOutput[5])
            filename:str = line[filename_st:].strip()
            
            if posixPaths:
                filename = Path(line[filename_st:].strip()).as_posix()
            
            if Read7ZipFile.isDirAttr(attr):
                filename += '/'
            filenames.append(filename)
        
        return filenames

    def read(self, filename:str) -> bytes:
        "Read/Extract a single file to stdout"
        
        args:List[str] = Read7ZipFile.READ_FILE_ARGS + [str(self.filepath.absolute()), filename ]
        cmdOutput = Read7ZipFile.runCommand(args)
        return cmdOutput # return bytes

    def readAll(self) -> List[bytes]:
        "Read/Extract all files to stdout"

        args:List[str] = Read7ZipFile.READ_ARGS + [str(self.filepath.absolute())]

        cmdOutput = Read7ZipFile.runCommand(args)
        return cmdOutput # return bytes