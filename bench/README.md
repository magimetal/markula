# Markula and Defuddle on local HTML

This is a comparison of two **CLI commands**, not their libraries or general web accuracy. The small fixtures are synthetic. Several are regression tests for Markula, and the final results include fixes prompted by this comparison.

## Reproduce

From the repository root, use Blood 0.0.30, Python 3.11+ and the **Defuddle 0.19.4** CLI. To include the baseline, build commit 3558d30 in a separate checkout with `BLOOD_TOOLCHAIN` set to its pinned version and copy its release binary to `build/baseline`. It is detected automatically.

```sh
blood pkg fetch
blood build -o ./markula
defuddle --version
python3 bench/compare.py
# The development benchmark alone needs a CommonMark parser.
python3 -m venv /tmp/markula-bench-env
. /tmp/markula-bench-env/bin/activate
python3 -m pip install markdown-it-py==4.0.0
python3 bench/test_real.py
# Optional network capture. Check permission for every URL before running.
corpus=$(mktemp -d)
python3 bench/capture.py "$corpus"
python3 bench/real.py "$corpus" 10
```

The synthetic run writes to `build/comparison/`. Wrong status, output, empty-page behavior, or ordered log records fail validation. Read the [scoring sheet](expectations.md) for judgments that aren't byte comparisons.

## Saved public pages

The [manifest](manifest.tsv) records URLs, final destinations, UTC capture times (host clock) and SHA-256 of the HTML bytes. We kept snapshots, generated reports, and tool output **outside Git**. Public readability does not grant republication rights. Capture skips existing records and refuses inaccessible pages; do not work around denials. A new capture can differ. Compare hashes before comparing runs; the runner validates each local sidecar and refuses missing inputs. Use only sources you have permission to process. This is a convenience sample, concentrated on technical sites.

Of 40 inputs, **eight are [reserved](holdout.txt)**. The runner never feeds those pages to the tools. Have someone else prepare expectations for them before opening the snapshots or running an evaluation. The other 32 cover docs, standards, articles, news, scientific papers, tutorials, short pages, non-English text and one JS shell. These are development data, including the six reviewed examples, not a test of generalization.

| Static CLI | Text /96 | Leaks /24 ↓ | Format /32 | Titles /32 | Destinations /7 | Navigation /3 | Late misses ↓ | Errors | Median ms | Max MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3558d30 |94|3|31|26|7|0|1|0|3.03|18.89|
| Markula |94|3|31|26|7|3|1|0|3.13|18.89|
| Defuddle 0.19.4 |74|6|28|19|3|0|2|1|170.36|307.34|

See [per-page results](results.tsv) and [source probes](probes.tsv). Each page has three case-insensitive text probes after light Markdown normalization, one structural check (heading, fence pair, pipe separator, or prose), and a normalized title comparison from a separate untimed JSON run. We also count one unwanted phrase where specified. A late miss flags success with an early or middle hit but no late hit. It can flag missing JS, not just truncation. TOCs can pass a text probe even when the chapter is absent. There is **no overall accuracy score**.

**Link scoring changed.** We render CommonMark with table support in memory, outside timed runs, then inspect the HTML without executing it or fetching anything. Destination credit requires an actual link with the expected href. Angle brackets, reference syntax and optional titles are equivalent; Defuddle now gets credit for the Python link. On three internal probes, navigation also requires the decoded fragment to match an explicit ID or named anchor. All three tools were rescored. The baseline kept all seven destinations but lost the RFC 9309, RFC 9110 and SQLite targets. We don't assume renderer-specific heading slugs or check external reachability.

As a separate check, all 1,443 distinct per-page local fragment destinations emitted by Markula matched explicit targets in this run. This counts only links emitted, not links omitted. It does not guarantee navigation in Markdown viewers that strip HTML.

No other probe changed against 3558d30. Markula still missed two text probes on the JS shell and leaked a tagline, a menu item and a login link. Defuddle exited 1 for the preformatted Atom standard. The median increased 0.10 ms (3.3%) with no change in maximum RSS at this precision. The new pass indexes references on pages with named targets and emits anchors, adding work especially on long standards. Repeated timings varied at this scale.

### Blind review (pending)

Each completed run publishes a new `$corpus/BATCH/` directory by renaming a private staging directory after writing reports, tool outputs, metrics and key. Earlier batches stay intact. Give an authorized reviewer only the generated `review-*.html` files. Open them locally: the original HTML is inert text alongside two randomized Markdown outputs. Score retention, cleanliness, structure and links, then export JSON. Match the batch ID to the separate `BATCH/key.json` only after scores are locked. Each array lists tools in A/B order. The randomization hides labels, not recognizable formatting. No independent human scores have been collected. Leave #3 open.

