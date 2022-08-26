# Implementation/Schema Notes

Putting assumptions/schema here so goals/features is not cluttered.  
Contains code stuff and class explanations, will remove most of these as I write and implement the classes and write comments there.

# TODO List:

### Startup
- [x] Threaded startup
  - [x] basic threading
  - [x] Optimize startup thread (GUI freezes when multiple updates go in a row)
  - [x] Swap to QRunnable/ThreadPool to be more flexible
- [ ] Read from file database* for fast load
- [ ] Settings to remember last opened tabs

### Overall/Main Window
- [ ] Styling for the whole app
- [ ] Remove top window thing, (the header)
- [ ] Add status bar
  - [ ] Update the status by adding to the text unless a clear comes in.

### Left Sidebar (Activity)
- [ ] Home icon should switch to Home tab
- [ ] Better icons & labels on left sidebar
- [ ] Shelves (List) Lists
  - [ ] Add collapsable list widget
  - [ ] Add + widget to shelf

### CenterTabs (Contains library, comicReader & options)  
  <sub>Prob swap to custom tab + stack widget so I can scroll the tabs without moving stuff</sub>
- [x] Display comicReader
- [ ] Override all the key inputs (Ctrl+tab/Ctrl+Shift+Tab can stay)
- [ ] Tabbar tweaks
  - [ ] Scroll only scrolls bar, doesn't switch tabs
  - [ ] Put button on right to show all opened comics in a dropdown
- [ ] Home tab should not be closeable?
- [ ] Search bar (pin this either at left toolbar or below tab bar)

### Library
- [ ] Move to its own class
- [ ] Layout
  - [x] Grid Layout
  - [ ] Create Flow Layout (height determined automatically, width is per image based)  
      <sub>Layout dynamically based on image width, height is fixed based on icons</sub>
  - [ ] Widget should fit width but scale dynamically in height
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
- [ ] formalize loadPage, loadPageNum & getPage differences
- [ ] Write ComicData object (for data outside file)
- [ ] Search
  - [ ] Create objects for tracking parsing
  - [ ] Create simple parser  
    <sub>Major time save if I keep track of objects parsed by index. Then I can do a string comparison first</sub>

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
- [ ] Show comic details
  - [ ] Show tags / tag colours
  - [ ] Add title
- [ ] Tooltip showing tags, artist name and extra
- [ ] Styling when comic is selected

### ComicReader
- [x] Show pages in order
- [ ] Add curr_page num
- [ ] Debug (show loaded pages)
- [ ] Title
- [ ] Add Mouse Controls
- [ ] Full Screen Comic Reader 
  - [ ] (note details sidebar should still be available?)
- [ ] Indicate read direction
- [ ] Use minimized scrollbar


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

Library: List of comics within a folder.
Shelf:   List of comics defined either by the user or a search function.

# Search
A realtime search is available for any library/list by searching all values of the comic/volume in the current library/shelf.
By typing a string that is dynamically parsed, the visible comics in the list will be reduced. The same syntax for searching is also used for creating auto-shelves.

Here's the syntax for entering and searching stuff.

`prop=value` 
- Property=value is the default comparison.
- prop: is some property of a comic/volume/page.
- =: is a typical comparison operator
- value: is a value when valid, keeps the comic in the search bar. 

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
- `&`/`|` : and/or to join multiple statements (could also use and/or but since these are keywords, it might mess up titles)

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
Horizontal : 1.8:1 or more. Usually for spreads or banners

### Panel
By default most pages are in "vertical" format. Panels are formatted for vertical by default, the default height is based on this. 

Vertical: Match height with aspect ratio  
Square: In flow layout, match height w/ aspect  
Horizontal: In flow, keep layout until 1:2.8 width. Then cutoff  
Ultra-vertical: Draw with 1:0.5 aspect ratio. Fade out lower part

### ComicReader
The overall comics might be vertical, but an individual comic can have different formats, if not various formats. Priority is to display the page horizontally centered without exceeding certain width limits.

However horizontal pages should be treated differently if all content is this size (Western comics). So
If majority of content is vertical, horizontal pages take the same ratio.
If a majority of content is horizontal, set to max width.

And of course there will be manual overrides for all of the above.

Vertical: set size to min(curr, 1280 * 1.2)
Square: set size to max width
Horizontal: vertical majority (ratio), otherwise max width


Eventually:
  - Change the page width based on the native res
    If there's a page that's wider than other pages, display 
      1) the left/right side as 2 pages 
      2) a double spread that fills the screen

  - Change scroll speed top/bottom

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
