# Markula and Defuddle on local HTML

This is a comparison of two **CLI commands**, not their libraries or general web accuracy. The small fixtures are synthetic. Several are regression tests for Markula, and the final results include fixes prompted by this comparison.

## Reproduce

From the repository root with Blood 0.0.22, Python 3 and the **Defuddle 0.19.4** CLI already installed:

```sh
blood pkg fetch
blood build -o ./markula
defuddle --version
python3 bench/compare.py
```

The script checks the Defuddle version, generates the two logs, then runs `./markula FILE` and `defuddle parse FILE --markdown` on the same files. It writes stdout and stderr separately under `build/comparison/`. Review the small outputs against the [scoring sheet](expectations.md). The script checks all generated records and destinations in order.

Tested the release build of the changes to `a54ce8b`, Blood 0.0.22 (#609f4152), Defuddle 0.19.4 with Node v24.21.0, and Python 3.15.3. Host: Apple M5 Pro, 64 GiB, arm64, macOS 27.0.1. No networking, compilation or installation in timed regions.

## Extraction

Expected text and clutter were specified from the HTML before comparing outputs. Tide and lantern were new to both commands in the first run; dispatch was added before the rerun. The rubric and small outputs were checked by inspection during development, **not independently reviewed by a human**. Use the source pages and rubric to review the judgments. A heading kept at the wrong level counts as retained text but loses structure. Defuddle may move a title to metadata; only Markdown stdout counts here.

| Page | Markula kept | Defuddle kept | Leaks, Markula / Defuddle | Fidelity and errors |
|---|---:|---:|---:|---|
| post | 3/3 | 2/3 | 0/3 · 0/3 | Both map targets correct. Defuddle omitted H1. |
| guide | 6/6 | 6/6 | 0/3 · 0/3 | Both kept inline code, bullets, both URLs, exact sh fence and warning. Defuddle used H2 for H1. |
| pier | 3/3 | 0/3 | 0/4 · 0/4 | Markula kept H1, west link and note. Defuddle returned no content, exit 1. |
| shell | — | — | 0/4 · 0/4 | Both correctly exited 1, empty stdout, diagnostic on stderr. |
| tide | 5/5 | 4/5 | 0/3 · 0/3 | Markula kept H1 → H2 and a Markdown footnote. Defuddle used two H2s, kept the HTML reference but omitted its target. |
| lantern | 6/6 | 5/6 | 0/3 · 0/3 | Both kept the accented link, query, Arabic H2 and hard break. Defuddle omitted the Japanese H1. |
| dispatch | 4/4 | 3/4 | 0/1 · 0/1 | Markula kept H1 but flattened the quotation. Defuddle omitted H1 but correctly marked the quote. |
| log-128 | 257/257 | 256/257 | 0/128 · 0/128 | Both exact ordered H2s, readings and chart links; only Markula retained H1. |
| log-2048 | 4097/4097 | 4096/4097 | 0/2048 · 0/2048 | Same result across all 2,048 records. |

On the seven small pages Markula kept 27/27 required text blocks and Defuddle 20/27. Neither leaked any of the 21 named unwanted blocks. This scoring rewards self-contained titles; it does not capture all formatting differences. The dispatch example shows why the structure check matters. The repetitive logs test scaling, not thousands of independent editorial decisions.

## Final timings

One untimed warmup per tool and input, then ten fresh processes in sequence. Median wall time from just before process creation through exit (including startup and writing output). Peak RSS is the largest child high-water mark from `wait4` across the ten runs, in MiB. The shell and failed pier command measure error paths. Machine load and filesystem caches can affect these short measurements.

| Page | Bytes | Markula ms | Defuddle ms | Markula MiB | Defuddle MiB |
|---|---:|---:|---:|---:|---:|
| post | 525 | 2.64 | 110.95 | 2.95 | 89.38 |
| guide | 767 | 2.89 | 113.09 | 2.98 | 89.95 |
| pier | 428 | 2.62 | 98.72 | 2.95 | 89.12 |
| shell | 330 | 3.37 | 128.45 | 2.95 | 91.08 |
| tide | 568 | 2.93 | 140.15 | 2.95 | 91.66 |
| lantern | 447 | 2.57 | 109.61 | 2.97 | 89.92 |
| dispatch | 374 | 2.86 | 124.26 | 2.95 | 90.61 |
| log-128 | 27,815 | 3.35 | 162.94 | 3.39 | 105.73 |
| log-2048 | 454,407 | 5.17 | 717.90 | 9.00 | 271.17 |

Markula used less peak RSS and had a shorter median process lifetime in every row. Startup is a substantial part of small-page times, especially with a Node-based CLI. These numbers do not predict performance in a long-lived process or over HTTP.

## What changed after the first run

- The aside filter removed the gauge note (4/5 retained) and left its reference dangling. Markula now recognizes semantic footnote asides. It also preserves the hard break previously lost in lantern. [Minimal regressions](../extract_tests.blood) and the two full fixture diffs cover both changes.
- `blood profile markula.main --alloc -- build/comparison/log-2048.html` showed about 2,050 whitespace-split allocations. Reusing the renderer’s word handling for link labels reduced total reported allocations from about 8.3K to 6.2K. DOM storage still dominates. Large-page RSS barely changed (9.02 to 9.00 MiB) and median time varied from 4.73 to 5.17 ms. This is an allocation reduction, not evidence of a speedup.
