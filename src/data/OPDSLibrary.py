# OPDS Module
# This module is desigend to transform Readables into OPDS files 
# that can be ingested by external readers

from datetime import datetime, timezone
from io import BytesIO
import random
from typing import IO, Dict, List, Tuple
from urllib.parse import urlencode

from data.ComicFileSystem import ComicFile, ComicZipFile
from data.DatabaseModules import DB_Manager
from data.ReadableModule import Readable, Comic, ReadableSearch, Volume
from xml.etree.ElementTree import ElementTree, Element
import xml.etree.ElementTree as ET
from data.AppSettings import AppSettings
from dds_utils import File_Formats, MimeType, getFileExtension

class OPDSConstants:
    "Constants for OPDS"
    OPDS_ATOM_NS = "http://www.w3.org/2005/Atom"
    OPDS_CATALOG_TYPE = "application/atom+xml;profile=opds-catalog;kind=navigation"
    OPDS_ENTRY_TYPE = "application/atom+xml;profile=opds-catalog;kind=acquisition"
    COVER_IMAGE = "http://opds-spec.org/image"
    COVER_THUMBNAIL = "http://opds-spec.org/image/thumbnail"
    ACQUISITION = "http://opds-spec.org/acquisition"
    OPEN_SEARCH = "http://a9.com/-/spec/opensearch/1.1/"

RouteResponse = Tuple[int, str, bytes] # (status_code, content_type, body)

def ElementWBody(tag:str, body_text:str=None, attrib:dict={}) -> Element:
    "Helper function to create XML element with optional attr and body text"
    elem = Element(tag, attrib)
    if body_text:
        elem.text = body_text
    return elem

