# Implementation/Schema Notes

Putting assumptions/schema here so TODO/Features/Readme is not cluttered.
Contains code stuff and class explanations and implmentation details, might remove some as I clean/reorder stuff

I really need to break up this file, its actually huge.


# abroad thoughts
- Error needs to be thrown for certain warnings during PyInstaller for missing modules. Had a build without PyQT I needed to track down.
- Auto-save should not occur during the read phase of comics as it messes up the parsing of that folder*
- On old PC, all QT functions need to be type-checked for non-float values
- Maybe preload the thumbnail folder to get images into memory faster?
- Put VS build/run/debug into the git so I don't need to remake it per PC
- Rebuild clean testing/debug folder?
- Instead of doing Files then Readables, build fake files (dont open) then load thumbnail from file or from CF so loading files doesn't cost read-time. 
- Add byte-size to details
- Add option to open page from details


# Terms
Explaining some Terms that I'm going to use a lot

## Comic Reading
| | |
| - | - |
| Page: | Single image/gif. (Pamphlet? page is a bad name) 
|Readable:| Comprising of comic/volume, a collection of readable objects. <sup>Usually has a details object with user defined info<sup>
|ComicFile:| File on disk where pages are stored
|Comic:| list of pictures that make up a single comic  
|Volume:| list of comics that make up a volume  (collection?)

## Organization
| | |
| - | - |
|Library:|  List of comics in the whole database
|Shelf:|    List of comics defined either by the user or a search function.
|ComicPanel:|    Viewable Tile with comic/volume details within a shelf/library

## Databasing
| | |
| - | - |
Index: | Searchable & indexed property on a readable object. See ##Index
IndexFlag:| A unique flag that identifies an IndexTerm as part of an Index
IndexTerm:| A Single term within a index.
IndexSet:| This wraps a set-like property around IndexTerms

## File-System
| | |
| - | - |
ComicFile:| File on disk where pages are stored
RootDatabase:| The 1st source of truth for Doujinsee. See #File/Comic/Database structure 
DirDatabase:| 2nd source of truth. Applies only to that directory
MonitoredDir:| Directories to search for new comicFiles



# Search

So the big advantages I plan is easy tagging, and flexible searching. So there's a lot of time spent on making search GOOD, and that's this block.

This is used for filtering library/shelves or creating smart shelves. 

Because there are only 2 valid search cases:
  - Case 1: I type something specific like a title or tag without the prop name. If its specific enough, searching everything doesn't matter. If it isn't then if there are enough results that I need a specific prop name then I should take the time to do that.

  - Case 2: I want to type a title/tag/artist but I don't want to pick a specific one. There I should use the compressed search syntax case or the full syntax.

So searchWidget will handle both situations by checking for the searchExp.operator

### Generic Search
-----
If no comparison operator is found, this is treated as a generic search. The search function will check if the searchStr is a substring of the title, artist, group or tag of all valid readables in the shelf/library.

It does not allow for fuzzy matching as that takes too long to perform.

# SearchExp
SearchExp is an expression that filters a bunch of Readables.
Think of it as a logical if statement for them. Not only can this string be dynamically parsed, it can be chained multiple times.

If you try and filter a property that is not available on that Readable, it is treated as False.

## Syntax
This is a single searchExpression.  Note evaluation is left to right.
> `<obj>.<prop> <comparison> <value>` 

| | |
|-|-|
`<obj>`|         type of object (readable, comic, etc) (optional)
`<prop>`|        is some property of a comic/volume/page. (title, tags, etc)
`<comparison>`|  is a typical comparison operator (>, <, ==, etc)
`<value>`|       is a value when valid, keeps the comic in the search bar. 

### Operator
>`<searchExp> <operator> <searchExp>`

| | |
|-|-|
`<operator>`|    an logical operator that combines expressions

### SearchExp Cases
> `<prop> <comparison> <value>` or `.<prop> <comparison> <value>`  
Valid, the default object becomes all objects in library/shelf matching the query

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

### Parser Notes
---
Should return SearchExp, Operator, SearchExp...  
Each SearchExp can be checked for validness or not

Parser also returns a type hint for colouring/marking searchExp locations.  
It only stores valid attributes/properties, so a searchExp with only a prop will have 1 type-hint and not 1+3 empty ones. Do not colour based on this typeHint

### Properties
- `.<prop>`: This means the property is comic by default
- `title`|`t`: Title of the comic (includes both eng & original)
- `title_eng`: English title of the comic
- `title_org`: Original language title of comic
- `artist`|`a`: artist name(s)
- `tag`|`tg`: tags. approx. is not allowed here

### Comparisons
- `=`/`!=`: exactly equals (case-insentisive) or doesn't equal
- `~`: approximately equals (string). For integers this is +- (10%+5) 
- `>`/`<`/`>=`/`<=`: typical int comparisons (date/int/float) only
- `v` / `^`: Find/Exclude an object within a sequence

