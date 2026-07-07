# OPDS Module
# This module is desigend to transform Readables into OPDS files 
# that can be ingested by external readers

from datetime import datetime, timezone
from io import BytesIO
from typing import IO, Dict, List, Tuple
import uuid
import mimetypes

from data.ComicFileSystem import ComicFile, ComicZipFile
from data.DatabaseModules import DB_Manager
from data.ReadableModule import Readable, Comic, Volume
from xml.etree.ElementTree import ElementTree, Element
import xml.etree.ElementTree as ET
from data.AppSettings import AppSettings
from dds_utils import File_Formats, getFileExtension

class OPDSConstants:
    "Constants for OPDS"
    OPDS_NAMESPACE = "http://www.w3.org/2005/Atom"
    OPDS_CATALOG_TYPE = "application/atom+xml;profile=opds-catalog;kind=navigation"
    OPDS_ENTRY_TYPE = "application/atom+xml;profile=opds-catalog;kind=acquisition"
    COVER_IMAGE = "http://opds-spec.org/image"
    COVER_THUMBNAIL = "http://opds-spec.org/image/thumbnail"
    ACQUISITION = "http://opds-spec.org/acquisition"

RouteResponse = Tuple[int, str, bytes] # (status_code, content_type, body)

def CreateElement(tag:str, attrib:dict={}, body_text:str=None) -> Element:
    "Helper function to create XML element with optional attr and body text"
    elem = Element(tag, attrib)
    if body_text:
        elem.text = body_text
    return elem

