# Implementation/Schema Notes

Putting implementations/schema here so TODO/Features/Readme is not cluttered.
Contains code stuff, class explanations and implmentation details, might remove some as I clean/reorder stuff

I really need to break up this file, its actually huge.

--------------

# Terms
Explaining some Terms that I'm going to use a lot

## Comic Reading
| | |
| - | - |
| Page: | Single image/gif. (Pamphlet?) 
|Readable:| Comprising of comic/volume, a collection of readable pages. <sup> Usually has a details object with user defined info like title, tags, etc <sup>
|ComicFile:| File on disk where pages are stored
|Comic:| Readable; list of pages that make up a single comic  
|Volume:| list of comics that make up a volume  (collection?)
|Virtual Comic: | Readable; the same as a Comic but stored only within a Volume. Cannot be indexed or accessed outside of the Volume
|Reader| Class that displays images to be read

## Organization
| | |
| - | - |
|Library:|  A list of comics in the whole database
|Shelf:|    Filtered list of comics defined either by the user or a search function.
|ComicPanel:|    Viewable Tile with comic/volume thumbnail and/or details within a shelf/library
|DetailsPane| Responsible for creating/editing Readables

## Databasing
| | |
| - | - |
Index: | Searchable & indexed property on a readable object. See ##Index 
IndexFlag:| A unique flag that identifies an IndexTerm as part of an IndexBook
IndexTerm:| A Single term within a index.
IndexSet:| This wraps a set-like property around IndexTerms
IndexBook| A class that wraps property names, flags, indexes & etc together

## File-System
| | |
| - | - |
DB_Manager | Class responsible for all edits to Readables and syncing Readable state, also writing & reading the database from disk
ComicFile:| File on disk where pages are stored
RootDatabase:| The 1st source of truth for Doujinsee. See #File/Comic/Database structure 
DirDatabase:| 2nd source of truth. Applies only to that directory
MonitoredDir:| Directories to search for new comicFiles

--------------------

# Search
-----
So a big advantage of Doujinsee is easy tagging and flexible searching. So there's a lot of time spent on making search GOOD and quick, and that's this block.

It's also used for filtering library/shelves or creating smart shelves. 

Currently there are only 2 valid search cases: Generic Search and SearchExp, because if you want more precise searching, you need to specify certain fields since SearchExp is more expensive than other options. When the filterText is a valid searchExp it switches to searchExp mode.

## Generic Search
If no comparison operator is found, this is treated as a generic search. The search function will check if the searchStr is a substring of the title, artist, group or tag of all valid readables in the shelf/library.


## SearchExp
-----
SearchExp is an expression that filters a bunch of Readables based on their data/properties.
Think of it as a SQL statement for Readable properties. Not only can this string be dynamically parsed, it can be chained multiple times. This gives programmable level flexibility in a user-defined string.

If you try and filter a property that is not available on that Readable, it is treated as False.
If the SearchExp is invalid, it is not evaluated at all. This includes chains, so if 1/2 are valid, only the valid one is used.

### Syntax
This is a single searchExpression.  Note evaluation is left to right.
> `<obj>.<prop> <compareOp> <value>` 
> `comic.title = The Last Stand`

| | |
|-|-|
`<obj>`|         type of object (readable, comic, etc) (optional)
`<prop>`|        is some property of a comic/volume/page. (title, tags, etc)
`<compareOp>`|  is a typical comparison operator (>, <, ==, etc)
`<value>`|       is a value when valid, keeps the comic in the search bar. 

#### LogicOperator
>`<searchExp> <logicOp> <searchExp>`
>`.title = One More Round Girl & .duration >= 1h`

| | |
|-|-|
`<logicOp>`|    an logical operator that combines expressions

#### SearchExp Regular & Edge Cases
> `<prop> <comparison> <value>` or `.<prop> <comparison> <value>` or `<obj>.<prop> <compareOp> <value>`
Valid, the default object becomes all objects in library/shelf matching the query

> `<prop> <logicOp> ...` or `<prop> <comparison> <logicOp> ...`  
Invalid, SearchExp is incomplete and ignored

> `<searchExp> <logicOp>` or `<logicOp> <searchExp>`  
Invalid cause logicOp is not between 2 valid expressions.
SearchExp is validated by itself and logicOp is ignored

