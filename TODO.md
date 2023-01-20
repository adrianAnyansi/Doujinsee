# Active thoughts

  **Library Management MVP**
  Volume is done-ish, Im gonna be testing (and making a backup) so I know its stable before moving forward. Fixed a lot of impl details so I'd like to clean things up. When that's stable, I'll move to Page Editor & Index Editor or etc.

## BIG BUG
The sizeHint for DetailPane is inconsistent 
  It was a silly spot to resize, need to review how that layout should work & react

Test Comic.comicFile == None 
  Make sure you cannot open Comics that have CF = None

When swapping tabs via the sidebar, the currentChanged is triggered despite the index not changing

When the deleteSgl is handled and closeTabSgl is thrown, it targets the tab currently open and not the tab in the background

Sometimes on slow page loading, the page load fails and is not picked up by the callback?? (hard to define)

## Active

In order to test Volume, I need: 
  GOTO: Just start loading the images as if I swapped to that page manually
  Volume.transfer: need a function that tells me if I swapped to a new Chapter.

  Allow ComicFile Editing and clearing. Gonna look into the in-place editing of certain widgets.
  Need to write the tab that lets you edit Virtual Comics, but that wants pageEditor sooo
  Gonna think bout it

  DB Viewer needs a sort, its painful to look for things
  CLEARLY show if a Comic has a missing /None comicFile
  Maybe write tests for the simple Volume/Comic/ComicFile generation

  For sanity, might set upper resize limit of 2000x2000 to the DB, people will literally scan to the depths of the earth and make huge goddamn uncompressed files

## TODO:
- ComicReader
  - Review page resizing
  - Review all
  - Add Volume to debug
- Page Editor & Volume expansion
  - Reset Mapping
  - Update Cover Image
  - Hide selection
  - Create comic/virtual comic from this
- Scripting
  - Simple smart tag function 
  - Dry-run
- Index Editor/Viewer
  - Edit colours
  - ComicPanel Display + Tooltip



## Optional
- Footer class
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
- Torrent tab
- Library sort
  - Release Date
  - Download Date
- Create virtual comic + comicReader if a file is dragged onto the program (or open from DB)


- Make the StackedWidgets only keep the Pixmap as an option, resizing is rare and my memory is crying* (easily goes to 4GB RAM) (resize code)


### Some Comic/Volume creation stuff
  
  Both folders & archive are folder formats. Obviously these can be nested and that causes issues cause 
  1) This makes the directoryList hard to retrieve
  2) This can be considered a Volume and I want to detect that

  Nested formats should be considered ComicFiles because all top-level folders should be considered a ComicFile. Because of the Volume paradigm, a single Comic or Volume can be built from any ComicFile if you should put multiple chapters in a single folder or even different Comics in a single folder.

  1) Explaining how to pull from Nested formats
    * In any case where the nested value is singular, i.e Folder -> 1 archive 
      Simply return the nested object as comicFile but use parent filepath*

    folder -> folder:   Already have a function that pulls all files from this
    archive -> folder:  Natively all files within the folder are considered top level
    
    folder -> archive:  Issue here is a comicfile designed for folders wants data from an archive which requires special functionality.
    archive -> archive: Need to unarchive each one and use the total combination

  2) Volume guessing

  For folder -> zip, I only have one case where there's a folder -> zip
  
  I'm done some tests to show that zips can be within zips (this seems unlikely however)


## Torrent checker

  I think I'd prob have a separate script for torrent <-> file comparison since its easier to do, and show it like a Git diff. I could add that to a tab but its just something I'd dont care to do since I need to identify both directories and I'm lazy.
  Could write a script that does the work and then displays it in terminal so I can clean up without needing to write a whole UI and stuff.
  TBF, I could just do a list Widget for both sides. I really don't care though, its a huge edge case.

