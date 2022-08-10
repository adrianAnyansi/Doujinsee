# Implementation/Schema Notes

Putting assumptions/schema here so goals/features is not cluttered.  
Contains code stuff and class explanations, will remove most of these as I write and implement the classes and write comments there.

# Complete:

Startup
- Threaded startup

Minor Main Menu Setup
Library View
- Grid display
- double=click ComicPanels open comics

ComicReader
- Prelim scaling



# TODO List:

Startup
- Optimize startup thread (GUI freezes when multiple updates go in a row)
- Read from file database* for fast load

Left Sidebar (Activity)
- 

Main View
- Create Flow Layout (height determined automatically, width is per image based)
    Layout dynamically based on image width
- icons & better labels on left sidebar
- add right side bar
- add search bar (drop down from top of Main/Search on left sidebar) (see database)
- Key shortcut and icon for closing tabs (not Home)

Database
- RAR file support
  - unar works but rarfile cant read stuff
- Movie support for gifs
- formalize loadPage, loadPageNum & getPage differences
- Write ComicData object (for data outside file)
- Search
  - Create objects for tracking parsing
  - Create simple parser
  - NOTE: Major time save if I keep track of objects parsed by index. Then I can do a string comparison first

ComicReader
- Add curr_page num
- Debug (show loaded pages)
- Title
- Add Mouse Controls
- Full Screen Comic Reader


Logging
- Need a better logging system
- Has to show important details in the python console
- Hide debug details but write to file
- Timestamp everything


# Main Window
3 Bars*
Left-Sidebar: Icons + extra information
- Library - Return to library icon
- List of manual lists
- Stats: Comics open, Running Tasks, 

Center: Holds different tabs. 
Later the fullscreen of this should enter a different mode
- Library- Tiles of cover pages  
    shows rating, num_pages, title. maybe tag colours  
    can also be different lists from the sidebar
- Options & Preferences  
    add list of options here
- Tabs of individual comics

Right sidebar: Collapsable Drawer or positioned above via absolute
- Comic: Show page thumbnails, name & page count. One stop for all details. Page display options
- Library: Create smart lists, search bar + filters. Sort options
- Volume: Change volume settings
- Comic/Volume: Swap between volume & comics







# Startup 
Open program, begin loading all thumbnails & database.  
Database:
 - Check the libraries (folders) for .ddb files (madeup format)
 - Load all the comics listed and send to viewer (or send at least 25-50 to fill viewer temporarily)
 - 

Library View:
- Start loading thumbnails in a background thread
- Load enough thumbnails to fill the default scrollarea.
- Create all panels or fake panels without images









# Terms
Comic: list of pictures that make up a single comic  
Page:  Single image/gif. (Pamphlet? page is a bad name)  
Volume: list of comics that make up a volume  

Library: List of comics within a folder.
Shelf:   List of comics defined either by the user or a search function.

# Library / X List (AKA. Shelf)

Shows a grid of comics with minor details about them. Can display different ways.
Focusing on Med Icon for now
  - Med Icon: Med Icon, right side (page_num, tags_icon, rank). bottom title.
  - Large Icon: Large Icon, bottom: page_num, rank. tags; artist; title
  - List: Small Icon, artist, title, page_num, tags, rank. (like file directory)

## Search
A realtime search is available for any library/list by searching all values of the comic/volume in the current library/shelf.
By typing a string that is dynamically parsed, the visible comics in the list will be reduced. The same syntax for searching is also used for creating auto-shelves.

Here's the syntax for entering and searching stuff.

`prop=value` 
- Property=value is the default comparison.
- prop: is some property of a comic/volume/page.
- =: is a typical comparison operator
- value: is a value when valid, keeps the comic in the search bar. 

### Properties
- `.<prop>`: This means the property is 
- `title`|`t`: Title of the comic (includes both eng & original)
- `title_eng`: English title of the comic
- `title_org`: Original language title of comic
- `artist`|`a`: artist name(s)
- `tag`|`tg`: tags. approx. is not allowed here

### Comparisons
- `=`: exactly equals (case-insentisive)
- `~`: approximately equals (string). For integers this is +- (10%+5) 
- `>`/`<`/`>=`/`<=`: typical int comparisons (date/int) only

### Logical statements
- `&`/`|` : and/or to join multiple statements


# Viewer

A tab/fullscreen widget that displays either a comic or volume of comics in order.
Eventually this will have keyboard support and a bunch of display options, but for now I just display the picture at native resolution.

## Other Features

Seeded with a comicfile object but this can be replaced with a list of comicfile objects.

Reader should also accept a comic info so it can have other features to add, like page_num or comic title.
read direction.

### Overlay
page_num: bottom right
page_percentage: bottom bar?
comic_name: transparent, top

## Features that are not "look at picture" 

Eventually:
  - Change the page width based on the native res
    If there's a page that's wider than other pages, display 
      1) the left/right side as 2 pages 
      2) a double spread that fills the screen

  - Change scroll speed top/bottom

  - Switch to a particular volume without losing position in the current reader
  - Support the mouse-wheel click

Keyboard Keys:
up/down:    scroll page
right/left: next/prev page
Esc: Close viewer
0/Numpad 0: Return to the first page
Numpad 1/2: Switch tabs

Don't really want to support the mouse cause its limiting, but might put some buttons on screen to get around that.
The wheel is move convienent for navigation though

Mouse:
Mouse wheel/click: scroll
Left/right: next/prev page

## Info









# Volume vs. Comic explanation

Simply, Volume is a group of Comics.  
Comic represents a single chapter/story.   
Volume can be a either: a sequel of similar stories or an anthology of stories.

When accessing panels, you can open a comic or volume. Opening a volume acts like opening multiple comics in sequence, but you edit individual comics. Editing the volume data is in a stacked tab.
You can go seemlessly up and down if there's a volume/comic link.  
You can also hide/show only volumes in library view.

Physical Links  
When fetching files, it can refer to a physical file (p-link= file N images) or virtual link (v-link= file-link [st_pg, num_pages]). A Volume can be a single p-link with comic links, or a v-link with multiple p-links.  

Technical  
Comic - physical: Unzip file and display all pages  
Comic - virtual:  Look at referenced zip and display all pages  
Volume - physical: Unzip file and display pages. When browsing, based on the comic  
Volume - virtual: Unzip all files in comic link & display pages in order. When viewing pages, display details for that comic link.  

Volume-Physical is just Volume-Virtual but you skip the comic-link resolution & merge stage. Same with comic, so its gonna be implemented like that.

Note: since the order should be stored in the comic, just gonna store [start_page, num_pages]








# Schema

Comic
``` YAML
 filename: string
 file_type : enum # (Folder, zip, 7z, gif)
 torrent:
    filename: string
    hashStr: hash
    name: string
 volume: boolean
 declare_type: (virtual/physical) # This is a file on disk or a collection/chapter
#  chapters: [{name, start_page, end_page}]
 cover_page: integer
 hidden_pages: [integer]
 page_num: integer # computed
 skip_cover: boolean
 read_history: [date] # Expire after 14 days
 download_date: date
 details:
    title: string
    japanese_title: string
    artist: string
    group: string
    tags: [string]
    characters: [string]
    series: [string]
    language: enum
    create_date: date
```

Volume
``` YAML
  volume_title: string
  page_num: integer # computed from comic_ids
  comic_links: [comic_ids] # ordered
  volume_type: enum # Story, Antology
  details: {
    artists: [] # computed
    cover_page: string
  }
```
