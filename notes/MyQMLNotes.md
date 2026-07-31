# The QML update

QML is the most forward facing answer to the current UI issues of the program.

QML uses the GPU to create & process images/text and has a more flexible UI process*.
However not only am I not familar with it but it becomes difficult to use and difficult to learn. Here is a simple plan on that transition which will be on a different git branch


# QML hierarchy
QML or QtQuick needs a bridge when doing QtWidget -> QML but there's no point doing QML -> QtWidget for a full transition. This means things lower in the hierarchy tree should be moved, focusing on impact before moving the whole application.

1. Main Menu/App 
2. Library, Comic Reader, other high-level tabs
3. Pop up tabs like Detail, QuickTag, Volume Creation
4. Smaller widgets like search with formatting, scrollbar, etc

# QML by impact

Being able to write this effectively means learning QML first so that I get full effectiveness from these tools

1. Library loads too many images, good perf win
2. ComicReader could reduce its memory footprint
3. VolumeEditor/PageEditor is very clunky and would benefit from rewrite
4. 

Once the big hitters are done, I will start to round off all the other issues.

# Updated Look
Lastly, not that I hate the current format but I'd like to change the sidebar & etc format to look nicer. Detail & QuickTag & etc were never actually updated for my styling and with better popups & styling, I can have a modern look.

Will spend a day/so doing styling adjustments and etc.
