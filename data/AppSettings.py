# AppSettings for entire application
from pathlib import Path
import logging, yaml

class AppSettings(object):
    "Throwing general settings here"

    ROOT_LOC = Path(r"C:\Users\Tobe\Videos\Doujinsee\test") # TODO: Rename to setting location
    CONFIG_FILE = Path(r"config.yml")
    THUMBNAIL_FOLDER = r"thumbnails/"
    MONITORED_FOLDER = set()

    ROOT_DB = "doujinsee.dds"
    DB_FOLDER = ".dd_db"
    LIBRARY_DB = "library.json"
    COMIC_FILE_DB = "comicFile"
    READABLE_DB = "readable"

    AUTO_IMPORT = True
    WRITE_DB_ON_EXIT = True
    PREFETCH = 9

    IMG_SAVE_FORMAT = 'png' # Used for thumbnails

    def writeConfigFile():
        "Write config file"
        writeDict = {}
        for attr in vars(AppSettings):
            if attr in ['writeConfigFile', 'readConfigFile'] or attr.startswith('_'):
                continue
            writeDict[attr] = getattr(AppSettings, attr)

        config_filename:Path = AppSettings.ROOT_LOC.joinpath(AppSettings.CONFIG_FILE)
        with open(config_filename, 'w') as config_file:
            yaml_str = yaml.dump(writeDict)
            config_file.write(yaml_str)
        logging.getLogger("ProgramSettings").info("Wrote Config File")

    def readConfigFile() -> bool:
        "Read config file"
        config_filename:Path = AppSettings.ROOT_LOC.joinpath(AppSettings.CONFIG_FILE)
        if not config_filename.exists():
            return False
        
        with open(config_filename, 'r') as config_file:
            config_txt:str = config_file.read()
            yaml_obj = yaml.load(config_txt, yaml.Loader)
            for attr_name in yaml_obj:
                try:
                    value = yaml_obj[attr_name]
                    setattr(AppSettings, attr_name, value)
                except:
                    logging.getLogger("ProgramSettings").warn(f"Could not read/set attr {attr_name}")
        
        logging.getLogger("ProgramSettings").info("Loaded Config File")
        return True