> `<searchExp> <searchExp>`  
Invalid, without a logical operator, searchExp1.value can be unbounded without space/closing bracket.
If searchExp2 is evaluated correctly, this is treated as searchExp1 OR searchExp2

> `<searchExp> <comparison> <searchExp>`  
Invalid, but both searchExp are valid and are treated as searchExp1 OR searchExp2

> `<operator1> <operator2>`  
Invalid but the expression is treated as operator1 ignoring operator2

### Parser Notes
---
Returns a chain of SearchExp.Chain objects. These can be SearchExp -> logicOp -> SearchExp ...
Brackets should look like
OpenBracket -> SearchExp -> logicOp ... -> SearchExp -> ClosedBracket

A separate validator is in Eval to check for order correctness.

Parser also returns a type hint for colouring/marking searchExp locations.  
It stores all evaluated operators in a list compared to the chain

#### Properties
- `.<prop>` | `<prop>`: This means the property is comic by default
- `title`|`t`: Title of the comic (includes both eng & original)
- `artist`|`a`: artist name(s)
- `tag`|`tg`: tags. approx. is not allowed here
- `pageCount`|`pg`: pageCount of the Readable

- `title_eng`: English title of the comic
- `title_org`: Original language title of comic

#### Comparisons
- `=`/`!=`: exactly equals (case-insentisive) or doesn't equal
- `~`: approximately equals (string). For integers this is +- (10%+5) 
- `>`/`<`/`>=`/`<=`: typical number comparisons (date/int/float) only
- `<>`/`<=>`/`<>=`/`<=>=`: range check with sequence

#### Sequences
- `#` / `!#`: Find/Exclude a single object or subset within a sequence
- `#*` : Sequence contains any value from other sequence

#### Logical statements (operators)
- `&`/`^` : and/or to join multiple statements 


---------------

### NOT (and the lack of it)

