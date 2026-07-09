import logging
import mimetypes
from pathlib import Path
from threading import Thread
from typing import List
from PyQt6.QtCore import QRunnable
from werkzeug.serving import make_server

from data.DatabaseModules import DB_Manager
from data.OPDSLibrary import OPDSLibrary
from data.ReadableModule import Readable

from flask import Flask, Response, send_from_directory, send_file, abort, request

from dds_utils import getDataFile

flask_app = Flask(__name__)

class OPDSServerThread(QRunnable):
    "Class to run the OPDS server in a separate Qthread"

    # TODO: Add port/host settings
    def __init__(self, library:List[Readable], 
                #  server_addr=AppSettings.OPDS_HOST, 
                #  port=AppSettings.OPDS_PORT
                 ):
        super().__init__()
        self.library = library
        self.stopThread = False
        self.opds_server = OPDSServer(library)
        self.logger:logging.Logger = logging.getLogger("OPDSServerThread")

    def run(self):
        "Run the OPDS server on a thread"
        self.logger.info(f"Starting Flask OPDS server thread")
        self.opds_server.run()
        self.logger.info(f"Running OPDS server on http://localhost:{self.opds_server.port}")
    
    def shutdown(self):
        "Stop the OPDS server"
        self.logger.info(f"Stopping Flask OPDS server thread")
        self.opds_server.stop()

class OPDSServer():

    DEFAULT_PORT = 6789
    DEFAULT_ADDRESS = "0.0.0.0"

    def __init__(self, library:List[Readable], 
                 server_addr=DEFAULT_ADDRESS, port=DEFAULT_PORT):
        self.library = library
        self.app = flask_app
        self.port = port
        self.address = server_addr
        self.opds_library = OPDSLibrary(library)
        
        self.server = None
        self._thread = None
        self.logger:logging.Logger = logging.getLogger("OPDSServer")

        if not getattr(self.app, "_opds_routes_registered", False):
            self.app.add_url_rule('/about', endpoint='about', view_func=self.about)
            self.app.add_url_rule('/opds', endpoint='opds_root', view_func=self.opds_root)
            self.app.add_url_rule('/opds/readable/<readable_id>', endpoint='get_opds_cbz_file', view_func=self.get_opds_cbz_file)
            self.app.add_url_rule('/opds/cover/<cover_filename>', endpoint='get_opds_cover', view_func=self.get_opds_cover)
            self.app.add_url_rule('/opds/stream/<readable_id>', endpoint='get_opds_page', view_func=self.get_opds_page)
            self.app.add_url_rule('/favicon.ico',  view_func=self.get_icon)
            self.app.add_url_rule('/opds/search', view_func=self.get_search_doc)
            self.app._opds_routes_registered = True

    def run(self):
        "Run the OPDS server on a thread"
        self.server = make_server(self.address, self.port, self.app)
        self._thread = Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()
        # self.app.run(host=self.address, port=self.port)
        # self.logger.info(f"Running OPDS server on http://localhost:{self.port}")
    
    def stop(self):
        "Stop the OPDS server"
        if self.server:
            self.server.shutdown()
            self._thread.join()
            self.logger.info(f"OPDS server stopped")

    def get_icon(self):
        "Returrn icon"
        icon_path = getDataFile("Doujinsee.ico", '')
        return send_file(icon_path, mimetype="image/vnd.microsoft.icon")
        # send_from_directory("./", "Doujinsee.ico")

    def about(self):
        "Get information about the OPDS server"
        # TODO: Add more details for debugging like version and comic list
        return Response("Doujinsee OPDS Server", status=200, mimetype='text/plain')

    def opds_root(self):
        "Get the OPDS root XML"
        page = request.args.get("page", default=1, type=int)
        xml_str = self.opds_library.opds_root(page=page)
        return Response(xml_str, 
                        status=200, 
                        mimetype='application/atom+xml; charset=utf-8')
    
    def get_opds_cbz_file(self, readable_id:str) -> Response:
        "Get a CBZ file for a readable by ID"
        # FIXME: Really hacky, get from hash map
        readable = DB_Manager.readableById.get(readable_id)
        # readable = next((r for r in self.library if r.id == readable_id), None)
        if not readable:
            abort(404)

        (zipfile, mimetype) = OPDSLibrary.GetOPDSCBZFile(readable)
        # TODO: Better translation into CBZ if required
        return send_file(zipfile, 
                         mimetype="application/x-cbz",
                         as_attachment=True,
                         download_name=f"{readable.getFullTitle()}.cbz" # Use the full title for the download name
                        )

    def get_opds_cover(self, cover_filename):
        "Get a cover image by filename from the thumbnail directory"

        cover_path = Readable.THUMBNAIL_PATH().joinpath(cover_filename)
        if not cover_path.exists():
            abort(404)

        resp = send_file(
            cover_path.absolute(),
            mimetype='image/png'  # TODO: Determine the correct mimetype based on the file extension
        )
        resp.headers.add('Access-Control-Allow-Origin', '*') # Dunno if this does anything btw
        return resp
    
    def get_opds_page(self, readable_id:str):
        "Get a page image by readable ID & page_idx"
        page_idx = request.args.get("page", type=int)
        if page_idx is None:
            return Response("Page number not provided in page param", status=400)

        img_bytes, file_ext = OPDSLibrary.GETOPDSPageFile(readable_id, page_idx)
        mimetype = mimetypes.guess_type(f"page.{file_ext}")[0] or "application/octet-stream"
        return send_file(
            img_bytes,
            mimetype=mimetype
        )
    
    def get_search_doc(self):
        "Get search root doc with/without params"
        search_query = request.args.get("q", None)
        if search_query is None:
            search_query = request.args.get("query", None) # Default from Readest & Episteme
        page = request.args.get("page", default=1, type=int)
        
        if search_query is not None:
            xml_str = OPDSLibrary.GetOPDSSearchResults(
                search_query.strip(),
                page=page
            )
            resp_mimetype = 'application/atom+xml; charset=utf-8'
        else:
            xml_str = OPDSLibrary.GetOPDSSearchDoc()
            resp_mimetype = 'application/opensearchdescription+xml; charset=utf-8'
        return Response(xml_str, 
                        status=200, 
                        mimetype=resp_mimetype)


if __name__ == '__main__':
    server = OPDSServer(library=[])
    server.run()