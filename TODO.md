Disclaimer
---
  This is for working thoughts & current checklists. For stuff that's in the program, coded & hardened and in unit-tests, see Implement_Notes.

# Work for today-ish

Volume (as Readable)
  ok Comic does
  - Indexing (add, edit & remove)
    - DO NOT ALLOW TAG REMOVAL
  - Reading (get/show pages, manage page order)
  - Serializing (add/remove from DB)
    
    - ON Deletion of Comic, need to change to Virtual if in a Volume
  - DetailPaning (adding tags/removing)

Virtual comics is shelved until DetailPane & PageEditor & ComicFileEditor get reworked
Review serialize ingest- mapping version to version will be useful

# Active thoughts

  Volume is priority- working on pre-reqs
  Here's the deal- I could get Volume technically working and it'd be useable for my usecase. But I'm quickly realizing even if I did the groundwork- Detail Pane needs to be redone.
  PageEditor needs to be redone.
  
  So I think looking into QT Designer is basically required now.

  PageEditor btw; is going to take a square format + staging area (like Comicrack or Windows thumbnails) instead of what it currently has. This is using a timeline format doesn't make much sense and you want to see the image being moved (and those around it).
  
  So what's needed
  Detail Pane
  - ComicFile Editor (Virtual Comic req)
  - Volume tabs
  - Volume only tags
  - Frozen versions of tag editors for Volume

  PageEditor rework
  (all prev mentioned features for it)

  So this all is on hold til I finish QT Designer testing.

  ---

# Goals
  
  0.2.0 or personal stable wants
    - Volume
    - QuickTag

  So the work Doujinsee currently needs depends on how much I use it; which isnt much as Im getting used to CA and pretty busy outside work. 
  I removed the milestones I had here cause they don't mean anything without specific features.
  
  Things to focus on:
  - Scripting: Not super useful to me specifically but it's a core part of what Doujinsee is
  - 


# BIG BAD BUG LIST

- Bad ZIP read crashes the program (similar to ZIP error where failure to read the file causes a crash). This seems caused by the fact that RAR5 is not (?) supported by unrar on windows (seriously why do we still use RAR files). RAR files should either be completely decommissioned OR a check is forced for RAR compatibility.

- PageRemap needs logging so I know the input+output
  - 01.jpg should be before 1.5.jpg (why do people do dumb naming schemes aaaa)
  - re-running pageMap does not update the pageCount until reload
    - Also make sure pagemapping does all the proper rewrites when changing pagemapping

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
  - This probably needs to be rewritten- its a lot
- Disable the undo/redo cache when saves occur- also review that about read-only in general
- TODO: Bug where the detailPane in ComicReader cannot be opened with the Ctrl+D shortcut. Not sure what causes this
  - FIXED? I made a new action to cover this, hasn't reoccurred
- When shrunk, the detailPane does not expand when a large amount of tags are written.
- There's a certain zip file that crashes when opened, gotta figure out why that was a crash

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


## Recalculating ComicFiles

TODO: Need to properly handle when comics are updated, or when Comics are switched to an updated/moved ComicFile
Because there's no interface to change a ComicFile link from the DetailPane, this needs to be looked at

## QImgLike Refactor

So I was dumb and deleted my thoughts on this
So here's a short recap

Currently, everything that cares about wrong types from getPage already handles it.
This is mostly to prevent tech debt.
Looked into the list impl for CPython and its a dynamic array? O(1) index but slow insert
So I'm sucking up the QImgLike size cause its prob a pointer and QImage aren't the same size anyway.
So I need to update the code to check type, and return the right image. GIF_Ref will be hidden from ComicReader.
Animated pages needs to be found calcDirectoryPages and stored by key in ComicFile; propg up to Readable whenever the pageMapping is changed.
Last note was: "Lot of work for small detail".

## Volume is (not) done*

  Saying volume is nearly done doesn't really explain what is left. Yes, Volume technically works. But its like saying "Well, the pencil is standing on its end and hasn't fallen yet!" The foundation isnt set and that's why this section exists.

  The good thing about my database is that not only can I manually edit it easily, the program will crash or ignore information on startup (I hope.) So I plan to test and battle-test Volume until I'm comfortable with it; the same way Delete was tested and still had bugs when I tried to use it in person.

  So why isn't it done? I've taken some stabs at it but wasn't confident and abadoned it for Fuzzy&Search. I'm comfortable with the edge cases to properly scope this time and I've wanted to write this working-explanation for a while. Once that's done, I'll be writing out the Volume code and then the UI (which is not simple.) Finally I'd do the unit-tests and sleep nicely.

  Virtual Comics is a good solution, but its an incomplete explanation for the entire problem; so here's the rest of it.

