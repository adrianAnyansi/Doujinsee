# Work for today

  Partial searchExp to be properly tested and handled
    Note: I'm delaying this- I need more thinking on how to return the updated typeHint; and if I want to do that during Eval. Also what should be highlighted for what kind of error, whether invalid should be False/True, how to return invalid errors & etc. 

  FuzzyMatch score fixing & refactor

  Fuzzy needs to bias word matching based on length of word not generic
  
  Start working on QuickTag

  Formalize Volume and virtual Comics/chapters within it

# Active thoughts

  Did a lot of hacky stuff that I might end up removing which sucks. The parser was something I had to cut losses on.
  Now I'm mostly done with SearchExp (yes the whole rewrite was just so I could do title # str and search quickly, but I got excited)

  After FuzzyMatch, go to 0.1.5

  I want to sidetrack and finish FuzzyMatch scoring, because its a requirement for QuickTag.

  PC transition is almost done, it wasn't stable so I lost so much time but I think it's fine now. *crosses fingers*

  SearchExp still needs some final fixes:
    Properly define the cases and add testcases for all
    Figure out a better solution for len checks
    See if the parser should be thrown away, is there any case where it's useful

  Smooth scrolling logic needs to work on AutoRepeater somehow, build functions for it, add QTimer, etc.

  Add new colours to the cover image overlay:
    delete = red diagonal line

  Make the search bar more noticeable and on the left side (dark out the bottom)
    Also auto-hide when unfocused, since I cant fix the cursor? Or just change the background

  Found a new bug- inputting _ in a SuggestWidget crashed the program
    Need to make it so certain crashes do not get propogated upwards to the main window
  
  Fix bug with suggestwidget colouring
    Hide/consume already used tags, or change their colouring

  Also, start making auto-backups of the DB. I'm going to have issues eventually.
  
  Need more weight on sequential letter matches, see #Fuzzy Search Thoughts

  Quick Tag sounds really good right now
    auto focus
    text + Enter = add tag
    -text + Enter = remove tag
    group tags by type based on user settings

  Currently quickLoad cuts my main DB from 33s startup to about 9s
    The library is practically unusable without the full list anyways so its on by default now


# BIG BUG LIST

- PageRemap needs logging so I know the input+output
  - 01.jpg should be before 1.5.jpg (why do people do dumb naming schemes aaaa)
  - re-running pageMap does not update the pageCount until reload
    - Also make sure pagemapping does all the proper rewrites when changing pagemapping

- Thumbnail
  - If a thumbnail is being generated, the comicFile is not checked
  - PNG & thumbnail settings are not used from the config

- If renaming a page within a ComicFile, a crash occurs possibly due to the fileDirectoryList not being updated with proper info?
(note: zip file info might be saved & not updated)
[2023-08-03 18:52:40,393] [CRITICAL ]::__main__@791              > Traceback (most recent call last):
  File "ui\ShelfModule.py", line 904, in <lambda>
  File "ui\ShelfModule.py", line 901, in refreshPageMapping
  File "data\ReadableModule.py", line 525, in setCoverThumbnail
  File "data\ReadableModule.py", line 453, in getPage
  File "data\ComicFileSystem.py", line 199, in getPage
  File "data\ComicFileSystem.py", line 246, in loadPageToCache
  File "data\ComicFileSystem.py", line 512, in loadPage
  File "zipfile.py", line 1464, in read
  File "zipfile.py", line 1545, in open
zipfile.BadZipFile: File name in directory '01.jpg' and header b'Judi01.png' differ.

- Copying rich-text from a textEdit to itself will still paste as rich-text on the 1st attempt.
  - FIXED?

- DetailPane sizing should be looked at. Need to review that code and how to get a native response.
- When swapping tabs via the sidebar, the currentChanged is triggered despite the index not changing

- When the deleteSgl is handled and closeTabSgl is thrown, it targets the tab currently open and not the tab in the background
  - FIXED?

