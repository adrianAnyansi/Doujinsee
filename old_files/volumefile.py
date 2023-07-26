# NOTE: This file was written years ago and is not longer used. (deprecated)
# 2 flaws;  1) using regex to read beencode64 is inefficient and error-prone
#           2) saving everything to a hash by different dictionaries instead of objects is duplication

# Therefore its superceeded by the TorrentFileModule.py script which can be run in script mode,
# Or can be hooked into the program to do the same work but retrieve the torrentInfo for later use.

# Here's some python for manual* management
# Designed to correlate content/torrents across Windows folders
# Auth. MiloticMaster
# The aim is to have management that's fast & scriptable outside other programs

import re, os, sys, time
from pprint import pprint, pformat
from random import random
import signal
import threading

# First, ingest all files from registered locations
# CONTENT files
tc_loc = [  r'D:\HGST\bin',      # Torrented zipped - also raw string cause Windows paths
            r'D:\HGST\CRADLE',    # Torrented folders
        ]
hc_loc = [r'D:\HGST\SHARED'] # Hard coded files/filenames
c_loc = tc_loc + hc_loc 

# TORRENT files
tf_dl_loc = [ r'D:\HGST\Licenses',
              r'D:\HGST\Policies', 
         ]

tf_u_loc = [ r'C:\Intel\T',
             r'D:\Intel\T.2']

tf_loc = tf_dl_loc + tf_u_loc

c_files = [] # All content by file names
title_dir = {} # Directory by title
artist_dir = {} # Directory by artist
filename_dir = {} # Directory by filename

tf_dir = {} # Directory of torrent files
tf_lib = r'D:\HGST\rwdriver.ini' # Cache library of torrents

# comic object is-
#   title   artist
#   incomplete   canFix
#   fullpath   fullname
#   has torrentfile
#   file type (Z=zip, R=rar, F=folder, other)

b_file = []
# Bad file
#   canFix
#   fullname   fullpath
#   filetype

d_file_warn = [] # duplicate warning

totals = {      # Monitoring totals cause I'm a stats nerd
    'content': 0,   'torrent': 0,
    'c_loc': {},    't_loc': {}
}

s_ingest_time = time.perf_counter() # Timing

# Don't ask bout this one - I hate regex 
file_pattern = re.compile("(?P<R>\(.+?\))*\s*\[(?P<a>.+?)\]\s*(?P<t>[^\[(]+)\s*(?P<p>\(.+?\))*\s*(?P<o>\[.+\])*(?P<tl>\{.+\})*(?P<ft>\.\w+)*")
artist_pattern = re.compile("(.+)\s*\((.+)\)")


# ------------------------------------------------------------------------------------------------------------------------------------------------------
# SCRIPT START
# ------------------------------------------------------------------------------------------------------------------------------------------------------

