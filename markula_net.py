"""Opt-in network modes. Only the sibling Blood executable converts HTML."""
import argparse
from collections import deque
import fnmatch
from html.parser import HTMLParser
from http.client import HTTPConnection, HTTPSConnection, HTTPException
import ipaddress
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from urllib.parse import quote, urljoin, urlsplit, urlunsplit
from xml.etree import ElementTree

MAX = 5 * 1024**2
VERSION = '0.1.0-alpha.4'
UA = f'Markula/{VERSION} (+https://github.com/magimetal/markula)'


class Stop(Exception):
    """Stop the entire session, including queued and browser requests."""


def normalize(url, base=''):
    if len(url) > 8192 or re.search(r'[\x00-\x20\\\x7f]', url):
        raise ValueError
    u = urlsplit(urljoin(base, url))
    if u.scheme not in ('http', 'https') or not u.hostname or u.username is not None:
        raise ValueError
    host = u.hostname.encode('idna').decode().rstrip('.')
    if not re.fullmatch('[a-zA-Z0-9.-]+', host) or u.port == 0:
        raise ValueError
    if u.port is not None and u.port != (443 if u.scheme == 'https' else 80):
        host += f':{u.port}'
    path = quote(u.path or '/', safe="/%:@!$&'()*+,;=-._~")
    # Normalize encoded dot segments before both robots matching and transport.
    path = octets(path)
    path = urlsplit(urljoin('https://unit.invalid/', '/.' + path if path.startswith('//') else path)).path
    normalized = urlunsplit((u.scheme, host, path, octets(u.query), ''))
    if len(normalized) > 8192:
        raise ValueError
    return normalized


def origin(url):
    u = urlsplit(url)
    return f'{u.scheme}://{u.netloc}'


def octets(value):
    def unreserved(m):
        c = chr(int(m[1], 16))
        return c if c.isascii() and (c.isalnum() or c in '-._~') else m[0].upper()
    return re.sub('%([a-fA-F0-9]{2})', unreserved, quote(value, safe="/%:?@!$&'()*+,;=[]"))


class Robots:
    def __init__(self, text):
        groups = []
        self.sitemaps = []
        rules = None
        for line in text.lstrip('\ufeff').splitlines():
            key, _, value = line.partition('#')[0].partition(':')
            key, value = key.strip().lower(), value.strip()
            if key == 'sitemap':
                self.sitemaps.append(value)
            elif key == 'user-agent' and value:
                if rules is None or rules:
                    agents, rules = [], []
                    groups.append((agents, rules))
                agents.append(value.lower())
            elif rules is not None and key in ('allow', 'disallow', 'crawl-delay'):
                rules.append((key, value))
        product = 'markula' if any('markula' in a for a, _ in groups) else '*'
        self.delay = 1.0
        self.rules = []
        for agents, rules in groups:
            if product not in agents:
                continue
            for key, value in rules:
                if key == 'crawl-delay':
                    if re.fullmatch(r'\d+(?:\.\d+)?', value):
                        self.delay = max(self.delay, float(value))
                elif value.startswith('/') or value.startswith('*'):
                    rule = octets(value)
                    pattern = rule.removesuffix('$').replace('[', '[[]').replace('?', '[?]')
                    if not rule.endswith('$'):
                        pattern += '*'
                    self.rules.append((len(rule), key == 'allow', pattern))

    def allows(self, url):
        target = octets(url[len(origin(url)):])
        return target == '/robots.txt' or max(((n, ok) for n, ok, pat in self.rules
            if fnmatch.fnmatchcase(target, pat)), default=(0, True))[1]