- Sometimes on slow page loading, the page load fails and is not picked up by the callback?? (hard to define)
- On blur, the cursor does not disappear (Qt cursor not mine)
- Bug when you resize ComicReader and switch pages, the curr page is not resized
- Disable the undo/redo cache when saves occur- also review that about read-only in general
- TODO: Bug where the detailPane in ComicReader cannot be opened with the Ctrl+D shortcut. Not sure what causes this
  - FIXED? I made a new action to cover this, hasn't reoccurred
- When shrunk, the detailPane does not expand when a large amount of tags are written.


# TODO List

## TODO:
--------------
- Page Editor & Volume expansion
  - Update Cover Image
  - Hide selection
  - Create comic/virtual comic from this
  - Edit comic/virtual comic
  - Add/Change ComicFile (should have disclaimer)
- Scripting
  - Simple smart tag function
  - Dry-run
- Index Editor/Viewer
  - Edit colours in the system (+ external file for program settings)
  - ComicPanel Display + Tooltip

- Tag Window
  - Separate tag window for comics to make typing new ones easier
  - change colours for tags so its easier to differentiate

## Optional
--------------
- Details
  - Add more stuff for volume/pages etc
- Footer class refactor
- Layout optimization?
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
  - better syntax highlighting
  - Formalize searchExp coloring (Also add support for lists/arrays)
  - Under searchBar, make a disambigation so I know what symbols are what and what the value is evaluating as, or if the prop is available
  - searchExp != [] does not work correctly while = does

- Library sort
  - Release Date
  - Download Date
- Create virtual comic + comicReader if a file is dragged onto the program (or open from DB)
- Automatically track monitored folder
- When a library/shelf is being filtered, it should display an icon so I know the entire library isnt being shown. Similar effect with sorting
- Make the StackedWidgets keep the max Pixmap as an option, resizing is rare and my memory is crying* (easily goes to 4GB RAM) (resize code)
    - Make the whole ComicReader capable of handling QPixmaps for testing
  - is it faster to scale pixmap or qimage? I feel I've tested this before. Or use a QPainter transform? (which could be GPU)

- Need feedback on already used tags, maybe changing the colour used in the optionlist
- Stuff is coloured even if its not been used/saved (should I also show removed tags before save?)

- On switching pages, make page blink if there's more image below the screen
- custom mouse cursor maybe?
- Add a "Open On Disk" to right-click/Detail Pane
- Sorting by file-size in Database Viewer



# Long Thoughts
--------------

## Rewriting the SearchExp parser.
- SearchChain should have a partial complete so user-input/shelf can use it independently.
  It also needs a partialValid for testing.
- Simplify Eval
  - Make the type/list/value combined so I'm not juggling variables
  - Make internal evaluation based on OPERATOR -> TYPES where approriate (much cleaner due to number of edge_cases)
- Allow partial match in EvalChain
  - Make it so chains can reduce to valid partials if asked
- Upgrade typeHint
  - I think it will have to be 2 pass, since the input-string =/= SearchExp, and I can't eval the SearchExp before it's built
  - But I will be making new objects for the pass that hold the color type
    Also makes sense to create a linked list like SearchChain so I can do easy replacement, or do list insert
    - Then during the eval pass, I can make edits and show errors or ignored text
      I might be easier to change return types so the Eval function doesn't have to do object matching
      And the typeHint will directly link to text so I can make proper updates.
    Type:
      Don't do value color until 2nd pass
      Color . , [] () independently
      Color errors in red
      If an object is invalid, red error
      If a searchExp or op is invalid, gray (ignored)
          
    Fixed bug with != (but it assumes every != is valid*) (double check this)
    
    seq = [n1, n2] is ordered, instead of unordered
    seq # [n] doesn't seem to work at all
    seq #= [n] works for both of the above (unintentional)

    str # str2 doesn't work (really useful for titles)
    CONSIDER: Something for doing partial matches in lists

    neither quotes/brackets are handled right now

    partial match and handling