# Ingest all CONTENT / FILES
# ------------------------------------------------------------------------------
for loc in c_loc:
    # print(f"From {loc}")
    l_total = totals['c_loc'].setdefault(loc, {'valid':0, 'bad':0 })
    l_total['total'] = len(os.listdir(loc))
    for obj in os.listdir(loc): # Process each directory
        # print(f"\tProcessing {obj}")
        c_obj = {'fullname': obj, 'fullpath': loc}

        titleMatch = file_pattern.match(obj)
        if (titleMatch): 
            # ------------------------------------------------------------
            # Regex stuff to get all fields, save to object
            # print('\t',titleMatch.groups())
            c_obj['artist'] = titleMatch.group('a')
            if '(' in c_obj['artist']:
                a_match = artist_pattern.match(c_obj['artist'])
                c_obj['group'] = a_match.group(1).strip()
                c_obj['artist'] = a_match.group(2).strip()

            # This has to be greedy since only artist + title is technically valid
            c_obj['title'] = titleMatch.group('t').strip()

            if titleMatch.group('p'):
                c_obj['parody'] = titleMatch.group('p').strip('()')
            if titleMatch.group('R'):
                c_obj['release'] = titleMatch.group('R').strip('()')

            c_obj['filetype'] = titleMatch.group('ft') if titleMatch.group('ft') else 'F'
            title_dir[c_obj['title']] = c_obj   # Save by title
            artist_dir.setdefault(c_obj['artist'], []).append(c_obj) # Save by artist
            if (c_obj.get('group')):
                artist_dir.setdefault(c_obj['group'], []).append(c_obj)  # Save group by artist

            if not c_obj.get('artist') or not c_obj.get('title'): # This might be unreachable??
                print(f'Technically unreachable {loc} / {obj}')
                b_file.append(c_obj)
                continue    # Yeah I don't get regex- its really annoying holy shit people just name the file correctly
            l_total['valid'] += 1
            
        else:   # Didnt match regex, append to bad file name
            # ------------------------------------------------------------
            filetype_match = re.match(".+\.(\w+)$", obj) # Do simple regex
            c_obj['filetype'] = filetype_match.group(1) if filetype_match else 'F'
            c_obj['canFix'] = loc in hc_loc
            b_file.append(c_obj)
            l_total['bad'] += 1


        # Do a duplicate check AND add to filename
        if filename_dir.get(obj):
            d_file_warn.append(f'Duplicate {c_obj["fullname"]} file \n\t {filename_dir[obj]["fullpath"]} \t {c_obj["fullpath"]}')
        else:
            filename_dir[obj] = c_obj  # Append by file name

        c_files.append(c_obj)   # Append to total content files
    
        print('''\033[K%s files processed...\r''' % len(c_files), end="", flush=True) #TODO: Flush at a reasonable FPS?
        # time.sleep(0.001)
        # sys.stdout.flush()

totals['content'] = len(c_files)
print(f'\nTook {time.perf_counter()-s_ingest_time:0.4f} s')

t_misplaced = []         # Misplaced torrent files
t_duplicate_warn = []    # Duplicated torrent files
t_register_warn  = []    # File is downloaded but license is in the wrong spot (prob superseeded by duplicates)
t_invalid_filetype = []
ntf_files = []

t_files = []        # Total list of torrent files

t_ingest_time = time.perf_counter()

# Threading this. So thanks to GIL, writing to dictionary is thread-safe, so updating content objects real-time is safe.
# However I'm putting a lock to basically say: value is incomplete.

# INGEST TORRENT FILES
# -----------------------------------------------------------------
def print_tf_th(msg):
    tf_thread_msgs.append(msg)

