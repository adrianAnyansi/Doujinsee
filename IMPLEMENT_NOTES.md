# Implementation/Schema Notes

Putting assumptions/schema here so goals/features is not cluttered.  
Contains code stuff and class explanations, will remove most of these as I write and implement the classes and write comments there.

# TODO List:

### Startup
- [ ] Threaded startup
  - [x] basic threading
  - [ ] Optimize startup thread (GUI freezes when multiple updates go in a row)
- [ ] Read from file database* for fast load
- [ ] Settings to remember last opened tabs

### Overall/Main Window
- [ ] Styling for the whole app
- [ ] Remove top window thing, (the header)
- [ ] Add status bar
  - [ ] Update the status by adding to the text unless a clear comes in.

### Left Sidebar (Activity)
- [ ] Home icon should switch to Home tab
- [ ] Better icons & labels on left sidebar
- [ ] Shelves (List) Lists
  - [ ] Add collapsable list widget
  - [ ] Add + widget to shelf

### CenterTabs (Contains library, comicReader & options)  
  <sub>Prob swap to custom tab + stack widget so I can scroll the tabs without moving stuff</sub>
- [x] Display comicReader
- [ ] Override all the key inputs (Ctrl+tab/Ctrl+Shift+Tab can stay)
- [ ] Tabbar tweaks
  - [ ] Scroll only scrolls bar, doesn't switch tabs
  - [ ] Put button on right to show all opened comics in a dropdown
- [ ] Home tab should not be closeable?
- [ ] Search bar (pin this either at left toolbar or below tab bar)

### Library
- [ ] Layout
  - [x] Grid Layout
  - [ ] Create Flow Layout (height determined automatically, width is per image based)  
      <sub>Layout dynamically based on image width, height is fixed based on icons</sub>
- [ ] Right-click should open Details sidebar/other

### Options
- [ ] TODO: Provide options here

### Right Sidebar (Details)
- [ ] Add comic book details in form
- [ ] Add page editor/viewer
- [ ] Add volume links

### Database & data stuff
- [x] RAR file support
  - [x] unar works but rarfile cant read stuff (using UnRar + modified rarfile.py)
- [ ] Movie support for gifs
- [ ] formalize loadPage, loadPageNum & getPage differences
- [ ] Write ComicData object (for data outside file)
- [ ] Search
  - [ ] Create objects for tracking parsing
  - [ ] Create simple parser  
    <sub>Major time save if I keep track of objects parsed by index. Then I can do a string comparison first</sub>

### ComicPanel
- [x] Generate sizes
  - [x] Med Icon size
  - [ ] Large Icon
  - [ ] List view
- [x] Show scaled image
- [ ] Scale horizontal images to height
- [ ] Show comic details
  - [ ] Show tags / tag colours
  - [ ] Add title
- [ ] Tooltip showing tags, artist name and extra

### ComicReader
- [ ] Add curr_page num
- [ ] Debug (show loaded pages)
- [ ] Title
- [ ] Add Mouse Controls
- [ ] Full Screen Comic Reader 
  - [ ] (note details should still be available?)
- [ ] Indicate read direction


###  Logging
- [ ] Output to console and to file
  - [ ] File is debug, console is warning+
- [ ] Timestamp everything


# Descriptions

More descriptive text for stuff that doesnt fit well in checklists or need to be explained

## Terms
Comic: list of pictures that make up a single comic  
Page:  Single image/gif. (Pamphlet? page is a bad name)  
Volume: list of comics that make up a volume  (collection?)

Library: List of comics within a folder.
Shelf:   List of comics defined either by the user or a search function.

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
- `&`/`|` : and/or to join multiple statements (could also use and/or but since these are keywords, it might mess up titles)


### Overlay
page_num: bottom right
page_percentage: bottom bar?
comic_name: transparent, top

# Features 

## Image sizes

Comic books tend to be A4-ish aspect ratios around 1:1.4, but this differs a lot per book and per page. A consistent way to handle this is necessary.
Pages are catergorized as such: 
Ultra-vertial: (unclear) but manga thats very tall/long
Vertical : 1:1.4 size, manga pages
Square : 1:1 or 1.3:1 size. Most square-ish
Horizontal : 1.8:1 or more. Usually for spreads or banners

### Panel
By default most pages are in "vertical" format. Panels are formatted for vertical by default, the default height is based on this. 

Vertical: Match height with aspect ratio  
Square: In flow layout, match height w/ aspect  
Horizontal: In flow, keep layout until 1:2.8 width. Then cutoff  
Ultra-vertical: Draw with 1:0.5 aspect ratio. Fade out lower part

### ComicReader
The overall comics might be vertical, but an individual comic can have different formats, if not various formats. Priority is to display the page horizontally centered without exceeding certain width limits.

However horizontal pages should be treated differently if all content is this size (Western comics). So
If majority of content is vertical, horizontal pages take the same ratio.
If a majority of content is horizontal, set to max width.

And of course there will be manual overrides for all of the above.

Vertical: set size to min(curr, 1280 * 1.2)
Square: set size to max width
Horizontal: vertical majority (ratio), otherwise max width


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

Mouse:
Mouse wheel/click: scroll
Left/right: next/prev page

## Volume vs. Comic explanation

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


## ComicFile vs Comic

Cause of comics/volumes, a folder/zip =/= 1 comic. So the objects are separate.
Comic file-links to a ComicFile using the filename + pages_range (empty page range means entire file)
Volume links to a single/multiple comics which can link to one or multiple ComicFiles that are loaded from the ComicReader.









# Schema

## ComicFile
``` YAML
  filename: string  # name of folder/zip
  filepath: string   # library is the file path
  page_count: integer
```

## Comic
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

## Volume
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
