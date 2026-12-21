"""Only publish whitelisted editor files on loopback and an optional private LAN."""
import argparse
import base64
import gzip
import json
import traceback
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address, ip_interface
from pathlib import Path
from threading import BoundedSemaphore, Thread
from urllib.parse import urlsplit

from capture import private
from six_batch import FIRST

from .flow import Flow, dumps

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]/'vcp_placement_lab'
ROOT = HERE.parents[3]
MIME = {'.js': 'text/javascript', '.html': 'text/html', '.css': 'text/css',
        '.bin': 'application/octet-stream'}


def three_path():
    three = HERE/'node_modules/three'
    if not three.is_dir():
        three = LAB/'node_modules/three'
    if not (three/'build/three.module.js').exists():
        raise FileNotFoundError('Run npm install in the editor directory to install Three.js.')
    return three


def static_files():
    pages = {'/': HERE/'index.html'}
    examples = ROOT/'build/inflation-base/editor'
    pages['/examples/rectus'] = examples/'rectus.vcp.json'
    pages['/examples/serratus'] = examples/'serratus.vcp.json'
    for entry in HERE.iterdir():
        if entry.suffix in MIME:
            pages['/'+entry.name] = entry
    three = three_path()
    for name in ('three.core.js', 'three.module.js'):
        pages['/'+name] = three/'build'/name
    for name in ('controls/OrbitControls.js', 'loaders/STLLoader.js', 'loaders/OBJLoader.js'):
        pages['/'+Path(name).name] = three/'examples/jsm'/name
    pages['/bvh.js'] = LAB/'node_modules/three-mesh-bvh/build/index.module.js'
    return pages


def legacy(pages):
    if not (LAB/'web/index.html').exists():
        return
    pages['/placement/'] = LAB/'web/index.html'
    for name in ('OrbitControls.js', 'STLLoader.js', 'OBJLoader.js'):
        pages['/placement/'+name] = pages['/'+name]
    for file in (LAB/'web').iterdir():
        if file.suffix in MIME:
            pages['/placement/'+file.name] = file
    for name in 'guide bones 13377 13375 79979 13398 13336 13358'.split():
        pages['/'+name+'.bin'] = ROOT/'build/vcp-placement-lab'/(name+'.bin')


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data, mime='application/json'):
        zipped = len(data) > 16384 and 'gzip' in self.headers.get('Accept-Encoding', '')
        if zipped:
            data = gzip.compress(data, compresslevel=1)
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('X-Content-Type-Options', 'nosniff')
        if zipped:
            self.send_header('Content-Encoding', 'gzip')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get('Host') != self.server.authority:
            return self.send_error(403)
        name = urlsplit(self.path).path
        if name == '/catalogue':
            return self.reply(200, self.server.menu)
        if name == '/' and urlsplit(self.path).query == 'author':
            name = '/placement/'
        path = self.server.pages.get(name)
        if not path or not path.is_file():
            return self.send_error(404)
        mime = 'application/json' if path.suffix == '.json' else MIME[path.suffix]
        return self.reply(200, path.read_bytes(), mime)

    def do_POST(self):
        if self.path != '/step' or self.headers.get('Host') != self.server.authority:
            return self.send_error(403)
        if self.headers.get('Origin') != 'http://'+self.server.authority:
            return self.send_error(403)
        if not self.server.slots.acquire(False):
            return self.reply(429, dumps(dict(error='Worker busy. Try again shortly.')))
        try:
            self.calculate()
        except (BrokenPipeError, ConnectionError, TimeoutError):
            pass
        finally:
            self.server.slots.release()

    def calculate(self):
        try:
            size = int(self.headers.get('Content-Length', '-1'))
            if not 0 < size <= 64*1024**2:
                raise ValueError('Choose a nonempty file up to 64 MiB.')
            self.connection.settimeout(60)
            body = self.rfile.read(size)
            meta = self.headers.get('X-Study')
            command = json.loads(base64.b64decode(meta) if meta else body)
            result = self.server.worker.submit(self.server.run_step, command, body if meta else b'')
            data = result.result()
        except Exception as exc:
            traceback.print_exc()
            return self.reply(422, dumps(dict(error=str(exc)[:550] or 'Calculation failed.')))
        self.reply(200, data)


class Server(ThreadingHTTPServer):
    def verify_request(self, request, client_address):
        return ip_address(client_address[0]) in self.network


def bind(stack, cidr, port, worker, flow):
    iface = ip_interface(cidr)
    if iface.version != 4 or not iface.ip.is_private or iface.network.prefixlen < 8:
        raise ValueError('Use a private IPv4 interface.')
    server = stack.enter_context(Server((str(iface.ip), port), Handler))
    server.network = iface.network
    server.pages = static_files()
    legacy(server.pages)
    server.worker, server.run_step = worker, flow.execute
    server.slots = BoundedSemaphore(3)
    server.authority = f'{iface.ip}:{port}'
    server.menu = dumps(dict(flow.menu(), legacy='/placement/' in server.pages))
    print('http://'+server.authority+'/', flush=True)
    return server


def serve(args, flow):
    with ExitStack() as stack:
        worker = stack.enter_context(ThreadPoolExecutor(max_workers=1))
        local = bind(stack, '127.0.0.1/8', args.port, worker, flow)
        if args.lan:
            lan = bind(stack, args.lan, args.port, worker, flow)
            Thread(target=lan.serve_forever, daemon=True).start()
            stack.callback(lan.shutdown)
        local.serve_forever()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--atlas', type=Path, required=True)
    parser.add_argument('--lan')
    parser.add_argument('--port', type=int, default=8746)
    args = parser.parse_args()
    with private(args.project, FIRST) as session:
        serve(args, Flow(session, args.atlas))


if __name__ == '__main__':
    main()
