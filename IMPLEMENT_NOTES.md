# Implementation/Schema Notes

Putting assumptions/schema here so goals/features is not cluttered.  
Contains code stuff and class explanations, will remove most of these as I write and implement the classes and write comments there instead.



# TODO List:

So a little stuck on what to do next. There are a few things to note

Code cleanup- everything's in 3 classes now and its hella confusing
Search - separate searchbox to module, emit event when typing
Suggestion - Show suggestions for certain indexes
Library - Rewrite layout so I can animate it and scale it properly
ComicReader - cleanup on styling & controls
Details - Add detail view and editing for comics
Options - Have to track adding comicFiles & etc in scripts tab

So I think the main thing is I need the DB up and running so I can start to save and work with indexes. Then I should make thumbnails so I can get the main app running faster

## Current work (This para will get constantly updated)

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


# Descriptions

More descriptive text for stuff that doesnt fit well in checklists or need to be explained

## Terms
Comic: list of pictures that make up a single comic  
Page:  Single image/gif. (Pamphlet? page is a bad name)  
Volume: list of comics that make up a volume  (collection?)

Library:  List of comics within a folder* or the whole database
Shelf:    List of comics defined either by the user or a search function.
Panel:    Viewable Tile with comic/volume details in a shelf/library

Index:  Searchable property on a readable object


# Search

A realtime search is available for any library/list by searching all values of the comic/volume in the current library/shelf.
By typing a string that is dynamically parsed, the visible comics in the list will be reduced. The same syntax for searching is also used for creating auto-shelves.

Here's the syntax for search. Note evaluation is left to right.

## Syntax
This is a single searchExpression
`<obj>.<prop> <comparison> <value>` 
- <obj>         type of object
- <prop>        is some property of a comic/volume/page.
- <comparison>  is a typical comparison operator
- <value>       is a value when valid, keeps the comic in the search bar. 

### Operator
`<searchExp> <operator> <searchExp>`
- <operator>    an logical operator that combines expressions

### Edge cases
> `<prop> <comparison> <value>` or `.<prop> <comparison> <value>`
Valid, the default object becomes all objects in library/shelf

> `<prop> <operator> ...` or `<prop> <comparison> <operator> ...`
Invalid, but all text before the operator is considered a prop if a comparison cannot be found.

> `<searchExp> <operator>` or `<operator> <searchExp>`
Invalid cause operator is not between 2 valid expressions. SearchExp 1 is validated by itself

> `<searchExp> <searchExp>`
Invalid, without a logical operator, searchExp2 becomes searchExp1.value+searchExp2
If searchExp1.value is enclosed in quotes, treat as searchExp1 OR searchExp2

> `<searchExp> <comparison> <searchExp>`
Invalid, but both searchExp are valid and are treated as searchExp1 OR searchExp2

> `<operator> <operator>`
Invalid but the operator is treated as operator TRUE operator


### Properties
- `.<prop>`: This means the property is 
- `title`|`t`: Title of the comic (includes both eng & original)
- `title_eng`: English title of the comic
- `title_org`: Original language title of comic
- `artist`|`a`: artist name(s)
- `tag`|`tg`: tags. approx. is not allowed here

### Comparisons
- `=`: exactly equals (case-insentisive)
- `~`: approximately equals (string). For integers this is +- (10%+5) 
- `>`/`<`/`>=`/`<=`: typical int comparisons (date/int) only

### Logical statements
- `&`/`^` : and/or to join multiple statements 
NOTE: Not doing unary NOT, cause its annoying and I'm tired of expanding my class
There's 


## SearchParser Notes
Letter by letter parser makes string -> searchExpressions.
Except the format of a tuple with `(<searchExp>, <searchTerm>, <searchExp>...)`
Each is tagged valid if the filter should use or ignore it.

Parser also returns a type hint for colouring/marking searchExp locations.
It only stores valid attributes/properties, so a searchExp with only a prop will have 1 type-hint and not 1+3 empty ones.


## Fuzzy Match
So the idea was to use Sublime's fuzzy matching to parse the titles, artists and tags. However its very likely I dont need it because for the most part, matching substrings is very good. The fuzzy matcher works for filenames/functions rather than titles, but I'd love to try something more suited for my use-case.

Lets think some examples:
Exotic Syndrome -> Exo, Extic, exotic synd, ex syd, ex snyd
A Loving and Lewd Ox -> Ox, Lewd Ox, lwd ox, loving lewd ox
The Lewd Pink Girl is for NTR as I Expected  -> Lewd NTR, Girl Lewd NTR, Pink Girl NTR
Diary of a Vixen -> Vixen, Vixen Diary, Diary Vixen
Welcome to the Demi-Human Medical Center -> Demi Human, Medical Demi-Human, Medical Human

