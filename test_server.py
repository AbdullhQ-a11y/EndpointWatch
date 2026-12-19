import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch
from server import Handler, ThreadingHTTPServer, Session


class LocalAPI(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.session = Session(self.folder)
        self.addCleanup(self.server.server_close)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)

    def call(self, path, method='GET', **headers):
        c = HTTPConnection(*self.server.server_address, timeout=4)
        try:
            c.request(method, path, headers=headers)
            r = c.getresponse()
            return r.status, r.read()
        finally:
            c.close()

    def test_boundaries(self):
        self.assertEqual(self.call('/scan')[0], 404)
        self.assertEqual(self.call('/scan', 'POST', Origin='https://example.org')[0], 403)
        self.assertEqual(self.call('/', Host='example.org')[0], 403)
        self.assertEqual(self.call('/../monitor.py')[0], 404)

    def test_assets(self):
        for route in ('/', '/ui.js', '/ui.css', '/demo'):
            self.assertEqual(self.call(route)[0], 200)
        self.assertEqual(len(json.loads(self.call('/demo')[1])['events']), 5)

    @patch('server.startup', return_value=({}, 0))
    @patch('server.processes', return_value=({}, 0))
    @patch('server.connections', return_value=({}, 0))
    def test_scan(self, *_):
        headers = {'Origin': 'http://%s:%d' % self.server.server_address, 'X-EndpointWatch': 'local'}
        def scan():
            return json.loads(self.call('/scan', 'POST', **headers)[1])
        (self.folder / 'nested').mkdir()
        self.assertFalse(scan()['events'])
        (self.folder / 'test.txt').write_text('sample')
        self.assertEqual(scan()['events'][0]['action'], 'Added')