## FuzzyMatch Thoughts

  So now that I've improved SearchExp (in the other branch), I've been putting some thought into making some changes to FuzzyMatch Scoring.
  See it has an issue where it takes two words; say "delete" and "deals" (not good examples); and when it matches "del" it says delete == deals or deals > delete because deals has less penalty from missed letters and input_string order is ignored during scoring.

  So the improvement is:
    1. Letter finding that penalizes jumps & misordering
      (but it would need to do this while also keeping order after merging, meaning I cant do 2 without having an ordered list)
      
      I thought of a possible solution- have a penalty based on the last known position of the last letter. Then use that int as an offset to the final score. Also I might cache the scoring, but that has gone bad before so...

    2. Transition to binary overlap and stop using sets/tuples until return the textHint values
 
Thats a lot of work when I haven't even solved the Volume issue (or know how to), so its on the backburner at this time. 
I need to think about the functions I want PageEditor to do and then draw out the UI for it so I know how it's going to fit into DetailPane and etc.

## General - Library Management Backlog for 1.0.0
  - Database control for volume is probably un-tested, I should go back to that.
  - Index Editor is sort-of hard-coded in, and it's really not as necessary as I thought. I like the [untagged] definition but it needs Scripting.

## Nested folders
  
  Both folders & archive are folder formats. Obviously these can be nested and that causes issues cause 
  1. This makes the directoryList hard to retrieve
  2. This can be considered a Volume and I want to detect that

  Nested formats should be considered ComicFiles because all top-level folders should be considered a ComicFile. Because of the Volume paradigm, a single Comic or Volume can be built from any ComicFile if you should put multiple chapters in a single folder or even different Comics in a single folder.

  [x] Folder -> Folder
  [ ] Folder -> Zip
  [x] Zip -> Folder
  [ ] Zip -> Zip

  For folder -> zip, I only have one case where there's a folder -> zip
    And Im gonna replace that file
  No Zip -> Zip examples
  
  So no plans on working on this right now


# Volume is (not) done*

  So volume is nearly done. I'm worried about adding it to the main database because DB corruption would be terrible. And I don't want to have some hidden error since Volume is underused.
  But virtual comic seems fine; its not a hard solution. But I'm going to test the hell out of it first. I already missed a bug with volumeLink so I'm not going to transition until its done.

## What's needed?

  Page Editor : I need to be able to re-order stuff. Though its a very rare use-case. Its also helpful for regular Comics who are broken.
  Comic Editor : I already have this, simple ordering of Comics. But I need to be able to add Virtual Comics in here.
                  And to be able to add virtual comics, that needs a nested window or something of that sort.

  ComicMapping -> Chapters -> PageMapping [disable-reorder]
    Thoughts: I want the underlying code to follow the Comic/Virtual Comic.
    Ignore Comics overlapping, that just means your organization is terrible.
    This means once I have the Comics in order, I have a pageMapping of all the above. Since the Comics must be well formed, I assume this mapping is.
    Then, I can choose the Chapters automatically by each virtual Comic, cause the Comic counts as a sorted page. Then if I need to skip things for the Comics ONLY (like covers or credits) I can. That can be optional though.
    So making Chapters -> Virtual Comics.

