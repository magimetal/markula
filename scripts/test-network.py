"""Local policy, transport and render checks. --render needs playwright and Chrome."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from markula_net import Robots, UA, normalize

version = subprocess.check_output(['./markula', '--version'], text=True).split()[1]
assert UA.startswith(f'Markula/{version} ')

policy = Robots('''User-agent: *
Disallow: /
User-agent: Markula
Disallow: /hidden
Allow: /hidden/a$
Disallow: /*.pdf$
User-Agent: MARKULA
Disallow: /café
Disallow: /same
Allow: /same
''')
for path, allowed in [('hidden',False), ('%68idden',False), ('hidden/a',True), ('hidden/abc',False),
                      ('a.pdf',False), ('a.pdf?b',True), ('caf%C3%A9',False), ('same',True)]:
    assert policy.allows('https://test.invalid/'+path) == allowed, path
assert normalize('https://EXAMPLE.ORG:443/a/../b#x') == 'https://example.org/b'

seen = []
sitemaps = ['/map.xml']

class Site(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = self.path
        seen.append((path, time.monotonic()))
        code, kind = 200, 'text/html'
        data = b'<p>Private</p>'
        if path == '/robots.txt':
            kind = 'text/plain'
            maps = ''.join(f'Sitemap: {base + path if path.startswith("/") else path}\n' for path in sitemaps)
            data = ('User-agent: *\nDisallow: /private\n'+maps).encode()
        elif path == '/':
            data = b'''<h1>Home</h1><p>Intro</p><a href='/private'>No</a>
            <a href='//localhost:9/no'>External</a><a href='/a/../two#x'>Two</a>
            <a href='/two'>Again</a><a href='/rate' rel=nofollow>Skip</a>'''
        elif path == '/two':
            data = b"<h1>Two</h1><p>End</p><a href='/three'>Three</a>"
        elif path == '/map.xml':
            data = f'<urlset><url><loc>{base}/two</loc></url></urlset>'.encode()
        elif path == '/comment.xml':
            data = f'<?xml version="1.0"?><urlset><!-- sitemap --><url><loc>{base}/two</loc></url></urlset>'.encode()
        elif path == '/unsafe.xml':
            data = f'<!DOCTYPE urlset [<!ENTITY x "{base}/two">]><urlset><url><loc>&x;</loc></url></urlset>'.encode()
        elif path == '/app/':
            data = b'''<main>Home</main><script>
                if (location.hash === '#/docs/install') document.querySelector('main').innerHTML = '<h1>Install</h1><p>Run setup.</p>';
            </script>'''
        elif path == '/nested-busy':
            data = b'''<main><section aria-busy="true">Preparing notes</section></main><script>
                setTimeout(() => {
                    const section = document.querySelector('section');
                    section.innerHTML = '<h1>Report</h1><p>Complete.</p>';
                    section.setAttribute('aria-busy', 'false');
                }, 950);
            </script>'''
        elif path == '/loading-heading':
            data = b'''<main><h1>Reference</h1><h2>Loading</h2><p>Load a file.</p>
                <div hidden aria-busy="true"></div></main>'''
        elif path in ('/report-loading', '/report-wait'):
            placeholder = 'Loading…' if path == '/report-loading' else 'Please wait'
            data = f'''<meta charset="utf-8"><main><h1>Report</h1><p>{placeholder}</p></main>
                <script>setTimeout(() => document.querySelector('p').textContent = 'Complete report.', 950)</script>'''.encode()
        elif path in ('/delayed', '/stuck'):
            data = b'<main>Loading...</main>'
            if path == '/delayed':
                data += b'''<script>setTimeout(() => document.querySelector('main').innerHTML = '<h1>Report</h1><p>Complete.</p>', 950)</script>'''
        elif path == '/js':
            data = f'''<main></main><script>
            fetch('/private');fetch('http://localhost:{self.server.server_port}/foreign');
            setTimeout(() => document.querySelector('main').innerHTML = '<h1>Awake</h1><p>'+ (localStorage.done || 'Fresh') + ' <a href="two">Link</a></p>', 80);
            setTimeout(() => localStorage.done = 'Stale', 100);
            </script>'''.encode()
        elif path == '/empty':
            data = b'<main></main>'
        elif path == '/rate':
            code = 429
        elif path == '/redirect':
            code = 302
        self.send_response(code)
        if code == 429:
            self.send_header('Retry-After', '30')
        if code == 302:
            self.send_header('Location', f'http://localhost:{self.server.server_port}/foreign')
        self.send_header('Content-Type', kind)
        self.end_headers()
        self.wfile.write(data)


def call(*args, status=0, local=True):
    seen.clear()
    env = os.environ.copy()
    env['MARKULA_TEST_ORIGIN'] = base if local else ''
    p = subprocess.run(['./markula', *args], capture_output=True, input=b'', env=env, timeout=15)
    assert p.returncode == status, (args, p, seen)
    if status:
        assert not p.stdout and p.stderr, p
    return p.stdout.decode()


with ThreadingHTTPServer(('127.0.0.1', 0), Site) as server:
    base = 'http://127.0.0.1:'+str(server.server_port)
    Thread(target=server.serve_forever, daemon=True).start()
    for prefix in ([], ['crawl'], ['--render']):
        call(*prefix, base, local=False, status=1)
        assert not seen
    call('--bearer', base, status=1)
    assert not seen
    call(base+'/redirect', status=1)
    assert [p for p,_ in seen] == ['/redirect']
    lines = call('crawl', base, '--depth', '1', '--json').splitlines()
    assert [json.loads(x)['title'] for x in lines] == ['Home','Two']
    assert [p for p,_ in seen] == ['/robots.txt','/','/two'], seen
    assert min(b[1]-a[1] for a,b in zip(seen,seen[1:])) > .90
    for path in ('/rate','/redirect','/private'):
        call('crawl', base+path, status=1)
        assert len(seen) == (1 if path == '/private' else 2)
    call('crawl', base, '--max-bytes', '16', status=1)
    with TemporaryDirectory() as out:
        call('crawl', base, '--max-pages','1','--output',out,'--sitemap')
        assert (Path(out)/'0001.md').read_text().startswith('# Home')
        assert [p for p,_ in seen] == ['/robots.txt','/map.xml','/']
    if '--render' in sys.argv:
        times = []
        for i in range(4):
            start = time.monotonic()
            md = call('--render', base+'/js', '--timeout', '9')
            times.append(time.monotonic()-start)
            assert md == f'# Awake\n\nFresh [Link]({base}/two)\n', md
            assert [p for p,_ in seen] == ['/robots.txt','/js'], seen
        print('Render (1 warmup + 3 runs, including pacing):', statistics.median(times[1:]), 's')
        call('--render', base+'/empty', '--timeout','3', status=1)
        routed = call('--json', '--render', base+'/app/#/docs/install', '--timeout', '8')
        assert [p for p,_ in seen] == ['/robots.txt','/app/'], seen
        delayed = call('--render', base+'/delayed', '--timeout', '8')
        assert json.loads(routed)['markdown'] == '# Install\n\nRun setup.\n', (routed, delayed)
        assert json.loads(routed)['url'] == base+'/app/#/docs/install'
        assert delayed == '# Report\n\nComplete.\n', delayed
        for path in ('/report-loading', '/report-wait'):
            report = call('--render', base+path, '--timeout', '8')
            assert report == '# Report\n\nComplete report.\n', (path, report)
        assert call('--render', base+'/nested-busy', '--timeout', '8') == delayed
        assert call('--render', base+'/loading-heading', '--timeout', '5') == '# Reference\n\n## Loading\n\nLoad a file.\n'
        for _ in range(2):
            start = time.monotonic()
            call('--render', base+'/stuck', '--timeout', '3', status=1)
            assert time.monotonic() - start < 7, 'timeout cleanup exceeded grace period'
    for maps, selected in [(['/comment.xml'], '/comment.xml'),
                           (['https://other.invalid/map.xml', '/private', '/map.xml'], '/map.xml'),
                           (['/unsafe.xml'], '/unsafe.xml')]:
        sitemaps[:] = maps
        lines = call('crawl', base+'/seed', '--sitemap', '--json').splitlines()
        extra = [] if selected == '/unsafe.xml' else ['/two']
        assert [p for p,_ in seen] == ['/robots.txt',selected,'/seed'] + extra, seen
        assert [json.loads(line)['url'] for line in lines] == [base+path for path in ['/seed']+extra]
    server.shutdown()
print('Network tests passed')