def torrentIngestor():
    print_tf_th(f'--------------------TORRENT INGESTOR RESULTS------------------------------------------')
    for loc2 in tf_loc:
        totals['t_loc'][loc2] =  len(os.listdir(loc2))
        t_total = totals['t_loc'][loc2]
        for tor in os.listdir(loc2):
        # For each torrent file in torrent locations
            tf_obj = {}
            if not tor.endswith('.torrent'):
                # print_tf_th(F'TT: Tor name {tor} is an invalid torrent file extension')
                t_invalid_filetype.append(tor)
                continue
            
            with open(loc2 + '/' + tor, mode='r', encoding='utf-8', errors='ignore') as f: # ignore cause of non ASCII chars idk about
                tf_firstline = f.readline() # wish this was faster but its mostly file cache, improving str comp doesnt match
                while('name' not in tf_firstline):
                    tf_firstline = f.readline()
                    if tf_firstline == '':
                        print_tf_th(f'TT: Tor {tor} is faulty/invalid')
                        break
                
                try: # Grab name & details then set
                    tf_obj['name'] = re.match('.+name\d+:(.+?)\d+:.+', tf_firstline).group(1)
                    tf_obj['fullpath'] = loc2
                    tf_obj['fullname'] = tor
                except:
                    print_tf_th(f'TT: CNF tor name for {tor}: {tf_firstline}') # Hasn't triggered so far
            
            if filename_dir.get(tf_obj['name']):   # Found matching content file
                if filename_dir[tf_obj['name']].get('hasLicense'): # Matching file already has matching file
                    t_duplicate_warn.append(f"{loc2} | {filename_dir[tf_obj['name']]['tor']['fullpath']} / {tor}")
                else:
                    filename_dir[tf_obj['name']]['hasLicense'] = True
                    filename_dir[tf_obj['name']]['tor'] = tf_obj
                    if (loc2 in tf_u_loc):
                        t_register_warn.append(tf_obj) # If in TBD folder, alert
            else:
                if (loc2 not in tf_u_loc):  # If not in *to be downloaded location
                    t_misplaced.append(tf_obj) # Couldn't find matching content file

            t_files.append(tf_obj)
            
            totals['torrent'] += 1
            # Since this is no longer realtime, doesn't matter? Can't paste it with user input occurring
            # print('''\033[K%s torrents processed...\r''' % totals['torrent'], end="", flush=True)

    # print_tf_th(f'\nTook {time.perf_counter()-t_ingest_time:0.4f} s')
    print_tf_th(f'\nTorrent ingest complete: Took {time.perf_counter()-t_ingest_time:0.4f} s')
    # set hasLicense to False
    ntf_files.extend([c_obj for c_obj in c_files if not c_obj.get('hasLicense') and c_obj['fullpath'] not in hc_loc])

    print_tf_th(f'{len(t_register_warn)} torrent unregistered \t {len(t_duplicate_warn)} torrent duplicates \t {len(t_misplaced)} torrent orphaned')
    print_tf_th(f'{len(t_invalid_filetype)} invalid files ')
    print_tf_th(f'-------------------------------------------')
    # signal.raise_signal(signal.SIGBREAK, tf_thread_done)


def tf_thread_done():
    print('I have no context here...')
    signal.signal(signal.SIGBREAK)

# START THREAD
tf_thread_msgs = []
tf_Thread = threading.Thread(target=torrentIngestor)
tf_Thread.start()


print(f'''
Found {len(b_file)} misnamed files  \tFound {len(d_file_warn)} duplicate files \tFound {len(ntf_files)} torrentless files

{c_loc[0]} contains \t\t{totals['c_loc'][c_loc[0]]['total']} total
{c_loc[1]} contains \t{totals['c_loc'][c_loc[1]]['total']} total
{c_loc[2]} contains \t{totals['c_loc'][c_loc[2]]['total']} total''')

print(f'''
HHH-DB has {totals["content"]} files. What do you want to check?
Search by Title:         T:
Search by Artist:        A:    
Describe 1st Title:      D:  (use D:# to choose index)

Open:                    O      Quit:                    Q

List Torrents Misplaced:    LM   Duplicated:    LTD Orphaned: --
List Content Misnamed:      F    Duplicated:    LD  Orphaned: TF

''')


