# Active thoughts

## Big Bugs to ensure Doujinsee is stable*
- When first tag is added to tag DB, the suggestWgt gets updated and triggered despite the box being empty = (check but likely had to do with )
- Stop Iteration- IndexList was dirty despite not having any changes, both remove/add was empty but unsure what the values where, probably empty-set = (temp check to prevent issues)
- Adding lock for widgetLock = complete

- Digit parse is not accurate. Letters > Digits and subscript/superscript gets picked up as digits that I don't want to parse. (Also who tf has ^2 in a page name, come on)


### Notes that I should put somewhere else
- When a library/shelf is being filtered, it should display an icon so I know the entire library isnt being shown. Similar effect with sorting

### MVP MVP MVP

- Implement comic details update sgl for comicPanel and ComicReader

quickly do the small panel mode?


### Future thoughts

- I should handle folder -> zip the same way folder/zip is handled, but it's so weird since I can't treat it as a generic flat directory like zip does.
  I should also test zip -> zip too to ensure that doesn't work.



ComicPanel should have 3 modes
1) the regular full panel mode
  - Added coloured tags using QPainter, brings up tooltip with tag list
    - I need to leave tags until I have IndexList + colors set so I can see them lol
  - Im still iffy about the rating so lets ignore that
  - 

2) Mini mode where a bit of the page is shown

3) List mode where its a table basically showing all stats

- I gotta write a function that arranges files with the same method as Windows Explorer, called a natural sort. Need it to be fast cause I'm sorting through like 50K strings

# MVP:

So I decided fuck it, we programming.
I need a better MVP explaination, ComicPanel took like 1 day to complete.

With my current layout, I can import comics in like 5 mins so I dont need too much. The organizational & sorting stuff can come later, right now it can just be a glorified ComicReader.

A lot of stuff is gonna be related to Options/Database as I think the comic details can be re-used. Well, depending on if I do the save thing properly.

Checklist:
  1. I need to be able to set the monitored folders and do it within the program. This lets me set what the program is viewing.
  2. I need to re-order pages. A lot of pages are not in alphabetical order.
  3. Set cover-page; optional but might be necessary
  4. 

Hm I need to think about it. Tomorrow then.

1) Where will the final library & database be stored?
2) What is the MVP to begin building the main program?

My primary goal will now be working towards building this MVP.
For 1) I think the flashdrive is the best spot. I'm probably gonna separate the seeded files from the flashdrive since I don't want to seed from the flashdrive.

Not a huge list honestly. Once this is done, I'll package the program and import my full database to it, so I can see all the errors. Then I'll continue with features but be able to update things as I go.

## Database
If the DB isnt stable, then it will be difficult to transfer labels after I've done it, although its much faster than ComicRack. So a focus is to have it mostly complete or have it able to recover old versions, which isnt too hard.

- Support editing & importing of all important properties.
  - This includes: tags, artists, groups, titles which I currently have.
- The directory* database was for other people, I can do with the root DB.
- Importing of ComicFile works well, should I make auto-import option?
- Move the indexing code out of DB_Manager for clarity reasons before it gets messy
- Options need to be ingested
- Need to be able to set directories to be monitored within the app.
- Need to formalize the data files and the thumbnail/data file location
- Need an updateReadable signal? to refresh certain properties

## Library
Would like shelves, although it's not necessary for MVP. With the search system, I'll get most of what I want.
Actually no, I need auto-shelves to sort things with no tags at least.

Would like to group panels by artist/tag but not MVP worthy.
- Clean up the Comic Panels & scroll speed.
- Add number of comics/etc to left-sidebar
- Fix searchExp to work in the searchWidget so I can search
- Fix tab header styling
- Allow mouse control close tab
- Drop down on the right side

## Other
- Fix the text cursor draw in widgets
- Fix transparent scrollbar for background (inherit)


## Readable / ComicReader
Wanna support stories, HTML/TXT. Probably excluding doc.
Should support Volumes, but not in MVP if too hard
- Open Details in here
- GIF support (since its "simple")


## Details
- Need page re-ordering

## Indexing
- tags need different/unique colours

## Scripting
- Need to at least
  - Pick out comics with no tags, or add an imported tag
  - Sort by folder



# TODO List:

- Library Layout
    Implement keyboard navigation?
    Implement middle-click scroll?

- Widget Tester
    Fix IndexTagColor so I can give hashes different colours
    Add the index color testing to this for viewing

- ComicPanel
    Properly show the image size as well as allow fixed sizes
    Pretty up the styling
      Title background/font
      Add the rating stuff

- Index Viewer Tab
    Shows all Indexes and the number of books in that index
    Different internal tabs for each indexBook?

- ComicReader
    Cleanup styling a bit
    Context menu to do stuff that I can't currently do mouse-only
    Support QMovie on GIFs
    Add DetailPane to this window
    Make it so the image cannot be a certain max size compared to the window
    Images are 1px too wide
    Need to sync details between different detailPanes

- Details Pane
    Compress titles/formatting a little
      - Push the buttons into a layout
    Implement drag button
      Find good place to put the thing (or flick to different corners*)
      Or make draggable over everything else
    Add separators/line breaks?
    Implement dirty flag to reset, also put in layout
    Maybe pin main buttons to fixed so its always visible
    Add page editor

- DB
  Need to write the DB in background to ensure that I dont lose data

- IndexEdit
    Copy/Paste functionality for the indexes*
    Make dynamic scaling for multiple lines in textEdit
    
    Add a test of the available tag colours in Widget Tester
    Need to separate out the logic for
      single line*
      index with suggestions
      index without suggestions (cause Enter don't work rn)

- IndexSearchWidget
    Start using the custom text/suggest widgets here

- Utils
  Consistent hash required

- Options - Have to track adding comicFiles & etc in scripts tab

# Bug list:
- When index is removed and box is empty, the dirty flag is not reset
- jpnTitle editing is not supported
- With Dinner between the Flower & the Pig pg 141.png, is compressed via deflate64 and requires either an external zip lib or a workaround.
- Mouse click in textedit sends cursor in the wrong position
- On blur, the cursor does not disappear (Qt cursor not mine)
- Bug when you resize ComicReader and switch pages, the curr page is not resized
- Sometimes when filtering, the library view disappears
- Thumbnails are not re-generated if the filename is saved but doesn't exist
- Thumbnails that are wide/square need more resolution or look low res
- some images are larger than the current limit of 150MB
- Disable the undo/redo cache when saves occur- also review that about read-only in general
- When importing from directory, new files are not added (visually) to GUI
- parseDoujinshi function is not properly parsed and misses both names & artists
- while resizing small comic - Error -3 invalid code size set?? 
    - On Nericurls, resize on last page and spam next page causes a transverse error**


## Current work (This para will get constantly updated)

Thinking about the coupling of comicDetails and the programming.
I can declare all the indexes using this references and they tie into the tag flag.
But I can't share the tag flag as the : is an invalid variable name.
So I can link the prop name to indexes- but whats the advantage in programmatically creating stuff. 
I need to do tag -> prop anyways. Lets see the use cause for prop-index outside the grouping stuff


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