Im not doing unary NOT (i.e !<searchExp>). Here is the reasoning.
1. Nearly every case where you'd want to do unary NOT can be covered by changing the operator. i.e = to != or # to !#
  - While I'm supporting bools, I will force you to use = so bool = True for easy reading and no implicit casting on certain types.
  
  - The only case is for multiple searchexp (!(<searchExp> & <searchExp>)) but that could be written as 
    <inv_searchExp> | <inv_searchExp> and be more clear.
    I.E:  !(artist # A & pageCount = 20) => artist !# A | pageCount != 20
    
    The 2nd one is more clear and more natural to how people talk.
    i.e ("Show all books that are NOT 20 pages long by Artist A" opposed to "Show all books that aren't from Artist A OR 20 pages long" )
  
2. The complexity to the parser, now that it's more flexible its possible but the parser likes SearchExp to be ordered so this would be on the chain level.

3. For unary NOT, not only is this complicated for non-bool types, the parser doesn't know bool properties before the Eval stage. Meaning a lot of bad parsing that's only detected very late.

I think this is the best solution for both a programmer (easier to parse) and for non-technical users (easier to say)
If I find a use-case for it, I might re-consider but I don't have one or foresee one until I do some advanced Shelving.

### Brackets & Quotes
Pretty common for these languages, but there are 2.  
[] - square brackets purely for value sequences, cannot be nested (no current use-case)  
() - for organization on the SearchExp level, explained above.

"" - Quotes are used to delimit strings in the value state.
There's some special parsing needed for this that will be handled in the userValueParser

### Value resolving 
-------
When comparing the searchExp value (str) to a Readable python data type, the value (CmpObj) needs to be parsed into a valid type first. The value can also be a sequence of those types, or an empty sequence [].  
This describes the 5 base types (ValidPropType)
***
1. **int/float => num** - i.e 12 OR 12.34, (int/float)  
  negative nums ignored (no use-case)
2. **a_date** - i.e 2023-12-03 (absolute date)  OR 2023-12-03T12:15  (ISO YYYY-MM-DD) format. Python type is Datetime  
  While I considered something less strict, it's just really hard to parse a date structure, and while I considered locale, what if you transfer a string between locales? I have to store that on the parse/repr.  
  I'm a proponent of that format anyway and its easy to parse. Sorry to the MM/DD or DD/MM fans but it helps with date_range, see below.

    Any date with limited precision for a range check can be considered a sequence with the range between the earliest and latest time of the range.  
    I.E 2025-12-03 -> [2025-12-03T00:00, 2025-12-04T00:00]  
    This will be converted to during the range or sequence checks, 
    - i.e date <> 2025-12-03 will be implied to be date within that range.

    For = comparisons, limited precision date will be considered as the earliest time.  
    Valid inputs:
    - YYYY-MM-DD
    - YY-MM-DD
    - MM-DD
    - THH:MM or HH:MM
    - THH(am/pm)

    For updates backfill, current date will always be filled in, i.e For 12-05 if year 2025 will become 2025-12-05, then earliest time will be 00:00.  
    I remember considering times in future might change but in ISO this will not happen imo.

3. **r_date** - 6D OR 6W OR 6Y OR 6Y5M 6H23m, (timedelta/datetime)  
  This is cast into a datetime at runtime. Can be negative or decimal.  
    h = hour; d = day; w = week; m = month; y = year

    To avoid the M = months/minutes issue without requiring the user to use T (which they may be unfamilar with), 
    (I'll think of something *shrug*)


4. **str** - any str like sdafasdf. "" forces str
5. **seq[] + above types** - [ any val ]
6. **empty seq[]** - [] special conditions for certain comp

> <sub>Defining the DB object value as `prop.val` and the external user comparison value as `comp.val`<sub>

Value is converted into a python object using YAML which handles int, float, strings & sequences. Since string is the default of anything not matching the primitive data types, this shouldn't error.
I might write a simple parser to make this faster, but currently it's not priority. String Values get cached so it's probably not an issue.

### Value comparisons

No Markdown tables, just text here.
Going to explain every command and comparison

#### Direct comparisons
= : Equals comparison. Primary does a DIRECT match.
***
| | |
|-|-|
str = str       |         str == str (lower)
[] = []         |         [] == []          | which is always True
seq = seq       |         set(seq) == set(seq)
num = num       |         num == num, num will be cast to the comparison type (int/float)
a_date = a_date |     datetime == datetime (might remove some precision)
a_date = r_date |     datetime == datetime

| | |
|-|-|
str = NON str   |     INVALID, False
[] = seq        |     INVALID, False
seq = NON seq   |     INVALID, False
seq = str       |     Apparently I had a thought that seq = val is seq # val, but I think that's not what equals is for. Either do seq # val or seq = [val] to be specific
seq = num       |     Length check
str = num       |     Length check, strs are sequences
num = NON num   |     INVALID, False
a_date = NON a_date |   INVALID, False

NOTE: So my issue is that; seq = num is weird because it should fail due to wrong typing, but it needs to do a length check. This implies that ~ does length cast, which implies that str = num does length checks. It might be best to disallow ~ from length checks & then cast str = num?

The issue is that its weird to make 4 extra operators for one obscure check. Maybe entirely disallow str = num & str * num, that case seems silly.

!= : Not-Equals comparison. Literally the opposite of Equals, does no special processing for any sequence.

~ : Approx. Designed to be like equals, but allow for some wiggle room
| | |
|-|-|
str ~ str       |       fuzzy match str to around 90%. Use the simple match not the fuzzy
[] ~ []         |       returns true
seq ~ seq       |       INVALID, use the # comparison for subsets. (Maybe match within 90% of elements?)
num ~ num        |      match with 90% of prop.val
a_d ~ a_d       |       match with 1 deviation of prop.val, so 10-02 would expand to 09-02 -> 11-02

similar to =, return False

#### Numeric Comparisons
Most of the numeric comparisons act the same so I will use * to represent <,>,<=,>=.

*: Numeric comparison. Do number compare unless otherwise
num * num       |      num * num with number compare, no need to convert type.
[]  * num       |      [].length * num; do logic with the length of the sequence
seq  * num       |      [].length * num; do logic with the length of the sequence
seq * seq       |       UNSURE, maybe compare the two sequence lengths?
str * ANY       |       str.length * num; do logic with length
a_d * a_d       |       treat as range + comparison. say from ABC, B is the day range of 10-02. AB matches <= 10-02 and A matches < 10-02
a_d * not a_d       |       INVALID, makes no sense



#### Sequence Comparisons
These are particularly to compare sequences against each other.
Note that seq are either [str] or [num], and [str] does a lower-case comparison.

\# : Has element or [els].
str # str2      |       str2 in str
[] # [] or seq # []  |   Always true
seq # str        |      str in seq.lower
seq # seq       |       seq2.lower subset of seq.lower
a_d # a_d       |       UNSURE Dunno what to make of this- a_d = a_d already does range comparisons. Maybe you check if seq[a_d] contains a_d?
num # ANY       |       INVALID
num # seq or str # seq or a_d # seq | flip order, check does seq # num and etc       

!#: Not-Has element or subset. Inversion of Has element
See above

\#=: This was planned for subset, but I'm not sure what to use this for right now.

#### Operator Notes
Operators work as expected;
<searchExp> AND <searchExp>, <searchExp> OR <searchExp>; with partial edge-cases detailed above.
Note that there is no AND presidence, <searchExp> OR <searchExp> AND <searchExp> =/= <searchExp> OR (<searchExp> AND <searchExp>)
As you probably guessed this is cause it's easier for the parser and we want the user to be explicit.
A non-programmer will not do 2 operators while expecting the AND to override (and I don't want to provide feedback for it)


Old notes below
---

- If a numeric comparison like `>` is used on a non-numeric type, throw error.  
- If a sequence comparison `#` is used on a non-sequence, throw error
- If the types do not match and the `read.val` is not a sequence of that type, return False.  
- If types match (non-sequence), eval the two ordered `read.val op comp.val`  

> In Python, a sequence might be converted into a set so equality can be done.
However with primitive types, this may not be necessary

- If both primitive data types,
  - ERROR if don't match
  - NATIVE: A = B, A > B, etc otherwise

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
    - Treat [] == [] as set compr
    - [] ^ [] split into multiple [] ^ S  
    - Ignore ~  
    - Ignore [] nop [] where nop is a numeric operation  

> TODO: Think about others when they come up

Also becoming quite obvious I need an additional flag for the approx operator
something like ~/23 or ~/5% to control the bounds instead of hardcoding it


-----

# Fuzzy Match

The other search biggie.
So another big thing to make adding tags quick is being able to approximately search strings, and rank & score them based on how good the match is.
Current fuzzy match attempts to find the best match per query word without overlapping. Inspired by forrestthewoods implementation but entirely reworked at this point.

FuzzyMatch currently just returns an object with a score and the highlighted indexes based on input. Eventually it will be moved to C as performance at 1K is already having issues when there's a very long input string, and its one of the most important & optimized thing in the program.

View notes in TODO.md, its a lot and not necessary to understand how app works

## Scoring

Scoring is fine tuned, but currently it's a mixed-weight of 
1. Matching first letter
2. Preserving letter order
3. Matching consecutive letters and words

-------

# Index/IndexTerm
------
An index is a user/system-tag, an unique string that describes a Comic/Volume in some way.
For example, "Short" could be an index that identifies Readables that are less than 15 pages long, etc.

Indexes are easily mutable without code and are the best way to tag, identify and sort Readables. The DB_Manager also mantains a list of Indexes -> Readables so that certain Indexes can be searched quickly.

Underneath, an index is a unique case-insensitive string local to the IndexFlag.
So  Artist: Taylor Swift == Artist: taylor SWIFT
but Artist: Taylor Swift != Group: Taylor Swift

```YAML
  indexTerm : {
    true_str: str, # display string
    hash_str: str, # case-insensitive string
    hash: int      # hash using ##### algo
  }
```

An index has some extra attributes for catergorization:
I've split this away from the index to keep the object on Readables simple
```YAML
  indexTermDesc : {
    hash_str: str,    # Link string
    color: color,     # Color to color index as
    aliases: List[str], # Indexes that are considered identical
    desc: str         # User-defined text describing the index
  }
```

## IndexGroup/IndexFlag
Is simply an alias for Indexes with the same flag. Currently general index color is based on the IndexGroupping colour/flag

## Create/Validate Index
When an index is created, it is `not valid`. This means it could be desynced from attributes in the Main DB. The Index or IndexSet should be sent through IndexValidator (which contains the state of all Indexes) to ensure it is valid and can be added to DB_Manager.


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

## SuggestWidget

Suggestion box for getting index/string values into text boxes. Goals:

1. reuseable: Global widget I can reuse with any input widget. Can float on-top of the whole application for free.
2. generic: Works for any string/index needed to be added to anything accepting those.
3. flexible: Easy to setup, easy to integrate with other widgets/signals. Logic should allow for mouse/key input for selection and work the same for anything.

Still being tweaked but currently:
It only works with strings. When activated, it signals both the string selected & the index selected. The parent of the suggestionWidget/textBox is in charge of sending the strings and managing the optionList sent.

Also supports a colorList for background/foreground colours.
Also supports a filter that sorts/filters the string contents based on FuzzyMatch results.

## Tag Input/Window (QuickTag)

After manually adding tags for many comics (200 of 1200 btw), Im starting to see the limitations of system. It works, but it could be quicker.
1. It takes 3 clicks to reach tags; either by mouse: context-menu -> click tags or Ctrl+D -> Ctrl+Down assuming it gets focus from the ComicReader. Considering you have to do this a lot, it's tedious.

2. Its hard to figure out what's been used. There simply arent enough colours to group everything into meaningful bands, and I'd still need to read each tag to figure out similar bands. Tags also have a random order since Python Set has deliberate random ordering that I can't be bothered to wrap since reading tags are not the goal anyways.

3. Removal/Duplicates is kind of hard. Added onto the reading issue, you now need to arrow-key to the right tag (and the cursor is a little hard to see sometimes) and then delete it. Duplicates is the combination of problem of 2 & 3 where its hard to see duplicates; and the text is not cleared which slows future editing.

Solution is simple. 
1. Add a special window with only tags in ComicReader that automatically has keyboard focus. (Also transparent BG so I can see the comic still)

2. Steal the format of doujinshi sites with grouped tags & set order. The tags are no longer bunched up and can be sorted.

3. New tag insertion method- Suggest Widget is still used to add new tags; but 2. is a read-only window above it. Adding tags is the same, but removing tags can be toggled by pressing - or some other combination. Then typing in a current tag will remove it; meaning I don't have to cursor over. And I can use SuggestWidget to autofill too.

I don't plan on working on this at the moment; but it will save a lot of time for tagging stuff. Might also add some helpers to remind myself which tags I need to consider.






# Features & UI
---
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
Thumbnails are made on request/when the Comic is imported/when cover image is changed. They are stored in the settings folder.

## ComicReader
Note that I currently keep QTImages in memory and resize them when requested; which eats a lot of memory up. However resizing the pixmap is tedious and untested, so I need math on that.

The overall comics might be vertical, but an individual comic can have different formats, if not various formats. Priority is to display the page horizontally centered without exceeding certain width limits.


If majority of content is vertical:
  - And current page is around double the aspect ratio, display as spread, meaning use vertical aspect ratio and set position to left/top scrollbar
  - Else display as max width because this is likely a banner
If majority of content is horizontal:
  - Display as max width

And of course there will be manual overrides for the above per page.

So thoughts about horizontal after implementing some versions. Its hard to test this since the examples are sparse but:
Essentially it's so rare AND not reliable (for Western comics) to find spreads. Most horizontals I found* are banners or just a wide photo. Even if it IS a spread, sometimes resolution is changed so you can't compare the photos together. Sometimes the pages are separate, sometimes they're joined. As of now, I can't tie these in a nice math bow. I need more info and I'm going to use horizontal_max_width now while I gather information.

i.e  has 2-3 spreads but they are joined pages.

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
1. Summing / reading sizes on disk is faster than md5
2. Torrent comparison is easy
3. This is only used when searching for an orphaned files. Will talk about this in-


### Torrent checker

  So one sleepless night, I literally rewrote the torrent comparison program into a commandline* script. Upon using it, the problem was obvious-
  To properly delete a torrented file, not only the file & torrent must be deleted, but also the torrent from the torrent program, which requires manual intervention- and in that section I can delete both data & torrent at the same time.
  So the goal of deleting the torrent+data would always cause a issue in the torrent program before, so this is satisifactory for me.
  In the case I change my mind, the functions has outputs to put into a UI; so it can be reabsorbed later.

  But yeah I had to do bencoding library and whatever and the code is more efficient than the previous one. Now it does matching, deletion, file-checking, etc, etc.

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

Having said that, gonna write a main-file and leave import logic for later. I need to resolve the problem of Comic comparison (but you know it has no solution. Just use a ComicFile+approx(pagelist+Name) and let the user resolve it.)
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
1. Objects like ComicPanel only want 1 page, and ComicReader wants to load images on its own time without prefetching and locking the GUI thread.
2. Using thread lazy-loading, you want to define how much you prefetch so it can be done in parallel instead of synchronous
3. The main issue seems to be not file-IO but displaying, so it might not matter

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
