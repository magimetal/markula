<p align="center">
  <img src="assets/markula.webp" width="820" alt="Markula — a vampire bat carrying a page marked with a Markdown heading symbol">
</p>
<p align="center"><strong>A Markdown vampire written in <a href="https://github.com/anomalyco/blood">Blood</a>.</strong></p>

Markula turns an HTML page into a Markdown note. It keeps the article’s headings, links, lists, code, quotes, tables and footnotes, and tries to leave the site navigation behind. Read a file, pipe in HTML or fetch a URL. Static extraction needs no Python, Node.js or browser.

[Install](#install) · [Benchmarks](#benchmarks) · [JSON](#json-for-scripts) · [Agent skill](#agent-skill)

## First bite

```sh
printf '%s\n' '<nav>Home</nav><article><h1>Midnight ferry</h1><p>Bring the <a href="/map">map</a>.</p></article>' | markula -
```

```md
# Midnight ferry

Bring the [map](/map).
```

## Install

### From source

Install [Blood 0.0.22](https://github.com/anomalyco/blood/releases/tag/v0.0.22), Clang 16+ and Git. If you already have a checkout, start in its root at `blood pkg fetch`.

```sh
git clone https://github.com/magimetal/markula.git
cd markula
blood pkg fetch
blood build -o ./markula
mkdir -p "$HOME/.local/bin"
ln -s "$PWD/markula" "$HOME/.local/bin/markula"
```

The symlink points into the checkout. Keep that directory in place, or skip the last two commands and run `./markula` directly.

### From a prerelease archive

Once **v0.1.0-alpha.1** is published, download the archive for your platform and its matching `.sha256` file from [GitHub Releases](https://github.com/magimetal/markula/releases). You don’t need Blood to run the binary.

| Platform | Archive | Notes |
|---|---|---|
| Apple Silicon, macOS 15+ | `markula-0.1.0-alpha.1-macos-arm64.tar.gz` | Official builds require Developer ID signing and Apple notarization. First launch may need internet access. Local builds are ad-hoc only. |
| Linux x86_64, glibc | `markula-0.1.0-alpha.1-linux-x86_64.tar.gz` | Tested on Ubuntu 24.04 under x86_64 emulation, not on native hardware. No musl build. |

Run this in the download directory. It checks the archive before extracting it and keeps the optional Python adapter beside the executable.

```sh
(
  set -e
  case "$(uname -sm)" in
    'Darwin arm64') platform=macos-arm64 ;;
    'Linux x86_64') platform=linux-x86_64 ;;
    *) echo 'No archive for this platform' >&2; exit 1 ;;
  esac
  name=markula-0.1.0-alpha.1-$platform
  if command -v sha256sum >/dev/null; then
    sha256sum -c "$name.tar.gz.sha256"
  else
    shasum -a 256 -c "$name.tar.gz.sha256"
  fi
  mkdir -p "$HOME/.local/bin" "$HOME/.local/lib"
  tar -xzf "$name.tar.gz" -C "$HOME/.local/lib"
  ln -s "$HOME/.local/lib/$name/markula" "$HOME/.local/bin/markula"
)
```

### Verify the install

```sh
export PATH="$HOME/.local/bin:$PATH"
markula --version
markula --help
```

If `~/.local/bin` isn’t already on your PATH, add the `export` line to your shell profile (`~/.zshrc` or `~/.bashrc`).

- **Upgrade from source:** Update the checkout and repeat the two Blood commands. The symlink still works.
- **Upgrade an archive:** Verify and extract the new archive, then replace only the symlink you created with one pointing at the new executable.
- **Uninstall:** Remove the `~/.local/bin/markula` symlink and, for an archive install, its versioned directory under `~/.local/lib/`. Your notes are separate.

## Benchmarks

<p align="center">
  <img src="assets/markula-benchmarks.webp" width="820" alt="Markula and Defuddle on 32 saved HTML pages. Markula took less time, used less peak memory and kept 20 more of the 96 required text snippets. Full results follow.">
</p>

We ran Markula v0.1.0-alpha.1 and [Defuddle](https://github.com/kepano/defuddle) 0.19.4 on the **same 32 saved HTML pages**. Markula had a shorter median runtime and lower peak memory use on every page in this run. Both tools missed some titles and kept some clutter.

| Static CLI check | Markula | Defuddle |
|---|---:|---:|
| Median wall time per page | 3.56 ms | 179.88 ms |
| Highest peak memory (RSS) | 18.92 MiB | 307.89 MiB |
| Required text snippets kept | 94/96 | 74/96 |
| Unwanted phrases retained (fewer is better) | 3/24 | 6/24 |
| Pages passing the sampled formatting check | 31/32 | 28/32 |
| Matching titles | 26/32 | 19/32 |
| Sampled link destinations preserved | 7/7 | 3/7 |
| Sampled internal links with matching anchors | 3/3 | 0/3 |
| Commands that failed | 0/32 | 1/32 |

**Where Markula did better.** On the Go 1.22 post, Markula opened with “Go 1.22 is released!” while Defuddle put “The Go Blog” first. Markula also kept the sampled internal links and their targets in RFC 9309, RFC 9110 and the SQLite guide.

**Where Defuddle did better.** It removed the chapter menu from the Git book, matched the title of NASA’s Earth facts page and turned “Introducing JSON” into a heading. Markula kept the menu, shortened the NASA title to “Earth” and put the JSON heading in a table.

**Where both fell short.** Neither static command recovered the quotes on [Quotes to Scrape](https://quotes.toscrape.com/js/). Markula exited successfully with only a title and login link. The same page yielded the quotes with `--render`, which runs a browser and costs more time.

**How we measured:** On an Apple M5 Pro running macOS 27.0.1, we warmed up each CLI once per page, then timed ten fresh processes. The table shows the median of the page medians and the largest peak RSS. Timings include startup but exclude networking and rendering. The checks count three text snippets per page, one formatting feature per page and selected phrases and links.

The sample leans toward technical documentation. These checks don’t establish overall accuracy, and [independent review is pending](https://github.com/magimetal/markula/issues/3). See the [prerelease results](https://github.com/magimetal/markula/blob/main/PRERELEASE.md), [test cases](https://github.com/magimetal/markula/blob/main/bench/probes.tsv) and [benchmark method](https://github.com/magimetal/markula/blob/main/bench/README.md). The detailed tables in `bench/` cover an earlier run.

## One page at a time

Pass a UTF-8 HTML file or use `-` for stdin. Markdown goes to stdout, so you can redirect it to a file.

```sh
markula article.html
markula - < article.html
markula 'https://go.dev/blog/go1.22' > go1.22.md
```

File and stdin inputs stay offline and keep relative links. For same-document links, Markula keeps referenced HTML IDs and named anchors in the note. Markdown viewers that strip inline HTML may discard those targets. URL input uses system `curl` (7.63+ with HTTPS and compression support) with certificate verification. Markula checks each redirect and resolves links against the final URL or a valid HTML `<base href>`. This mode never follows article links, loads assets or runs scripts.

- HTTP(S) only, no embedded credentials. At most four redirects, four seconds to connect, eight seconds per hop and ten seconds total for the transfers.
- Up to 5 MiB per decoded response. The final response must be HTTP 200, UTF-8 and `text/html` or `application/xhtml+xml`. All input modes reject documents cut off by the 200,000-node parser limit.
- Use URLs you have permission to read. Markula stops on HTTP denials and rate limits without retrying. Connections use public IPv4 addresses pinned after DNS resolution, including redirects. Proxies are disabled. The system resolver itself may take longer than the transfer budget. This is a local CLI, not a sandbox for arbitrary URLs.

Success exits 0. Read, fetch and extraction errors (including [empty pages](fixtures/shell.html)) exit 1. Invalid arguments exit 2. Diagnostics go to stderr instead of the note.

## JSON for scripts

Add `--json` to get one compact object and a newline. For example, running `markula --json fixtures/post.html` on the [ferry article](fixtures/post.html) gives:

```json
{"markdown":"# Midnight ferry\n\nThe café opens at dusk & the last ferry leaves at midnight.\n\nBring the [castle map](/maps/castle).\n","title":"Midnight ferry","author":null,"published":null,"url":null}
```

Decoded `markdown` matches the normal output, including the final newline. Missing fields are `null`. Markula normally takes the article H1 before Open Graph or the document title. It discounts linked mastheads and numbered chapter headings. A named author takes precedence over `article:author`. Markula prefers `article:published_time` over a generic date and leaves the original date format intact. A valid HTTP(S) canonical link wins over the final fetched URL. A local path is never a source URL.

## Saved pages and optional network modes

For an article you can access, save its HTML or export the rendered document from your browser. Use `--base` to resolve links without making any requests:

```sh
markula --base https://example.org/notes/ saved.html
markula --json --base https://example.org/notes/ - < exported-dom.html
```

Only the modes below need the sibling [network adapter](markula_net.py) and Python 3.11+ on macOS or Linux. Install the adapter beside the executable. It sends HTML and the final URL back through the same Blood extractor. These modes fetch robots.txt first, follow only same-origin redirects, request uncompressed responses and reject unexpected encodings. Use only authorized URLs. Stop if a site requires login, payment, or a CAPTCHA. No browser profiles or cookie jars are imported.

### A small crawl (experimental)

```sh
markula crawl https://example.org/ --depth 2 --max-pages 25 --json
markula crawl https://example.org/ --output ./articles --sitemap
```

A single breadth-first queue follows same-origin links. Default output is Markdown separated by horizontal rules. `--json` streams one note per line; `--output` creates numbered Markdown files and won't overwrite existing files. Ctrl-C leaves completed notes in place. The start page has depth zero. Defaults (maximums):

- `--depth 1` (5), `--max-pages 10` (100 attempts), `--timeout 90` (600 seconds), `--max-bytes 20971520` (100 MiB total body budget, 5 MiB per response). Robots, sitemap and redirects use extra requests, not page slots.
- At least one second between requests. Longer crawl delays are honored. Access denial, rate limiting or Retry-After stops the session instead of retrying. A missing robots.txt (404/410) permits crawling; policy fetch failures stop it. Rules use the Markula product token, wildcard fallback, longest matches and allow on ties. The crawler skips noindex pages and nofollow links. `--sitemap` tries the first declared same-origin XML URL set, not recursive indexes.

### Pages that need JavaScript (experimental)

Use an existing Chrome or Chromium installation. Install Python [Playwright](https://playwright.dev/python/) in a virtual environment outside the checkout. Activate it whenever you use `--render`. Markula doesn’t download a browser.

```sh
python3 -m venv "$HOME/.local/share/markula-venv"
. "$HOME/.local/share/markula-venv/bin/activate"
python3 -m pip install 'playwright==1.66.1'
markula --render 'https://quotes.toscrape.com/js/' --timeout 20
```

Each invocation starts a fresh headless session. Hash routes are preserved for browser navigation but never sent to the server. Markula waits for at least 450 ms of stable text and checks for visible busy regions within the content. A loading placeholder alone is not enough. This is a heuristic: delayed updates without a loading indicator can still arrive too late. The operation timeout defaults to 20 seconds (max 60). Browser cleanup has up to two more seconds. Only same-origin GETs for scripts, styles and data are served, through the checked adapter. The request budget is 24 intercepted requests including the document, plus policy and redirect hops. Service workers, downloads and WebSockets aren't needed. Remote code still runs: don't use this as an isolation boundary for hostile sites. Third-party assets, long-running apps, shadow roots, interaction and lazy loading can all affect completeness.

### Authorized HTTPS integration

If an API explicitly supports bearer authentication and returns HTML, pipe a short-lived, read-only token from a secret manager into `markula --bearer https://example.org/private/note`. The token goes only to the requested HTTPS origin, never to robots.txt, a browser or the crawler. Don't put credentials in arguments, URLs, snapshots or reports. Treat the resulting note as private. A site may include sensitive data in its response.

## Known limits

Page selection is heuristic. Multi-story layouts can leak menus or lose context. Markdown can't represent every table span, layout, formula, or nested inline style. Images require alt text. Static mode can return a shell for a script-driven article. Inspect the end of important notes.

## Agent skill

The [Markula skill](skills/markula/SKILL.md) teaches agents how to choose an input, check the extracted note and use the optional network modes. Copy the `skills/markula` folder from the checkout or release archive into your agent’s skills directory. Keep `markula` on the agent’s PATH.

## Tests

The ordinary integration suite uses Python's standard library and curl. Its servers bind only to loopback. The tests set `MARKULA_TEST_ORIGIN` for a single literal 127.0.0.1 origin. Leave it unset in normal use.

```sh
blood pkg fetch
blood test
blood check
blood lint
blood build -o ./markula
./scripts/test-cli.sh
python3 scripts/test-network.py
# Optional, with Playwright and Chrome:
python3 scripts/test-network.py --render
# Opt in to public HTTPS and local TLS checks (also requires openssl):
python3 scripts/live.py
```

The [CLI tests](https://github.com/magimetal/markula/blob/main/scripts/test-cli.sh) check byte-for-byte output, JSON, HTTP limits, exit codes and diagnostics. The package pins the pure Blood [HTML parser](https://github.com/context-dot-dev/blood-browser/tree/b19ecb0e0e1c3501ef0f910569a9e6e826faf8fb/pkg/html) and DOM types from Blood Browser.

## License

Markula is released under the [MIT License](LICENSE). See the [changelog](CHANGELOG.md) and [third-party notices](THIRD-PARTY-NOTICES.md).