# Volume is done

  The virtual comic vs real comic works perfectly. I can't move between the two, the current implementation is designed to only work to combine Comics but I'll be able to do more soon.
  I'm real happy with the solution, although I haven't figured out a clean way to break a ComicFile into multiple Comics/Virtual Comics. That prob needs its own UI.

  A lot of cleanup has put more CRUD in DB which should make it stable I hope.

## Volume/Comic Creation
  Using a dropdown bypasses a lot of stuff boring stuff (yay). And I programmed DetailPane to handle the Create case so I can have a virtual Volume/Comic and do anything I'd like with it. *Chef's kiss*
  DetailPane needs proper resizing & layout support though.

## Page Editor
  Both Volume and Comic need pageEditor/widget for organizing stuff.
  However this widget (to be good) needs more work than I want to do right now.

  QListWidget is convienent, but its also lacks
  1) rubberband support
  2) Ability to resize widgets (for comicList proper size*)
  3) A good reorder icon/drag feedback

  To explain how it'd work
  Volume:
    L->R layout, Widget width is based on pageCount
    Right-click to delete comic
  Comic:
    Reset pageMapping
    L->R layout, consistent size
    Colour gradient in order, unless page is hidden/disabled
    Right-click to label, disable, set cover image

  I'm thinking a horizontal scrolling box with selectable widgets in a hlayout, then there's a toolbar saying N selected

## Main Menu

  Icon-Text looks ugly, needs a UI pass.
  Currently the formula is everything is a tab, not a sidebar like most things.
  
  There's no multiple split tabs, I see no reason to support that. 
    - ComicReader/Options/Database needs no interaction with anything else
    - You really gonna be reading 2 Readables side-by-side
    - Shelving/Library might want to drag & drop, but I can drag&drop to the sidebar. So the advantage is seeing stuff in the shelving, so you don't really need that.

  - Library (toggle)
  - Shelving (collapsable)
    - List... (of shelves)
      Search shelves?
      Can drag drop to shelves
      * Also maybe split the auto/manual shelves
  - Database (object list) - list of all objects
  - Options
    - Add new monitoring folders here
    - Other stuff
  - Add New

  TabPanel for tab options
  - Library
    - Sort Options (toggle) (random button can be here) artist/
    - Open random
    - Change View


### Delete files

Current impl

- Delete ComicFile
    All above Comics get orphaned. Without a valid ComicFile, ComicReader should be closed automatically
- Delete ComicFile on Disk
    *Note you shouldn't be able to delete a ComicFile on disk without deleting the ComicFile object. Should look at this
    Same resolution as above, but the file is sent to trash using send2trash.
- Delete Comic
    Delete Comic from DB, and remove their indexes from the DB. 
    Haven't done the Volume resolution yet, damnit
      Should delete the volumeLink and remove it from the comicList
      Then prob make a pageMappingSgl and send that out so ComicReader can get it
- Delete Volume
    Delete Volume from DB and remove indexes
    Go through each comic and remove the volumeLink 


### Index Editor
  This seems pretty important too for management. Seeing indexes & changing colours is really helpful too. I also want descriptions quickly so I can keep track of how I tag things- and how many things are tagged.

  This needs listView AND a collapsable editor.
  Grouping: Num + Color as collapsible header
    color range: here
  tagName (number) v
    color |   
    aliases:  (checkbox to replace or add all)
    desc textbox:




# abroad thoughts

- Maybe preload the thumbnail folder to get images into memory faster?
- is it faster to scale pixmap or qimage? I feel I've tested this before. Or use a QPainter transform? (which could be GPU)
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


## Optional

- Momentum scroll
  - Makes it look nice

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
- Save open tabs on exit

## Working bugs

- cursor issue
  - fixed the cursor timer, based on time rather than paint events
    completely disabled the original cursor (thank god) so dont gotta deal with that now

### Notes that I should put somewhere else
- When a library/shelf is being filtered, it should display an icon so I know the entire library isnt being shown. Similar effect with sorting