## Synthetic extraction

Expected text and clutter were specified from the HTML before comparing outputs. Tide and lantern were new to both commands in the first run; dispatch was added before the rerun. The rubric and small outputs were checked by inspection during development, **not independently reviewed by a human**. Use the source pages and rubric to review the judgments. A heading kept at the wrong level counts as retained text but loses structure. Defuddle may move a title to metadata; only Markdown stdout counts here.

| Page | Markula kept | Defuddle kept | Leaks, Markula / Defuddle | Fidelity and errors |
|---|---:|---:|---:|---|
| post | 3/3 | 2/3 | 0/3 · 0/3 | Both map targets correct. Defuddle omitted H1. |
| guide | 6/6 | 6/6 | 0/3 · 0/3 | Both kept inline code, bullets, both URLs, exact sh fence and warning. Defuddle used H2 for H1. |
| pier | 3/3 | 0/3 | 0/4 · 0/4 | Markula kept H1, west link and note. Defuddle returned no content, exit 1. |
| shell | — | — | 0/4 · 0/4 | Both correctly exited 1, empty stdout, diagnostic on stderr. |
| tide | 5/5 | 4/5 | 0/3 · 0/3 | Markula kept H1 → H2 and a Markdown footnote. Defuddle used two H2s, kept the HTML reference but omitted its target. |
| lantern | 6/6 | 5/6 | 0/3 · 0/3 | Both kept the accented link, query, Arabic H2 and hard break. Defuddle omitted the Japanese H1. |
| dispatch | 4/4 | 3/4 | 0/1 · 0/1 | Both marked the quotation; only Markula retained H1. |
| log-128 | 257/257 | 256/257 | 0/128 · 0/128 | Both exact ordered H2s, readings and chart links; only Markula retained H1. |
| log-2048 | 4097/4097 | 4096/4097 | 0/2048 · 0/2048 | Same result across all 2,048 records. |

On the seven small pages Markula kept 27/27 required text blocks and Defuddle 20/27. Neither leaked any of the 21 named unwanted blocks. This scoring rewards self-contained titles; it does not capture all formatting differences. The dispatch example shows why the structure check matters. The repetitive logs test scaling, not thousands of independent editorial decisions.

## Timing method and synthetic results

Blood 0.0.22 (#609f4152) release builds, Node v24.21.0, Defuddle 0.19.4 and Python 3.15.3 on an Apple M5 Pro (arm64, macOS 27.0.1). Each comparison used the same local HTML for all tools. One warmup, then ten fresh processes in sequence per page and tool: `./markula FILE`, `./build/baseline FILE` and `defuddle parse FILE --markdown`. Median wall time includes startup and writing output. Peak RSS is the highest child high-water mark from wait4 across the ten runs. Real-page aggregates above are the median of the page medians and maximum of the peaks. Failed commands measure error paths. No builds, installs, network transfers or browsers in static timings.

| Input | Bytes | Base ms | New ms | Defuddle ms | Base MiB | New MiB | Defuddle MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| guide | 767 | 2.42 | 2.46 | 107.79 | 3.08 | 3.09 | 89.98 |
| lantern | 447 | 2.4 | 2.62 | 107.32 | 3.06 | 3.08 | 90.28 |
| pier | 428 | 2.36 | 2.57 | 94.41 | 3.03 | 3.05 | 89.42 |
| post | 525 | 2.35 | 2.47 | 103.33 | 3.06 | 3.08 | 89.19 |
| shell | 330 | 2.41 | 2.69 | 97.17 | 3.03 | 3.05 | 87.81 |
| tide | 568 | 2.43 | 2.47 | 101.9 | 3.03 | 3.06 | 89.64 |
| dispatch | 374 | 2.37 | 2.53 | 97.42 | 3.03 | 3.05 | 90.06 |
| log-128 | 27815 | 2.49 | 2.6 | 136.47 | 3.45 | 3.47 | 111.77 |
| log-2048 | 454407 | 4.97 | 5.09 | 676.37 | 9.08 | 9.09 | 270.19 |

The startup cost dominates small inputs. On log-2048, `blood profile markula.main --alloc -- build/comparison/log-2048.html` still showed DOM growth as the largest allocation site (8.9 MiB cumulative, not RSS). The new binary grew from 1,397,333 to 1,430,468 bytes.

**Rendering is separate.** With Chrome 159.0.8154.113 and Playwright 1.66.1, `python3 scripts/test-network.py --render` measured 2.26 s median over three fresh local renders after a warmup, including robots, pacing, launch, readiness, extraction and cleanup. This doesn't measure public-site load time or browser-tree RSS.