### What is Volume and why is it complicated?
  Volume's goal is simple; create a Readable that either combines multiple ComicFiles, splits 1 ComicFile or both. How to do that has been in contention for a while in my head- and I had a solution then changed it multiple times during implementation so I'm now I'm here for the last time *crosses fingers*

  Going from File -> Comic is simple. Keep track of pages, build things around that. Volume should just be N+1, but it isnt cause Volume needs to inherit from Comic's attributes; but also be its own Readable. How does a Volume use a Comic when it's part of a file, and how does a Volume use a single file multiple times? More importantly, if I want a Comic to be part of a Volume but not BE a comic within the database; how do I do that?


### Virtual Comics [and why its the only solution]
  This is where Virtual Comic comes in which is a simple idea but copy-your-homework fit. Instead of trying to build an object that abstracts a Comic or a ComicFile (and no you can't nest Volumes), just make ComicFiles into a Comic with a special flag removing them from the database. Then they retain the same properties without need of special treatment.
  That also solved the use-case of Comics which **needed** to be independent but also part of a Volume, and allow for quick swapping of each.

  Despite how cleanly virtual comic solves the database issue; I didn't think about using it for other solutions that I'll talk now.
  Volume needs a Chapter dynamic, so you can quick flip between multiple sections of the Volume (Comics) and keep track of where you are. I thought I should save "space"/"data" by once again trying to force Chapters to be Readable objects when splitting ComicFiles into multiple Comics, but trying to implement it showed me how far off the road it is. Virtual Comics needs to be underlying structure of Volumes. And yes that means the 5 page intro to a Volume needs to be it's own Virtual Comic.

### Other Volumes Concern
  Ok so if Volume was just N+1, it would just be Comic. What other issues do I dislike about Volumes that I'm trying to solve?
  An issue with a certain site is that all tags, artists & details are mashed together making it irritating to read. With Virtual Comics, it quickly solves this problem by having everything hooked to "chapters" then builds the Volume around it. 
  
  Volume having it's own unique or global tags seems redundant, but lets define the situations where this might make sense.
    [Required]
    - Tags: There might be volume specific tags that should not be applied to a individual Chapter*; i.e Short-Story Collection, Best-Seller-Connection, etc. So Tags are recommended for Volumes
    - Title: Obviously it needs it's own title
    - Most computed properties: These get calculated on the fly and the functions can be changed to fit Volume's requirements
    - Page_mapping & Page retrieval: This is it's own subject in edge-cases
    [Optional]
    - Artists: Artists are defined in a readable, so they can be inherited from it's chapters. Unless we want to define some other definitions of author where are the author compiled or edited the Volume in a way; which doesn't have a current use-case.
    - Groups: This is also a similar issue to Artists. Optional

### What's needed for Volume?
  1. Page Editor : This needs to be useable for Comics & Volume. Page Editor is almost done for Comics and can be expanded. I just need to hook things together.
  2. Database source. I gotta make sure Volume actually works like it should, you'd be surprised the amount of database manipulation occurs whenever changes are made in the backend.
  3. All the edge ca-

### All the edge cases (differing Comics & Volumes)

  Well, I was going to make a feature list but its better to just list the problem + solution.

- How does page remapping work with Volume?
    Volume inherits the pageMapping from each Comic (V or C) and can re-order the comics/chapters.
    It can also hide or un-hide pages from Comic pageMappings.
    It cannot modify/override a Comic's pageMapping order.

    The reason Volume cannot change the **order** of pageMapping's is that there's no use-case to change a Comic's pages solely for a Volume.
    Say there's a specific page that applies only to a Volume or vice versa, it makes sense to hide that page for the Volume/Comic.
    So what's a use-case of an order of pages that applies only to a Volume/Comic?
      1. There's the case where maybe a Comic has Volume specific pages that's not relevant spacially to the Comic (i.e funny pages that could be subject to the end in a compliation.) In this case, might make sense to separate the pageMapping without allowing for re-ordering.
      2. Any case where a Comic has a specific page that might be ignored (say a Volume credits/index of contents page), this can either be handled with Comic hidden pages via pageMapping, or by Volume splitting these pages into Chapters so they can be 1. ignored by Comic pageMapping 2. Skipped via Chapter select.

    ---
    In order to have Volume-wide pageMapping be useful, Volume needs to be able to unhide pages which requires an implementation of the HiddenPages variable to be reflected in Comic.
    While page labelling is helpful, pageMapping is more fundamental.

    This implementation is for later when I see the use-case.

      Comic pageMapping is just an array of ints [int]
        Hidden pages needs to be [(int, idx)]
        and then pageEditor is built from combining these two
        build a function from Readable that combines both for PageEditor & writes both when pageEditor is done

      Volume pageMapping inherits from Comic pageMapping including hidden.
        I will reference the comic with the pageMapping so Comics can be removed & switched.
        Wait if Comics are interlaced + volume pageMapping; what does switching ChapterList do? The interlace will have to transfer over right; which requires an remove+insert on the pageMapping... I feel like just remove the comic and insert like new instead.

- Deletion
    I already did some of this, but unlike Comics which have 1 link to ComicFile; Volume has several. Because Virtual Comics are contained in the Volume, they are deleted along the object. But for Comics, I need to do a back & forth to link the Comic **to** the Volume. Which is why VolumeLink exists, so I know what links to what. As long as that is airtight, Volume deletion is fine & Comics can handle the others.
    
    For Comic removal, that volumeLink is needed to remove the reference from the Volume. Unlike Comic which has 1 single reference and can simply be disabled without it's disk data; Volume would need it removed and need to resolve the pageMapping, count & access by itself.
    I will need an option to have Volume insert a "missing Chapter" or erase the Chapter completely.

### Nice to Haves
  I talked a lot about the bad, but should talk about the good.
  Chapter select is something that goes natively into ComicReader; 0 already takes you to the beginning and there should be shortcuts for moving between chapters. The code already allows for arbitary page movement.

  Flag of Volume is already nice to differ Readables, and Virtual comics will always be available for use.
    I'm thinking of putting v_comics in their own DB; this is cause when moving data, it's harder to matchup virtual comics shared between Volumes (also you can't share them period).
    Sharing v_comics isn't a use-case though- and if that doesn't happen, then v_comics are always valid.

  Gotta fix the page number as well; that requires a bit of math I think.


### Volume/Comic Creation
  Using a dropdown bypasses a lot of stuff boring stuff (yay). And I programmed DetailPane to handle the Create case so I can have a virtual Volume/Comic and do anything I'd like with it. *Chef's kiss*
  DetailPane needs proper resizing & layout support though.
  
  In the Volume Detail option, you can already add Comics to the ChapterList.
  However Im adding a [Add From ComicFile] button
    1. Select a ComicFile; Virtual Comic gets built in the background
    2. Display a Page Editor (Splitter) based that Virtual Comic for adding breakpoints, declaring chapters & page reorder.
    3. Returns Virtual Comic(s) built from the Page Editor to be added to the ChapterList.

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

  Should be a dialog box / checkbox and I've already ingested Volumes as Comics so its very far down the list.
  Also virtual comics need a virtual flag, although I'd have that flag in the Volume Details plane anyways.
  Also see nested folder notes



### Page Editor
  I've wrote some of this; QRubberband didnt work. (I think it's not the best solution since I can't click & drag cleanly)
  Drag & Drop works, reorder works, Im just tired to go back to it.
  
  I need to look at an example of what a video-editor does in terms of timeline stuff and work on that.
  Zooming, select range (should display start+stop), being able to see insert point
  All this requires an custom widget. I guess I have to do that; specially to handle all these custom actions & displays.

  Needed
  - Thumbnails image otherwise it's useless without exit enter
  - Right-click hides a page (removes it from pageMapping, but should keep its order)
  - Reset button
  - Star above cover page


------

## QuickTag
  NOTE: Need to compress these notes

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

### Alternate easier solution - Mini-QuickTag

  So the solution for quick tag was theorized via solving 2 issues-
  1. Tagging sucks and removing tags sucks. 
    The current solution of auto-focus, +tag/-tag with an modified dropdown solves this issue perfectly; I'm not going to modify that solution.

  2. Remembering what needs to be tagged and verifying tags exist is difficult.
    This is not entirely solved by QuickTag & catergories. 
    
  
  NOTE: Difference is that mini-quicktag doesn't show categories 
      Category: 
    In my experience, a lot of the issue with tagging is that I cannot remember certain necessary factors based on current actions in the comic. Like I can read a comic that has X artstyle or Y character and forget to add the tag in the first place. This can't be solved with a category flag saying "Add this character" without some AI knowing what to add in the first place. Having a category named "Character" might remind me to add the character, but it's only a suggestion. It's also much harder to add certain vague tags based on less important actions within a story without having the action name right in front of you.
    I.E `Fight-scene` is a typical big action point that can be easily remembered once you see it. But something like `villian introduction` could be glossed over. `Love interest` could be a tag, it could not be a tag, it might be tagged under `Relationship` or it could not count for the specific rule. There isn't a way to best prompt the right tag without having knowledge of action -> tag; instead of tag -> action.
      (This gives a good reasoning for Index Editor, but category can provide a better lookup but doesn't fix the knowledge issue)

    Therefore it makes sense to separate the QuickTag from the Category view implementation, and this way I can have that advantage away from category implementation. QuickTag will add some lookup ability when checking already added tags, but category requires something else.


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
      Should delete the volumeLink and remove it from the ChapterList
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


### Optimizations thoughts
---- 
- Binary representation: Treating the matchStrs as binary should speed up a lot. Recursive updates become int-copy+addition instead of list duplication, overlap becomes a single bitwise-and, I expect maybe 30-40% increase. But need to write a class to handle all that.

- Word based scoring system will reduce how much gets looked at the edges of the recursive breadth search. Could be 10-20%+

- Combinations currently generate every possible N combination, then from that generate every 2 combination (if score is higher) which is a lot of memory+time. Currently testing a generator that will heap sort the combinations in order. Will still have to do 2combination but I could do a nested-for instead.

- Caching. Current worst case is multiple 1 letter words which gets evaluated separately. Naive caching on the recursive-word will get rid of duplicates, but I believe the combination gains are the issue.
  - Also caching the target_str breakdown, hard to measure the gain of this but when doing multiple searches from library then its useful.
  
- Not relying on first letter so much. Need a different paradigm that can pick up slight mispellings and handle a word broken across multiple words.

- Might change the limit ranges to not include center

### Optimization Notes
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


## SearchExp

So SearchExp is mostly done; I don't think it will be much faster nor does it need to be much faster.

A big improvement will be searching via DB_Database indexes & titles instead of doing that from the Shelf list. But it's not necessary at the speed that search currently runs.

SearchExp however needs syntax improvements and parsing improvements so a rewrite of the Parser (and UserValue Parser) will happen.
I was writing user value parser (cause I was dumb and thought I could add date parsing in a day or two) but that's not going to happen; so shelved

### Parser
I rewrote the parser to use the superior data-type of linked list which was good, but I haven't added the improvements of quotes, brackets and NOT.

The parser also has some oversights based on the intpretation of property/object locations, comparison/logical length and etc. It's fine 90% of time but it will make mistakes in the future. The logic of the parser also has issues where it's somewhat hard to understand/modify the flow of the state machine and fall-backs/assumptions are not indicated well OR not explained at all.
This might not need a major rewrite until NOT/Brackets are looked at; but the rewrite is needed eventually.

#### FEEDBACK / Error Handling
I want to upgrade the capabilities of the parser for syntax highlighting and to show errors in the type-hinting.
Again this requires a parser rewrite but I think the data-structure for that will be similar to SearchChain which means I gotta rewrite that function to use that data structure instead. 
So Parse needs to return SearchChain, TypeHint & Error Message. 
Upgraded TypeHint needs to change colour based on input and index, so it can no longer be linked to the SearchChain directly. (Also I want to cache it but since the whole thing has to be reparsed, doesn't matter)
Error Message needs a user-friendly msg on where the error is, and how to fix it. Never done that before.

#### NOT
  I said NOT isn't necessary but I thought of a use-case
  Say I say
    "Give me all comics that are greater than <NUM> pages AND from artist <NAME>." That query looks like pageCount > <NUM> & artist # <NAME> .
  But if I do the opposite
    "Give me everything but <same thing as above>", the query is !(pageCount > <NUM> & artist # <NAME>) 
    which actually is (pageCount <= <NUM> | artist !# <NAME>). No typical user will remember that. 
  I might implement a special case of !() just for compound states and that can work with the bracket system to simply negate the answer to the query.

#### BRACKET
  This is pretty simple- the SearchChain has a flag noting open/close bracket.
  During the evaluation stage of SearchExp, it nests the answer and returns the final boolean there.
  I wanted to implement it during the Chain rewrite but I think the complete state-machine update should be done at once; I don't like that code.

#### Partial
  I'm not quite sure if partial should be based on a 
  1. well intentioned Eval of a SearchExp; or 
  2. I should return evaluate as much as I can until it breaks. 
  Problem 2. only works without brackets & NOT when I have only 2 piece operators, so it's a bad option.
  I haven't even gone through all the options of malformed text so maybe shelve that

  Previous note: For that same reason, evaluating partial should be written after the user feedback is performed since its where the First Possible Error is found. The valid parser will change when I add more operators so I'd be wasting time.

### Type Hint
  This needs partial to be defined for all the edge-cases now
    Can't do type hint until second pass- there's some logic requiring lookback/partial
    Color . , with a soften colour
    Color [] () independently 
    Color errors in red
    If an object/prop is invalid, red error
    If a searchExp or op is ignored, gray (ignored)

### User-Input Parser

I shelved this cause the performance is unimportant when I cache the YAML parser.
Also there's huge issues with parsing array's and numbers (doesn't ignore whitespace) at the moment.
However I need it for date/time comparisons, so it will happen.

#### Actual implementation notes for future self
No, don't try and mash the date / number parsers together.
It's difficult and it makes hard to work to cover any edge-case in parsing (like the day/month issue) and like the regular parser, would be a pain to extend.
The plan should be
  1. NUMBER - Evaluate as number as long as possible
    2. DATE If hit date char (/ or :), pop off the number and eval (also I'm allowing . & - for fractional+negative values)
    3. Otherwise consider a number at a char terminating string
      4. But if there's a NON-WHITESPACE char before the end of value, its a STRING
  5. Any disqualification (Number contains multiple periods, date is not valid) becomes a STRING
  
Put these in separate functions; basically let the number parser run; the date (with bool return); then r_date (with bool return), etc.

#### Type-Inference
There's really only 2 states now that a_date & r_date have been defined properly.
It's either the top level value; or its a STRING. So I do the best eval:
NUM
A_DATE/R_DATE
STRING

Maybe I should add a format for INDEX? The comparing property will never not be index though- see below

#### Index Types
I overhauled the type system when it comes to SearchExp comparisons but it should be able to convert index types from the IndexValidator and compare those quicker. That might have to be within the update for Shelf comparisons rather than within this system since user-input might not always match.

Basically if the property is an INDEX, try and search within the Database or do a Validation test (method that checks if it's in the Index already?)

#### Abstract Date
This of course hasn't been done yet- no dates have been exposed. It also requires a big update to the ParseUserValue which is why it's been left out.


## Technology Updates
These are some notes for QML investigation; probably not going to work on this for a very long time since it's a vanity thing and is a huge refactor for menial benefit
### PySide6 (or more)
Basically most tutorials are for PyQt which made me choose that first; however 
  PyQt has a GPL license which requires the source code to be public (excluding the commerical license)
  PySide has a LGPL license which only requires dynamic linking, which is preferred.

However I don't know the specific differences between implementation; so its very dicey to transition to it. Here are a few things that are required.
- Image Alloc needs to be updated to allow viewing of very big images, I do a manual override of environment variables currently.
- All ImageReaders are need to be updated & tested to ensure the work correctly.
- All the threading & timers need to be tested as well

Bascially its going the GUI and ensuring that everything works the same-

### QML
QML is basically "Hardware accelerate your GUI" which seems important

Basically it needs a rewrite of all my widgets & custom UI, that will take a while.
I'm currently learning QML / Qt Design Studio so I'm simply writing notes-

Important things:
  - Flow Layout: QML has it's own, but I still want to write my implementation. Keeping the dynamic fill is important.
  - All custom widgets as already noted
  - TextInput and Tagging 

### Python 11
Currently I'm technically on 3.9 & 3.10, 3.10 has this nasty "improvement" where C++ bindings that previously got cast to integers... no longer did- SO it broke a LOT of things since I was never casting anything.
There are some performance improvements as well and fortunately I don't have much changes that rely on Python versions (maybe some code that I removed a bit ago)

However since versions keep coming out, so this might be a floating target.
Again, it's just formally required to support this since I've been developing on 3.10 and haven't updated my pip requirements too much.


# The Big List
---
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
- [x] Volume ChapterList Editor
  - [ ] Extra panels for ChapterList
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
  - [x] ChapterList set/get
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