### Logical statements (operators)
- `&`/`^` : and/or to join multiple statements 
NOTE: Not doing unary NOT, cause its annoying and I'm tired of expanding my class


## Value resolving and comparisons
-------
When comparing the searchExp value (str) to a Readable python data type, here's how that works.

Value is converted into a python object using YAML which handles int, float, strings & sequences. Since string is the default of anything not matching the primitive data types, this shouldn't error.

> <sub>Defining the DB object as `read.val` and the comparison as `comp.val`<sub>

- If a numeric comparison like `>` is used on a non-numeric type, throw error.  
- If a sequence comparison `v` is used on a non-sequence, throw error
- If the types do not match and the `read.val` is not a sequence of that type, return False.  
- If types match (non-sequence), eval the two ordered `read.val op comp.val`  

> In Python, a sequence might be converted into a set so equality can be done.
However with primitive types, this may not be necessary

- If `read.val` is a sequence, the following apply  
  - For [S,...] op S where S are strings:  
    Convert = to v and != to ^  
    Ignore ~ right now
  
  - For [N,...] op M where N & M are numeric,   
    treat < as does [N,...] contain 1 element < M  
    etc for other numeric comparisons

- If `comp.val` is a sequence and `read.val` is not, following apply  
  - For A = [A,...] (and !=) where A is Any type  
    convert to [A,...] v A or [A,...] ^ A by swapping values  
  
  - For N op [M,...] where N,M is a numeric type and op is numeric comparison  
    Throw error  

  - For A ^ [A,...], throw error  
    
- If `comp.val` and `read.val` are sequences  
    - Treat [] == [] as normal  
    - [] ^ [] split into multiple [] ^ S  
    - Ignore ~  
    - Ignore [] nop [] where nop is a numeric operation  

> TODO: Think about others when they come up


Also becoming quite obvious I need an additional flag for the approx operator
something like ~/23 or ~/5% to control the bounds instead of hardcoding it




# Fuzzy Match

The biggie.  
So another big thing is being able to approximately search indexed items with simple strings.  
Current fuzzy match attempts to find the best match per query word without overlapping. Inspired by forrestthewoods implementation but with several tweaks.



### Some General Non-Performance Improvements
---
- Because it starts to search from the beginning of the word as an anchor, it does not best match a case like: `wordbreak` = `break word`. It will only match word, and maybe break if its close enough to the anchor.
Thought is check per letter while ruling out letters that have been visited.

- It will sometimes prioritize small words over larger ones: i.e matching and/was/or over other matches. Might increase the adjacency match bonus to account of this, already did but gotta monitor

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






# Index/IndexTerm
An index is basically a unique case-insensitive string that describes a comic/volume in some way. Its intent to make it easy to add descriptive strings to Readables, and easy to search them when required. It should also be easy to get a list of Readables matching an Index. Unsurprisingly this requires a lot of logic to work this way.

Currently only artist/tag/groups are indexed. Each has a corresponding flag to identify it.

## Create/Validate Index
Index == Index when `indexFlag+str.lower()` equal, meaning that the case_sensitive string can desync from each other. This means an index must be validated by confirming its either 
1) not in the fullIndexDict 
2) the same as the fullIndexDict.  

Only validated indexes should be used placed in the database.

## Add Readable to DB
Once the index has been validated, a Readable can be added to the central database. 
1) Each index gets validated
2) The index gets added to a MasterIndexSet, which contains the indexes used so far from that tag.
3) The IndexAppendix (Index -> Readable) has the readable added to it.


### Notes to get deleted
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


# TextEdit & Index input

## IndexSet & Text Input
This is basically one of the really big things I need to get right, easy manipulation of tags and artists.

Im going to treat the index like a link/slack/discord name that cannot be edited. If I need to spell-check an index, its best to do it in the Index Editor and just replace the one in the details pane.

During input, the commas are not included in the highlight.
Comma, ENTER & TAB are used to trigger logic to add the current word to an indexList and retrigger highlighting. Letters not in the indexList are disgarded.

Here's how Im planning the hierarchy.
Textbox talks to SuggestWidget in a defined way that allows for TAB & search out of the box.

### Read-Only Text
CustomTextEdit now supports a read-only-text function, which locks text & the cursor around that text. The code speaks for itself but there's a lot of things to make it act like Discord names, but currently lacks mouse-support.

## IndexSuggestion

Suggestion box for getting index/string values into text boxes. Goals:

1) reuseable: Global widget I can reuse with any input widget. Can float on-top of the whole application for free.
2) generic: Works for any string/index needed to be added to anything accepting those.
3) flexible: Easy to setup, easy to integrate with other widgets/signals. Logic should allow for mouse/key input for selection and work the same for anything.

Still being tweaked but currently:
It only works with strings. When activated, it signals both the string selected & the index selected. The parent of the suggestionWidget/textBox is in charge of sending the strings and managing the optionList sent.

Also supports a colorList for background/foreground colours.
Also supports a filter that sorts/filters the string contents based on FuzzyMatch results.




# Features & UI

