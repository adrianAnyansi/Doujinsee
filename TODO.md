# Active thoughts

DB is very stable but needs the auto-save updated- answered in the DB organziation more thoughts part.

So my actual plan is a little messy. My main goal currently is getting Volume working so I can work on downloading a particular long running series. Even though I hashed out Volume stuff previously, I have more thoughts about how to do it.

# PageCount Thought
  I'm making pageCount a computed attribute, the issue is its overhead thats unnecessary
  Im probably going to rewrite the code for setting pageMapping/etc, so when that is edited, pageCount is set. 

# Bug
  When swapping tabs via the sidebar, the currentChanged is triggered despite the index not changing
  - When the deleteSgl is handled and closeTabSgl is thrown, it targets the tab currently open and not the tab in the background




## Library Management MVP

Having perfect knowledge & management of the DB is my goal here. Doing deletion showed me how simple CRUD is implemented now that the Index management has moved outside the DB_Manager module, it basically requires zero extra effort. 
However Volume continues to be difficult, but thats what I plan to do today :salute:

## Think about:
- Auto save logic
  - Seems stable but UI is ugly
  - Doesn't handle editing changes* (cleanly)
- Deletion
  Only time we care about deleting the object is if a ComicReader has the object open and its been deleted from disk
  Otherwise do either a generic change or nothing

## TODO:
- Enable unsearchable for library*
- Volume
  - Creation window
  - Virtual comic setting window
  - Page Editor
    - Redo Mapping
    - Update Cover Image
- Index Editor/Viewer
  - Edit colours
  - ComicPanel Display + Tooltip
- Auto-save logic improvements

## Optional
- Footer class
- Library Display options
- Deletion
  - Consider send2trash for deletion*
- Layout optim
  - I did the cache test, could do it for the balanced layout
- Shelving
  - Improve searchExp parser + testing
- Version the database files
  - Where do I put this data? Need a schema note
- Scripting basics
  - Alias thoughts
  - Fixed/programmed tags
- TabBar rewrite
- SearchExp, test and fix bugs. 
  - support for multiple searchexp
  - better syntax highlighting


# Volume problem pt. 2
  Im back, and programming deletion showed me an oversight I forgot about- 
  1) Adding and removing comics has a lot of consequences, so I actually want to avoid it more than I expected.
  2) Volumes can have a lot of afterwords & in-between pages. I want the comic within a Volume to immediately start reading the comic (like a chapter skip), so having comics forced to hold that info messes that up.

  So I've decided to combine the virtual comic implementation with the searchable-comic implementation. Virtual comic will be completely contained within the Volume.

  Actually this can be simpler.
  If it should be searchable, make a Comic in the main DB. 
  Not searchable, Comic in the Volume.
  The exact same Comic implementation is used, the same Volume->Comic edit
  This side-steps the entire issue of Volume controlling CRUD of Comic searchability as it entirely depends if it uses a ref in the DB or locally.

## Creating Comics

  This will use the Comic Creation Panel.
  At the top, it will either be New Comic or Volume: Volume Name; to show where the final Comic will go.
  
  ComicFile -> suggestionWidget off all ComicFiles
  I can re-use DetailPane, but I'll need to swap a new things out
  I'll only use title, comicfile so I don't need to complicate the creation process

## Volume Creation

  Currently I want Creation screens to be minimal so the update logic is far from the create logic. So-
    Title
    ComicFile-List?

## Page Editor

  Volume needs pageEditor as that's what Im gonna use (a variation) for organzing chapters.
  OR, I could be lazy and use listWidget drag & drop.
  
  Its also a good place to put coverImage + recalc pageMapping buttons

  There's a QRubberBand which should give me a box to compare stuff against. 
  I'm thinking a horizontal scrolling box with selectable widgets in a hlayout, then there's a toolbar saying N selected
  Or I can do list widget again and skip all that