# Options

  Will think more about what's supposed to be in here, I'm tired tho

## Library
Shelving will be nice, but searchExp needs to be expanded quite a bit.
I need to develop and sketch out the left side bar to fit all this stuff.

Grouping isn't something I use a lot, but it's helpful.

Would like to group panels by artist/tag but not MVP worthy.
- Implement middle-click scroll?

## Other/Widgets
- Copy/Paste functionality for the indexes*

## Readable / ComicReader
Wanna support stories, HTML/TXT. Probably excluding doc.

## Details
- Need page re-ordering
- Implement drag button
    Find good place to put the thing (or flick to different corners*)
    Or make draggable over everything else
- Add page editor

# Scripting
- Need to at least
  - Pick out comics with no tags, or add an imported tag
  - Sort by folder  

# Database
If the DB isnt stable, then it will be difficult to transfer labels after I've done it, although its much faster than ComicRack. So a focus is to have it mostly complete or have it able to recover old versions, which isnt too hard.

- Directory database seems like it should just be a copy of root database with restrictions to the comics written.

## Indexing
- tags need different/unique colours

# FuzzyMatch implementation Notes

Moved my notes over here. I don't plan on testing anymore significant improvements until 

### Some General Non-Performance Improvements
---
- Because it starts to search from the beginning of the word as an anchor, it does not best match a case like: `wordbreak` = `break word`. It will only match word, and maybe break if its close enough to the anchor.
Thought is check per letter while ruling out letters that have been visited.

- It will sometimes prioritize small words over larger ones: i.e matching and/was/or over other matches. Might increase the adjacency match bonus to account of this, already did but gotta monitor

- Re-use letter adjacency and remove duplicate word overlaps. If I know a word is a duplicate, I can cut down both letter checking & set overlap by about x3 (depending on number of matches)

|Scoring:| |
-- | -
Matched Letter|      +3
Matched Leading Letter| +6
Unmatched Letter|    -1
Adjacency letter bonus| +4
Word match bonus| +10
<!-- Unmatched Leading Letter| -3 -->

> Im keeping my notes while I was working on this cause this took like 3 weeks jfc

### Some hard implementation notes
----
System breaks query_str into list/array of words of letters
Breaks target/search into letter -> idx map.
Using the start of the letter as the anchor, it searches locally for the best recursive match and returns that.
Then it combines the possible word matches and picks the highest score that has no overlap.
Currently on my machine it takes around 0.030s for ~20 titles with 4 queries. Dunno if its better than the recursive JS one but its great so far.


Optimizations thoughts
---- 
- Binary representation: Treating the matchStrs as binary should speed up a lot. Recursive updates become int-copy+addition instead of list duplication, overlap becomes a single bitwise-and, I expect maybe 30-40% increase. But need to write a class to handle all that.

- Word based scoring system will reduce how much gets looked at the edges of the recursive breadth search. Could be 10-20%+

- Combinations currently generate every possible N combination, then from that generate every 2 combination (if score is higher) which is a lot of memory+time. Currently testing a generator that will heap sort the combinations in order. Will still have to do 2combination but I could do a nested-for instead.

- Caching. Current worst case is multiple 1 letter words which gets evaluated separately. Naive caching on the recursive-word will get rid of duplicates, but I believe the combination gains are the issue.
  - Also caching the target_str breakdown, hard to measure the gain of this but when doing multiple searches from library then its useful.
  
- Not relying on first letter so much. Need a different paradigm that can pick up slight mispellings and handle a word broken across multiple words.

- Might change the limit ranges to not include center

Optimization Notes
----

#### 02/10/22
---
Notes: Gains can be made from  
from 0.222 fuzzyWordRestricted  
0.0566 mergeMatchTuples, binary will make this 1 operation, would eliminate this but changing tuple to int is very complicated, might make an object  
0.0517 generate2Combinations making a generator will make this much much faster and less memory, I would guess perhaps x2 or x3  
0.0517 scoring the fuzzyString with a retrictive positive format will make this faster by x2  

