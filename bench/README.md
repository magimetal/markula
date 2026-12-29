# Markula and Defuddle on local HTML

This is a comparison of two **CLI commands**, not their libraries or general web accuracy. The small fixtures are synthetic. Several are regression tests for Markula, and the final results include fixes prompted by this comparison.

## Reproduce

From the repository root, use Blood 0.0.22, Python 3.11+ and the **Defuddle 0.19.4** CLI. To include the baseline, build commit 0456b1d in a separate checkout and copy its release binary to `build/baseline`. It is detected automatically.

```sh
blood pkg fetch
blood build -o ./markula
defuddle --version
python3 bench/compare.py
# Optional network capture. Check permission for every URL before running.
corpus=$(mktemp -d)
python3 bench/capture.py "$corpus"
python3 bench/real.py "$corpus" 10
```

The synthetic run writes to `build/comparison/`. Wrong status, output, empty-page behavior, or ordered log records fail validation. Read the [scoring sheet](expectations.md) for judgments that aren't byte comparisons.

## Saved public pages

The [manifest](manifest.tsv) records URLs, final destinations, UTC capture times (host clock) and SHA-256 of the HTML bytes. We kept snapshots, generated reports, and tool output **outside Git**. Public readability does not grant republication rights. Capture skips existing records and refuses inaccessible pages; do not work around denials. A new capture can differ. Compare hashes before comparing runs; the runner validates each local sidecar and refuses missing inputs. Use only sources you have permission to process. This is a convenience sample, concentrated on technical sites.

Of 40 inputs, **eight are [reserved](holdout.txt)**. The runner never feeds those pages to the tools. Have someone else prepare expectations for them before opening the snapshots or running an evaluation. The other 32 cover docs, standards, articles, news, scientific papers, tutorials, short pages, non-English text and one JS shell. These are development data, including the six reviewed examples, not a test of generalization.

| Static CLI | Text hits /96 | Leaks /24 ↓ | Format /32 | Titles /32 | Targets /7 | Late misses ↓ | Errors | Median ms | Max MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0456b1d |84|15|29|15|6|4|0|2.93|18.81|
| Markula |94|3|31|26|7|1|0|3.14|19.06|
| Defuddle 0.19.4 |74|6|28|19|2|2|1|172.03|305.81|

See [per-page results](results.tsv) and [source probes](probes.tsv). Three case-insensitive text substrings per page after light Markdown normalization; one unwanted phrase where specified; one structural check (heading, fence pair, pipe separator, or prose); normalized title equality from a separate untimed JSON run; and seven exact Markdown destination checks. A late miss flags success with an early or middle hit but no late hit. It can flag missing JS, not just truncation. TOCs can pass a text probe even when the chapter is absent. Format checks do not verify every block, and destination strings don't prove the targets are still reachable. There is **no overall accuracy score**.

The two remaining text misses were both on the JS shell. Markula still leaked a tagline, a menu item and a login link. Defuddle exited 1 for the preformatted Atom standard. On RFC 9309 Markula went from one hit to three, including the authors. The extra rendering and selection checks cost 0.21 ms on the median page in this run. Measurement noise matters at this scale.

### Blind review (pending)

Give an authorized reviewer only the generated `review-*.html` files. Open them locally: the original HTML is inert text alongside two randomized Markdown outputs. Score retention, cleanliness, structure and links, then export JSON. Match the batch ID to the separate `key-BATCH.json` only after scores are locked. Each array lists tools in A/B order. The randomization hides labels, not recognizable formatting. No independent human scores have been collected. Leave #3 open.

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
| guide | 767 | 2.27 | 2.4 | 107.81 | 2.98 | 3.08 | 90.39 |
| lantern | 447 | 2.3 | 2.46 | 102.44 | 2.97 | 3.06 | 89.88 |
| pier | 428 | 2.29 | 2.43 | 107.55 | 2.95 | 3.03 | 89.45 |
| post | 525 | 3.05 | 2.97 | 117.39 | 3.02 | 3.06 | 89.3 |
| shell | 330 | 2.79 | 3.12 | 98.58 | 2.95 | 3.03 | 87.72 |
| tide | 568 | 2.27 | 2.36 | 101.03 | 2.95 | 3.03 | 90.0 |
| dispatch | 374 | 2.35 | 2.63 | 100.69 | 2.95 | 3.03 | 90.02 |
| log-128 | 27815 | 2.4 | 2.6 | 136.01 | 3.38 | 3.45 | 105.03 |
| log-2048 | 454407 | 4.85 | 5.08 | 671.76 | 9.0 | 9.08 | 270.64 |

The startup cost dominates small inputs. On log-2048, `blood profile markula.main --alloc -- build/comparison/log-2048.html` still showed DOM growth as the largest allocation site (8.9 MiB cumulative, not RSS). The new binary grew from 1,313,925 to 1,397,332 bytes.

**Rendering is separate.** With Chrome 159.0.8154.113 and Playwright 1.66.1, `python3 scripts/test-network.py --render` measured 2.23 s median over three fresh local renders after a warmup, including robots, pacing, launch, readiness, extraction and cleanup. This doesn't measure public-site load time or browser-tree RSS.
