"""Exercise the installed MCP server through real, interactive stdio pipes."""
import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import subprocess
from threading import Thread, Timer


parser = argparse.ArgumentParser()
parser.add_argument('--bin', default='./markula')
parser.add_argument('--smoke', action='store_true', help='Offline handshake and extraction only')
args = parser.parse_args()
version = subprocess.check_output([args.bin, '--version'], text=True, timeout=5).split()[1]
html = """<meta name="author" content="Zoë"><article><h1>Night ferry 🌙</h1>
<p>Bring the <a href="map">map</a>.</p></article>"""


def note(*flags, data=None):
    return json.loads(subprocess.check_output([args.bin, '--json', *flags], input=data,
                                              encoding='utf-8', timeout=12))


def receive(proc, request_id):
    line = proc.stdout.readline()
    assert line.endswith('\n'), f'Missing or incomplete response to {request_id!r}: {line!r}'
    msg = json.loads(line)
    assert msg['jsonrpc'] == '2.0' and msg.get('id') == request_id, msg
    assert ('error' in msg) != ('result' in msg), msg
    return msg


def request(proc, request_id, method, params):
    msg = dict(jsonrpc='2.0', method=method, params=params)
    if request_id is not None:
        msg['id'] = request_id
    print(json.dumps(msg, ensure_ascii=False), file=proc.stdin, flush=True)
    if request_id is not None:
        return receive(proc, request_id)


def call(proc, request_id, name, arguments, expected=None):
    msg = request(proc, request_id, 'tools/call', dict(name=name, arguments=arguments))
    if expected is None:
        assert msg['result'].get('isError') is True, msg
        return msg['result']['content'][0]['text']
    result = msg['result']
    assert not result.get('isError') and result['structuredContent'] == expected, msg
    assert result['content'] == [dict(type='text', text=expected['markdown'])], msg


def unknown_tool(proc, request_id, name, url):
    msg = request(proc, request_id, 'tools/call', dict(name=name, arguments=dict(url=url)))
    assert msg['error']['code'] == -32602, msg


@contextmanager
def session(offline):
    cmd = [args.bin, 'mcp'] + (['--offline'] if offline else [])
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding='utf-8') as proc:
        # A server that buffers replies until EOF must fail rather than hang the suite.
        watchdog = Timer(25, proc.kill)
        watchdog.start()
        try:
            init = request(proc, 1, 'initialize', dict(protocolVersion='2025-11-25',
                           capabilities={}, clientInfo=dict(name='markula-test', version='1')))['result']
            assert init['protocolVersion'] == '2025-11-25' and 'tools' in init['capabilities'], init
            info = init['serverInfo']
            assert info['name'] == 'markula' and info['version'] == version, info
            request(proc, None, 'notifications/initialized', {})
            tools = request(proc, 2, 'tools/list', {})['result']['tools']
            schemas = {t['name']: t['inputSchema'] for t in tools}
            wanted = {'markula_extract'} if offline else {'markula_extract', 'markula_fetch'}
            assert set(schemas) == wanted and len(tools) == len(wanted), tools
            assert set(schemas['markula_extract']['properties']) == {'html', 'base_url'}
            if not offline:
                assert set(schemas['markula_fetch']['properties']) == {'url'}
            yield proc
            proc.stdin.close()
            assert proc.wait(timeout=4) == 0 and proc.stdout.read() == '', 'Unexpected output or exit on EOF'
        finally:
            watchdog.cancel()
            if proc.poll() is None:
                proc.kill()


seen = []


class Page(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        seen.append(self.path)
        body = html.encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


local = note('-', data=html)
if args.smoke:
    with session(offline=True) as proc:
        call(proc, 'first', 'markula_extract', dict(html=html), local)
else:
    with ThreadingHTTPServer(('127.0.0.1', 0), Page) as server:
        origin = f'http://127.0.0.1:{server.server_port}'
        url = origin + '/notes/ferry'
        os.environ['MARKULA_TEST_ORIGIN'] = origin
        Thread(target=server.serve_forever, daemon=True).start()
        with session(offline=True) as proc:
            unknown_tool(proc, 3, 'markula_fetch', url)
            call(proc, 'after-error', 'markula_extract', dict(html=html, base_url=url),
                 note('--base', url, '-', data=html))
        assert not seen, seen

        with session(offline=False) as proc:
            print('{', file=proc.stdin, flush=True)
            assert receive(proc, None)['error']['code'] == -32700
            for i, invalid in enumerate([{}, {'html': 1}, {'html': '<main></main>'},
                                         {'html': html, 'base_url': 'file:///tmp/'},
                                         {'html': html, 'path': 'file.html'}], 3):
                call(proc, i, 'markula_extract', invalid)
            for i, invalid in enumerate([{}, {'url': 42}, {'url': 'file:///tmp/note'},
                                         {'url': url.replace('://', '://reader@')},
                                         {'url': url, 'headers': {}}, {'url': url, 'render': True}], 10):
                call(proc, i, 'markula_fetch', invalid)
            unknown_tool(proc, 20, 'markula_crawl', url)
            limit = 5 * 1024 * 1024
            assert 'HTML exceeds' in call(proc, 30, 'markula_extract', dict(html='x' * (limit + 1)))
            full = '<p>' + ('x' * (limit - 7)) + '</p>'
            assert 'note exceeds' in call(proc, 31, 'markula_extract', dict(html=full))
            assert '8 KiB' in call(proc, 32, 'markula_fetch', dict(url=url + 'x' * 8192))
            assert '8 KiB' in call(proc, 33, 'markula_extract', dict(html=html, base_url=url + 'x' * 8192))
            assert not seen, seen
            call(proc, 21, 'markula_fetch', dict(url=url), note(url))
            call(proc, 'next', 'markula_extract', dict(html=html), local)
        server.shutdown()
        assert seen == ['/notes/ferry'] * 2, seen

print('MCP tests passed.')
