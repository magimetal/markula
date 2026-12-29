"""Binary JSON and transport checks. No external network, browser or packages."""
import gzip
import json
import os
from pathlib import Path
import subprocess
import ssl
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import time


def cli(*args, data=b'', error=None):
    result = subprocess.run(['./markula', *args], input=data, capture_output=True,
                            timeout=14, env=dict(os.environ, NO_PROXY='*', no_proxy='*'))
    if error:
        assert result.returncode == 1 and not result.stdout and error.encode() in result.stderr, result
    else:
        assert result.returncode == 0 and not result.stderr, result
        return result.stdout.decode()


def note(path, data=b''):
    line = cli('--json', path, data=data)
    assert line.endswith('\n') and line.count('\n') == 1
    obj = json.loads(line)
    assert set(obj) == {'title', 'markdown', 'author', 'published', 'url'}
    assert obj['markdown'] == cli(path, data=data)
    return obj


for name in ['post', 'guide', 'pier']:
    path = Path('fixtures', name + '.html')
    obj = note(path)
    assert obj == note('-', path.read_bytes())
    assert obj['markdown'] == path.with_suffix('.md').read_text()
    assert obj['author'] is obj['published'] is obj['url'] is None

assert note('-', b'<p>Hello') == dict(markdown='Hello\n', title=None, author=None, published=None, url=None)
obj = note('-', '<title>Old</title><meta name="author" content="Zoë"><meta property="article:published_time" content="2026-01-01"><h1>"月" 🌙</h1><p>Yes'.encode())
assert (obj['title'], obj['author'], obj['published']) == ('"月" 🌙', 'Zoë', '2026-01-01')
cli('--json', 'fixtures/shell.html', error='no readable content')
cli('-', data=b'<p>First</p>' + b'<br>' * 200_010, error='node limit')
cli('file:///no', error='HTTP(S)')

version = cli('--version').split()[1]
requests = []
token = secrets.token_hex(16)


class Pages(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        requests.append((self.path, self.headers['User-Agent']))
        path = self.path
        redirects = {'/start': 'dir/note', '/loop': '/loop', '/unsafe': 'file:///no'}
        if path == '/robots.txt':
            assert 'Authorization' not in self.headers
            self.send_response(404)
            self.end_headers()
            return
        if path == '/auth':
            assert self.headers.get('Authorization') == 'Bearer '+token
        if path in redirects:
            self.send_response(302)
            self.send_header('Location', redirects[path])
            self.end_headers()
            return
        if path == '/slow':
            time.sleep(12)
            return
        if path in ['/403', '/429', '/404', '/206']:
            self.send_response(int(path[1:]))
        else:
            self.send_response(200)
        if path != '/untyped':
            self.send_header('Content-Type', 'application/pdf' if path == '/pdf' else 'text/html; charset=UTF-8')
        payload = b'<h1>Page</h1><img src="/asset"><p>See <a href="map">here</a>.</p>'
        if path == '/base':
            payload = b'<base href="/docs/"><link rel="canonical" href="page">' + payload
        if path == '/dir/note':
            payload = b'<base href="javascript:x">' + payload
        if path == '/echo':
            payload = ('<p>'+token+'</p>').encode()
        if path == '/gzip':
            self.send_header('Content-Encoding', 'gzip')
            payload = gzip.compress(payload)
        if path == '/large':
            self.send_header('Content-Encoding', 'gzip')
            payload = gzip.compress(payload + b'x' * (5 * 1024 * 1024))
        self.send_header('Content-Length', str(len(payload) + (10 if path == '/cut' else 0)))
        self.end_headers()
        self.wfile.write(payload)


with ThreadingHTTPServer(('127.0.0.1', 0), Pages) as server:
    scheme = 'http'
    if '--tls' in sys.argv:
        scheme = 'https'
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(sys.argv[-2], sys.argv[-1])
        server.socket = context.wrap_socket(server.socket, server_side=True)
    base = f'{scheme}://127.0.0.1:{server.server_port}'
    os.environ['MARKULA_TEST_ORIGIN'] = base
    Thread(target=server.serve_forever, daemon=True).start()
    if scheme == 'https':
        cli(base + '/start', error='certificate')
        os.environ['CURL_CA_BUNDLE'] = sys.argv[-2]
    offline = f'<base href="{base}/"><img src="/asset"><p><a href="here">local</a></p>'
    assert note('-', offline.encode())['markdown'] == '[local](here)\n'
    assert not requests
    obj = note(base + '/start')
    assert obj['url'] == base + '/dir/note' and f'[here]({base}/dir/map)' in obj['markdown'], obj
    obj = note(base + '/base')
    assert obj['url'] == base + '/docs/page' and f'[here]({base}/docs/map)' in obj['markdown'], obj
    assert [p for p, _ in requests] == ['/start', '/dir/note'] * 2 + ['/base'] * 2, requests
    assert cli(base + '/gzip') == f'# Page\n\nSee [here]({base}/map).\n'
    for path, error in [('403', '403'), ('429', '429'), ('404', '404'), ('206', '206'),
                        ('pdf', 'expected HTML'), ('untyped', 'expected HTML'), ('unsafe', 'redirect'), ('loop', 'too many'),
                        ('cut', 'transfer failed'), ('large', '5 MiB'), ('slow', 'timed out')]:
        requests.clear()
        cli('--json', base + '/' + path, error=error)
        assert [p for p, _ in requests] == ['/' + path] * (5 if path == 'loop' else 1), requests
        assert all(ua.startswith(f'Markula/{version} ') for _, ua in requests)
    if scheme == 'https':
        os.environ['SSL_CERT_FILE'] = sys.argv[-2]
        assert '# Page' in cli('--bearer', base+'/auth', data=token.encode())
        cli('--bearer', base+'/echo', data=token.encode(), error='echoed credentials')
    server.shutdown()
