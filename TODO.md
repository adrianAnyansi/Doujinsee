Disclaimer
---
  This is for working thoughts & current checklists. For stuff that's in the program, coded & hardened and in unit-tests, see Implement_Notes.

# Work for today-ish

  Volume stuff
  - Take a 2nd look at page Editor UX and implement page hiding
  - Implement page cover and put UI to properly save
  - write pageHide to DB

  - Implement database functions of Volume
  - Start to sketch out DetailPane and etc

# Goals

  I'm trying to define some goals since Doujinsee has been fairly stable and I have other projects to work on. I've got a lot of stuff outside Doujinsee to consider- so this is merely some future planning for when I'm ready to fully commit to new features.

  I'm considering 0.2.0 as personally stable, reliable for my use but missing some UI and stability that I would really like.

  0.3.0 is just 0.2.0 but extremely stable. 
  
  0.5.0 is Alpha, program is stable, reliable, tested and contains GUI/logs/warnings for a new user. I would release and gain feedback for new features, while promising current non-necessary features.

  1.0.0 is something I'd release publicly and ask for money for with updated UI & GUI, fully tested program and all major features including Scripting & all other features.

# Active thoughts

  Ok both are fairly secure but there needs to be more complete testing. While fuzzymatch is too abstract to be tested properly; SearchExp is like 80% tested; but still not fully complete; along with brackets & NOT.
  Going to elaborate in #Long_thoughts 

  Also temporarily shelving Quick Tag as well. I think its not big- but its not a full solution for the problem. That leaves Volume.

  So lets go through the things I want for 0.2.0, or personal stable.

  I want Volume so I can label and sort the remaining comics I have. I want QuickTag since I know Detail is unwieldy for read & write. I'm struggling to think of anything else right now.

  ---

  Quick Tag sounds really good right now
    auto focus
    text + Enter = add tag
    -text + Enter = remove tag
    group tags by type based on user settings


# BIG BAD BUG LIST

- Bad ZIP read crashes the program (similar to ZIP error where failure to read the file causes a crash). This seems caused by the fact that RAR5 is not (?) supported by unrar on windows (seriously why do we still use RAR files). RAR files should either be completely decommissioned OR a check is forced for RAR compatibility.

- PageRemap needs logging so I know the input+output
  - 01.jpg should be before 1.5.jpg (why do people do dumb naming schemes aaaa)
  - re-running pageMap does not update the pageCount until reload
    - Also make sure pagemapping does all the proper rewrites when changing pagemapping

- Thumbnail
  - If a thumbnail is being generated, the comicFile is not checked
  - PNG & thumbnail settings are not used from the config
    (NOTE: using png as default, seems QT might not support others)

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

- Quick Load blinks when adding new comics (due to quickLoad not being disabled)

# SMALL(ish) FEATURES

- tab should go to next closest instead
- Make =* into it's own length check to separate from str = num
- When closing a tab, choose next open tab that's not Library
- Have a script* clear unused thumbnails
- Create backup databases on a regular basis (with timestamps)
- Smooth scrolling
- Add colours & options to cover images (diagonal line for delete)

- Make the search bar more noticeable and on the left side (dark out the bottom)
    Also auto-hide when unfocused, since I cant fix the cursor? Or just change the background

- Fix bug with suggestwidget colouring (FIXED?)
    Hide/consume already used tags, or change their colouring

- Bug with inputting _ has already been (FIXED)
    Need to make it so certain crashes do not get propogated upwards to the main window


# TODO List

## Main TODO:
--------------
- Page Editor & Volume expansion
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
  - Build Shelving tabs & functionality from Library
- Version the database files
  - Where do I put this data? Need a schema note
- Scripting basics
  - Alias thoughts
  - Fixed/programmed tags
- TabBar rewrite
- Library sort
  - Download Date
- Create virtual comic + comicReader if a file is dragged onto the program (or open from DB)
- Automatically track monitored folders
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

## Upgrading the SearchExp parser.
So SearchChain is pretty successful, it's one of those situations where Linked-Lists actually are useful? Fun.

Why am I not doing Partial if its so simple? So the thing is it would be better wrapped up with other improvements. What SearchExp requires 
  1. NOT/Brackets/Quotes
  2. User feedback based on the evaluation of the string
  3. Type Hint improvements to SearchChain
Both of those require the parser to be upgraded; first to evaluate all the new features but also because the best time to parse for errors. Another thing is that I want to wrap the typeHint into SearchChain (?) so its not an array output.
For that same reason, evaluating partial should be written after the user feedback is performed since its where the First Possible Error is found. The valid parser will change when I add more operators so I'd be wasting time.
Eval is 90% done & wayyy better, testing 70% done, it doesn't need work right now.

