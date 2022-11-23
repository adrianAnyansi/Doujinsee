# Active thoughts

## MVP
So current MVP should be stuff for the database, so I can use my full database and start importing tags and etc, but know that my efforts wont be squashed by a new version.

I also would like to read every comic comfortably.
Maybe GIF support too.

### MVP Priority
- Page sorting & etc
- Set some comics as hidden
- Maybe a ComicFile Viewer to create new Comics from, though I can do that manually
- Options Tab to change stuff during usage

## Working bugs

- Fix the 0 index start bug
  - Review the suggestWidget optionList/colorList stuff
    Cause optList is only updated on focus (which makes sense but not on refresh)
    the optionList is never updated from zero and parent has values but child does not
    Fixed by forcing putting a check that forces the indexList to update if the widget has focus, so there's no desync. Shifted some functions around there too.

- fix the dirty set thing
  - caused the dirtyFlag never being updated since the read-only text os never changed. Fixed by making the code manually check when the set is empty

- cursor issue
  - fixed the cursor timer, based on time rather than paint events
    completely disabled the original cursor (thank god) so dont gotta deal with that now

- When pasting text into the index, it crashes
  - I haven't been able to reproduce this, might be 0-index related?

- Tag Color is now a simple string hash thats consistent

- Parsing is being super dumb right now, need to put it in testing right now

- tabbar improvements
  - Both drag & drop and the tooltip stuff was native
    - I want to make the tooltip stuff not cache so it doesn't slow down stuff.
      It should check if the mouse if over the tabbar and generate then.
  - For dropdown, look at TabWidget.cornerWidget & disable arrows

- Page editor pretty high
- IndexEditor is pretty high on the list too
- Volumes would be nice but need the page reference for that you know
  - That needs the drag/drop stuff

  
## Later, not MVP or Bug
- Move pageLoad queue and functions into an object -> make it passable to comicPanel/global ref
- Wheel event needs smoothing and needs momentum

- Gotta figure out a way to internally track memory- or at least memory not to over use it

- parseDoujinshi keeps spitting out empty artists/group. Really irritating
- Scroll bar click should be instant go

## TODO:

- Pages reorder - really important
- parseDoujinsee title
- TabBar improvements
- TextEdit dynamic line scaling

- Index Editor and I need to see/set colouring for random tags
- Text cursor draw
- GIF support & generalize Page reading
- Resize logic and max page width for SQUARE
- Save open tabs on exit

- Start thinking about Volumes
- Clean up Doujinsee code
  - Maybe move main window out of there


## Big Bugs to ensure Doujinsee is stable*
- When first tag is added to tag DB, the suggestWgt gets updated and triggered despite the box being empty = (check but likely had to do with )
  - Stop Iteration- IndexList was dirty despite not having any changes, both remove/add was empty but unsure what the values where, probably empty-set = (temp check to prevent issues)
  - Due to the dirty flag of empty set, that causes this set/set problem. Mitigated for now
- Adding lock for widgetLock = complete
- Digit parse is not accurate. Letters > Digits and subscript/superscript gets picked up as digits that I don't want to parse. (Also who tf has ^2 in a page name, come on) = fixed this after a LOT of (unnecessary) work 
- Really gotta clean up the file name parsing function, or test it properly



### Notes that I should put somewhere else
- When a library/shelf is being filtered, it should display an icon so I know the entire library isnt being shown. Similar effect with sorting
- I should have a button to delete comic+comicFile from the database. Makes it easier to reload stuff for testing...?
- Pages with significant sizes (i.e Are you Fine with that) freeze the program* (seems to be most noticeable after 100ms)
- If you open a comic and close it but the resize is late, a null reference gets called and crashes the program
- Would be nice to have a shortcut that cycles between forms in DetailPane, thinking either Ctrl+Tab or Ctrl+Space but those have their own intution shortcuts
- SQLite will not be considered for thumbnails since it complicates the stack and its hard to edit. Also the claims that its faster than disk is maybe not reliable.


