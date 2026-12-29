"""Run from the project root using Python 3 on macOS or Linux."""
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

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


def run(command, dest):
    with dest.open('wb') as f, dest.with_suffix('.err').open('wb') as err:
        start = time.perf_counter_ns()
        p = subprocess.Popen(command, stdout=f, stderr=err)
        _, status, usage = os.wait4(p.pid, 0)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        p.returncode = os.waitstatus_to_exitcode(status)
    rss = usage.ru_maxrss / (1048576 if sys.platform == 'darwin' else 1024)
    return elapsed, rss, p.returncode


for page in pages:
    for name, command in [('markula', ['./markula', page]), ('defuddle', ['defuddle', 'parse', page, '--markdown'])]:
        dest = out / f'{page.stem}-{name}.md'
        run(command, dest)  # warmup
        times, rss, codes = zip(*(run(command, dest) for _ in range(10)))
        assert len(set(codes)) == 1, (dest, codes)
        print(page.stem, page.stat().st_size, name, codes[0], f'{statistics.median(times):.2f} ms',
              f'{max(rss):.2f} MiB', flush=True)

# Check every generated record, not just a sample at the start and end.
for count in (128, 2048):
    expected = []
    for i in range(count):
        expected.extend([f'## Station {i}', f'Reading {i}: a light wind blew across the bay at dawn. '
                         f'See the [chart](charts/{i}) for the hourly measurements and tidal range.'])
    for name in ('markula', 'defuddle'):
        lines = (out / f'log-{count}-{name}.md').read_text().splitlines()
        records = [line for line in lines if line and line != '# Station log']
        print(count, name, 'H1:', lines.count('# Station log'), 'exact ordered records:', records == expected,
              'leaks:', sum('Buy ticket' in line for line in lines))