- SearchChain should have a partial complete so user-input/shelf can use it independently.
- Upgrade typeHint
    Type:
      Don't do value color until 2nd pass
      Color . , [] () independently
      Color errors in red
      If an object is invalid, red error
      If a searchExp or op is invalid, gray (ignored)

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


## Volume is (not) done*

  Saying volume is nearly done doesn't really explain what is left. Yes, Volume technically works. But its like saying "Well, the tower is standing on its end and hasn't fallen yet!" The foundation isnt set and that's why this huge paragraph exists.

  The good thing about my database is that not only can I manually edit it easily, the program will crash or ignore information on startup (I hope.) So I plan to test and battle-test Volume until I'm comfortable with it; the same way Delete was tested and still had bugs when I tried to use it in person.

  So why isn't it done? I've taken some stabs at it but wasn't confident and abadoned it for Fuzzy&Search. I'm comfortable with the edge cases to properly scope this time and I've wanted to write this working-explanation for a while. Once that's done, I'll be writing out the Volume code and then the UI (which is not simple.) Finally I'd do the unit-tests and sleep nicely.

  Virtual Comics is a good solution, but its an incomplete explanation for the entire problem; so here's the rest of it.

### What is Volume and why is it complicated?
  Volume's goal is simple; create a Readable that either combines multiple ComicFiles, splits 1 ComicFile or both. How to do that has been in contention for a while in my head- and I had a solution then changed it multiple times during implementation so I'm now I'm here for the last time *crosses fingers*

  Going from File -> Comic is simple. Keep track of pages, build things around that. Volume should just be N+1, but it isnt cause Volume needs to inherit from Comic's attributes; but also be its own Readable. How does a Volume use a Comic when it's part of a file, and how does a Volume use a single file multiple times? More importantly, if I want a Comic to be part of a Volume but not BE a comic within the database; how do I do that?