### Future optional stuff
- TextEdit should expand when the text doesn't fit on one line
- Auto tagging- should be able to add/remove tags via scripting.
- Dragging for DetailsPane
- IndexEditor
- If there's a zip in a folder, it should be its own comicFile.
    - This is cause its VERY likely that its from a torrent otherwise you'd just remove the zip from there.
    - Actually, I should treat all folders like this. I haven't found the nested exmaple so far.
- Change circular dependancies for global refs and stuff
- Different ComicPanel modes, different sorting options
- Test zip -> zip. SHouldn't be possible but we'll see



# General

Still haven't quite thought of how to organize stuff.
Need to do the torrent file stuff which should be much easier now that I'm better at this whole Python thing.

Gotta draw logo and some animations cause Im a little bored.

- Consistent hash required

# Settings

- Gotta work on optionsTab/Pane so I can edit stuff in real-time without going to the file all the time
- Add more intermediate stuff to it 

# UI

# Styling
  - Make Left Sidebar flush with left margin
  - tab titles have max width and ... and tooltips on their titles?
  - tab titles have x for closing, and x get hidden during run-off
  - Fix borders to make stuff flush with content

## Comic Panel
ComicPanel should have 3 modes
1) the regular full panel mode
  - Added coloured tags using QPainter, brings up tooltip with tag list
    - I need to leave tags until I have IndexList + colors set so I can see them lol
  - Im still iffy about the rating so lets ignore that

2) Mini mode where a bit of the page is shown

3) List mode where its a table basically showing all stats in a table

## Library
Shelving will be nice, but searchExp needs to be expanded quite a bit.
I need to develop and sketch out the left side bar to fit all this stuff.

Grouping isn't something I use a lot, but it's helpful.

Would like to group panels by artist/tag but not MVP worthy.
- Add number of comics/etc to left-sidebar
- Fix searchExp to work in the searchWidget so I can search
- Allow mouse control close tab
- Implement middle-click scroll?

## Other/Widgets
- Fix the text cursor draw in widgets
- Copy/Paste functionality for the indexes*
- Make dynamic scaling for multiple lines in textEdit
- Dynamic/Smooth scroll for scrollbar?


## Readable / ComicReader
Really really gotta do GIFs soon.
Wanna support stories, HTML/TXT. Probably excluding doc.
Should support Volumes, but not in MVP if too hard
- GIF support (since its "simple")
- Make it so the image cannot be a certain max size compared to the window

## Details
- Need page re-ordering
- Implement drag button
    Find good place to put the thing (or flick to different corners*)
    Or make draggable over everything else
- Add separators/line breaks?
- Implement dirty flag to reset, also put in layout
- Maybe pin main buttons to fixed/sticky so its always visible?
- Add page editor

# Scripting
- Need to at least
  - Pick out comics with no tags, or add an imported tag
  - Sort by folder  

# Database
If the DB isnt stable, then it will be difficult to transfer labels after I've done it, although its much faster than ComicRack. So a focus is to have it mostly complete or have it able to recover old versions, which isnt too hard.

- Should slow-down coverImage generation, even though its on another thread it still causes slow-down on import.
- Directory database seems like it should just be a copy of root database with restrictions to the comics written.
- Auto import logic should be looked at. Need to exclude some as well


## Indexing
- tags need different/unique colours




# Bug list:
- When index is removed and box is empty, the dirty flag is not reset
- With Dinner between the Flower & the Pig pg 141.png, is compressed via deflate64 and requires either an external zip lib or a workaround.
- On blur, the cursor does not disappear (Qt cursor not mine)
- Bug when you resize ComicReader and switch pages, the curr page is not resized
- Sometimes when filtering, the library view disappears
- Disable the undo/redo cache when saves occur- also review that about read-only in general
- parseDoujinshi function is not properly parsed and misses both names & artists


# The Big List
This is where all the features go to. None get removed so I can see progress

### Startup
- [x] Threaded startup
  - [x] basic threading
  - [x] Optimize startup thread (GUI freezes when multiple updates go in a row)
  - [x] Swap to QRunnable/ThreadPool to be more flexible
  - [x] Load all directories in order (parallel later maybe?)
  - [x] Comics load into the main Library
- [x] Read from file database* for fast load
- [x] Settings are read/written from a config file
- [ ] Settings to remember last opened tabs