## Menu
  The main menu needs a list of things to put there so I can put stuff in the lower corner.
  I needed to do this much earlier but Im dumb and haven't really thought about the order of stuff.

  Currently the formula is everything is a tab, not a sidebar like most things.
  There's no multiple split tabs, I see no reason to support that. 
    - ComicReader/Options/Database needs no interaction with anything else
    - You really gonna be reading 2 Readables side-by-side
    - Shelving/Library might want to drag & drop, but I can drag&drop to the sidebar. So the advantage is seeing stuff in the shelving, so you don't really need that.

  - Library (toggle)
  - Shelving (collapsable)
    - Add New
    - List... (of shelves)
    ** Cant Search the Shelves?
    * Also maybe split the auto/manual shelves
  - Database (object list) - list of all objects
  - Options
    - Add new monitoring folders here
    - Other stuff

  - Library
    - Sort Options (toggle) (random button can be here)
    - Open random
    - Change View


### Delete files
Current thoughts on this

  - Delete Comic, 
    This could happen cause I made a copy of the comic for some reason I no longer need. Note that the AUTO-IMPORT comic only occurs if the ComicFile is new to the system, so its not recreated. The ComicFile becomes abandoned.
  
  - Delete Comic + ComicFile.
    There's no reason to have this option since the ComicFile auto updates on read. 
    If the byteSize changes, a signal is thrown/flag to the Comic to say "Hey, the byteSize changed. Contents may be different." 
      * Btw when the heck do I throw that, the Comic isn't built yet.
    I think the comic shouldn't do anything automatically, since there are many ways the pages could change
      - No page change, only quality  -> Do nothing, clear flag
      - Pages added/removed           -> Move/Modify pageMapping
  
  - Delete Comic + ComicFile and File on disk. (and torrent)
    Usually I need this a lot due to duplicates. Hard removing the whole file involves both this and torrent program, which sort of sucks.

  - Delete Volume 
    Will need to specify if the Comics (and which) will also be deleted. Ok now there are too many layers of deletion; should I abstract that?
    Having a single deletion screen with checkboxes will be much better than these options.
    It will also help going upwards, I can show 'this file has X inherits' so that can be handled.

### Torrenting
  So reading torrent files is easy (also should multi-thread reading files imo), what to do with that info is not.
  First, I need to define which ComicFiles actually should be covered by torrents.
  Then there needs to be a tag/property that declares 3 states
    - Has torrent
    - Missing torrent
    - Torrent not needed
    * Torrent exists but file doesnt
  Then a script needs to run it in the background, not as startup as that's system blocking so that requires the Scripting module.

  I just don't think its that's necessary now that I can use qBittorent to regen torrents at will. Later I can verify torrent backup but I gotta think about stuff more.

  So Im thinking with the ComicFile visual list (like Readable Library but for ComicFile), I can add the flag for torrent setting with a different variable. Also lets me defer the torrent check until I need it, and I can create a new object that has nothing to the ComicFile too. 

### Index Editor
  This seems pretty important too for management. Seeing indexes & changing colours is really helpful too. I also want descriptions quickly so I can keep track of how I tag things- and how many things are tagged.

  This needs listView AND a collapsable editor.
  Grouping: Num + Color as collapsible header
    color range: here
  tagName (number) v
    color |   
    aliases:  (checkbox to replace or add all)
    desc textbox:

### Detail Pane / Page Editor
  Going to add a 2nd tab to this to make the Page Pane
  - Recalculate PageMapping
  - Set Cover Image
  - Re-order with Page Editor

# Big stuff

## Main focus right now
- Torrent handling so I can start to prune/delete older stuff (specially clean up my Download folder)

- Page Editor
- Index editor + scripting
- Shelving
- Layout size caching might speed things up further
- Custom TabBar
- Custom Resizer/Dragger for DetailPane


## big but low prio
- Readable Library Sort Options
  - Artist
  - Title
  - Release Date
  - Download Date

