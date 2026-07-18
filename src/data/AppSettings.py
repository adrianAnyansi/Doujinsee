# AppSettings for entire application
from pathlib import WindowsPath, Path
import logging, yaml
from typing import Set, Dict
from dds_utils import getDataFile
from os.path import join as path_join

class AppPalette(object):
    "Stores all the App colours"

    font_name = "Candara"

    font_color = "snow" # default text color
    font_disabled_color = "lightgray"
    font_highlight_color = "white"

    scroll_pink_color = "#ec37bf"
    scroll_pink_color_trans = f"#{int(255*0.45):=02x}" + scroll_pink_color[1:]
    search_wgt_bg_color = "#383596"
    # search_wgt_blueg_trans = "rgba(56, 53, 150, 25%)"
    search_wgt_blue_trans = f"#{int(255*0.25):=02x}" + search_wgt_bg_color[1:]
    
    # Base widget BG and colors
    doujinsee_bg_color = "#240a2e" # Base app background
    widgetBG_dark_color = '#441654' # default doujinsee background

    widgetBG_disabled_color = '#371739' # disabled buttons
    widgetBG_hover_color = '#842ba2' # hover buttons
    widgetBG_pressed_color = "#d524b6"

    # Tab library background colo
    tab_bg_color = "#3f1e6c" # used for library/shelf tab
    comic_panel_highlight = "#7c3ee6"
    tabbar_bg_selected_color = "#832b9f"
    tabbar_bg_inactive_color = "#441654" # Same as default widget bg

    # Tooltips
    tooltip_bg = "#5e2565"
    tooltip_alt_bg = "#46114c"

    tooltip_font = '11px "Roboto" yellow'

    suggest_font = "#DFDFDF"
    suggest_highlight_font = "#FFD700"
    suggest_hover_bg = "#84418d"
    suggest_highlight_bg = "#4944b0"

    # old suggestion BG colors
    old_suggest_font = "#0F0F0F"
    old_suggest_bg = "#202020"
    old_suggest_alt_bg = "#2c2d2e"
    old_suggest_hightlight_bg = "#14264a"
    old_suggest_hover = "#3b4240"

    settings_prop_value = "#9458e3"

    # buttons*

    # Context-Menu
    context_menu_highlight = "#566fe4"
    
    # Used for detail pane
    detailPane_virtualComic_BG = "#9a56b3"
    detailPane_comic_BG = "#613a99" # Used for DetailsPane, contentlist
    # Popup colors
    popup_bg_color = "#613a99"
    popup_alt_color = "#615a99"
    popup_select_color = "#411a79"
    popup_hover_color = "#6131dd"
    popup_editable = "#9158e3"
    popup_dark_bg_color = "#3f1e6c"
    popup_border_color = "#878282"

    # Deprecate pls
    widgetPopup_color = "#ce1cff" # Used by Delete dialog box TODO: Use global background

    # db manager TODO: change these to not look like a high-school project
    widgetBG_color = 'purple' # used only for database manager, TODO: Remove
    widgetBG_alt_color = '#7f3ab0' # used in db manager

    confirm_color = "#008000" # green HTML
    exit_color = "#FF0000" # red HTML
    blue_color = "#4682B4" # Steel blue

    btn_bg_color = "#8A2BE2"
    
    table_header_color = "#4181C0"
    table_bg_color = "#461469"

    
    # qmenu_hover_color = "#9130b3"

    qmenu_stylesheet = f"""
        QMenu {{
                background-color: {popup_bg_color}; 
                color: {font_color};
                font-weight: bold;
                padding: 0px;
        }}
        QMenu::item:selected {{
                background-color: {context_menu_highlight}; 
                color: {font_highlight_color};
                }}
    """

    checkbox_size = 16
    qcheckbox_stylesheet = """
        QCheckBox:disabled {
            color: gray;
        }
        QCheckBox::indicator {
            width: %(checkbox_size)spx;
            height: %(checkbox_size)spx;
        }                      

        QCheckBox::indicator:unchecked {
            image: url(%(unchecked_image_path)s);
        }

        QCheckBox::indicator:checked {
            image: url(%(checked_image_path)s);
        }

        QCheckBox::indicator:disabled {
            image: url(%(disabled_image_path)s);
        }

        QCheckBox::indicator:unchecked:disabled {
            image: url(%(unchecked_disabled_image_path)s);
        }
        
    """ % {
        "unchecked_image_path": '/'.join(getDataFile('unchecked.png', extra_path="icons").relative_to(Path.cwd()).parts),
        "checked_image_path": '/'.join(getDataFile('checked.png', extra_path="icons").relative_to(Path.cwd()).parts),
        "disabled_image_path": '/'.join(getDataFile('checked_disabled.png', extra_path="icons").relative_to(Path.cwd()).parts),
        "unchecked_disabled_image_path": '/'.join(getDataFile('unchecked_disabled.png', extra_path="icons").relative_to(Path.cwd()).parts),
        "checkbox_size": checkbox_size
    }

    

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

# TODO: Move icons here instead of text files

class IconLibrary(object):
    
    exit = 'exit.png'
    flag = 'flag_draft.png'
    plus = 'plus.png'
    minus = 'minus.png'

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
    FILTERS_INT_DB:str = "filters"

    AUTO_IMPORT:bool = True
    AUTO_SAVE:bool = True
    WRITE_DB_ON_EXIT:bool = True
    READ_DB_ON_LOAD:bool = True

    ENABLE_TAB_PREVIEW:bool = False
    QUICK_LOAD:bool = True
    USE_QML_READABLE_LIBRARY:bool = True
    USE_QML_GRIDVIEW_LIBRARY:bool = False
    
    PREFETCH:int = 5
    IMG_SAVE_FORMAT:str = 'webp' # Used for thumbnails
    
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
                    logging.getLogger("ProgramSettings").warning(f"Could not read/set attr {attr_name}")
        
        logging.getLogger("ProgramSettings").info("Loaded Config File")
        return True