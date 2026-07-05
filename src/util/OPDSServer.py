import logging
import mimetypes
from pathlib import Path
from threading import Thread
from typing import List
from PyQt6.QtCore import QRunnable
from werkzeug.serving import make_server

from data.AppSettings import AppSettings
from data.OPDSLibrary import OPDSLibrary
from data.ReadableModule import Readable

from flask import Flask, Response, send_from_directory, send_file, abort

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
            self.app.add_url_rule('/opds/cover/<cover_filename>', endpoint='get_cover_image', view_func=self.get_cover_image)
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

    def about(self):
        "Get information about the OPDS server"
        # TODO: Add more details for debugging like version and comic list
        return Response("Doujinsee OPDS Server", status=200, mimetype='text/plain')

    def opds_root(self):
        "Get the OPDS root XML"
        xml_str = self.opds_library.opds_root()
        return Response(xml_str, 
                        status=200, 
                        mimetype='application/atom+xml; charset=utf-8')
    
    def get_opds_cbz_file(self, readable_id):
        "Get a CBZ file for a readable by ID"
        # FIXME: Really hacky, get from hash map
        readable = next((r for r in self.library if r.id == readable_id), None)
        if not readable:
            abort(404)

        (zipfile, mimetype) = OPDSLibrary.get_opds_cbz_file(readable)
        return send_file(zipfile, 
                         mimetype='application/zip', 
                         as_attachment=True,
                         download_name=f"{readable.getFullTitle()}.zip"  # Use the readable's full title for the download name
                         # TODO: Download name should be the [artist] title
                         # download_name=f"{readable_id}.cbz"
                        )

    def get_cover_image(self, cover_filename):
        "Get a cover image by filename from the thumbnail directory"

        cover_path = Readable.THUMBNAIL_PATH().joinpath(cover_filename)
        if not cover_path.exists():
            abort(404)

        return send_file(
            cover_path,
            mimetype='image/png'  # TODO: Determine the correct mimetype based on the file extension
        )


if __name__ == '__main__':
    server = OPDSServer(library=[])
    server.run()