## Virtual Comics
  Need to cover more edge cases.
  How do I flag a VComic to inherit the Volume text? Maybe automatically on creation + button. That way its clean from Volume -> Comic as an overwrite.

  Should Volume inherit data from its children? Well updating a volumeLink comic will have to chain upwards.
  I forgot if Volume has independent tags or not, I think it should?
    but didnt I want to do minus tags? So a volume doesn't over-tag itself-
    thinking about this
  But not independent artists/groups since that's declared by the Comic.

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
  4) Deletion

  To explain how it'd work
  Volume:
    L->R layout, Widget height* (width) is based on pageCount
    Right-click/Delete to delete comic
    Double click switches tab
    DragnDrop order
  Comic:
    Reset pageMapping
    L->R layout, consistent size
    Colour gradient in order, unless page is hidden/disabled
    Right-click to label, disable, set cover image
    star above cover image (if set)

  virtual comic conversion flag also needs to be set, separate from the logic of deleting a comic (just convert the comic before deletion)

  I'm thinking a horizontal scrolling box with selectable widgets in a hlayout, then there's a toolbar saying N selected

  Drag & Drop API to move them using a big indicator

## Virtual Volume Comic - Creation
    From here, can pick a ComicFile which then goes into the Page Editor
    Can make a selection, and then set that as a virtual comic
      A list is shown below, same delete strat
      No overlaps permitted
      Different colours for each
    
    Exit closes the widget
    Save creates a new Volume using those virtual Comics and opens the DetailPane for that
  
  This is a bottom-up editor instead of a top-down, I can skip this as long as I dont care about chapters in certain comics

## Auto-Volume Creator
  See the nested notes but basically
  Looking at the directory can infer a Volume so I writing thoughts here.
  
  1. If nested folders/archives exist, 
    Make into virtual comics with folder name = parsed title
  2. If pages > 5 have different prefixes,
    Prefix = virtual comic name
  
  Don't do automatically, instead make a dialog for the user.
  Also user can choose which Comics should be virtual or not

  Since this requires a lot of inferrence based on directoryList, I'm very much not doing it right now.





# Main Menu
---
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


# Index Editor
  This seems pretty important too for management. Seeing indexes & changing colours is really helpful too. I also want descriptions quickly so I can keep track of how I tag things- and how many things are tagged.

  This needs listView AND a collapsable editor.
  Grouping: Num + Color as collapsible header
    color range: here
  tagName (number) v
    color |   
    aliases:  (checkbox to replace or add all)
    desc textbox:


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



# Scripting
Will put way more notes here

- Need to at least
  - Pick out comics with no tags, or add an imported tag
  - Sort by folder  

I need to sketch this UI. Also the how to handle stuff that's not on the main thread?
  - For DB organization, I want to run check programs. 
  - Need a sort of Interface that reports the status of threads
    - This will enhance feedback of the script. Will also help understanding startup
    - This requires a high-level object to contain, order & schedule all threads. As there needs to be a single constant reference for this.
    - Currently thinking it like this:
      - Number of steps with names & percentage.
      - A signal that updates the UI with the progress of a thread/step
      - completetion signal



# FuzzyMatch implementation Notes

Moved my notes over here. I don't plan on testing anymore significant improvements until I need them.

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

#### 26/06/23
Noting some changes I did previously to writing today (16/08/23)
This was mostly a refactor with some tweaks as I was trying to debug some irritations I had with the FuzzyMatch logic.
Changed lookback amount, moved some functions around to group scoring/sorting/etc, also marked old functions as deprecated.

The core issue I found is that generally, certain situations will occur a better result in a smaller word because the order doesn't matter.
Obviously this is an issue, but my current code doesn't care about word order, only final location. 
It's also pretty hard to contain that information when the recursive function is spitting out 3 different sets and has 18 arguments.

I've shelved that idea for now, but obviously if I go back and start doing this, I will need to make an object that contains both binary representation for overlap and array representation for coloring and order.
Then the scoring function needs to take that object as well. That's a big order that I'm going to shelf for now.





# The Big List
This is where all the features go to. None get removed so I can see progress

## Startup
- [x] Threaded startup
  - [x] basic threading
  - [x] Optimize startup thread (GUI freezes when multiple updates go in a row)
  - [x] Swap to QRunnable/ThreadPool to be more flexible
  - [x] Load all directories in order (parallel later maybe?)
  - [x] Comics load into the main Library