#### 10/10/22  
---
Added the comb generator, small time improvements but mostly made the worst case scenario runnable thanks to early-outs  
overlap is only 5% of the runtime now  
gen2comb is 10%  
most time is in subWordScore, scoring (even the early-outs)

*I thought of a new optimization during overlap code  
Apparently this is a set-packing problem but a subset problem.  
If Im combining 5 words, I do (N-1)! combinations of 2, or merge everything in (N-1)  
But I can backtrack and detect which elements overlapped ONLY CAUSE my data is discrete.

Say 1,2,3,4 get merged but when adding 4, I detect overlap. I know 4 & N is an overlap. I also know by stopping early which index triggered the overlap. So I can search the other matchLists @ index I, which detects the overlap and returns which indexes caused it.  
However Im not gonna chase more optimizations as I have other work to do.

#### 11/10/22
*Implemented a clamped score function, but cause score is already in the ns, it had no benefit.

*From the worst case "n n n n n n", the number of overlaps tested ballons to ~100K due to so many overlaps needing testing. Alot of these failures are just perfect matches which can be pruned from the system premptively.  
But a match can show in 2 words without the words being equal, so I cant remove it

#### 12/10/22
With a prelim linearMerge and the frozenset handling the perfect overlap situation, this actually handles the worst case scenario excellently. There are more improvements but I want to finish SuggestionWidget first before drowning time into that.  
1) Comb gen should return smaller combinations natively to remove the need for the worstCase. Because it cant overlap, (A, NULL) = (A) and it makes everything faster.  
2) Create a second cache with generated fzsets. Instead of creating every subset comb, search the 2ndCache to get the largest value. This prevents empty iteration for overlapValues.  
3) On true float up, do the same combination stuff as remainderset  

#### 15/10/22
I think linearMerge works pretty well as far as I can tell. Its gotten to complex to simply keep in my head anymore. The alphabet case is very fast (mostly cause of no overlap and an early out). But using a high comb & 1 overlap can cause a huge number of combinations and cache checks. This can be negated by only comparing words that have similar letters. HOWEVER I'm chasing this way too much. Going back to the index stuff.  

#### 06/11/22
Just a thought while brainstorming stuff. Python sets are actually hash tables, so insert/delete is O(1) optimally. So I can create sparse array's in this way by just adding indexes to a single set. This might be faster since overlap is no longer based on the full word overlap.

#### 07/11/22
Did some testing and then some more testing after I made the dumb error of doing set unions to find sparse is actually comparable to binOverlap which is nuts. Thats an easy win although I'd need to make a lot of internal changes.

Another thought I had was the word overlap pre-check, but expanded to a letter pre-check. I can just take the smaller sparseSet and check.  
So it requires a data-type where letter:set notation exists.

I don't think the word isolation check is helpful since vowels exist, it works best in a scenario where there are multiple non overlap words with some overlap words. Since I only write 1-5 words at a time and vowels exist, I dont think its worth.

I actually think this sparseSet will be extremely helpful, but the worst case scenarios are so unlikely that I don't think working on them is worth.

Instead I want to do 2 things. 
- 1. Do the conversion to sparseSets
- 2. On the search, the rScore should quit when 3 letters are not matched. This prevents when its a very long input strings matching everything.
- 3. You should be able to input a minimum score to quit out if it doesn't match, so the program doesn't search 300 strings when only 30 are close.

Also score notes:
small letter counts have higher scores than better matches in long matches cause the decrease is more than the increase. I think a general doubling of match rewards will resolve this. Or give words a bigger disadvantage for not matching letters in the query.




# Bug list:
- On blur, the cursor does not disappear (Qt cursor not mine)
- Bug when you resize ComicReader and switch pages, the curr page is not resized
- Disable the undo/redo cache when saves occur- also review that about read-only in general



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
