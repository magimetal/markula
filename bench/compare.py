"""Run from the project root using Python 3 on macOS or Linux."""
from pathlib import Path
import subprocess
from measure import measure, tools

out = Path('build/comparison')
out.mkdir(parents=True, exist_ok=True)
assert subprocess.check_output(['defuddle', '--version'], text=True).strip() == '0.19.4'
pages = sorted(Path('fixtures').glob('*.html')) + [Path('bench/dispatch.html')]
for count in (128, 2048):
    page = out / f'log-{count}.html'
    with page.open('w') as f:
        print('<!doctype html><title>Station log</title><main><article><h1>Station log</h1>', file=f)
        for i in range(count):
            print(f'<section><h2>Station {i}</h2><p>Reading {i}: a light wind blew across the bay at dawn. '
                  f'See the <a href="charts/{i}">chart</a> for the hourly measurements and tidal range.</p>'
                  f'<aside>Buy ticket {i} today</aside></section>', file=f)
        print('</article></main>', file=f)
    pages.append(page)


for page in pages:
    for name, command in tools(page):
        dest = out / f'{page.stem}-{name}.md'
        ms, rss, code = measure(command, dest)
        print(page.stem, page.stat().st_size, name, code, ms, 'ms', rss, 'MiB', flush=True)
        if name == 'baseline':
            continue
        empty = page.stem == 'shell' or (name == 'defuddle' and page.stem == 'pier')
        if code != int(empty) or bool(dest.stat().st_size) == empty:
            raise SystemExit(f'unexpected status/output: {dest}')
        if empty and not dest.with_suffix('.err').stat().st_size:
            raise SystemExit(f'missing diagnostic: {dest}')
        if name == 'markula' and not empty and not page.stem.startswith('log-'):
            if dest.read_bytes() != page.with_suffix('.md').read_bytes():
                raise SystemExit(f'Markdown mismatch: {dest}')

# Check every generated record, not just a sample at the start and end.
for count in (128, 2048):
    expected = []
    for i in range(count):
        expected.extend([f'## Station {i}', f'Reading {i}: a light wind blew across the bay at dawn. '
                         f'See the [chart](charts/{i}) for the hourly measurements and tidal range.'])
    for name in ('markula', 'defuddle'):
        lines = (out / f'log-{count}-{name}.md').read_text().splitlines()
        records = [line for line in lines if line and line != '# Station log']
        if records != expected or lines.count('# Station log') != int(name == 'markula'):
            raise SystemExit(f'log mismatch: {name}, {count}')
        print(count, name, 'H1:', lines.count('# Station log'), 'exact ordered records:', records == expected,
              'leaks:', sum('Buy ticket' in line for line in lines))