class Session:
    def __init__(self, seed, seconds, limit):
        self.site = origin(seed)
        self.deadline = time.monotonic() + seconds
        self.remaining = limit
        self.next = 0
        self.robots = Robots('')
        self.stopped = False
        self.local = self.site == os.getenv('MARKULA_TEST_ORIGIN') and urlsplit(seed).hostname == '127.0.0.1'

    def left(self):
        left = self.deadline - time.monotonic()
        if self.stopped or left <= 0:
            raise Stop('session stopped or timed out')
        return left

    def get(self, url, *, policy=False, token=None, visited=None):
        for _ in range(6):
            if self.remaining <= 0:
                raise Stop('transfer limit')
            if origin(url) != self.site or not self.robots.allows(url):
                raise ValueError('outside allowed paths')
            if visited is not None:
                if url in visited:
                    raise ValueError
                visited.add(url)
            pause = max(0, self.next - time.monotonic())
            if pause >= self.left():
                raise Stop('time limit')
            time.sleep(pause)
            u = urlsplit(url)
            address = socket.getaddrinfo(u.hostname, u.port, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
            ip = ipaddress.ip_address(address)
            if not self.local and (not ip.is_global or ip.is_multicast or ip.is_reserved or
                                   address.startswith(('192.0.0.', '192.88.99.'))):
                raise ValueError('not public')
            proto = HTTPSConnection if u.scheme == 'https' else HTTPConnection
            conn = proto(u.hostname, u.port, timeout=min(8, self.left()))
            # Connect to exactly the address vetted above; preserve Host, TLS SNI and verification.
            conn._create_connection = lambda pair, *a, **kw: socket.create_connection((address, pair[1]), *a, **kw)
            headers = {'User-Agent': UA, 'Accept-Encoding': 'identity'}
            if token:
                headers['Authorization'] = 'Bearer ' + token
            try:
                self.next = time.monotonic() + self.robots.delay
                conn.request('GET', url[len(self.site):], headers=headers)
                r = conn.getresponse()
                if r.status in (401, 403, 407, 429, 451, 503) or 'Retry-After' in r.headers:
                    self.stopped = True
                    raise Stop('access denied or host requested backoff')
                if r.status in (301, 302, 303, 307, 308) and r.getheader('Location'):
                    url = normalize(r.getheader('Location'), url)
                    if token and token in url:
                        raise Stop('refusing a redirect that echoed credentials')
                    continue
                if policy and r.status in (404, 410):
                    return url, {}, b''
                if r.status != 200 or r.getheader('Content-Encoding', 'identity').lower() != 'identity':
                    raise ValueError
                length = r.getheader('Content-Length')
                cap = min(MAX, self.remaining)
                if length and int(length) > cap:
                    raise Stop('transfer limit')
                # An incomplete chunked body also consumes the session budget.
                data = bytearray()
                try:
                    while len(data) <= cap:
                        chunk = r.read1(min(65536, cap + 1 - len(data)))
                        if not chunk:
                            break
                        data.extend(chunk)
                finally:
                    self.remaining -= len(data)
                if len(data) > cap:
                    raise Stop('transfer limit')
                if length and len(data) != int(length):
                    raise Stop('incomplete response')
                if re.search(r'(?i)\b(noindex|none)\b', r.getheader('X-Robots-Tag', '')):
                    raise ValueError
                return url, r.headers, bytes(data)
            finally:
                conn.close()
        raise ValueError('redirect limit')

    def start(self):
        _, _, data = self.get(self.site + '/robots.txt', policy=True)
        self.robots = Robots(data.decode('utf8', 'replace'))
        if self.robots.delay > self.left():
            raise Stop('insufficient time for host pacing')
        self.next = max(self.next, time.monotonic() + self.robots.delay)


class Links(HTMLParser):
    def __init__(self, data, headers):
        super().__init__()
        self.base = None
        self.links = []
        self.directives = ' '.join(headers.get_all('X-Robots-Tag', [])).lower()
        self.feed(data.decode('utf8'))
        self.close()
        if re.search(r'\b(noindex|none)\b', self.directives):
            raise ValueError
        if 'nofollow' in self.directives:
            self.links.clear()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta' and (a.get('name') or '').lower() in ('robots', 'markula'):
            self.directives += ' ' + (a.get('content') or '').lower()
        if tag == 'base' and self.base is None and 'href' in a:
            self.base = a['href'] or ''
        if (tag == 'a' and a.get('href') and 'nofollow' not in (a.get('rel') or '').lower().split()
                and len(self.links) < 2000):
            self.links.append(a['href'])


def page(session, url, **kw):
    final, headers, data = session.get(url, **kw)
    if headers.get_content_type() not in ('text/html', 'application/xhtml+xml'):
        raise ValueError
    return final, headers, data


def extract(binary, session, url, data, as_json, token=None):
    # Reject reflected credentials before the URL becomes a child argument or
    # Markdown escaping could change the spelling of a token in the response.
    if token and (token in url or token.encode() in data):
        raise Stop('refusing a response that echoed credentials')
    args = [binary] + (['--json'] if as_json else []) + ['--base', url, '-']
    p = subprocess.run(args, input=data, capture_output=True, timeout=session.left())
    if p.returncode or (token and token.encode() in p.stdout):
        raise ValueError
    return p.stdout


class SitemapBuilder(ElementTree.TreeBuilder):
    def doctype(self, name, pubid, system):
        # Refuse DTDs (including entity declarations), not XML comments.
        raise ValueError('sitemap DTDs are not supported')


def crawl(binary, session, args):
    queue, scheduled, visited = deque(), set(), set()

    def add(link, base, depth):
        if len(scheduled) >= args.max_pages * 10 or depth > args.depth:
            return
        try:
            url = normalize(link, base)
        except ValueError:
            return
        if origin(url) == session.site and url not in scheduled and session.robots.allows(url):
            scheduled.add(url)
            queue.append((url, depth))

    add(args.url, '', 0)
    if not queue:
        raise Stop('robots exclusion')
    if args.sitemap and args.depth:
        for link in session.robots.sitemaps:
            try:
                sitemap = normalize(link)
            except ValueError:
                continue
            if origin(sitemap) != session.site or not session.robots.allows(sitemap):
                continue
            try:
                _, _, xml = session.get(sitemap)
                parser = ElementTree.XMLParser(target=SitemapBuilder())
                tree = ElementTree.fromstring(xml, parser=parser)
                for loc in tree.findall('{*}url/{*}loc'):
                    if loc.text:
                        add(loc.text.strip(), session.site, 1)
            except (ElementTree.ParseError, ValueError):
                pass
            break
    saved = attempts = 0
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
    while queue and attempts < args.max_pages:
        url, depth = queue.popleft()
        if url in visited:
            continue
        attempts += 1
        try:
            final, headers, data = page(session, url, visited=visited)
            parsed = Links(data, headers)
            base = urljoin(final, parsed.base or '')
            for link in parsed.links:
                add(link, base, depth + 1)
            result = extract(binary, session, final, data, args.json)
        except (ValueError, HTTPException, OSError):
            print('markula: skipped unavailable or unreadable page', file=sys.stderr)
            continue
        if args.output:
            with (args.output / f'{saved+1:04}.md').open('xb') as f:
                f.write(result)
        else:
            sys.stdout.buffer.write(result if args.json or not saved else b'\n---\n\n' + result)
            sys.stdout.flush()
        saved += 1
    return int(not saved)


def render(session, url, headers, data, fragment):
    try:
        from playwright.sync_api import sync_playwright, Error
    except ImportError:
        raise Stop('render requires Python playwright and installed Chrome/Chromium')
    chrome = next((shutil.which(n) for n in ('chromium', 'chromium-browser', 'google-chrome') if shutil.which(n)), None)
    if not chrome and sys.platform == 'darwin':
        chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    if not chrome:
        raise Stop('Chrome/Chromium not found')
    # No browser network fallback. Intercept GETs and fulfill them through
    # the same checked transport as the crawler. Never forward browser headers.
    def route(r):
        nonlocal budget
        try:
            req = r.request
            if req.method != 'GET' or budget <= 0:
                return r.abort()
            budget -= 1
            if req.resource_type == 'document' and budget == 23 and normalize(req.url) == url:
                h, body = headers, data
            elif req.resource_type in ('script', 'xhr', 'fetch', 'stylesheet'):
                _, h, body = session.get(normalize(req.url))
            else:
                return r.abort()
            keys = ('content-type', 'content-security-policy', 'x-content-type-options')
            r.fulfill(body=body, headers={k: h[k] for k in keys if k in h})
        except Stop:
            session.stopped = True
            r.abort()
        except (ValueError, OSError, HTTPException):
            r.abort()

    budget = 24
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=chrome, headless=True, chromium_sandbox=True,
                timeout=session.left()*1000, args=['--disable-background-networking', '--disable-quic',
                    '--proxy-server=http://blocked.invalid:65535', '--proxy-bypass-list=<-loopback>',
                    '--host-resolver-rules=MAP * ~NOTFOUND', '--force-webrtc-ip-handling-policy=disable_non_proxied_udp'])
            try:
                context = browser.new_context(service_workers='block', accept_downloads=False, user_agent=UA)
                context.route('**/*', route)
                context.route_web_socket('**/*', lambda ws: ws.close())
                tab = context.new_page()
                # The transport and robots check use only the resource URL.
                # Hash routers, however, need the fragment from the first script.
                navigation = url + '#' + fragment if fragment else url
                tab.goto(navigation, wait_until='domcontentloaded', timeout=session.left()*1000)
                # Quiet placeholder text isn't a completed article. Require a
                # stable, non-busy content region within the same deadline.
                tab.wait_for_function(r'''() => {
                    const area = document.querySelector('main, [role="main"], article') || document.body;
                    const text = area?.innerText.trim();
                    const busy = '[aria-busy="true" i]';
                    const pending = area?.closest(busy) || Array.from(area?.querySelectorAll(busy) || [])
                        .some(el => !el.closest('[hidden], [aria-hidden="true"]') &&
                            el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden');
                    // A title may arrive before the body. Test the remaining
                    // text as a whole, not each line (e.g. a “Loading” heading).
                    const title = area?.querySelector('h1, h2, h3, h4, h5, h6')?.innerText.trim();
                    const body = title && text?.startsWith(title + '\n') ? text.slice(title.length).trim() : text;
                    if (!body || pending || /^(?:loading|please wait)\s*[.…]*$/i.test(body)) {
                        window.__markulaText = null;
                        return false;
                    }
                    const now = performance.now();
                    if (window.__markulaText !== text) {
                        window.__markulaText = text;
                        window.__markulaLast = now;
                    }
                    return now - window.__markulaLast > 450;
                }''', polling=100, timeout=session.left()*1000)
                session.left()
                if normalize(tab.url) != url or (fragment and urlsplit(tab.url).fragment != fragment):
                    raise Stop('unexpected navigation')
                dom = tab.content().encode()
                if len(dom) > MAX:
                    raise Stop('rendered DOM exceeds 5 MiB')
                return navigation, dom
            finally:
                browser.close()
    except Error:
        raise Stop('browser failed or timed out')