- [x] Read from file database* for fast load
- [x] Settings are read/written from a config file
- [ ] Settings to remember last opened tabs
- [ ] Put default location in AppData?


## UI
-----
### Overall/Main Window
- [-] Styling for the whole app
- [ ] Remove or style window header
      - This seems hard, the benefits aren't much to just not have the white header
- [ ] Move status bar to new class
  - [x] Update the status by adding to the text unless a clear comes in.
  - [-] Generic slot for updating statusBar from anywhere
  - [ ] Formalize the fields into the global_ref_obj
- [ ] Move tabPanel into global_ref
- [ ] Formalize global pageLoad code

#### Left Sidebar (Activity)
- [x] Library icon should switch to Library tab
- [x] Move to own class
- [-] Better icons & labels on left sidebar
- [ ] Shelves (List) Lists
  - [x] Create collapsable list widget
  - [ ] Add line spacer for smart shelves
- [ ] Add New dropdown
  - [/] Add Volume
  - [ ] Add from ComicFile
  - [ ] Add Shelf
- [ ] Style total comics/open comics from library better

#### CenterTabWidget (Stuff around the Tab, not tab itself)
  <sub>Prob swap to custom tab + stack widget so I can scroll the tabs without moving stuff</sub>

- [x] Display comicReader
- [x] Use 1,2 to cycle tabs
- [ ] Tabbar tweaks
  - [ ] Put button on right to show all opened comics in a dropdown
  - [x] Hovering over the tab should show the picture (Opera stuff)
  - [ ] Right-click on TabBar for context menu
  - [ ] Tab icons
  - [ ] Close icon shows when tab selected
- [x] Home tab should not be closeable?
  - It can be hidden but not closed.
- [-] Drag & Drop tab order
- [ ] Move mainTabBar into global_ref
- [ ] Consider if centerTab logic can be its own class
- [x] Tooltip
  - [ ] Recreate tooltip when switching pages

#### TabPanel
  - [x] Move to own class
  - [ ] Library/Shelf panel
    - [x] Add sort options
      - [x] Title
      - [ ] Artist
      - [ ] Date
    - [x] Total comics num
    - [x] Random button
    - [x] Shuffle

### Library
- [x] Move to its own class
- [x] Search bar (pin this either at left toolbar or below tab bar)
- [x] Layout/view
  - [x] Grid Layout
  - [x] Create Flow Layout (height determined automatically, width is per image based)  
      <sub>Layout dynamically based on image width, height is fixed based on icons</sub>
    - [x] Flow Layout should space contents depending on panels
    - [x] Widget should fit height but scale dynamically with width
    - [ ] Animated locations for filter/sorting
  - [ ] List View
- [ ] Drag and Drop into shelving
- [ ] Keyboard selection for comics (key/mouse input)
- [ ] Shelving support
  - [x] Add filter to class
- [x] Dynamically load comics as they're created
  - [x] Comic queue
  - [ ] Disable queue for quicker UI load
- [x] Change UI buttons
  - [x] Sort
  - [ ] View
- [x] Detail Pane
- [ ] Deletion
- [ ] Toggle options for Volume/Virtual
- [ ] PgUp/PgDown to scroll to end

### Scripting
- [ ] Make script icon and tab (class)
- [ ] Make script to generate comics based on unlinked comicFiles
- [ ] Make thumbnails based on current comics
- [ ] Generate titles/artists based on filename
- [ ] Make it able to read from file

### ComicPanel
- [x] Generate sizes
  - [x] Med Icon size
  - [ ] Small Icon
- [x] Show scaled image
- [x] Scale horizontal images to width
- [x] Show comic details
  - [ ] Show tags / tag colours
    - [ ] Tag tooltip
  - [ ] Show rating
  - [x] Add title
  - [x] Artist
- [x] Double-click opens Readable
- [x] Middle click opens without switching
- [x] Right-click should open Details sidebar/other
- [ ] Right-click show menu
  - [ ] Detail option
  - [ ] Delete Readable