- ComicPanel Tags with tooltip for info
- Volume is nice for JDSeal and the "mormons in space" work, also futa club
- Shelves, UI and signal support* (Not yet, making a practical list first)
- Folder to zip should load a zip file (within the folder/) - not sure how to do this cleanly except in certain exceptions
- Make the StackedWidgets only keep the Pixmap as an option, resizing is rare and my memory is crying* (easily goes to 4GB RAM) (resize code)

## Done-ish
- 7za.exe is supported but only for deflate64 cases. I have no 7z in my library but 7Z+etc support is as easy as an extra if statement (plus more stuff to handle directoryList deferred)
- DB saving disabled until ingest is complete (auto-save still continues)
- Lots of startup improvements
- GIF review seems stable
- Rest in commit

# abroad thoughts
- Error needs to be thrown for certain warnings during PyInstaller for missing modules. Had a build without PyQT I needed to track down.
- Auto-save should not occur during the read phase of comics as it messes up the parsing of that folder*
- Maybe preload the thumbnail folder to get images into memory faster?
- Put VS build/run/debug into the git so I don't need to remake it per PC
- Add option to open page from details (I forgot if I meant individual page or a (goto page?) version )
- is it faster to scale pixmap or qimage? I feel I've tested this before. Or use a QPainter transform? (which could be GPU)
- Once again, while disabled (hidden) the add comicPanels runs much much faster. Might do that for stuff off-screen.
- the Ctrl+D shortcut breaks when clicking on DetailPane (reviewing this?? might be fixed)
- Need feedback on already used tags, maybe changing the colour used in the optionlist
- stuff is coloured even if its not been used/saved (should I also show removed tags before save?)

- On switching pages, make page blink if there's more image below the screen
- Formalize searchExp coloring (Also add support for lists/arrays)
  - Under searchBar, make a disambigation so I know what symbols are what and what the value is evaluating as, or if the prop is available
- searchExp != [] does not work correctly while = does
- Find a way to stop drawing other text cursor
- custom mouse cursor maybe?
- Seems like there's a race condition on loading images(GIFs in particular).
  - Thought is if the same page is targetted twice, the 1st load (now invalidated) can return 2nd and overwrite
- Add a "Open On Disk" to right-click/Detail Pane
- Review the Delete/Hide functionality
- Torrent flagging and thoughts


# Searching Notes
SearchExp is mostly done, need to add more tests
  I'm surprised it works so well, removing the YAML parser made it fast
  - Should have a search property for the len of sequences, but I need another operator for that.
    Also the only use-case is checking if artists has 0,1,2 artists
    Also I'd likely want a numerical comparison so something like *> ??
    Finally, dunno if my parser respects "" well
  - Doing [] == [] with strings is case-senstive, and again, set
  
  - Need better structure for chained SearchExp instead of List? Thinking a double-linked list imo, or something better.
  - Need to format the Term.Operator and other terms 
  - The formatting needs to react better to data-types, generic search and invalid searchExps.
  - Need an interrupt maybe?
  - Gotta fix/work with SuggestionWidget for testing the names and such

# MVP
So current MVP notes

Database should be solid, so I can start using tags and new updates won't invalidate the old schema.
  - Most stuff seems done here. I don't think there will major changes to the schema
  - IndexEditor is helpful for tag colour, but only useful with ComicPanel QPainter

I also would like to read every comic comfortably, that means fixing most of the page order/read bugs.
  - Page order seems very stable, but since mistakes can only be found with real data, hard to verify.
  - GIF support required*

Save location is going to be my old original HDD. Flashdrive will be a transfer device as handling write/read is not its job over a USB-A connection

### MVP Thoughts
- GIF Support
  - Need to rewrite the resize page logic for this
  - necessary for certain comics I'd like
  - also needs page re-order as gifs tend to not be sorted properly
  - Also needs speed control if possible