def main(binary, argv):
    parser = argparse.ArgumentParser(prog='markula', add_help=False, allow_abbrev=False)
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--timeout', type=int)
    parser.add_argument('--render', action='store_true')
    parser.add_argument('--bearer', action='store_true')
    parser.add_argument('--sitemap', action='store_true')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--depth', type=int)
    parser.add_argument('--max-pages', type=int)
    parser.add_argument('--max-bytes', type=int, default=20*1024**2)
    parser.add_argument('items', nargs='+')
    args = parser.parse_args(argv)
    single = args.render or args.bearer
    if args.render and args.bearer:
        parser.error('--render and --bearer cannot be combined')
    if args.output and args.json:
        parser.error('choose either --output or --json')
    if single:
        if len(args.items) != 1:
            parser.error('expected one URL')
        if args.output or args.sitemap or args.depth is not None or args.max_pages is not None:
            parser.error('--output, --sitemap, --depth and --max-pages require crawl')
    elif len(args.items) != 2 or args.items[0] != 'crawl':
        parser.error('expected crawl URL')
    args.depth = 1 if args.depth is None else args.depth
    args.max_pages = 10 if args.max_pages is None else args.max_pages
    seconds = (20 if single else 90) if args.timeout is None else args.timeout
    for option, value, low, high in [('--timeout', seconds, 1, 60 if single else 600),
                                     ('--depth', args.depth, 0, 5), ('--max-pages', args.max_pages, 1, 100),
                                     ('--max-bytes', args.max_bytes, 1, 100*1024**2)]:
        if not low <= value <= high:
            parser.error(f'{option} must be between {low} and {high}')
    args.url = normalize(args.items[-1])
    def timeout(*_):
        raise Stop('session timed out')
    signal.signal(signal.SIGALRM, timeout)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    signal.alarm(seconds)
    token = None
    if args.bearer:
        if not args.url.startswith('https://') or sys.stdin.isatty():
            raise Stop('expected HTTPS and a piped bearer token')
        token = sys.stdin.readline(8194).rstrip('\r\n')
        if not re.fullmatch('[A-Za-z0-9._~+/=-]{1,8192}', token):
            raise Stop('invalid bearer token')
    session = Session(args.url, seconds, args.max_bytes)
    session.start()
    if not single:
        return crawl(binary, session, args)
    url, headers, data = page(session, args.url, token=token)
    Links(data, headers)
    if args.render:
        fragment = quote(urlsplit(args.items[-1]).fragment, safe="!#$%&'()*+,-./:;=?@[]^_~|")
        # Playwright owns its event loop. A simultaneous SIGALRM exception can
        # interrupt its timeout handling and leave browser.close() waiting.
        # Keep the original operation deadline and allow two seconds to reap.
        def cleanup_timeout(*_):
            os.write(2, b'markula: browser cleanup timed out\n')
            os._exit(1)  # closing the driver pipe also signals Playwright to stop

        signal.signal(signal.SIGALRM, cleanup_timeout)
        signal.setitimer(signal.ITIMER_REAL, session.left() + 2)
        url, data = render(session, url, headers, data, fragment)
        signal.signal(signal.SIGALRM, timeout)
        signal.setitimer(signal.ITIMER_REAL, session.left())
        Links(data, headers)
    result = extract(binary, session, url, data, args.json, token)
    sys.stdout.buffer.write(result)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1], sys.argv[2:]))
    except KeyboardInterrupt:
        sys.exit(130)
    except Stop as e:
        sys.exit('markula: ' + str(e))
    except Exception:
        sys.exit('markula: invalid, disallowed or unreadable input')