Yuriko-san no Ninkatsu Kiroku -> 

So order shouldn't matter in checking then.
For Japanese names, makes sense to emphasize same word letter matching over English words due to constant mispelling

As recommended by ForrestTheWoods in https://www.forrestthewoods.com/blog/reverse_engineering_sublime_texts_fuzzy_match/

    Score starts at 0
    Matched letter: +0 points
    Unmatched letter: -1 point
    Consecutive match bonus: +5 points
    Separator bonus: +10 points
    Camel case bonus: +10 points
    Unmatched leading letter: -3 points (max: -9)

Some thoughts:
    Separator bonus is huge, ignore camel case
    Consective match should be improved but per word for Japanese mispelling
    Trying to best match per word is better than letter -> word comparisons


## Index
Here IndexTerm is any word that can be indexed aka artist/tag/group
Check: terms are unique across groupings, an artist:term =/= a tag:term??
Check: Should terms include spaces? No reason we should treat blah blah = blahblah

For search, I need to have a class that can be compared case-insensitively but can store the Camel Case version for Fuzzy Searching

So for the grouping termSet & booksByTerm, each term is stored in the termSet.
When a new book is added/changed, the term is converted into the IndexTerm, meaning the comparison is case-insensitive. A helper function then checks the termSet and retrieves the most up to date term or stores the Term if not existing.

When searching for a term, the entire Set can be searched in order or an exact match can be made in O(1). 

Ok I have to start rolling this into a class since its getting complex. Set does not have O(1) retrieval, only O(1) checking.

So index must be
1) Case-insensitive and hashable including the indexFlag
2) Terms and Indexed values should be retrievable in O(1) via the hash 
3) Terms should be listable for searching

1) Special class for hash + replaceable key
2) dict {key:key} for the O(1) term retrieval
2.5) dict {key:set(comic_id)} for the O(1) term retrieval
3) dict.keys for key iteration

```YAML
  indexTerm : {
    true_str: str,
    hash_str: str,
    hash: int
  }
```

FLOW-ADD
ComicReadable gets added
Indexes are generated/retrieved on the ComicReadable
When ComicReadable is added to library, indexes are updated

FLOW-MODIFY
ComicReadable indexes get saved to buffer before edit
When modify complete, 
  - generate removed indexes
  - retrieve new indexes





# Features 

## Image sizes

Comic books tend to be A4-ish aspect ratios around 1:1.4, but this differs a lot per book and per page. A consistent way to handle this is necessary.
Pages are catergorized as such: 
Ultra-vertial: (unclear) but manga thats very tall/long
Vertical : 1:1.4 size, manga pages
Square : 1:1 or 1.3:1 size. Most square-ish
Horizontal : 1.8:1 or more. Usually for spreads or banners or just different stylized content

### Panel
By default most pages are in "vertical" format. Panels are formatted for vertical by default, the default height is based on this. 

Vertical: Match height with aspect ratio  
Square: In flow layout, match height w/ aspect  
Horizontal: In flow, keep layout until 1:2.8 width. Then cutoff  
Ultra-vertical: Draw with 1:0.5 aspect ratio. Fade out lower part

### ComicReader
The overall comics might be vertical, but an individual comic can have different formats, if not various formats. Priority is to display the page horizontally centered without exceeding certain width limits.


If majority of content is vertical:
  - And current page is around double the aspect ratio, display as spread, meaning use vertical aspect ratio and set position to left/top scrollbar
  - Else display as max width because this is likely a banner
If majority of content is horizontal:
  - Display as max width

And of course there will be manual overrides for the above per page.

So thoughts about horizontal after implementing some versions. Its hard to test this since the examples are sparse but:
Essentially it's so rare AND not reliable (for Western comics) to find spreads. Most horizontals I found* are banners or just a wide photo. Even if it IS a spread, sometimes resolution is changed so you can't compare the photos together. Sometimes the pages are separate, sometimes they're joined. As of now, I can't tie these in a nice math bow. I need more info and I'm going to use horizontal_max_width now while I gather information.

PaiFellaLady has 2-3 spreads but they are joined pages.

- Switch to a particular volume without losing position in the current reader
- Support the mouse-wheel click

