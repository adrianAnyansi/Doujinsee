import os.path as os_path
import sys
import unittest

sys.path.append(os_path.dirname(os_path.dirname(os_path.dirname(__file__))))

from util.OPDSServer import OPDSServer


class OPDSServerRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = OPDSServer(library=[])
        cls.client = cls.server.app.test_client()

    def test_about_route(self):
        response = self.client.get('/about')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, 'text/plain')
        self.assertEqual(response.get_data(as_text=True), 'Doujinsee OPDS Server')

    def test_opds_root_route_returns_atom_feed(self):
        response = self.client.get('/opds')
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/atom+xml', response.content_type)
        body = response.get_data(as_text=True)
        self.assertIn('<feed', body)
        self.assertIn('Doujinsee Library', body)

    def test_cover_route_returns_not_found_for_missing_file(self):
        response = self.client.get('/opds/cover/missing.png')
        self.assertEqual(response.status_code, 404)

    def test_unknown_route_returns_not_found(self):
        response = self.client.get('/missing')
        self.assertEqual(response.status_code, 404)


if __name__ == '__main__':
    unittest.main()
