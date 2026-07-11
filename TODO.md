Disclaimer
---
  This is for working thoughts & current checklists. For stuff that's in the program, coded & hardened and in unit-tests, see Implement_Notes.

# Current thoughts

Lets go over the wins of things I can build next
- Finish Shelves (add/remove/edit)
I don't use this as opposed to using the searchFilter 90% of the time, untagged is the only complex query I have

- Volume & Page refactor
I have volumes I need to tag, and QML list could provide a better interface. It would take a lot of code refactor + test, THEN a lot of UI/UX refactoring. Also QImgLike is in this too.

- Index Group/Tags
Doing the regactor on this will help with some tagging, and it makes some updates easier. But I need to add edit, aliases, grouping class, lots of architecture is needed.

- Parser
  It just will be fun to do-
  I'm getting addicted to parsers.
  Also there's no search logic for dates

- Details modified date & 



I don't know what to work on next- some of the core goals like Scripting aren't super relevant to me anymore as a personal project.
The competition is pretty fierce and competing with Kavita/Komga/Calibre against ingrained users + different use-cases doesn't make sense. I'd love to contribute to the Divina/WebPub manifest and implement that but that's far off.

Almost everything I want to improve involves UI, so QML is creeping up. QML requires a near complete rewrite in the end, so I'd like to start with smaller experiements.

# Fixes from reading my code
- Comprehensive fixes to Volume*
- Updates to pageMapping (hiddenPage ambiguity)
- QML the filter add menu
- QML the Volume Creation menu
- Interface with qtorrent API to remove torrents/check?
  https://github.com/qbittorrent/qBittorrent/wiki/WebUI-API-(qBittorrent-4.1)#delete-torrents
- Add date modified to Details so OPDS/other is updated
- Change details to use a mapping so I don't need to update with new data each time.. but setting + defaults would be a pain I need to think about as well
  - I'd need to use the JSON serializer correctly for these
- Remove all RAR files, convert to zip into the SHARED folder
- Convert ComicFile to use file_names instead of extensions
  - Check the animated flag on comicFile
  - for LoadPage, put the QGIF_Ref/QMovie into a function
- Indexing for exact tag searching in DB_Manager (this is a decent amount of work)
- Comprehensive testing(?) for Readable
  - Moving all the tests to reasonable locations
- Convert thumbnails to webp and delete unused
- Improvements to fuzzy match on whole words, small words and popularity
  - break up word:adjective for testing
- Index module whole replace for renaming/alisases
- Abstract date parser / implementation
  - Also regular date parser
  - This also requires the separation of number/string/array parser
- Implement brackets for SearchExp
- Finish the Shelf/Filter implementation (this is 0.2.2)
- Move main sidebar code out of Doujinsee file
- Bi-directional hash (dict[val, idx] & arr[val,val])

# Work for today-ish
  - Add search results from generic search/searchExp
    - Probably remove the different terms, one term
    - Using Kavita atm to figure what the system is doing, it seems like multiple searchTerms aren't suggested
  - Add the default grouping for folders? Or at least a recently added would be cool
  
  - Remove double threading from Flask

  - Make the tag symbol separate from searching
  - color grouping code logic?
    - this code needs to be written from scratch then
    - I also might want to wait until QML rewrite to see what these look like
  - UserParser will be worked on later but still move to new file

# Active thoughts

## ComicInfo
https://anansi-project.github.io/docs/category/comicinfo
Do some minor conversion
Also try and do some Divina(?) conversion for my current metadata, to match a standard
github.com/readium/webpub-manifest/blob/master/profiles/divina.md
Since dunno about tags though

## Random thoughts from the past  
- I really hate the TableWidget implementation so I'll write my own sometime
- Auto-Volume import will also get deferred, that logic is very annoying and the ContainerFolder seems like a weak implementation*

## Small things
- Add a flag to enable writes from debug (for certain tests/fixes to main)