- Forgot about the deflate64 bug.
  - Prob switch backend to 7za flat
  - Also do some performance testing for individual zip vs single file
- Config: Unload images when pre-fetch is on. It costs too much memory (Im regularly at 3GB for opening like 10 comics) and you rarely go backwards.

- Search Parser
  - For organization, I want to say things like:
    - Show me untagged comics
    - Show me comics without artists, etc
  
  The search widget needs a hard look-over, but this also hooks into->

- Shelving
  - This is basically the search parser ran over the Readables. It needs a lot of structure:
  - When a readable is added, evaluate it by the shelving
  - When a readable is edited, remove it from its shelves and re-evaluate (I need ordered set*) as if it was a new readable*


## Optional
- Index Editor
  - Makes it easy to correct misspelled stuff
  - Need 2 for schema:
    - Info: short description of the index. Mostly for tags
    - Alias: Other names that count as this index. Still considering how this will work in general
    - Color: If not default colour, what color is this tag

- Page Sorting 
  - Need good UI sort, draw this out
  - Handle hiding pages and moving selection of pages in order (zooming)
  - Load thumbnails for all images
  - Changing cover image should be done here as well

- Library Sorting
  - Since I have direct layout access, sorting is kinda easy. just need icons for it.
  - And a place to place the widget. Thinking it might be the 

- DetailPane
  - styling
  - dragging (can be reused for other stuff)

- ctrl+up/down switches between DetailPane fields for easier moving
  - Convience function
  - If there's no suggest widget, emit a next signal?

- Momentum scroll
  - Makes it look nice

- Different ComicPanel forms
  - Good for the big 800+ big library

- Torrent parsing
  - Now that the database is stable, loading torrents into it is pretty beneficial.
  - Now I'm better at programming, easy to parse the string and pick out stuff I want without huge regex parsing
  - Do need the comicPanel view first though

- Maybe a ComicFile Viewer to create new Comics from, though I can do that manually
- Set some comics as hidden
  - Allow deletion of comics + comicfile so they can be re-imported
  - Monitor the actual folders so I can track changes
- Options Tab to change stuff during usage

- Scripting
  I need to sketch this UI. Also the how to handle stuff that's not on the main thread?
  - For DB organization, I want to run check programs. 
  - Need a sort of Interface that reports the status of threads
    - This will enhance feedback of the script. Will also help understanding startup
    - This requires a high-level object to contain, order & schedule all threads. As there needs to be a single constant reference for this.
    - Currently thinking it like this:
      - Number of steps with names & percentage.
      - A signal that updates the UI with the progress of a thread/step
      - completetion signal

## Working bugs

- Fix the 0 index start bug
  - Review the suggestWidget optionList/colorList stuff
    Cause optList is only updated on focus (which makes sense but not on refresh)
    the optionList is never updated from zero and parent has values but child does not
    Fixed by forcing putting a check that forces the indexList to update if the widget has focus, so there's no desync. Shifted some functions around there too.
  
  - Round 2 cause it was still there. Turns out when I edit text, that triggered the text_change which captured the suggestWidget, so every widget HAD the suggestWidget which is really dumb. Now I just check for focus, but likely I need to prevent textChange for that setter in the future.

- fix the dirty set thing
  - caused the dirtyFlag never being updated since the read-only text os never changed. Fixed by making the code manually check when the set is empty

- cursor issue
  - fixed the cursor timer, based on time rather than paint events
    completely disabled the original cursor (thank god) so dont gotta deal with that now

- When pasting text into the index, it crashes
  - I haven't been able to reproduce this, might be 0-index related?

- If the program is closed while AUTO_IMPORT Comics are being generated, this will cause the CF > Comics, and those CF files are never re-imported.

# OTHER

- Tag Color is now a simple string hash thats consistent
  - Sometimes suggestWidget color isnt accurate, dunno why

- Parsing is being super dumb right now, need to put it in testing right now
  - Tested this and its stable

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