### Virtual Comics
  This is where Virtual Comic comes in which is a simple idea but copy-your-homework fit. Instead of trying to build an object that abstracts a Comic or a ComicFile (and no you can't nest Volumes), just make ComicFiles into a Comic with a special flag removing them from the database. Then they retain the same properties without need of special treatment.
  That also solved the use-case of Comics which **needed** to be independent but also part of a Volume, and allow for quick swapping of each.

  Despite how cleanly virtual comic solves the database issue; I didn't think about using it for other solutions that I'll talk now.
  Volume needs a Chapter dynamic, so you can quick flip between multiple sections of the Volume (Comics) and keep track of where you are. I thought I should save "space"/"data" by once again trying to force Chapters to be Readable objects when splitting ComicFiles into multiple Comics, but trying to implement it showed me how far off the road it is. Virtual Comics needs to be underlying structure of Volumes. And yes that means the 5 page intro to a Volume needs to be it's own Virtual Comic.

### Other Volumes Concern
  Ok so if Volume was just N+1, it would just be Comic. What other issues do I dislike about Volumes that I'm trying to solve?
  An issue with a certain site is that all tags, artists & details are mashed together making it irritating to read. With Virtual Comics, it quickly solves this problem by having everything hooked to "chapters" then builds the Volume around it. 
  I thought that I would want to set "Volume global tags", but with the copy & paste tag function; I can simply ctrl+c+v quickly. 

  Honestly I can't think of much more that's not handled by the flags of just knowing it's a volume. I might still want to add extra details but I can concern myself with that later.

### What's needed for Volume?
  1. Page Editor : This needs to be useable for Comics & Volume. Page Editor is almost done for Comics and can be expanded. I just need to hook things together.
  2. Database source. I gotta make sure Volume actually works like it should, you'd be surprised the amount of database manipulation occurs whenever changes are made in the backend.
  3. All the edge ca-

### All the edge cases

  Well, I was going to make a feature lisst but its better to just list the problem + solution.

- How does page remapping work with Volume?
    Volume inherits the pageMapping from each Comic (V or C) and can re-order the comics.

    In order to have Volume-wide pageMapping be useful, Volume needs to be able to unhide pages which requires an implementation of the HiddenPages variable to be reflected in Comic.
    While page labelling is helpful, pageMapping is more fundamental.

    The only main reason for this is to have certain Volume-only pages enabled, which is a bit of overkill for that specific issue. I might leave implementation for later when I see the use-case.

      Comic pageMapping is just an array of ints [int]
        Hidden pages needs to be [(int, idx)]
        and then pageEditor is built from combining these two
        build a function from Readable that combines both for PageEditor & breaks for writing

      Volume pageMapping inherits from Comic pageMapping including hidden.
        I will reference the comic with the pageMapping so Comics can be removed & switched.
        Wait if Comics are interlaced + volume pageMapping; what does switching ComicList do? The interlace will have to transfer over right; which requires an remove+insert on the pageMapping... I feel like just remove the comic and insert like new instead.

- Deletion
    I already did some of this, but unlike Comics which have 1 link to ComicFile; Volume has several. Because Virtual Comics are contained in the Volume, they are deleted along the object. But for Comics, I need to do a back & forth to link the Comic **to** the Volume. Which is why VolumeLink exists, so I know what links to what. As long as that is airtight, Volume deletion is fine & Comics can handle the others.
    
    For Comic removal, that volumeLink is needed to remove the reference from the Volume. Unlike Comic which has 1 single reference and can simply be disabled without it's disk data; Volume would need it removed and need to resolve the pageMapping, count & access by itself.


### Volume/Comic Creation
  Using a dropdown bypasses a lot of stuff boring stuff (yay). And I programmed DetailPane to handle the Create case so I can have a virtual Volume/Comic and do anything I'd like with it. *Chef's kiss*
  DetailPane needs proper resizing & layout support though.
  
  In the Volume Detail option, you can already add Comics to the ComicList.
  However Im adding a [Add From ComicFile] button
    1. Select a ComicFile; Virtual Comic gets built in the background
    2. Display a Page Editor (Splitter) based that Virtual Comic for adding breakpoints, declaring chapters & page reorder.
    3. Returns Virtual Comic(s) built from the Page Editor to be added to the ComicList.

    This Splitter version needs to handle
      - Chapter declare
      - Show/Hide page
      - Cover image for volume

#### Auto-Chapter
  This is pretty simple, though I really don't want to do it right now. 
  1. If nested folders/archives exist, 
    Make into virtual comics with folder name = parsed title
  2. If groups of pages > 5 have different prefixes,
    Prefix = virtual comic name

  Should be a dialog box and I've already ingested Volumes as Comics so its very far down the list.
  Also virtual comics need a virtual flag, although I'd have that flag in the Volume Details plane anyways.
  Also see nested folder notes

### Page Editor
  I've wrote some of this; QRubberband didnt work. (I think it's not the best solution since I can't click & drag cleanly)

  Drag & Drop works, reorder works, Im just tired to go back to it.

  Needed
  - Thumbnails image otherwise it's useless without exit enter
  - Right-click hides a page (removes it from pageMapping, but should keep its order)
  - Reset button
  - Star above cover page

## QuickTag

  So quick notes because I need to work on something else today.
  QuickTag tries to solve 2 issues;
  1. Tagging sucks, typing is great but the field doesn't focus and DetailPane covers part of the screen.
  2. Forgetting / Making corrections is a huge issue. It's hard to remember what tags are available (specially custom ones) and its hard to cursor to remove a tag.

  QuickTag is just a custom UI that uses the T keyboard shortcut
  - Auto focuses cursor/keyboard when opened
  - Groups tags based on the user feedback for quick review
  - Highlights tags if they've been used
  - Quick-add/remove tags using +tag/-tag

All of these address point 1, but only kind of. The friction of some extra mouse/key input to get to tags doesn't come up that often; and for new comics I need to update the name as well like 20% of the time.

The issue is point 2 is not reallly addressed by QuickTag. The grouping might remind me to not forget about things like artstyle- but specifics are not helped by this issue. So until I can solve that problem, QuickTag is shelved.


## UI Improvements
### Main Menu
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


## Index Editor
  Im starting to feel this is a glorified button? With scripting providing the index swap, SearchExp sorting extremely fast and coloring done externally- ok well it's still useful but its not critical. I'll likely not be working on it until the very very end.

  This needs listView AND a collapsable editor.
  Grouping: Num + Color as collapsible header
    color range: here
  tagName (number) v
    color |   
    aliases:  (checkbox to replace or add all)
    desc textbox:


## Scripting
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



## FuzzyMatch implementation Notes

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

#### 04/09/23
Hey so I'm going to stop doing this diary format since I'm mostly happy with the performance and that was the main reason I was talking about all of these different implementations and etc. Lets talk about the tweaks I made in this one. Once again, tweaked scores to be more reasonable based on testing.
I've added a class called Overlap that abstracts the letter matching completely, and it uses binary so it's at max speed. Not much to add, its boilerplate and I should stop trying to use simple types when I need multiple uses and updates to data.

The sorting code is fairly simple and has no cost to the time complexity. It simply penalizes the score if the previous matched letter isn't adjacent to the current one. This fixes my issue with mispellings ranking higher than proper spelling.
Also added percent score officially, so word length can be ignored.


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
- [-] Move tabPanel into global_ref
- [x] Formalize global pageLoad code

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