Ok this is where I describe HOW I want things to work/perform/do rather than pages upon pages for technical notes


## ComicPanel

With flow layout, image widths are no longer a problem. The FlowLayout will dynamically resize to make an image best-fit into a horizontal box.

The aim is to have multiple ways of displaying stuff. All contains the page count.
1. Full Panel mode, show the whole image with dynamic resize. Has a bunch of widgets for displaying side stuff.
2. Mini mode (see reference image). The Image is cropped into a smaller size and is displayed without extra detail info.
3. List mode with only an icon & table mode.


## ReadableLibrary

Its much better is to load as many ComicPanel's as possible (loading & parsing comicFile/Comic) from disk is super super fast. I think the amount of slots being spawned at once overloaded the app and crashed it.
I do have code to queue the additions but its kind of unnecessary, though Im keeping it as a fail-safe/for weaker CPUs

Contains a SearchWidget to filter comics
Contains a sort function that re-sorts comics

Might do a thing that groups panels? I don't like it so I'm not pressed


### Side Bar

In Full Panel, the side contains useful widgets to be hovered.
1. Rating - Show an icon that shows the rating of the Readable.
2. Tags - A bunch of coloured iamges showing the common tags. Might do a function that prioritizes certain tags + colours.
3. Type - Type of readable: Volume, Comic, etc

### Thumbnails
Making thumbnails for the panels needs to be done at some point and currently it's performed when ComicPanel asks to display the image for the first time. This seems performant right now but might change later. 

Its also the best time to ditch the QImage since I don't have a better place to do that


## ComicReader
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


### Image sizes

Comic books tend to be A4-ish aspect ratios around 1:1.4, but this differs a lot per book and per page. A consistent way to handle this is necessary.
Pages are catergorized as such: 
Ultra-vertial: (unclear) but manga thats very tall/long
Vertical : 1:1.4 size, manga pages
Square : 1:1 or 1.3:1 size. Most square-ish
Horizontal : 1.8:1 or more. Usually for spreads or banners or just different stylized content




# File/Comic/Database structure

ComicFile -> Comic -> Volume.
This data is stored separately, so a ComicFile can be edited independently to its Comic, etc. Seems to be the best way to indirectly tie files to comic representations.

## ComicFile

Represents file/folder on disk. Since this represents the content, its important to track this link to the Comic. Also this should be recoverable if the directory is moved or renamed. All the object is responsible for is retrieving pages/content for a high-level object.

The unique id for a ComicFile is the filename.
This means if the underlying content is changed in any way, the link is not broken to Comics/Volumes.
NOTE: But if the ComicFile is changed, do a reflow for all connected objects. Comics/Volumes need to recalc the pageCount/order? Or just leave it?

For the unique hash, I'm using the byte size of that content instead of a md5_hash. This is cause
1) Summing / reading sizes on disk is faster than md5
2) Torrent comparison is easy
3) This is only used when searching for an orphaned files. Will talk about this in-

### Orphaned ComicFiles

When a ComicFile cannot be found and there's an Readable connecting to it, it's considered orphaned. After importing the comicFiles from other monitored folders, Doujinsee will try and replace the ComicFile reference (via a Scripting thread/function). 

The criteria for a match is:
1. Is there a ComicFile with the same EXACT filename (`moved files`)
    S.E
2. Is there a ComicFile with the same BYTE_SIZE (`renamed&|moved files`)
    This is an easy way to match a file/folder. Now there's a possible collision, but it's so rare that I'm going to use it. It's a massive outlier.
3. Is there a ComicFile with a similar name via FuzzyMatch (`replaced files`)
    This is a best-match check assuming the file is placed by something with a similar title.
    There will be many edge-cases for this so might make this notice.

- Finally, should there be 2+ ComicFiles in a criteria match this, it is not changed and a notice is made for the user to resolve.

## Comic

### Natural Sort/Pages

So a pretty common issue is when you get pages labelled 1.jpg instead of 01.jpg, leading to 1.jpg > 11.jpg > 2.jpg cause 11 > 2. In order to enforce this I have to check break each filename to normalize it. These notes are to find the most efficient algo, or rather if it matters at all.

First, is string v. string better than string v. List[string] timing
Testsuite says string is about 5% faster, but the conversion should be added cause 
  If totals >= 10, only 9 pages need to be updated
  If totals >= 100, 99 pages need to be updated.
    Ignoring usecase of > 1000

Converting iterates over the string so using M as string length, thats N*M for baseline which is a lot. Trying to avoid that.

My current thought is len checks which is an N comparison. But I've been thinking about this for like AGES. Is there even a good algorithm better than splitting the string?
Optimally I can do substring replacement on affected pages, but ONLY if I verify that every page matches that pattern- which is really hard. 

I thought of an algorithm that has a POSSIBILTY of being more efficient. But the snag is I always need to verify the suffix before the number so I can't skip checking those.
I think I'm just gonna break the word down and save the suffixes to a buffer so the sort is faster.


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