### Overall/Main Window
- [-] Styling for the whole app
- [ ] Remove or style window header
      - This seems hard, the benefits aren't much to just not have the white header
- [x] Add status bar
  - [x] Update the status by adding to the text unless a clear comes in.
  - [ ] Generic slot for updating statusBar from anywhere
  - [ ] 

### Left Sidebar (Activity)
- [x] Home icon should switch to Home tab
- [ ] Better icons & labels on left sidebar
- [ ] Shelves (List) Lists
  - [ ] Add collapsable list widget
  - [ ] Add + widget to add shelf
- [ ] Style total comics/open comics from library better

### CenterTabs (Mostly TabBar & MainLayout stuff)
  <sub>Prob swap to custom tab + stack widget so I can scroll the tabs without moving stuff</sub>

- [x] Display comicReader
- [ ] Override all the key inputs (Ctrl+tab/Ctrl+Shift+Tab can stay)
- [ ] Tabbar tweaks
  - [ ] Put button on right to show all opened comics in a dropdown
  - [ ] Hovering over the tab should show the picture (Opera stuff)
  - [ ] Right-click on TabBar for context menu
- [x] Home tab should not be closeable?
  - It can be hidden but not closed. Might not want to load all coverImages on startup
- [ ] Drag & Drop tab order

### Library
- [x] Move to its own class
- [x] Search bar (pin this either at left toolbar or below tab bar)
- [x] Layout
  - [x] Grid Layout
  - [x] Create Flow Layout (height determined automatically, width is per image based)  
      <sub>Layout dynamically based on image width, height is fixed based on icons</sub>
  - [x] Widget should fit height but scale dynamically with width
  - [ ] Flow Layout should space contents depending on panels
  - [ ] Animated locations for filter/sorting
- [x] Middle click opens without switching
- [x] Right-click should open Details sidebar/other
- [ ] Keyboard selection for comics (key/mouse input)

### Options
- [ ] TODO: Provide options here

### DetailsPane
- [x] Add comic book details in form
    - [x] Editable fields
    - [ ] Drag button 
- [ ] Add page editor/viewer
  - [ ] Drag and drop for page title
- [ ] Add volume links

### Database & data stuff
- [x] RAR file support
  - [x] unar works but rarfile cant read stuff (using UnRar + modified rarfile.py)
- [ ] Movie support for gifs
- [ ] Document support
- [x] formalize loadPage, loadPageNum & getPage differences
- [x] Write ComicData object (for data outside file)
- [x] Search
  - [x] Create objects for tracking parsing
  - [x] Create simple parser  
- [ ] Keep reference of comicFile locations

### Scripts
- [ ] Make script icon and tab (class)
- [ ] Make script to generate comics based on unlinked comicFiles
- [ ] Make thumbnails based on current comics
- [ ] Generate titles/artists based on filename
- [ ] Make it able to read from file

### ComicPanel
- [x] Generate sizes
  - [x] Med Icon size
  - [ ] Small Icon
  - [ ] List view
- [x] Show scaled image
- [x] Scale horizontal images to width
- [x] Show comic details
  - [ ] Show tags / tag colours
  - [ ] Show rating
  - [x] Add title
  - [x] Artist

### ComicReader
- [ ] Support
  - [x] Images
  - [ ] GIFS
  - [ ] Documents
  - [ ] Movies?
- [x] Show pages in order
- [x] Debug (show loaded pages)
  - [x] Title
  - [x] Add curr_page num & page filename
  - [x] Show loaded pages
- [x] Add Mouse Controls
- [ ] Full Screen Comic Reader
  - [ ] (note details sidebar should still be available?)
- [ ] Indicate read direction
- [x] Use minimized scrollbar
- [ ] If resized vertically, scrollbar does not adapt to internal container
      - I forgot why I wrote this. Resizing doesn't affect the current sizing
- [x] Unload all pages when tab is closed
- [ ] Review all the resize/image coding
- [ ] Can I center horizontal images?
- [ ] Throw a page/count on the status/left sidebar 


###  Logging
- [x] Output to console and to file
  - [x] File is debug, console is warning+
- [x] Timestamp everything
- [ ] Log rotation
- [x] Capture libpng & other C-library warnings