# Manages the OPDS Read-Only module
class OPDSLibrary(object):
    "Manages the OPDS Read Only module"

    def __init__(self, library:List[Readable], enable_pse:bool=True):
        "Create a OPDS Module Library"

        self.library = library
        # Enable PSE (Page Sequence Extension) for OPDS
        self.enable_pse = enable_pse

    # def get_opds_routes():
    #     "Get the OPDS routes for the server"
    #     return [
    #         ("/opds", OPDSLibrary.opds_root),
    #         ("/opds/readable/<readable_id>", OPDSLibrary.get_opds_cbz_file),
    #         ("/opds/cover/<cover_filename>", OPDSLibrary.get_cover_image)
    #     ]
    
    def ReturnXMLStr(xml_tree:ElementTree) -> str:
        "Return an XML response from an ElementTree"
        return ET.tostring(xml_tree.getroot(), encoding='utf-8', method='xml', xml_declaration=True)

    def get_mime_type(readable:Readable) -> str:
        if isinstance(readable, Comic) and isinstance(readable.comicFile, ComicZipFile) and not readable.comicFile.isRAR:
            # TODO: Review logic
            # return "application/vnd.comicbook+zip"
            # Moon+ Reader doesn't recognize this format and returns a stupid error its really annoying
            return "application/x-cbz"
        else:
            return "application/zip"
        
    def HashRootLoc() -> int:
        "Hash root location for testing purposes"
        root_nums = [ord(lt) for lt in str(AppSettings.ROOT_LOC.absolute())]

        answer = 0
        for num in root_nums:
            answer += num
            answer <<= 1

        return answer

    def opds_root(self) -> str:
        "Get OPDS root xml, listing all folders by default"
        
        root:Element = Element("feed", {"xmlns":"http://www.w3.org/2005/Atom", 
        "xmlns:opds":"http://opds-spec.org/2010/catalog",
        "xmlns:dc":"http://purl.org/dc/terms/"})

        if self.enable_pse:
            root.attrib["xmlns:pse"] = "http://vaemendis.net/opds-pse/ns"

        
        root.append(CreateElement("id", body_text=f"urn:uuid:Doujinsee-OPDS-Library:{OPDSLibrary.HashRootLoc()}")) # TODO: Is unique UUID required? What caching is occurring
        root.append(CreateElement("title", body_text="Doujinsee Library"))
        # datetime.utcnow()
        root.append(CreateElement("updated", body_text=datetime.now(timezone.utc).isoformat(timespec="seconds"))) # TODO: Grab the library updated time
        root.append(Element("author"))
        root[-1].append(
            CreateElement("name", body_text="Doujinsee-OPDS-Server"))

        # Links/Navigation
        root.append(CreateElement("link", {"rel":"self", "href":"/opds", "type":OPDSConstants.OPDS_CATALOG_TYPE}))
        root.append(CreateElement("link", {"rel":"start", "href":"/opds", "type":OPDSConstants.OPDS_CATALOG_TYPE,
                                           "title": "Start Page"}))

        # Generate folders, might be required
        # folders = OPDSLibrary.generate_folders(self.library)

        # TODO: Enforce pagniation since there are >1000 comics

        # return 10 entries for testing
        num_entries = 100
        test_entries = []

        for readable in DB_Manager.ReadableList():
            test_entries.append(readable)
            if len(test_entries) >= num_entries:
                break

        root_hash = OPDSLibrary.HashRootLoc()
        for readable in test_entries:
            entry = OPDSLibrary.GetOPDSEntry(readable, root_hash)
            root.append(entry)


        entry_tree = ElementTree(root)
        return OPDSLibrary.ReturnXMLStr(entry_tree)
    

    def opds2_root(self) -> str:
        "Get OPDS JSON root"
        root_dict = {}
        root_dict["metadata"] = {"title": "Doujinsee root"}
        root_dict["links"] = [
            OPDSLibrary.CreateNavLink2("self", "/opds")
        ]
        # TODO: Entries here


    def CreateNavLink2(rel:str, href:str, type:str="application/opds+json") -> Dict[str, str]:
        "Helper to create nav links"
        return {
            rel: rel,
            href: href,
            type: type
        }

    def generate_folders(library:List[Readable]):
        "Generate a list of folders from the library"
        folders = set()
        for readable in library:
            if readable is Comic:
                folders.add(readable.folder)
        return list(folders)
    
    def GetOPDSEntry(readable:Readable, root_hash:int) -> Element:
        "Get OPDS entry for a readable"
        entry:Element = Element("entry")
        entry.append(CreateElement("id", body_text=f"rid:{root_hash}:readable:{readable.id}"))
        entry.append(CreateElement("title", body_text=readable.getFullTitle()))

        updated_date = (readable.downloadDate if isinstance(readable, (Comic, Volume)) else datetime.now(timezone.utc)).isoformat()
        # updated_date = datetime.now(timezone.utc).isoformat()
        # NOTE: Readest does not update icons unless this is changed
        entry.append(CreateElement("updated", body_text=updated_date)) #TODO: Update once time is saved on readable

        # TODO: Summary is required 
        # TODO: Put tag details + full title/etc
        entry.append(CreateElement("summary", {"type":"text"},
                                   body_text="---"))
                                #    body_text=", ".join([tag.true_str for tag in readable.details.tags])))

        for artist in readable.details.artists:
            author = Element("author")
            author.append(CreateElement("name", body_text=artist.plainStr))
            entry.append(author)

        # NOTE: Figure out nicer ways to use & search this
        for tag in readable.details.tags:
            entry.append(Element("category", {"term":tag.true_str, "label":tag.true_str}))

        # Cover image link
        img_mimetype = mimetypes.types_map.get('.'+AppSettings.IMG_SAVE_FORMAT)
        if img_mimetype and readable.coverImageFileName:
            entry.append(Element("link", {
                "rel":OPDSConstants.COVER_IMAGE, 
                "href":f"/opds/cover/{readable.coverImageFileName.name}", 
                "type":img_mimetype}))
            entry.append(Element("link", {"rel":OPDSConstants.COVER_THUMBNAIL, 
                "href":f"/opds/cover/{readable.coverImageFileName.name}", 
                "type":img_mimetype}))

        # Add download link (for cbz only)
        if readable.isSingleZip:
            entry.append(Element("link", {
                "rel":OPDSConstants.ACQUISITION, 
                "href":f"/opds/readable/{readable.id}", 
                "title": "CBZ",
                "type":OPDSLibrary.get_mime_type(readable)}))
            entry.append(Element("link", {
                "rel":OPDSConstants.ACQUISITION, 
                "href":f"/opds/readable/{readable.id}", 
                "title": "Raw Zip",
                "type":"application/zip"}))
            
        # Testing for Moon+ Reader issues
        # entry.append(Element("link", {
        #     "type":"application/x-mobipocket-ebook", 
        #     "rel":"http://opds-spec.org/acquisition", "title":"Kindle (no images)", 
        #     # "length":"395008", 
        #     "href":"https://www.gutenberg.org/ebooks/2680.kindle.noimages"
        # }))

        # Add Page Streaming extension
        # TODO: For Volume, need a better way to get first page
        if isinstance(readable, (Comic, Volume)):
            # Get the first page and the image type
            _cf, first_file_idx = readable.mapToComicFileAndFileIdx(0)
            _cf.calcDirectoryList()
            pg_filename = _cf.directoryList[first_file_idx]
            file_ext = getFileExtension(pg_filename)
            mimetype = mimetypes.types_map['.'+file_ext]

            entry.append(Element("link", {
                "rel": "http://vaemendis.net/opds-pse/stream",
                # TODO: File formats should be handled better with enum -> mimetype
                "type": mimetype,
                "href": f"/opds/stream/{readable.id}?page={{pageNumber}}",
                "pse:count": str(readable.pageCount)
            }))
        
        return entry
    

    def GetOPDS2Entry(readable:Readable) -> Dict[str, str]:
        "Return publication"

        pub_root = {}

        link = {}
        

    def GetOPDSCBZFile(readable:Readable) -> Tuple[IO[bytes], str]:
        "Get the CBZ file for a readable"
        if isinstance(readable, Comic):
            # TODO: If the pageList is not the same, need to generate a new CBZ file with the correct page order
            if isinstance(readable.comicFile, ComicZipFile):
                if readable.comicFile.isRAR:
                    # TODO: Convert to comic file and rezip
                    raise NotImplementedError("RAR to CBZ conversion not implemented yet")
                else:
                    zip_file = open(readable.comicFile.absPath, 'rb')
                    return zip_file, File_Formats.ZIP
                    # return readable.comicFile.zip, File_Formats.CBZ
            else: # Is folder
                # TODO: Zip and return file
                raise NotImplementedError("Folder to CBZ conversion not implemented yet")
        else:
            return None
        
    def GETOPDSPageFile(readable_id:str, page_idx:int) -> Tuple[IO[bytes], str]:
        "Get a page file with its extension"

        readable = DB_Manager.readableById.get(readable_id)
        if not readable:
            raise FileNotFoundError(f"Readable ID {readable_id} not found")
        
        # Get the cf & file_idx from the readable
        cf, file_idx = readable.mapToComicFileAndFileIdx(page_idx)
        # Load the bytes from the CF file
        img_bytes:bytes = cf.loadPageBytes(file_idx)
        file_ext = getFileExtension(cf.directoryList[file_idx])
        return BytesIO(img_bytes), file_ext

