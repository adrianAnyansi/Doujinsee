# Doujinsee
This is an application similar to ComicRack that's designed specifically for reading Doujinshi and other Manga as well as organizing & tagging the database.

![Screenshot](./sample_images/Screenshot%202023-07-26%20182549.png)

## Goals
Why am I building this in the first place? What does it need to do?

[x] Self contained application, requires no installation (excluding external content library)  
[x] Do not modify the zip/folder (name/contents) or torrent file  
[-] Torrent file is paired with content so it can be imported by a BitTorrent client  
[x] Native client speed  
[-] Automatic management (imports, databasing, etc)  
[ ] Manual User Scripting Support  
[ ] History of last read, pages & tabs opened  
[x] Custom Metadata & Tagging  

## Current competitors
Why am I not using X?

There are other options like Codex/Comictagger/Comixed and ThreeTwo/Komga/Kavita/Uboquity which do e-book/comic book reading. They don't fit my case for several reasons.

- A lot of them are web-based which is restrictive because: 
    - 1) Web creates a visit history that either requires a single page application or messes up page/comic navigation by forcing it on specific browser rules. It also saves in your browser history, which clutters up your regular browser use. Also its another discovery point of an open port in a public space.
    
    - 2) I rarely use other devices other than my phone. This isn't worth the complexity in setting up a permanent awake server and opening multiple tabs. Should a server become a good idea, it can be setup on top of the current program.
    
    - 3) A native app is faster at loading files and isn't as heavy on memory as a browser.

    - 4) Being linked to a browser for editing and viewing files means file-access is very limited, so a native app is needed to that access.

- Most of them are designed around ComicInfo (used by ComicVine) schema. This lends itself to modifying a lot of comic files/locations which contradicts torrent seeding. 

    This also uses metadata formats and limited tagging. External tagging is non-optional and quickly filling out other information is helpful with a better custom GUI.
    Supports Tagging: Komga, Kavita

- Most split roles between manager and reader. Obv those programs want to build on ComicRack/ComicTagger instead of making new standards, but I require both roles on my own standard.

- Having Comicrack's flexible scripting system is helpful on import & management since I'm don't get CV metadata, other scripts (like changing tags/etc) is also useful and not available in competitors via Python. Its also very useful for generating smart lists and custom sorting by tag.

- Some do not allow reading of raw images in a folder. For some older doujinshi this is a requirement, or at least I need a script to collaborate files togther. I also can add gif & movie support, while adding file typing.

- Building something like this will teach me how to bundle a Windows/etc Application, which is something I dont have experience in.

- Support for bunching up collections without using directories is useful. Same for splitting collections.

## Download

If there's a release available, download it and extract it to the area you'd like. 
This is a private project & making a buildable/downloadable release is not currently a priority.


# Implemenation/Documenation
See [implementation notes](IMPLEMENT_NOTES.md)

# LICENSE
This program is currently not available for public-use.
A license is TBD.
