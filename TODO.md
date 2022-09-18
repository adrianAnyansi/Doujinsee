# TODO List:

So a little stuck on what to do next. There are a few things to note

Code cleanup- everything's in 3 classes now and its hella confusing
Search - separate searchbox to module, emit event when typing
Suggestion - Show suggestions for certain indexes
Library - Rewrite layout so I can animate it and scale it properly
ComicReader - cleanup on styling & controls
Details - Add detail view and editing for comics
Options - Have to track adding comicFiles & etc in scripts tab


## Current work (This para will get constantly updated)

Currently working on startup & database, so I can get thumbnails to work.
So serializing both Comics & ComicFiles -> JSON -> Comic/ComicFiles is paramount.
Once that's done, startup will be much faster AND I can edit Comic Details and have them saved to disk.


Startup 
  - Read root DB
  - Check monitored folders, ingest and auto-import
  - Start up the library tab, begin loading or generating thumbnails


Ingest Types
  - Read root db, load all comicFiles and Comics
    - Load all comicFiles
    - Load all Comics with their ids

  - For monitored folders
    - Parse DB, add comicFiles/Comics
      - Ingest new comicFiles
      - If namespace is different, comics get new ids and references to volumeLink get saved
    - Ingest all comicFiles that are not in main DB
    - With auto-import file flag, create Comics based on the comicFiles

Search
  Split search box away from stuff
  Have slot to handle searchExp changes  

Suggestion Box (split from search)
  Suggestion box will be reusable by all widgets as an auto-fill tooltip
  I need to write both the fuzzy-search and then the floating widget

Better comicPanel stuff
  Use QPainter?
  Figure out fixed size

Better Library Layout
  Since Layout's dont provide the animation I want, need to write my own which takes time

Details
  Need to have editable fields, prob not for testing
  Need another TextEdit that has different logic from the search box thing

ComicReader:
  Not doing QMovie's atm, that requires a decent amount of restructuring

Still investigating image resize- slow down is caused by non-RGB32 formats but dunno if this affects image quality for grayscale?


# Style checklist
So for obvious reasons I'm not doing styling for a while. However not only does styling have functional visual use, it also kind of looks nice. So keeping a list of things to update is helpful.

I like the purple theme. Could be dark purple too

### Left Sidebar: 
  - Make flush with left margin
  - Change layout and colouring to be lighter version of current background. 
  - Move layout to collapse stuff at the top
  - Make it scrollable so stuff doesn't break btw

### Middle-Tabs:
  - Redo tab format to look more like this https://res.cloudinary.com/practicaldev/image/fetch/s--gp6es5jm--/c_imagga_scale,f_auto,fl_progressive,h_420,q_auto,w_1000/https://dev-to-uploads.s3.amazonaws.com/uploads/articles/ncta1kr2fjynh3dvto1o.jpeg 
  - tab titles have minimum width and ... and tooltips on their titles?
  - tab titles have x for closing, and x get hidden during run-off
  - Fix borders to make stuff flush with content

### Comic Panel:
  - Formalize icon/list sizes
  - QPainter stuff? to draw geometric shapes and such

### Startup
- [x] Threaded startup
  - [x] basic threading
  - [x] Optimize startup thread (GUI freezes when multiple updates go in a row)
  - [x] Swap to QRunnable/ThreadPool to be more flexible
- [ ] Read from file database* for fast load
- [ ] Settings to remember last opened tabs

### Overall/Main Window
- [ ] Styling for the whole app
- [ ] Remove or style window header
- [x] Add status bar
  - [x] Update the status by adding to the text unless a clear comes in.

### Left Sidebar (Activity)
- [x] Home icon should switch to Home tab
- [ ] Better icons & labels on left sidebar
- [ ] Shelves (List) Lists
  - [ ] Add collapsable list widget
  - [ ] Add + widget to shelf

### CenterTabs (Contains library, comicReader & options)  
  <sub>Prob swap to custom tab + stack widget so I can scroll the tabs without moving stuff</sub>

- [x] Display comicReader
- [ ] Override all the key inputs (Ctrl+tab/Ctrl+Shift+Tab can stay)
- [ ] Tabbar tweaks
  - [ ] Put button on right to show all opened comics in a dropdown
- [x] Home tab should not be closeable?
- [ ] Search bar (pin this either at left toolbar or below tab bar)
- [ ] Right-click on TabBar for context menu
- [ ] Drag & Drop tab order

### Library
- [x] Move to its own class
- [ ] Layout
  - [x] Grid Layout
  - [ ] Create Flow Layout (height determined automatically, width is per image based)  
      <sub>Layout dynamically based on image width, height is fixed based on icons</sub>
  - [ ] Widget should fit width but scale dynamically in height
- [x] Middle click opens without switching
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
- [x] formalize loadPage, loadPageNum & getPage differences
- [x] Write ComicData object (for data outside file)
- [ ] Search
  - [x] Create objects for tracking parsing
  - [x] Create simple parser  

### Scripts
- [ ] Make script icon and tab (class)
- [ ] Make script to generate comics based on unlinked comicFiles
- [ ] Make thumbnails based on current comics
- [ ] Generate titles/artists based on filename
- [ ] Make it able to read from file

### ComicPanel
- [x] Generate sizes
  - [x] Med Icon size
  - [ ] Large Icon
  - [ ] List view
- [x] Show scaled image
- [ ] Scale horizontal images to height
- [x] Show comic details
  - [ ] Show tags / tag colours
  - [x] Add title
- [ ] Tooltip showing tags, artist name and extra
- [ ] Styling when comic is selected

### ComicReader
- [x] Show pages in order
- [ ] Debug (show loaded pages)
  - [x] Title
  - [x] Add curr_page num
  - [x] Show loaded pages
- [x] Add Mouse Controls
- [ ] Full Screen Comic Reader 
  - [ ] (note details sidebar should still be available?)
- [ ] Indicate read direction
- [x] Use minimized scrollbar
- [ ] If resized vertically, scrollbar does not adapt to internal container
- [ ] Unload all pages when tab is closed


###  Logging
- [x] Output to console and to file
  - [x] File is debug, console is warning+
- [x] Timestamp everything
- [ ] Log rotation for testing?
- [ ] Capture libpng & other C-library warnings
