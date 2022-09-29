# Implementation/Schema Notes

Putting assumptions/schema here so goals/features is not cluttered.  
Contains code stuff and class explanations, will remove most of these as I write and implement the classes and write comments there instead.

# Descriptions

More descriptive text for stuff that doesnt fit well in checklists or need to be explained

## Terms
Comic: list of pictures that make up a single comic  
Page:  Single image/gif. (Pamphlet? page is a bad name)  
Volume: list of comics that make up a volume  (collection?)

Library:  List of comics within a folder* or the whole database
Shelf:    List of comics defined either by the user or a search function.
Panel:    Viewable Tile with comic/volume details in a shelf/library

Index:  Searchable & indexed property on a readable object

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

`Exotic Syndrome` -> `Exo, Extic, exotic synd, ex syd, ex snyd`
`A Loving and Lewd Ox` -> `Ox, Lewd Ox, lwd ox, loving lewd ox`
`The Lewd Pink Girl is for NTR as I Expected`  -> `Lewd NTR, Girl Lewd NTR, Pink Girl NTR`
`Diary of a Vixen` -> `Vixen, Vixen Diary, Diary Vixen`
`Welcome to the Demi-Human Medical Center` -> `Demi Human, Medical Demi-Human, Medical Human`

`Yuriko-san no Ninkatsu Kiroku` -> `yuri, yukiko, ninja`

So order shouldn't matter in checking then.
For Japanese names, makes sense to emphasize same word letter matching over English words due to constant mispelling

As recommended by ForrestTheWoods in https://www.forrestthewoods.com/blog/reverse_engineering_sublime_texts_fuzzy_match/

    Score starts at 0
    Matched letter: +0 points - Letter in input was in output
    Unmatched letter: -1 point - Letter was not found in output
    Consecutive match bonus: +5 points - Multiple 
    Separator bonus: +10 points
    Camel case bonus: +10 points
    Unmatched leading letter: -3 points (max: -9)

Some thoughts:
    Separator bonus is huge, ignore camel case
    Consective match should be improved but per word for Japanese mispelling
    Trying to best match per word is better than letter -> word comparisons

The way 'forrestthewoods' recursive methods works is generated the best positive match sequential letters. This works for small letters like his example: rrg, rtf, rag -> “Ragnaros the Firelord”. 
However I more want to match words as close as possible without letter order. I expect to write full words* if mispelled or missing letters, so an edited subtring would be best. 

I think my algorithm will be more like "match word to word as much as possible", try to maximize word comparisons.

----

I've been stuck on this for a few days so lets do it properly.
I need a fuzzy search scorer and stuff. Here are my requirements.

Words must match in any order. words must match even if joined or separated
`word break` = `break word`
`wordbreak` = `word break` & `break word`

Do not allow letters to substitute for different words.
For example:
  `Lunge` should not match `strange and lame` - well it can but the score will be worse
  but it should priortize the word bonus

Do not double up the same letter obviously 

Scoring
Matched Letter      +3
Matched Leading Letter +6
Unmatched Letter    -1
<!-- Unmatched Leading Letter -3 -->
Adjacency letter bonus +4
Word match bonus +10

Ok system works, but has massive downside cause random access causes combinatory explosion. (I should have expected this imo). What I want is a sort of score checker that can hopefully try and figure out what to prioritize without checking every single option.

Word restriction forces a lot of narrowing of the problem space.
However it doesnt work with the `wordbreak` -> `word break` example, and it has to span a word or break that rule.

Maybe a better idea is, given an ordered list, how can I maximize the value without brute forcing? It becomes this problem of 
1) Ok where's the best independent index for this letter
2) Ok whats the most adjacency bonus I can get with the given letters

----
Day 3 of thinking about this.
I think the method of "maximizing the value" can work if I look at the possible positions the letters can be in. Since adjacency bonus is better than leading bonus, I can eliminate positions that cannot get that bonus and work backwards to see what we lose for going for obvious wins. Then I can evaluate best possible positions by saying- "ok what do we lose if we use a letter here."
But this is still assuming every letter is individual and that's not what I want. The location of words should be important

So the idea Im working on is, take a starting letter as its unlikely for me to get that wrong. Determine if the next letter is close-by, giving a score for it. Then I can transverse only when score is high and quit out when I don't find matches.
(Funny enough this is basically the same algorithm as the original fuzzy search basically modified)

----
Havent even tested the word version, however I have to now sort the stuff and avoid overlaps. The algorithm sucks to write so let me outline it.

First, sort each word match from highest to lowest, add a (0, []) at the end.
Then based on the score, sort the combinations based on highest possible score to lowest possible score. This is like combinatory but with sorting. There's a way to do this by picking the next lowest change in order, but I'm not gonna do that. I'm gonna save the highest success and loop through everything.

----
28.09
So this might be my last main thoughts on the issue, I got something that's extremely performant and what did you know, 417K recursive calls means you have an error in there somewhere. IIRC the errors were:

1) Everytime a letter was out of index range, instead of skipping it would return a recursive skip result. Initially this would overwrite a previous FOUND value so when I corrected it to append, I realized that it caused MANY recursive duplications of skipped letter checks. This was around 3.5s but removing it from the central loop was around 0.5s also

2) By using list comprehension and trying to push the first letter to be handled by the recursive function, I added another bug. The list comprehension made N calls to recurse, then the internal recursion would then loop through all instances of the start letter and begin calling those (in range) which wasnt substantial but did add up. Was about 0.5s

That plus refactoring brought a worst case scenario down to 0.066s for 40 strings which is pretty decent. Correction, it takes 0.009s to do that. Its that good.