# Manages the OPDS Read-Only module
class OPDSLibrary(object):
    "Manages the OPDS Read Only module"

    ROOT_HASH:str = None
    PAGE_SIZE:int = 40

    SHUFFLE_SEED:int = random.randint(1, 1_000_000)

    def __init__(self, library:List[Readable],
                enable_pse:bool=True,
            enable_search:bool=True):
        "Create a OPDS Module Library"

        self.library = library
        # Enable PSE (Page Sequence Extension) for OPDS
        self.enable_pse = enable_pse
        self.enable_search = enable_search

        OPDSLibrary.ROOT_HASH = OPDSLibrary.HashRootLoc()

    def shuffle_readables(readable_list:List[Readable]) -> List[Readable]:
        "Shuffle list based on SEED in place"

        seeded_rng = random.Random(OPDSLibrary.SHUFFLE_SEED)
        seeded_rng.shuffle(readable_list)

    # def get_opds_routes():
    #     "Get the OPDS routes for the server"
    #     return [
    #         ("/opds", OPDSLibrary.opds_root),
    #         ("/opds/readable/<readable_id>", OPDSLibrary.get_opds_cbz_file),
    #         ("/opds/cover/<cover_filename>", OPDSLibrary.get_cover_image)
    #     ]

    DEFAULT_DIRS = {
        "Random": "random",
        "All Titles": "all",
        "By Tags": "tag"
    }
    
    def ReturnXMLStr(xml_tree:ElementTree) -> str:
        "Return an XML response from an ElementTree"
        return ET.tostring(xml_tree.getroot(), encoding='utf-8', method='xml', xml_declaration=True)
        
    def HashRootLoc() -> int:
        "Hash root location for testing purposes"
        root_nums = [ord(lt) for lt in str(AppSettings.ROOT_LOC.absolute())]

        answer = 0
        for num in root_nums:
            answer += num
            answer <<= 1

        return answer

    def normalize_page(page:int) -> int:
        "Normalize page input to safe values"
        try:
            return max(1, int(page))
        except (TypeError, ValueError):
            return 1

    def build_paginated_href(base_path:str,
                              page:int,
                              query_params:Dict[str, str]=None) -> str:
        "Create a href for a paginated OPDS endpoint"
        params = {} if query_params is None else dict(query_params)
        params["page"] = str(page)
        return f"{base_path}?{urlencode(params)}"

    def BuildPaginationLinks(base_path:str,
                             page:int,
                             total_results:int,
                             self_type:str,
                             start_type:str=None,
                             query_params:Dict[str, str]=None) -> List[Element]:
        "Return OPDS pagination links for a feed"
        safe_page = OPDSLibrary.normalize_page(page)
        page_size = OPDSLibrary.PAGE_SIZE
        last_page = max(1, ((max(0, total_results) - 1) // page_size) + 1)
        current_page = min(safe_page, last_page)

        links = [
            Element("link", {
                "rel": "self",
                "type": self_type,
                "href": OPDSLibrary.build_paginated_href(base_path, current_page, query_params)
            }),
            Element("link", {
                "rel": "first",
                "type": self_type,
                "href": OPDSLibrary.build_paginated_href(base_path, 1, query_params)
            }),
            Element("link", {
                "rel": "last",
                "type": self_type,
                "href": OPDSLibrary.build_paginated_href(base_path, last_page, query_params)
            })
        ]

        if current_page > 1:
            links.append(Element("link", {
                "rel": "previous",
                "type": self_type,
                "href": OPDSLibrary.build_paginated_href(base_path, current_page - 1, query_params)
            }))

        if current_page < last_page:
            links.append(Element("link", {
                "rel": "next",
                "type": self_type,
                "href": OPDSLibrary.build_paginated_href(base_path, current_page + 1, query_params)
            }))

        if start_type:
            links.append(Element("link", {
                "rel": "start",
                "type": start_type,
                "href": "/opds"
            }))

        return links

    def opds_root(self, page:int=1) -> str:
        "Get OPDS root xml, listing all folders by default"
        
        root:Element = Element("feed", {"xmlns":"http://www.w3.org/2005/Atom", 
        "xmlns:opds":"http://opds-spec.org/2010/catalog",
        "xmlns:dc":"http://purl.org/dc/terms/"})

        if self.enable_pse:
            root.attrib["xmlns:pse"] = "http://vaemendis.net/opds-pse/ns"

        
        root.append(ElementWBody("id", f"urn:uuid:Doujinsee-OPDS-Library:{OPDSLibrary.HashRootLoc()}")) # TODO: Is unique UUID required? What caching is occurring
        root.append(ElementWBody("title", "Doujinsee Library"))
        # datetime.utcnow()
        root.append(ElementWBody("updated", datetime.now(timezone.utc).isoformat(timespec="seconds"))) # TODO: Grab the library updated time
        root.append(Element("author"))
        root[-1].append(
            ElementWBody("name", "Doujinsee-OPDS-Server"))

        readable_list = DB_Manager.GetReadableList()
        OPDSLibrary.shuffle_readables(readable_list)
        safe_page = OPDSLibrary.normalize_page(page)

        # Links/Navigation
        root.extend(OPDSLibrary.BuildPaginationLinks(
            base_path="/opds",
            page=safe_page,
            total_results=len(readable_list),
            self_type=OPDSConstants.OPDS_CATALOG_TYPE,
            query_params={}
        ))
        

        if self.enable_search:
            root.append(OPDSLibrary.GetOPDSSearchLink())

        # Generate folders, might be required
        # folders = OPDSLibrary.generate_folders(self.library)

        # TODO: Enforce pagniation since there are >1000 comics
        start_idx = (safe_page - 1) * OPDSLibrary.PAGE_SIZE
        end_idx = start_idx + OPDSLibrary.PAGE_SIZE
        test_entries = readable_list[start_idx:end_idx]

        root_hash = OPDSLibrary.HashRootLoc()
        for readable in test_entries:
            entry = OPDSLibrary.GetOPDSEntry(readable, root_hash)
            root.append(entry)


        entry_tree = ElementTree(root)
        return OPDSLibrary.ReturnXMLStr(entry_tree)
    

    def opds_root_v2(self) -> str:
        "Get OPDS JSON root"
        root_dict = {}
        root_dict["metadata"] = {"title": "Doujinsee root"}
        root_dict["links"] = [
            OPDSLibrary.CreateNavLink_v2("self", "/opds")
        ]
        # TODO: Entries here


    def CreateNavLink_v2(rel:str, href:str, type:str="application/opds+json") -> Dict[str, str]:
        "Helper to create nav links"
        return {
            rel: rel,
            href: href,
            type: type
        }

    def generate_folders(filter:str) -> List[Readable]:
        "Generate a list of folders from the library"

        filter_lower = filter.lower()
        read_list:List[Readable] = DB_Manager.GetReadableList()

        # TODO: Change to enums
        match filter_lower:
            case "all":
                return read_list
            case "new":
                # read_list.sort(
                #     readable.downloadDate
                # )
                return []
            case "random":
                return random.choices(read_list, OPDSLibrary.PAGE_SIZE)
            case "tags":
                pass
            case "popular":
                # Not implemented yet
                return[]
            case _:
                query_text = OPDSLibrary.DEFAULT_DIRS.get(filter)
                if query_text is None:
                    return []
                else:
                    return ReadableSearch.searchChainOrGeneric(
                        query_text,
                        DB_Manager.GetReadableList()
                    )
    
    def GetOPDSEntry(readable:Readable, root_hash:int=None) -> Element:
        "Get OPDS entry for a readable"
        entry:Element = Element("entry")
        root_hash = OPDSLibrary.ROOT_HASH if root_hash is None else root_hash


        entry.append(ElementWBody("id", f"rid:{root_hash}:readable:{readable.id}"))
        # NOTE: Only show title, display can be < 20 chars
        entry.append(ElementWBody("title", readable.details.title))

        updated_date = (readable.downloadDate if isinstance(readable, (Comic, Volume)) else datetime.now(timezone.utc)).isoformat()
        # updated_date = datetime.now(timezone.utc).isoformat()
        # NOTE: Readest does not update icons unless this is changed
        entry.append(ElementWBody("updated", updated_date)) #TODO: Update once time is saved on readable

        # TODO: Change to html for formatting
        entry.append(ElementWBody("summary",
            f"""
            {readable.details.title}
            ------------
            Artists: {', '.join([a.true_str for a in readable.details.artists])}
            Tags: {", ".join([tag.true_str for tag in readable.details.tags])}
            """,
                        {"type":"text"}
                                   ))
                                

        for artist in readable.details.artists:
            author = Element("author")
            author.append(ElementWBody("name", artist.plainStr))
            entry.append(author)

        # NOTE: Figure out nicer ways to use & search this
        for tag in readable.details.tags:
            entry.append(Element("category", {"term":tag.true_str, "label":tag.true_str}))

        # Cover image link
        if readable.coverImageFileName:
            img_filename = readable.coverImageFileName.name
            cover_mimetype = File_Formats.getFileExtension(img_filename).mimeType
            if cover_mimetype:
                entry.append(Element("link", {
                    "rel": OPDSConstants.COVER_IMAGE, 
                    "href": f"/opds/cover/{readable.coverImageFileName.name}", 
                    "type": str(cover_mimetype)}))
                # entry.append(Element("link", {"rel":OPDSConstants.COVER_THUMBNAIL, 
                #     "href":f"/opds/cover/{readable.coverImageFileName.name}", 
                #     "type":img_mimetype}))

        # Add download link (for cbz only)
        entry.append(Element("link", {
            "rel":OPDSConstants.ACQUISITION, 
            "href":f"/opds/readable/{readable.id}", 
            "title": "CBZ",
            "type": str(MimeType.CBZ)
        }))
        entry.append(Element("link", {
            "rel":OPDSConstants.ACQUISITION, 
            "href":f"/opds/readable/{readable.id}", 
            "title": "Raw Zip",
            "type": str(MimeType.ZIP)}))
            
        # Testing for Moon+ Reader issues
        # Moon Reader seems to only recognize the deprecated CBZ mimetype
        # entry.append(Element("link", {
        #     "type":"application/x-mobipocket-ebook", 
        #     "rel":"http://opds-spec.org/acquisition", "title":"Kindle (no images)", 
        #     # "length":"395008", 
        #     "href":"https://www.gutenberg.org/ebooks/2680.kindle.noimages"
        # }))

        # Add Page Streaming extension
        if isinstance(readable, (Comic, Volume)):
            stream_type = MimeType.WEBP
            if readable.pageCount:
                cf, file_idx = readable.mapToComicFileAndFileIdx(0)
                if cf.directoryList is None:
                    cf.prepFileAccess()
                if getFileExtension(cf.directoryList[file_idx]) == File_Formats.GIF:
                    stream_type = MimeType.GIF

            entry.append(Element("link", {
                "rel": "http://vaemendis.net/opds-pse/stream",
                "type": str(stream_type),
                "href": f"/opds/stream/{readable.id}?page={{pageNumber}}",
                "pse:count": str(readable.pageCount)
            }))
        
        return entry
    
    def GetOPDSSearchLink() -> Element:
        "Generate the template for search queries"

        link = Element("link",
            {"rel":"search",
            "href":"/opds/search",
            "type":"application/opensearchdescription+xml"})
        
        return link

    def GetOPDSSearchDoc() -> str:
        "Create page needed for searching"

        search = Element("OpenSearchDescription", {
            "xmlns": OPDSConstants.OPEN_SEARCH
        })
        search.extend([
            ElementWBody("ShortName", "Doujinsee Search+Exp"),
            ElementWBody("Description", "Use Generic search to search all titles/authors/tags equally. \n Use SearchExp for expression based searchs"),
            ElementWBody("Contact", "me"),
            Element("Query", {"role":"example", "searchTerms":"Jesse"})
        ])

        search.append(
            Element("Url", {"type":"application/atom+xml;profile=opds-catalog;kind=acquisition", "template":"/opds/search?q={searchTerms}"})
        )

        entry_tree = ElementTree(search)
        return OPDSLibrary.ReturnXMLStr(entry_tree)
    
    def GetOPDSSearchResults(search_query:str, page:int=1) -> str:
        "Given a searchTerm, return results or default"
        feed = Element("feed", {
            "xmlns":OPDSConstants.OPDS_ATOM_NS,
            "xmlns:pse": "http://vaemendis.net/opds-pse/ns"
        })

        feed.extend([
            ElementWBody("title", f"Search Results - {search_query}"),
            ElementWBody("id", f"uuid:doujinsee:search:{search_query}"),
            ElementWBody("updated", datetime.now(timezone.utc).isoformat()),
            Element("link", {
                "rel": "search",
                "title": "OpenSearch Description",
                "type": "application/opensearchdescription+xml",
                "href": "/opds/search"
            }),
            ]
        )

        author = Element("author")
        author.extend([
            ElementWBody("name", "Doujinsee Search Result")
        ])
        feed.append(author)

        readable_list = DB_Manager.GetReadableList()
        OPDSLibrary.shuffle_readables(readable_list)
        validChain = ReadableSearch.checkIfSearchExp(search_query)
        filteredList = []
        if validChain:
            filteredList = ReadableSearch.SearchExpMatch(validChain, readable_list)
        else: 
            filteredList = ReadableSearch.GenericSearchMatch(search_query, readable_list)
        
        safe_page = OPDSLibrary.normalize_page(page)
        total_results = len(filteredList)

        feed.extend(OPDSLibrary.BuildPaginationLinks(
            base_path="/opds/search",
            page=safe_page,
            total_results=total_results,
            self_type=OPDSConstants.OPDS_ENTRY_TYPE,
            start_type=OPDSConstants.OPDS_CATALOG_TYPE,
            query_params={"q": search_query}
        ))

        feed.append(
            ElementWBody("totalResults", 
                        str(total_results),
                        {"xmlns": OPDSConstants.OPEN_SEARCH})
        )
        feed.append(
            ElementWBody("itemsPerPage", 
                        str(OPDSLibrary.PAGE_SIZE),
                        {"xmlns": OPDSConstants.OPEN_SEARCH})
        )
        feed.append(
            ElementWBody("startIndex", 
                        str((safe_page - 1) * OPDSLibrary.PAGE_SIZE),
                        {"xmlns": OPDSConstants.OPEN_SEARCH})
        )

        if total_results > 0:
            root_hash = OPDSLibrary.HashRootLoc()
            start_idx = (safe_page - 1) * OPDSLibrary.PAGE_SIZE
            end_idx = start_idx + OPDSLibrary.PAGE_SIZE
            for readable in filteredList[start_idx:end_idx]:
                feed.append(
                    OPDSLibrary.GetOPDSEntry(readable, root_hash)
                )

        entry_root = ElementTree(feed)
        return OPDSLibrary.ReturnXMLStr(entry_root)

    def GetOPDSEntry_v2(readable:Readable) -> Dict[str, str]:
        "Return publication"

        pub_root = {}

        link = {}
    
    def GetOPDSCBZFile(readable:Readable) -> Tuple[IO[bytes], str]:
        "Get the CBZ file for a readable"

        try:
            return (readable.CreateZIPFile(
                True
            ), MimeType.ZIP)
        except FileNotFoundError:
            return None
        return None
        
    def GETOPDSPageFile(readable_id:str,
                        page_idx:int,
                        convert_to_webp:bool=False) -> Tuple[IO[bytes], File_Formats]:
        "Get a page file with its extension"

        readable = DB_Manager.readableById.get(readable_id)
        if not readable:
            raise FileNotFoundError(f"Readable ID {readable_id} not found")
        
        # Get the cf & file_idx from the readable
        cf, file_idx = readable.mapToComicFileAndFileIdx(page_idx)
        if cf.directoryList is None:
            cf.prepFileAccess()

        # Load the bytes from the CF file
        img_bytes:bytes = cf.loadPageBytes(file_idx)
        file_ext = getFileExtension(cf.directoryList[file_idx])

        if convert_to_webp and file_ext not in (File_Formats.WEBP, File_Formats.GIF):
            img_bytes = ComicFile.convertImageBytesPreservingAlpha(
                img_bytes,
                file_ext,
                File_Formats.WEBP,
                quality=90
            )
            file_ext = File_Formats.WEBP

        return BytesIO(img_bytes), file_ext