# Goals
---
  - Shelves [0.2.2]
  - TagGrouping, descriptions & Aliases [0.2.3]
  - Options [0.2.4]
  - UI tweaks?? QML look through [0.3.0]
  - Clean up dds_utils, its been a little silly for too long
  - QImageLike: DummyPage fix and implement correctly across system

  I fixed SearchExp, 
  All UI changes are shelved until QML changes

  ## TableViews
  All table views are really clunky, I want to use QML to make this look better (and more functional)

  ## PageEditor notes [0.2.0]
    Better drop indicator for rows? (UI update) TableWidget needs a rewrite ngl
    Fix centered UI for icons & etc (later)

# BIG BAD BUG LIST
- If an overlap occurs on the same comicFile in a single Volume, PageEditor will crash when creating the mapping
- Deletion from the DB view is terrible, I need it from detail view
- Readable with missing comicFile has no errors, does not open and crashes OPDS
- Readable changing title does not retrigger the filter, meaning that new Volumes are added & filtered under under the old name
Would need to trigger an individual filter for this Readable which would also override the virtualFlag
- Opening a GIF in pageEditor crashes it as the GIF_Reference cannot be viewed
- Clicking the Library tab when open deletes the side-tab 
  Side-tab needs to be rethought 
- Volumes do not trigger a detail update when the contentList has a detailUpdate
- You can paste a huge line of text into the tagList and the program dies :(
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
  - This probably needs to be rewritten- its a bug from the initial implementation
- Disable the undo/redo cache when saves occur- also review that about read-only in general
- When shrunk, the detailPane does not expand when a large amount of tags are written.
- There's a certain zip file that crashes when opened, gotta figure out why that was a crash
- Sometimes when tags are deleted, the rows don't update correctly. This is a similar issue with DB deletion

# General Feature List
---
## SMALL(ish) FEATURES
- SearchExp
  - Figure out if str has a use-case, I have str >= num but not =?
  - Make #* be (does seq contain ANY of [seq])? If I have this use-case cause AND statements are long
    - This would also be a combined statement 
  - Complete date comparisons and parser

- Tagging
  - Alias thoughts and sub-tag thoughts, tag properties?
  - Tag groups

- TabBar rewrite
  Use vertical tabs or something more useful that current.

- Scripting
  - Have a script* clear unused thumbnails
  - Simple smart tag (for pageCount or color)
  - Dry-run functionality

- Database stuff
  - Create backup databases on a regular basis (with timestamps)
  - Add colors to config file so I can address them instead of putting numbers
      Prob rewrite it so I can do color (header) -> list of tags
  - Edit color in UI
  - Automatically track monitored folders
    Need to update pageCount when changed

- UI
  - Add colours & options to cover images (diagonal line for delete tag/deleted on file)
  - Make the search bar more noticeable and on bottom right (dark out the bottom)
  - Remove the bad colorization with tags & etc

- Create temporary virtual comic when dragged to App
  - Don't save this unless asked/setting
  - Also would be cool to ingest that to a folder automatically

## MISC stuff (low priority)
---
- Library Sort by Download Date
  - Move the sorts to a dropdown instead of buttons
- Layout optimization?
  - I did the cache test, could do it for the balanced layout
- Sort by file-size in DB Viewer(use-case?)
- Page Editor: Double Spread logic or page individual tags

### UI clean-up after mock
  - UI for switching DetailPanes in Volume
      Simple logic, have Volume variable, can swap between or return to OG using setReadable
  - Lock Volume Details editing (?)
      Volume level tags will be ignored for now, using live-testing to figure out what I need next
  - Library needs multi-select for changing virtual flag probably
      Or change flag in Volume editor
  - debug & optimize the comic search (its very slow right now) (I dunno why I wrote this)
  - Right-click to Delete from Library, or just add a menu in general
  - Add icon when Library/Shelve has been filtered for feedback
  - Keep max size Pixmap or etc, memory usage for the program is a little out of control. Need to probably have settings for unloaded tabs
    - Proper testing/setting/notes for QPixmap. I think my testing was that you cant use the other object but cant remember.
  
  - Add feedback to show used tags in DetailPane
  - Refresh ComicPanel when details are changed?
  - Add some kind of UI when the page is not fully scrolled?
  - Custom Cursor? *shrug why did i suggest this*
  - Open On Disk in context menu


### Cover Image
  logic is broken for main database - but var is unused (review if this is still true?)

# Long Thoughts
---

## OPDS

Its a bit complicated but organizing my thoughts.
I'm targetting Moon Reader/KoReader, OPDS 1.2 (with streaming if possible, as that will use my current loadPage interface very nicely)

Working on the general interface

### Organization
  If generic search is possible, just use that with searchExp and return what I need, using the flat structure I have.

  Use categories if that is search/filterable as tags.

  If both of above are not possible, use simple directories by date, or by artist name, or by the 30 most used tags + other. and untagged.
  
### Library
  Currently OPDS takes a snapshot instead of using the DBManager, no particular reason other than it's an easy reference.


## Tagging
  Tagging works pretty great so far, its quick, its reliable, its cheap.
  In terms of adding tags without Scripting, it couldn't be faster, but there are more features that I want to add to this.

### TagGroups
  This is essentially just a grouping for tags so they can be the same color and have a description.
  But I'm thinking there's other things I can use it for-
    1. Scripting can use it to check a group of tags for requirements
    2. Coloring can be here instead
  Its not hard to do but the UI takes time (color picker anyone?)

### Modifiers
  I prefer direct modifiers as <noun:adjective> instead of <adjective noun> (in-order prescedance)
  So while I want to support that natively, the search function doesn't care-
    but it reduces the numbers of clicks. I.E I can do nou- and then scroll down in order?
  Might think more bout this

### Index Editor
  Really the only thing is adds is more direct searching/listings, as well as aliases & descriptions.
  This feels like it should be external? The system doesn't allow for aliases at all now so index editor will need to work around this which requires thought.

## General - Library Management Backlog for 1.0.0
  - Database control for volume is probably un-tested, I should go back to that.

## Database ingestion

### Nested folders & Auto build

  Auto build volume & nested folders go together.
  ComicFile (folder/zip) is designed to hold the entire on-disk thing, so now it has to adapt to virtual comics when creating a volume.

  The initial ComicFile will still be alphabetatical then Volume/Comic generation is determined.
  
  1. Nested conditions
  [x] Folder -> Folder
  [x] Zip -> Folder
  [ ] Zip -> Zip - Again Zip inside Zip has no logic. Will be similar to nested logic
  [ ] Folder -> Zip - ComicFile doesn't handle Folder & Zip extraction, so will need to nest logic when zip files are detected

  A single (check if there's a zip in there) will suffice, but I should throw a warning for now.
  
  2. If a page grouping can be determined, also put that grouping.

  Once the grouping is decided, I'll use the same virtual_comic creation method that Page Editor already has. The logic of finding those groupings is the hard part.


## Recalculating ComicFiles

TODO: Need to properly handle when comics are updated, or when Comics are switched to an updated/moved ComicFile
Because there's no interface to change a ComicFile link from the DetailPane, this needs to be looked at

## QImgLike Refactor

NOTE: I'm fairly sure I did this when rewriting the thumbnails, everything should use QImageLike

So I was dumb and deleted my thoughts on this
So here's a short recap

Currently, everything that cares about wrong types from getPage already handles it.
This is mostly to prevent tech debt.
Looked into the list impl for CPython and its a dynamic array? O(1) index but slow insert
So I'm sucking up the QImgLike size cause its prob a pointer and QImage aren't the same size anyway.
So I need to update the code to check type, and return the right image. GIF_Ref will be hidden from ComicReader.
Animated pages needs to be found calcDirectoryPages and stored by key in ComicFile; propg up to Readable whenever the pageMapping is changed.
Last note was: "Lot of work for small detail".

### Dummy Page
The PageEditor + a certain edge case made it important for me to send a DummyPage when retrieving a file from the ComicPage. It might need a more serious rethink instead, since 
1. PageEditor wants what's acutally in the pageMapping
2. ComicReader would just skip if page doesn't exist 
But really there should be syncing before so an invalid page is never retrieved.

## Volume
  Yeah I'm rewriting this AGAIN cause my old notes are long and too much.

  Volume has some scaffolding, but I want it DONE. Lets get down to business and machete anything blocking the way, 10% of my library is Volumes and I want to get to Shelves eventually.

### Why Volume's important & its goal
  The abstract from file on disk to Readable is great. The abstraction for multiple Comics is not.

  Why it's not currently done is
  1. Overthinking implementation and requirements instead of writing lists.
  2. UI required, which I can definitely skip or hack at but haven't
  3. Having half implemented it and not knowing the state of the codebase
  4. Overplanning and trying to build everything around it first, when Volume isn't blocked by them.

### Requirements
  #### Overall
  - Volume needs to take multiple Readables and act like a single Readable to ComicReader and other system stuff.
  - Volume details should be editable similar to Comics and inherit only what needed.
  - Volume should follow CRUD when interacting with the DB.

### Details
  - **Tags:** Some tags will be volume specific (i.e short-stories, best-seller, etc) and be added to the volume. But expect tags to be computed from all children.
  #### Unique props
    - **Chapter List:** Unique names for any number of chapters (not linked to Comics)
    - **Title:** Unique ofc
    - **Page_mapping & hidden:** This is a long one sorry
    - **tags, artists, etc:** All other attrs are computed sets from Comics Contents

### TODO before:
  - virutal_flag needs to be added (and grabbed from previous lib), and the index needs to be added from the comic file without losing that reference during serialization. 
  - hidden_pages needs to be implemented, with page_mapping overriden in some way that returns a good output to ComicReader. Also affects pageNum.

### What's absolutely needed?
#### Database
  Lots of database logic to put here. I did some of Create/Delete a while ago.
- CREATE: Add Vol_id, with content list. Use pointers to serialize to ids in DB.
- READ: Lots of cases I'm working on.
  ComicReader wants current chapter, next/last chapter & entered new chapter signal.
  Page_mapping needs to match Comic/Readable params
- UPDATE:
  Same as Readable, but underlying updates need to bubble up
- DELETE:
  On Volume Delete, Delete all virtual comics (assumption is virtual is for Volume use only, so if deref, delete)
  Comics need to delete links to Volume

#### Volume creation
  I already did a dropdown that does a lot of work. Will redo that in a bit.
  CreateVolume lets you add to ContentList and swap them.

#### Volume Editor
My thought is to allow DetailPane to use each readable, and have an internal button for swapping. This way I don't need a new widget or tabs, I probably need to do some special handling for Volume indexes. We'll see.

### Optional
  PageEditor: Helps organization Comics & Volume pages, but would need a lot of work for this and handle the Comic changes.
  Auto-Chapter: Detects nested folders or pages > 5 with similar prefixes, but ask for user confirmation.
  Add From ComicFile: (eventually) should let you add from ComicFile directly to Volume, creating a virtual Comic in the process

### Page Mapping & Chapters

  I went back & forth on chapters vs. v_comics, here's my decision.
  The benefit of chapters is easy add / change contents.
  V_Comics has everything else- so if I ONLY give v_comic the benefit of add/change contentList I have what I want.

  My best thought on this is dynamically generating v_comics for a specified ComicFile. Then everything in PageEditor works, dynamic v_comics allow re-mapping but external ones do not (but the whole thing can be dragged).
  Then I have the benefits of details, externalizing the comic & etc, but it remains dynamic.

  How this will work is the following. 
  PageEditor will have "Chapter Tags" which will do nothing. On Save:
    - Volume calculates the chapters, making a group of chapter - [comicFile, page mapping].
    - Volume checks it's contentList.
      - If its a comic, it should be impossible to edit this pageMapping. Discard
      - If a v_comic, check if this Volume is the only parent of this comic (volume_link)
        - If shared, treat as a Comic (uneditable as another Volume is using this) 
        - If unshared, edit the pageMapping directly (owned)
      
      The goal is a Comic/ shared v_comic should be uneditable as the point is we're "using" the information of a comic, and can only change it if it's owned.
    - Update the v_comic pageMapping when necessary. 
    - If there are more chapters than v_comics, make a new v_comic duplicating the root comic.
    Now, no other changes are needed for the page changes.

### TF with Page Mapping
  Ok so if I want universal Volume page-mapping to work, lets think this out.
  I need a group data structure for indexes with re-order with hidden.
  Could be page_order + hidden_index = page_mapping, because hidden needs order.
  Or page_mapping + hidden_w_index = page_order, only getting used for PageEditor

  Disabling page_reorder until I find a use-case. Hidden/Visible for Volume will exist in Page Editor.
  1. Comic/Volume specific pages are handled by visible/invisible
  2. Volume specific order within a Comic I don't know
  
  NOTE: OMG I thought of a use-case. 
  There are comics with no-dialogue versions, but the uploader was dumb and has pg1-pg1_clean-pg2-pg2_clean. I can split them properly this way.

  Ok so I've thought about the cases.
  [page_num]
  If page_num changes, unless I have a name -> index link (or image -> index since names can also change) tracking is impossible- so I have to ditch that info, and enable the new indexes.
  [reorder]
  I can track the reorder relative to the page_mapping
  [visible]
  If Comic hides a page that Volume is visible, do nothing (assume Volume specific)
  If Comic shows a page that Volume hides, show (assume Comic specific)

  Will elaborate on Volume page editor in PageEditor, but its currently unnecessary.
  But page mapping, visibility, cover & chapters will be editable there.

### ContentList

So this is the new ChapterList - what Readables make up the pages of Volume.
I renegged on the idea of forcing Virtual Comic -> Chapter, I'll have free-floating chapters in a 'title - page_idx' format.
The point of comic tags is to hitch onto Comics when flag is swapped, so ignore all details; they are purely comestic.

Otherwise they work how you expect, pushing their page_mapping & tags upwards for Volume's use.

### ComicReader stuff
  Chapter select & iteration is all I need for UI
  I already have most of this so whatev
  
  Also page number but that will go into the volume pagemapping code



## Shelves
Shelves was basically got yeeted for Filters, which is just better.
I didn't finish the implementation cause of UI stuff again, but its there yes.

## UI Improvements
### Main Menu
---
  I've basically redone this with the mock
  List of main icons:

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

### Table Widget
  Tables in QtWidgets look awful. It has the 1999 Excel dumbass row/table line formats instead of something clean.
  This goes under UI though.

## Database
### Delete files

Current impl, move this to impl. I've already tested and verified all of this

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



## Scripting
Will put way more notes here

  Input: 
  1. SearchExp.Chain for list of readables
  2. python action to occur on each Readable

  Output:
    1. give list of all readables affected
    2. and the diff between each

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

## FuzzyMatch
  See [FuzzyMatch](notes/FuzzyMatch_Impl_Notes.md)
  Basically no work right now, I've tweaked it to a good state.
  There are a bunch of details about how it works and improvements I made here.

## SearchExp

  See [SearchExp](/IMPLEMENT_NOTES.md#searchexp) for details on how it works.

  Its done excluding brackets and some edge cases.
  Will not be working on it for a while.
  UserParser will eventually be needed when dates are implemented, and those compare functions are added.

### UserParser
  I've basically wrote the SearchExp parser and eval parser into classes, which makes it super easy to extend and reason about. I'll do the same for UserValueParser, which also makes it really easy to reason about types and run multiple types concurrently.
  But it WILL take 3-4 days, so I don't want to do it soon. The only use-case for date is lastRead/downloadTime.

  I shelved this cause the performance is unimportant when I cache the YAML parser.
  

  #### Actual implementation notes for future self
  No, don't try and mash the date / number parsers together.
  It's difficult and it makes hard to work to cover any edge-case in parsing (like the day/month issue) and like the regular parser, would be a pain to extend.

  Each parser will work in parallel, and when they fail they'll simply stop parsing.
  Parsing types:
  0. Sequence - Keep track of closing bracket. There is no use-case for nested collections. Attempt to match all types if possible (if first element is a number, all elements should be numbers.)

  1. NUMBER: eval - at start, parse digits and .
  2. A_DATE: Using ISO so parse based on this.
  3. R_DATE: Parse like number, and just check if it ends in duration. loop for multiple
  4. BOOL: compare to true/false string
  5. STR: Anything not in the above. Strip enclosing quotes.

  #### Final-Type
  There are basically cases where value can be 2 types, i.e 22 is a number and string.
  String will always be considered the lower type because any value can be converted to a string.

  The Eval system already handles causes where a string is a valid fallback

  #### Index Types
  I don't remember why I wrote this, but the data-type of Indexes are strings; I can always make a complex comparison if the propValType is an index by adding all aliases instead of caring in Parser.


  #### Abstract Date
  This of course hasn't been done yet- no dates have been exposed. It also requires a big update to the ParseUserValue which is why it's been left out.

### Type Hint & Error handling
  Type hint is fine currently.
  However there needs to be another pass when evaluating, such as checking property names, types, order, etc. That's a future goal.

  For error-handling, I want to add a popup/swiggly line as well as a highlighted (this is wrong because X)

#### NOT
  I said NOT isn't necessary but I thought of a use-case
  Say I say
    "Give me all comics that are greater than <NUM> pages AND from artist <NAME>." That query looks like pageCount > <NUM> & artist # <NAME> .
  But if I do the opposite
    "Give me all comics except <same thing as above>", the query is !(pageCount > <NUM> & artist # <NAME>) which actually is (pageCount <= <NUM> | artist !# <NAME>).

  It's a weird use-case but doing NOT brackets is the same as doing regular brackets with extra parsing.


#### BRACKET
  This is pretty simple- the SearchChain has a new type of OPEN_BRACKET / CLOSE BRACKET.
  Eval can handle the logic, only Value parsing cares about this.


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
- [ ] update icons and etc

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
  - [ ] Import new Folder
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
- [x] Toggle options for Volume/Virtual
- [x] PgUp/PgDown to scroll to end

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
- [x] Smooth-scroll pages
- [x] Show Volume details

### DetailsPane
- [x] Add comic book details in form
    - [x] Editable fields
    - [ ] Drag button 
- [x] Add page editor/viewer
  - [ ] Drag and drop for page title (?)
- [x] Add volume links
- [x] Volume ChapterList Editor
  - [-] Extra panels for ChapterList
- [x] Swap between textfields with shortcut (PgUp/PgDown)
- [x] Auto split titles

### DatabaseView
- [x] ComicFile
  - [x] Deletion support
- [x] Comic List
  - [x] Deletion support
- [x] Volume List
  - [x] Deletion support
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
- [ ] TableWidget improvement

## Scripting
- [ ] Make script icon and tab (class)
- [ ] Make script to generate comics based on unlinked comicFiles
- [ ] Make thumbnails based on current comics
- [ ] Generate titles/artists based on filename
- [ ] Make it able to read from file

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

## Icon
  - [ ] Redraw all icons