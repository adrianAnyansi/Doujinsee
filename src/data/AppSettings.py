# AppSettings for entire application
from pathlib import WindowsPath, Path
import logging, yaml
from typing import Set, Dict

class AppPalette(object):
    "Stores all the App colours"

    defaultFont_color = "snow"

    widgetBG_dark_color = '#441654'
    widgetBG_color = 'purple'
    widgetFont_color = 'lightgray'
    widgetBG_alt_color = '#7f3ab0'
    widgetPopup_color = "#ce1cff"

    widgetBG_dark_purple = '#461469'

    qmenu_hover_color = "#9130b3"

    contextMenu_bg_color = "#4b2691"
    light_bg_color = "#81339c"

    virtualComic_BG = "#9a56b3"
    comic_BG = "#613a99" # Used for DetailsPane
    
    tabPanel_BG = "#5e1e47"

    qmenu_stylesheet = f"""
        QMenu {{
                background-color:purple; 
                color: snow;
                font-weight: bold;
        }}
        QMenu::item:selected {{
                background-color: {qmenu_hover_color}; 
                color: white;
                }}
    """

    @staticmethod
    def toRGBInt(text:str):
        ptr:int = 0
        if text.startswith('#'):
            ptr = 1

        r:int = int(text[ptr:ptr+2], base=16)
        g:int = int(text[ptr+2:ptr+4], base=16)
        b:int = int(text[ptr+4:ptr+6], base=16)
        a:int = 255

        if ptr+6 < len(text):
            a = int(text[ptr+6:ptr+8], base=16)
        
        return (r,g,b,a)

    # TODO: Write function that replaces variables with .format

class YamlCfgDumper(yaml.Dumper):
    "Custom Dumper for more human-editable classes"
    PATH_REPR = '!Path'
    SET_REPR = '!Set'

    def path_representer(dumper:yaml.Dumper, path:Path):
        return dumper.represent_scalar(YamlCfgDumper.PATH_REPR, str(path))

    def set_representer(dumper:yaml.Dumper, set:Set):
        return dumper.represent_sequence(YamlCfgDumper.SET_REPR, list(set))

class YamlCfgLoader(yaml.Loader):
    "Custom loader for convienent config options"
    def path_constructor(loader:yaml.Loader, node):
        str_value = loader.construct_scalar(node)
        return Path(str_value)

    def set_constructor(loader:yaml.Loader, node):
        list_value = loader.construct_sequence(node)
        return set(list_value)

YamlCfgDumper.add_multi_representer(Path, YamlCfgDumper.path_representer)
YamlCfgLoader.add_constructor(YamlCfgDumper.PATH_REPR, YamlCfgLoader.path_constructor)

YamlCfgDumper.add_representer(set, YamlCfgDumper.set_representer)
YamlCfgLoader.add_constructor(YamlCfgDumper.SET_REPR, YamlCfgLoader.set_constructor)


class AppSettings(object):
    """
    General App settings are in here
    These also act as default in the config file DNE
    """

    ROOT_LOC = Path(r"./settings/").absolute() # TODO: Rename to setting location?
    CONFIG_FILE = Path(r"config.yml")
    THUMBNAIL_FOLDER:Path = Path(r"thumbnails/")
    
    MONITORED_FOLDER:Set[Path] = set()
    TORRENT_FOLDER:Set[Path] = set()

    ROOT_DB:str = "doujinsee.dds"
    ROOT_LOG:str = "doujinsee.log"

    DB_FOLDER:str = ".dd_db"
    LIBRARY_DB:str = "library.json"
    
    COMIC_FILE_INT_DB:str = "comicFile" # TODO: Make these constant
    READABLE_INT_DB:str = "readable"
    VOLUME_INT_DB:str = "volume"

    AUTO_IMPORT:bool = True
    AUTO_SAVE:bool = True
    WRITE_DB_ON_EXIT:bool = True
    READ_DB_ON_LOAD:bool = True

    ENABLE_TAB_PREVIEW:bool = False
    QUICK_LOAD:bool = True
    
    PREFETCH:int = 5
    IMG_SAVE_FORMAT:str = 'png' # Used for thumbnails
    
    INDEX_OVERRIDE:Dict[str,str] = {} # Used for color overrides

    def writeConfigFile():
        "Write config file"
        writeDict = {}
        for attr in vars(AppSettings):
            if attr in ['writeConfigFile', 'readConfigFile'] or attr.startswith('_'):
                continue
            writeDict[attr] = getattr(AppSettings, attr)

        config_filename:Path = AppSettings.ROOT_LOC.joinpath(AppSettings.CONFIG_FILE)
        with open(config_filename, 'w') as config_file:
            yaml_str = yaml.dump(writeDict, Dumper=YamlCfgDumper)
            config_file.write(yaml_str)
        logging.getLogger("ProgramSettings").info("Wrote Config File")

    def readConfigFile() -> bool:
        "Read config file by copying every variable"
        config_filename:Path = AppSettings.ROOT_LOC.joinpath(AppSettings.CONFIG_FILE)
        if not config_filename.exists():
            return False
        
        with open(config_filename, 'r') as config_file:
            config_txt:str = config_file.read()
            yaml_obj = yaml.load(config_txt, Loader=YamlCfgLoader)
            for attr_name in yaml_obj:
                try:
                    value = yaml_obj[attr_name]
                    # FIXME: There is no type-checking for these set attrs
                    setattr(AppSettings, attr_name, value)
                except:
                    logging.getLogger("ProgramSettings").warn(f"Could not read/set attr {attr_name}")
        
        logging.getLogger("ProgramSettings").info("Loaded Config File")
        return True