leave = False
while not leave:

    if not tf_Thread.is_alive() and tf_thread_msgs:
        for msg in tf_thread_msgs:
            print(msg)
        tf_thread_msgs = None
    else:
        pass # Thread is still running
        # TODO: What logic am I supposed to do if theres user input but torrent ingest is done?
        # Doing this on windows is soo hard

    try:
        user_io = input('> ')

        if user_io == '':
            pass # Do nothing
        elif user_io.lower().startswith('t:'):
            io_titleSearch = ''.join(user_io.split(':')[1:]).strip()
            # print('Searching for title: %s' % io_titleSearch)
            results = [t for t in title_dir if io_titleSearch.lower() in t.lower()]
            print(f'Found {len(results)} result{"s" if len(results)!=1 else ""}. {"Listing top 10" if len(results)>10 else ""}')
            for t in results[:10]:
                print(f'T: {t} \t| A: {title_dir[t]["artist"]}')

        elif user_io.lower().startswith('a:'):
            io_search = ''.join(user_io.split(':')[1:]).strip()
            results = [a for a in artist_dir if io_search.lower() in a.lower()]
            print(f'Found {len(results)} result{"s" if len(results)!=1 else ""}. {"Listing top 5" if len(results)>5 else ""}')
            for a in results[:5]:
                print(f'A: {a}')
                for t in artist_dir[a]:
                    print(f'\t T: {t["title"]}')

        # elif user_io.startswith('TS:'):
        #     io_search = ''.join(user_io.split(':')[1:]).strip()
        #     result_list = [t for t in title_dir if io_search.lower() in t.lower()]
        #     if (len(result_list) > 0):
        #         result = title_dir[result_list[0]]
        #         print(f'Printing result of {result["title"]}')
        #         pprint(result)
        #     else:
        #         print('No results found')

        elif user_io.lower().startswith('f'):
            print(f'Found {len(b_file)} bad file names. Heres a list:')
            for bf in b_file:
                print(f" {bf['fullpath']} / {bf['fullname']}")

        elif user_io.lower().startswith('d:'):
            user_io_split = user_io.split(':')
            io_search = user_io_split[-1].strip()
            io_index = int(user_io_split[1]) if (len(user_io_split)>=3 and user_io_split[1].isdigit()) else 0
            result_list = [t for t in title_dir if io_search.lower() in t.lower()]
            if (len(result_list) > 0):
                result = title_dir[result_list[io_index]]
                if result:
                    print(f'Printing result of {result["title"]}')
                    pprint(result)
                else:
                    print(f'Invalid index, only %s results found' % len(result_list))
            else:
                print('No results found')

        elif user_io.lower().startswith('q'):
            print('You could have just Ctrl+C... :(')
        elif user_io.lower().startswith('o'):
            io_search = ''.join(user_io.split(':')[1:]).strip()
            result_list = [t for t in title_dir if io_search.lower() in t.lower()]
            if (len(result_list) > 0):
                result = title_dir[result_list[0]]
                print(f'Opening title {result["title"]}')
                # cmd = f' "D:\External Games\ComicRack\ComicRack.exe" "{result["fullpath"]}/{result["fullname"]}" '
                cmd = fr'start comicrack "{result["fullpath"]}\{result["fullname"]}" ' # While this shows a bug, it is valid
                # I was having trouble since again Windows paths....
                print('executing %s' % cmd)
                # os.system(cmd)
                os.popen(cmd) # Don't ask how this works- it just does
            else:
                print('No results found')
        elif user_io.lower().startswith('lm'):
            print(f'Found {len(t_misplaced)}. Listing first 10 misplaced')
            for t in t_misplaced[:10]:
                pprint(t)
                # print(f'TF: {pformat(t)} ')

        elif user_io.lower().startswith('ltd'):
            print(f'Found {len(t_duplicate_warn)}. Listing first 10 torrent duplicates')
            for t in t_duplicate_warn[:10]:
                print(f'TF: {pformat(t)} ')

        elif user_io.lower().startswith('ld'):
            print(f'Found {len(d_file_warn)} Listing first 10 content duplicate')
            for w in d_file_warn[:20]:
                print(f'W: {w} ')

        elif user_io.lower().startswith('tf'):
            print(f'Found {len(ntf_files)}/{len(c_files)} torrentless files ')

            ark_ntf_files = [c_obj for c_obj in ntf_files if 'bin' in c_obj['fullpath']]
            print(f'Listing files from {ark_ntf_files[0]["fullpath"]}')
            for t in ark_ntf_files[:10]:
                print(f'\tN: {t["fullname"]}')
                pprint(t)
        else:
            print(f'Sorry invalid input {user_io}.')


    except KeyboardInterrupt as e:
        import sys
        print(sys.exc_info())
        print('\nAlright, quitting.')
        break
    except Exception as e:
        print(sys.exc_info())
        print('Got an unknown exception-')
        break

    print('----------- \n')     