# OPDS Module
# This module is desigend to transform Readables into OPDS files 
# that can be ingested by external readers

from typing import IO, List, Tuple
import uuid
import mimetypes

from data.ComicFileSystem import ComicFile, ComicZipFile
from data.ReadableModule import Readable, Comic
from xml.etree.ElementTree import ElementTree, Element
import xml.etree.ElementTree as ET
from data.AppSettings import AppSettings
from dds_utils import File_Formats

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

    def __init__(self, library:List[Readable]):
        "Create a OPDS Module Library"

        self.library = library

    def get_opds_routes():
        "Get the OPDS routes for the server"
        return [
            ("/opds", OPDSLibrary.opds_root),
            ("/opds/readable/<readable_id>", OPDSLibrary.get_opds_cbz_file),
            ("/opds/cover/<cover_filename>", OPDSLibrary.get_cover_image)
        ]
    
    def return_xml_response(xml_tree:ElementTree) -> str:
        "Return an XML response from an ElementTree"
        return ET.tostring(xml_tree.getroot(), encoding='utf-8', method='xml', xml_declaration=True)

    def get_mime_type(readable:Readable):
        if readable is Comic:
            # TODO: Complete this logic properly
            if readable.comicFile is ComicZipFile:
                return "application/vnd.comicbook+zip"
        else:
            return "application/octet-stream"
        
    def opds_root(self) -> str:
        "Get OPDS root xml, listing all folders by default"
        # if not self.library:
        #     return "" # TODO: Return error
        
        
        root:Element = Element("feed", {"xmlns":"http://www.w3.org/2005/Atom", "xmlns:opds":"http://opds-spec.org/2010/catalog"})

        root.append(CreateElement("id", body_text=f"urn:uuid:Doujinsee-OPDS-Library")) # TODO: Is unique UUID required? What caching is occurring
        root.append(CreateElement("title", body_text="Doujinsee Library"))
        root.append(CreateElement("updated", body_text="2024-01-01T00:00:00Z")) # TODO: Grab the library updated time
        root.append(CreateElement("author", body_text="Doujinsee-OPDS-Server"))
        root.append(CreateElement("link", {"rel":"self", "href":"/opds", "type":"application/atom+xml;profile=opds-catalog;kind=navigation"}))

        # Generate folders, might be required
        # folders = OPDSLibrary.generate_folders(self.library)

        # TODO: Enforce pagniation since there are >1000 comics

        # return 10 entries for testing
        test_entries = []

        for readable in self.library:
            if isinstance(readable, Comic) and isinstance(readable.comicFile, ComicZipFile) and not readable.comicFile.isRAR:
                test_entries.append(readable)
                if len(test_entries) >= 10:
                    break

        for readable in test_entries:
            entry = OPDSLibrary.get_opds_entry(readable)
            root.append(entry)

        entry_tree = ElementTree(root)
        return OPDSLibrary.return_xml_response(entry_tree)
    
    def generate_folders(library:List[Readable]):
        "Generate a list of folders from the library"
        folders = set()
        for readable in library:
            if readable is Comic:
                folders.add(readable.folder)
        return list(folders)
    
    def get_opds_entry(readable:Readable) -> Element:
        "Get OPDS entry for a readable"
        entry:Element = Element("entry")
        entry.append(CreateElement("id", body_text=f"urn:uuid:readable:{readable.id}"))
        entry.append(CreateElement("title", body_text=readable.getFullTitle()))
        entry.append(CreateElement("updated", body_text="2026-01-01T00:00:00Z")) # TODO: Update once time is saved on readable
        entry.append(CreateElement("summary", body_text=str(readable.details.tags)))
        # TODO: Is summary required? 

        for artist in readable.details.artists:
            author = Element("author")
            author.append(CreateElement("name", body_text=artist.plainStr))
            entry.append(author)

        # TODO: Each tag can become it's own atom:category?
        # for tag in readable.details.tags:
        #     entry.append(Element("category", {"term":tag.true_str, "label":tag.displayStr}))

        img_mimetype = mimetypes.types_map.get('.'+AppSettings.IMG_SAVE_FORMAT)
        if img_mimetype and readable.coverImageFileName:
            entry.append(Element("link", {"rel":OPDSConstants.COVER_IMAGE, "href":f"/opds/cover/{readable.coverImageFileName.name}", "type":f"{img_mimetype[0]}"}))

        entry.append(Element("link", {"rel":"http://opds-spec.org/acquisition", "href":f"/opds/readable/{readable.id}", "type":OPDSLibrary.get_mime_type(readable)}))
        
        return entry
    
    def get_opds_cbz_file(readable:Readable) -> Tuple[IO[bytes], str]:
        "Get the CBZ file for a readable"
        if isinstance(readable, Comic):
            # TODO: If the pageList is not the same, need to generate a new CBZ file with the correct page order
            if isinstance(readable.comicFile, ComicZipFile):
                if readable.comicFile.isRAR:
                    # TODO: Convert to comic file and rezip
                    raise NotImplementedError("RAR to CBZ conversion not implemented yet")
                else:
                    zip_file = open(readable.comicFile.absPath, 'rb')
                    # zip_bytes = zip_file.read()
                    # zip_file.close() # Close the file after reading
                    return zip_file, File_Formats.ZIP
                    # return readable.comicFile.zip, File_Formats.CBZ
            else: # Is folder
                # TODO: Zip and return file
                raise NotImplementedError("Folder to CBZ conversion not implemented yet")
        else:
            return None