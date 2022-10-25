# TODO List:

- Details Pane
    Compress titles/formatting a little
    Add Save button to make/test simple changes
      Run function to create diffs for Detail Pane
      Find good place to put the thing (or flick to different corners*)
      Or make draggable over everything else
    Add tooltips over current details
    Add separators/line breaks
    Make dirty flags for textbox & indexes

- IndexEdit
    fix Mouse Selection*
    Copy/Paste functionality for the indexes
    Make dynamic scaling for multiple lines in textEdit
    
    Add a test of the available tag colours in Widget Tester
    Need to separate out the logic for
      single line*
      index with suggestions
      index without suggestions (cause Enter don't work rn)

- SuggestionWidget
    Figure out update/signal path for changes in an IndexList* for future

- TextEditStuff
    Gotta finish debugging textedit, and then move those functions (suggestion included) to my custom class

- Library Layout
    Flow Layout
      - Let Comic Panel be true size* (need to recalc thumbnails)
        Fix the scaling issue with current comicpanels and add artist/rating stuff
    Fix Generic Search to quickly parse comics by the generic search

- ComicReader
  Cleanup styling a bit
  Context menu to do stuff that I can't currently do mouse-only

- Utils
  Consistent hash required

Options - Have to track adding comicFiles & etc in scripts tab

With Dinner between the Flower & the Pig pg 141.png, is compressed via deflate64 and requires either an external zip lib or a workaround.

Since Python hash is not consistent (on purpose), I need a special 

## Current work (This para will get constantly updated)

Going to work on Detail pane, need to write a widget that prettifies the textbox. Or just read the styling

Need to fix the ComicPanel stuff cause it slightly goes over to limits without working in the grid format.


Search
  Link (signals) so that readableLibrary can use it to sort (but need to fix flowLayout first)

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

# The Big List

### Startup
- [x] Threaded startup
  - [x] basic threading
  - [x] Optimize startup thread (GUI freezes when multiple updates go in a row)
  - [x] Swap to QRunnable/ThreadPool to be more flexible
- [x] Read from file database* for fast load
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
- [?] Search bar (pin this either at left toolbar or below tab bar)
- [ ] Right-click on TabBar for context menu
- [ ] Drag & Drop tab order
- [ ] Hovering over the tab should show the picture (Opera stuff)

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
- [x] Search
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
- [x] Capture libpng & other C-library warnings
