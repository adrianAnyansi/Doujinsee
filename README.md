# Doujinsee info

## Goals
Why am I building this in the first place? What does it need to do?

- Self contained application, requires no installation (excluding external content library)
- Do not modify the zip/folder (name/contents) or torrent file
- Torrent file is paired with content so it can be imported by a BitTorrent client
- Automatic management (imports, databasing, etc)
- History of last read, pages & tabs opened
- Custom Metadata & Tagging

## Current competitors
Why am I not using X?

There are other options like Codex/Comictagger/Comixed and ThreeTwo/Komga/Kavita/Uboquity which do e-book/comic book reading. They don't fit my case for several reasons.
- A lot of them are web-based which is restrictive because: 
    - 1) Web creates a visit history that can be linked by an unsuspecting viewer. AKA the p0rn can be found through a browser instead of a hidden filesystem/executible. Also its another discovery point of an open port.
    
    - 2) The only other device I'd use is my phone. This isn't worth the complexity in setting up a permanent awake server and opening multiple tabs.
    
    - 3) A native app is faster at loading files and isn't as heavy on memory as a browser. Plus I can write my own web-server if required.

    - 4) Being linked to a browser for editing and viewing files means I cant save my tabs,

- Most of them are designed around ComicVine's database and traditional comics. This lends itself to modifying a lot of comic files/locations which contradicts seeding. 

    This also uses metadata formats and limited tagging. External tagging is non-optional and quickly filling out other information is helpful with a better custom GUI.
    Supports Tagging: Komga, Kavita

- Most split roles between manager and reader. Obv those programs want to build on ComicRack/ComicTagger instead of making new standards, but I require both roles on my own standard.

- Having Comicrack's flexible scripting system is helpful on import & management since I'm don't get CV metadata, other scripts (like changing tags/etc) is also useful and not available in competitors via Python. Its also very useful for generating smart lists and custom sorting by tag.

- Some do not allow reading of raw images in a folder. For some older doujinshi this is a requirement, or at least I need a script to collaborate files togther. I also can add gif & movie support, while adding file typing.

- Building something like this will teach me how to bundle a Windows/etc Application, which is something I dont have experience in.

- Support for bunching up collections without using directories is useful. Same for splitting collections.

- I need a open random comic (from list) option. Very important.

## Specfications

- Pick Random from Current List and open
- Search function by tag:, artist: or title:  with spell-checking*
- Thumbnail generation & caching
- Show if torrent exists or not
- Support zip, rar, 7z, folder, gif. mp4 is optional.
- Also async metadata/tag generation (either separate window or drawer). Tags should autofill and be added with Enter or Shift-Enter
- Keyboard shortcuts for reading & navigation
- Mouse shortcuts for reading & navigation
- Async scanning of library directory & book locations
- Support joining & breaking of volumes (can be treated as one volume or multiple books)
- Fullscreen page reading
- Edit page order, page cover and skip pages
- Support alternate names (japanese, romaji & english)

# Implemenation

See [implementation notes](IMPLEMENT_NOTES.md)


# Optional Features
(might move this to implementation notes)

- Crop covers (for the ones that are square or just messy)
- Peek at doujin by hovering over it
    
    Or peek at tags/artist
- Different title displays 
- Fit to screen (width), double page layouts
- List view for comics
- Tag colours