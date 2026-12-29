"""Score named probes, not human judgments. No network or holdout reads."""
from contextlib import contextmanager
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import secrets
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote

from markdown_it import MarkdownIt
from measure import measure, tools


@contextmanager
def review_batch(root, batch):
    # Same filesystem: publish the reports and answer key in a single rename.
    with TemporaryDirectory(prefix='.staging-', dir=root) as tmp:
        out = Path(tmp)
        yield out
        out.rename(root / batch)


class Navigation(HTMLParser):
    def __init__(self, markdown):
        super().__init__()
        self.links = set()
        self.targets = set()
        self.feed(MarkdownIt('commonmark').enable('table').render(markdown))
        self.close()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if tag == 'a' and name == 'href':
                self.links.add(value)
            if name == 'id' or (tag == 'a' and name == 'name'):
                self.targets.add(value)


def plain(text):
    text = re.sub(r'\[([^]\n]*)\]\([^)]*\)', r'\1', text)
    return ' '.join(re.sub(r'[\\*_~`]', '', text).split()).casefold()


def score(md, meta, expected, code):
    title, a, b, c, noise, structure, link = expected
    body = plain(md)
    hits = [plain(block) in body for block in (a, b, c)]
    patterns = {'heading': r'^#{1,6} ', 'table': r'^\s*\|? *:?-{3,}:? *\|',
                'code': r'^(?:`{3,}|~{3,})', 'prose': r'^\w'}
    matches = re.findall(patterns[structure], md, re.M)
    document = Navigation(md) if link else None
    preserved = int(link in document.links) if link else None
    internal = int(preserved and unquote(link[1:]) in document.targets) if link.startswith('#') else None
    return dict(kept=sum(hits), leak=int(plain(noise) in body) if noise else None,
                structure=int(len(matches) >= (2 if structure == 'code' else 1)),
                title=int(plain(meta.get('title') or '') == plain(title)),
                link=preserved, navigation=internal,
                tail_miss=int(not code and any(hits[:2]) and not hits[2]))


def main():
    root = Path(sys.argv[1]).resolve()
    repeat = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    if root.is_relative_to(Path.cwd()) or repeat < 1:
        sys.exit('Use an external snapshot directory and positive run count')
    if subprocess.check_output(['defuddle', '--version'], text=True).strip() != '0.19.4':
        sys.exit('expected Defuddle 0.19.4')
    probes = dict((line.split('|')[0], line.split('|')[1:]) for line in
                  Path('bench/probes.tsv').read_text().splitlines() if not line.startswith('#'))
    holdout = set(Path('bench/holdout.txt').read_text().split())
    urls = dict(line.split() for line in Path('bench/sources.txt').read_text().splitlines())
    if set(probes) & holdout or set(probes) | holdout != urls.keys():
        sys.exit('invalid split')

    rows, key = [], {}
    batch = secrets.token_hex(8)
    with review_batch(root, batch) as out:
        for name, expected in probes.items():
            page = root / (name+'.html')
            record = json.loads(page.with_suffix('.json').read_text())
            if record['url'] != urls[name] or record['sha256'] != sha256(page.read_bytes()).hexdigest():
                sys.exit('snapshot mismatch: '+name)
            pair = []
            for tool, command in tools(page):
                dest = out / f'{name}-{tool}.md'
                ms, rss, status = measure(command, dest, repeat)
                md = dest.read_text()
                props = (command[:-1]+['--json'] if tool == 'defuddle' else [command[0], '--json', page])
                extra = subprocess.run(props, capture_output=True)
                meta = json.loads(extra.stdout) if extra.returncode == 0 else {}
                metrics = score(md, meta, expected, status)
                rows.append(dict(id=name, tool=tool, ms=ms, peak=rss, status=status, **metrics))
                if tool != 'baseline':
                    pair.append((tool, md))
            secrets.SystemRandom().shuffle(pair)
            key[name] = [p[0] for p in pair]
            data = dict(id=name, batch=batch, source=page.read_text(), outputs=[p[1] for p in pair], sha256=record['sha256'])
            report = Path('bench/review.html').read_text().replace('REVIEW_DATA', json.dumps(data).replace('<', r'\u003c'))
            (out/f'review-{name}.html').write_text(report)
            print(name, flush=True)
        (out/'key.json').write_text(json.dumps(key))
        (out/'metrics.json').write_text(json.dumps(rows, indent=2))
    print('Batch:', root / batch)
    for tool in sorted({r['tool'] for r in rows}):
        results = [r for r in rows if r['tool'] == tool]
        print(tool, 'median ms, max peak MiB', statistics.median(r['ms'] for r in results), max(r['peak'] for r in results))
        for metric in ('kept', 'leak', 'structure', 'title', 'link', 'navigation', 'tail_miss', 'status'):
            samples = [r[metric] for r in results if r[metric] is not None]
            print(metric, sum(samples), '/', len(samples)*(3 if metric=='kept' else 1))


if __name__ == '__main__':
    main()
