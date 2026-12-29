import os
import statistics
import subprocess
import sys
import time


def run(command, dest):
    with dest.open('wb') as f, dest.with_suffix('.err').open('wb') as err:
        start = time.perf_counter_ns()
        p = subprocess.Popen(command, stdout=f, stderr=err)
        _, status, usage = os.wait4(p.pid, 0)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        p.returncode = os.waitstatus_to_exitcode(status)
    rss = usage.ru_maxrss / (1048576 if sys.platform == 'darwin' else 1024)
    return elapsed, rss, p.returncode


def measure(command, dest, repeat=10):
    run(command, dest)
    times, rss, codes = zip(*(run(command, dest) for _ in range(repeat)))
    if len(set(codes)) != 1:
        raise RuntimeError(f'inconsistent status: {dest}')
    return round(statistics.median(times), 2), round(max(rss), 2), codes[0]


def tools(page):
    yield 'markula', ['./markula', page]
    if os.path.isfile('build/baseline'):
        yield 'baseline', ['./build/baseline', page]
    yield 'defuddle', ['defuddle', 'parse', page, '--markdown']