There's more optimization I can do with the combinations and caching similar results* but I don't think it will be necessary. Being able to search 1000 strings in 0.1s was the goal and since this has multiple worst case scenarios Im happy to move on. 
ALSO I found out the fuzzy matcher I was comparing myself to was using the naive version that doesn't compare every possibility to find the best match so I'm upset about chasing that dream obviously.

Some future things to look at before I make it public:
- Binary representation: Im sure if the whole matchList was treated like an iterable / generator I can do overlap comparisons faster and indexing will be same time complexity.
- Word based scoring system will reduce how much gets looked at per scoring phase. Could be a x2 or x3 speed up. Also more accurate for scoring additions
- Combinations doesnt not break currently if combination did not overlap since I didnt order the combination scores. Shouldn't be a huge speedup.
- Caching. So If I do 'no no no' as the query, each no is evaluated separately. I can cache intermediate substrings so even something like 'no note' can reuse the same 'no' portion. Knowing what letters have been visited on what words (maybe letters linked via graph) could cut down search area.
  Also caching the query_str breakdown, not gonna do too much tbf. But caching the word list breakdown will save a lot of iterating when doing future fuzzyChecks.
  
- Not relying on first letter so much. Need a different paradigm that can pick up slight mispellings and handle a word broken across multiple words.
- Might change the limit ranges to not include center

Still some bugs with combinations I gotta check out properly, Might be a score issue, might be merge tuple issue, could be anything.
Yeah its a score issue
Need to make an object thats just the positive scoring for this test (that doesn't fix the sorting/addition issue completely)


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
ComicReadable indexes get saved to buffer before edit lock is removed
When modify complete, 
  - calc the diff
  - remove indexes and handle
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

- Thumbnails - Thumbnails should be generated in the background; So it makes sense to generate that thumbnail as the comic is created or when its needed.
  If I do it on comic creation/details edited, then it should always be ready for use.
  HOWEVER loading all thumbnails into memory when library isnt open (also lazy-loading) means that I preload a LOT into memory, so Library should load it. WHICH MEANS threading time...

Ok side note: thumbnails should get loaded by the library/shelf using it. So once stuff gets loaded, I open the Library Tab and then it can load thumbnails. On a thread. Based on whats viewable probably.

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


# File/Comic/Database structure

ComicFile -> Comic -> Volume.
This data is stored separately, so a ComicFile can be edited independently to its Comic, etc. Seems to be the best way to indirectly tie files to comic representations.

## ComicFile

Represents file/folder on disk. Since this represents the content, its important to track this link to the Comic. Also this should be recoverable if the directory is moved or renamed. All the object is responsible for is getting data.

So the unique id for the ComicFile is filename > md5_hash > filepath+(approx filename). 
  - Because Folders cannot be hashed, the folder is zipped and then hashed

Its rare for filenames/contents to be edited, so when the file is not found, all libraries are searched for matches in filename, hash, approx filename. If not found, then the comicFile is considered missing and the user should either update Comics pointing to it or create a new file to match it.

## Database

In order to prevent import losses, a copy of the Comic Database is located on disk in the location of the comics under the `.dd_db` folder. (Comic Database is just ComicFile+Comic+Volume info without user settings)
This is where the ComicFile->Comic binding is and where the thumbnails will be saved.

Ok lets clarify this: There's startup/folder import which are very similar.

1. read the database if exists, get all Readable data
2. For comicFiles not in database, import comicFile and create Comic object (auto-import flag)
3. For Comics that have no CF, try to find it or flag as missing

- Note: when comics are imported, auto-generate cover_page thumbnails for panels
I think its best to generate this as the Comic is created so ComicPanel doesn't have to load images

## Comic_id
So comic_id was supposed to be a unique number but imports ruin that. So what do I do about this? I feel like I have to use namespaces per folder, but then Volume comic_ids dont carry over multiple folders which again defeats the point. 

Solution: When the database is written, both the folder-local & main files are written, they're given a namespace flag. Comic_ids are therefore unnecessary except to keep stuff organized, and due to how importing works I should treat imported comics as new comics and give them new ids.

Having said that, gonna write a main-file and leave import logic for later. I need to resolve the problem of Comic comparison (but you know it has no solution. Just use a ComicFile+approx(pagelist+Name) and let the user resolve it.
(There are so many edge cases please save me)

Better explanation:
Comic_ids represent a permanent reference to a comic object. Regardless of any contents, link, etc, a Comic reference should remain the same as editing a Comic should edit the object not the reference.
When exporting the DB, comic_ids are only necessary for linking to volumes. So for the Root Database which is considered the main(master copy), those ids are loaded back in and the comic/volume ids are set. Essentially, comic_ids are trusted.
But with importing folders, we discard the ids BUT keep the references. This is what namespaces is for, to keep references when the comic_id cannot be trusted.


## Volume vs. Comic explanation

Simply, Volume is a group of Comics.  
Comic represents a single chapter/story.   
Volume can be a either: a sequel of similar stories or an anthology of stories.

When accessing panels, you can open a comic or volume. Opening a volume acts like opening multiple comics in sequence, but you edit individual comics. Editing the volume data is in a stacked tab. You can go seemlessly between a volume and the comics it edits, and you can also hide/show only volumes in library view.

### ComicReadable -> ComicFile

ComicFile are purely file on disk access, the Comic object represents both what pages are accessed in what order. Thus Comic object contains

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
 volumeLink: [Volume]
 comicFile: ComicFile
 pageRange: PageRange(st_idx, pageCount) 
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