Keyboard Keys:
up/down:    scroll page
right/left: next/prev page
Esc: Close viewer
0/Numpad 0: Return to the first page
Numpad 1/2: Switch tabs

Mouse:
Mouse wheel: scroll
Left/right of img: next/prev page
top 100px: return to 0

## Volume vs. Comic explanation

Simply, Volume is a group of Comics.  
Comic represents a single chapter/story.   
Volume can be a either: a sequel of similar stories or an anthology of stories.

When accessing panels, you can open a comic or volume. Opening a volume acts like opening multiple comics in sequence, but you edit individual comics. Editing the volume data is in a stacked tab. You can go seemlessly between a volume and the comics it edits, and you can also hide/show only volumes in library view.

### FileLink

`{comicFile, [start_idx, end_idx]}` end is exclusive
Cause of comics/volumes, 1 folder/zip =/= 1 comic. So this goes comic -> Comicfile
Comics hold the page order so it's not included here

Filelink is deprecated, instead Comic uses
comicFile:  file-link to file of pages
pageRange:  start_idx, pageCount. The range that's considered the comic's juristiction
pageMapping: [...idx] ordered page_indexes. User can change order/remove

Volumes just link to Comics so it overrides their getPage functions
There might be a case where a volume wants to override the pageMapping, there it would be easier to override the pageMapping during the getPage function than other stuff.


### Prefetch

The initial idea was the file-like-object would handle preloading images, so you would just fetch whatever page you wanted while file handled memory. 2 things complicated this
1) Objects like ComicPanel only want 1 page, and ComicReader wants to load images on its own time without prefetching and locking the GUI thread.
2) Using thread lazy-loading, you want to define how much you prefetch so it can be done in parallel instead of synchronous
3) The main issue seems to be not file-IO but displaying, so it might not matter

For those reasons, I'm removing prefetch logic from ComicFile. ComicPanel can schedule the cover_page load manually and lazy-load, ComicReader can do the same. Prefetch can become something managed by the UI and not the file.
Also the edge case- you can open multiple files, close them and comicFile will not free that memory. The UI has to know that the file is no longer needed and unload it. Also the UI can keep a reference while the comicFile unloads it (though prob just a QPixmap).

### Other

Take a look at libjpeg-turbo for faster JPEG decompression




# Schema

## ComicFile
This is the representation of the file on disk
``` YAML
  type: enum          # File type
  filename: string    # name of folder/zip
  fileath: string     # library is the file path
  # comicFile: ComicFile # ComicFile for File Type
  pageCount: integer  # Number of files
  prefetch: int       # num images to prefetch when retrieving a page
  directoryList: [string] # names of images in alphabetical order
  loadedPages: [qimg]
  loadedIdx: [int]
  fileHash: sha1_hexdigest
  torrent: # torrent file link
    filename: string
    hashStr: hash
    name: string
```

## Database
Singleton of the current database
> comicId is a incremental string id assigned to each comic/volume
>     c_## is comic, v_## is volume.
> fileHash is the SHA1 hash of the entire file.
> Comic_id/volume_id exists for writing, 

``` YAML
  comic_list: {comicId: Comic} 
  volume_list: {volumeId: Volume}
  nextComicId: int
  nextVolumeId: int
  smartShelfList: [
    {
      title: string
      query: searchQuery,
      hidden: [read_id],
      hideVolumeByDefault: boolean
     } : SmartShelf
  ],
```

## Index


## Comic
A single ComicBook and data about it
``` YAML
 comic_id: string (formatted as c_###)
#  filename: string
#  file_type : enum # (Folder, zip, 7z, gif)
 volumeLink: [Volume]
 comicFile: ComicFile
 pageRange: PageRange(st_idx, pageCount) 
#  chapters: [{name, start_page, end_page}]
 coverPageIdx: integer
 hiddenPages: [integer] # Less storage
 pageList: [integer] # NOTE: Keep this or keep hiddenPages
 pageCount: integer # computed
 skipCover: boolean
 readHistory: [date] # Expire after 14 days
 downloadDate: date
 details: # internal details for the comic, not digital
    title: string
    jpnTitle: string
    artistList: [term]
    group: [term]
    tags: [term]
    characters: [term]
    series: [term]
    language: enum
    scanlator: term # Might not keep this
    create_date: date
```

## Volume
``` YAML
  volume_id: int
  volume_title: string
  page_num: integer # computed from comic_ids
  comic_links: [comic_ids] # ordered
  volume_type: enum # Story, Antology
  details: {
    artists: [], # computed
    coverPageIdx: int
  }
```
