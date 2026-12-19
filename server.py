"""EndpointWatch local dashboard."""
import argparse
import json
import os
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from demo import demo
from monitor import files, Monitor
from windows import connections, processes, startup

ROOT = Path(__file__).resolve().parent
ASSETS = {'/': ('index.html', 'text/html'), '/ui.js': ('ui.js', 'text/javascript'),
          '/ui.css': ('ui.css', 'text/css')}


class Session:
    def __init__(self, folder):
        self.folder = folder
        self.monitor = Monitor()
        self.lock = threading.Lock()

    def scan(self):
        with self.lock:
            collectors = {'Files': lambda: files(self.folder)}
            if os.name == 'nt':
                collectors.update({'Processes': processes, 'TCP': connections, 'Startup': startup})
            result = self.monitor.update(collectors)
            if os.name != 'nt':
                result['warnings'].append('Live system inventory requires Windows.')
            result['folder'] = self.folder.name
            return result


class Handler(BaseHTTPRequestHandler):
    timeout = 8

    def log_message(self, *args):
        pass

    def reply(self, data, status=200, mime='application/json'):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', mime+'; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'self'; "
                         "style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def route(self):
        host = '%s:%d' % self.server.server_address
        if self.headers.get('Host') != host:
            return self.reply({}, 403)
        if self.command == 'GET':
            if self.path == '/demo':
                return self.reply(demo())
            if self.path in ASSETS:
                filename, mime = ASSETS[self.path]
                return self.reply((ROOT / filename).read_bytes(), mime=mime)
        elif self.path == '/scan':
            if (self.headers.get('Origin') != 'http://'+host or
                    self.headers.get('X-EndpointWatch') != 'local'):
                return self.reply({}, 403)
            return self.reply(self.server.session.scan())
        self.reply({}, 404)

    do_GET = do_POST = route


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument('--folder', type=Path)
    args = parser.parse_args()
    folder = args.folder or ROOT / 'WatchFolder'
    if not args.folder:
        folder.mkdir(exist_ok=True)
    if not folder.is_dir() or folder.is_symlink():
        parser.error('Select an existing, non-linked directory.')
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        server.session = Session(folder)
        url = 'http://%s:%d/' % server.server_address
        print('Ready', url, '| Ctrl+C to stop', flush=True)
        print('File monitoring folder:', folder, flush=True)
        threading.Timer(0.25, webbrowser.open, args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    run()