- [x] Generate thumbnail when loaded

### ComicReader
- [ ] Support
  - [x] Images
  - [x] GIFS
  - [ ] Documents
  - [ ] Movies?
- [ ] Show GIF progress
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
- [x] If resized vertically, scrollbar does not adapt to internal container
      - I forgot why I wrote this. Resizing doesn't affect the current sizing
- [x] Unload all pages when tab is closed
- [x] Review all the resize/image coding
- [x] Can I center horizontal images?
- [ ] Throw a page/count on the status/left sidebar 
- [ ] On first move, add to readHistory and truncate

### DetailsPane
- [x] Add comic book details in form
    - [x] Editable fields
    - [ ] Drag button 
- [ ] Add page editor/viewer
  - [ ] Drag and drop for page title
- [ ] Add volume links
- [x] Volume comicList Editor
  - [ ] Extra panels for comicList
- [x] Swap between textfields with shortcut (PgUp/PgDown)

### DatabaseView
- [x] ComicFile
  - [x] Deletion support
- [x] Comic List
  - [x] Deletion support
- [ ] Volume List
  - [ ] Deletion support
- [ ] Torrent diff
  - [ ] Torrent Deletion support
  - [ ] Button to calculate value
- [ ] All item sort (with searchWidget?)

### Widgets
- [x] SettingsProperty
- [x] CustomTextEdit
- [x] SearchWidget
- [x] Transparent Scrollbar
  - [x] Custom styling

## Database & data stuff
----
- [x] Root database
  - [x] Read
  - [x] Write
- [x] Ingest comicFiles from directory

- [x] ComicFile CD
- [x] Comic CRUD
  - [x] Add to index
  - [x] CF retrieval creation
  - [x] Update property
- [x] Volume CRUD
  - [ ] Virtual comic convert
  - [x] Comic retrieval creation
  - [x] Update property

- [x] Auto-save
  - [x] auto-save signal
  - [x] queue

- [ ] Add readable to shelf
- [x] Search
  - [x] Create objects for tracking parsing
  - [x] Create simple parser

- [x] Build connected graph of DB_objs

### ComicFile
- [x] Archive support
  - [x] 7z
  - [x] zip
  - [x] rar
    - [x] using unrar.exe and rarfile
- [x] Folder support
- [ ] Nested support
  - [x] Folder -> Folder
  - [ ] Archive -> Archive
  - [x] Archive -> Folder
  - [ ] Folder -> Archive
- [ ] Document support
- [x] Movie support for gifs
- [x] formalize loadPage, loadPageNum & getPage differences
- [x] Write ComicData object (for data outside file)
- [x] toJSON serial + deserialize
  

### Readable
- [x] Readable
  - [x] Readable generics
  - [x] Readable ID_Type enum
  - [x] change Signals
  - [x] JSON serialization
  - [x] SearchExp matcher
  - [x] mapPage/mapComicFile
  - [x] loadPage/getPage
- [x] Details
  - [x] IndexSets & etc
- [x] Comic
  - [x] pageMapping
  - [x] orphaned prop
  - [x] generate/save cover thumbnail
  - [x] JSON serialization
- [x] Volume
  - [x] comicList set/get
  - [x] comicReader helper funcs
  - [x] JSON serialization



## Options & AppSettings
- [ ] Change monitored folders
- [ ] Torrent options
- [ ] Change prefetch amount
- [ ] Change Bool
  - [ ] Auto save
  - [ ] auto import
  - [ ] write db
  - [ ] read db
  - [ ] tab preview

##  Logging
- [x] Output to console and to file
  - [x] File is debug, console is warning+
- [x] Timestamp everything
- [x] Log rotation
- [x] Capture libpng & other C-library warnings
- [ ] Add log UI

## Icon
  - [ ] Redraw all icons