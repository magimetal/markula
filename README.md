<p align="center">
  <img src="assets/markula.webp" width="820" alt="Markula, a vampire bat carrying a page marked with a hash sign">
</p>
<p align="center"><strong>A Markdown vampire written in <a href="https://github.com/anomalyco/blood">Blood</a>.</strong></p>

Markula turns web pages into Markdown and article metadata. It skips menus and sidebars while keeping headings, links, lists, code, quotes, tables and footnotes.

| [Blood library](#blood-library) | [Command line](#command-line) | [MCP server](#mcp-server) |
| --- | --- | --- |
| Call `markula.extract` on HTML in memory. No file or network permissions needed. | Read a file, pipe in HTML or fetch a URL. Get Markdown or JSON. | Give an agent two tools to read HTML and public pages. Run offline for HTML only. |
| [Add to a Blood project](#add-it-to-your-project) · [Example](https://github.com/magimetal/markula/tree/main/packages/markula#example) | [Install](#install) · [Usage](#one-page-at-a-time) · [JSON](#json-for-scripts) | [Connect a client](#mcp-server) · [Tools](#mcp-tools) |

[Benchmarks](#benchmarks) · [Rendering and crawling](#optional-network-modes) · [Agent skill](#agent-skill) · [Security policy](https://github.com/magimetal/markula/blob/main/SECURITY.md)

## First bite

**In Blood**

```blood
let page = """
    <nav>Home</nav>
    <h1>Midnight ferry</h1>
    <p>Bring the <a href="/map">map</a>.</p>
    """
let note = markula.extract(page, "https://example.org/notes/")?
```

**In a shell**

```sh
printf '%s\n' '<nav>Home</nav>' '<h1>Midnight ferry</h1>' \
  '<p>Bring the <a href="/map">map</a>.</p>' | markula --base https://example.org/notes/ -
```

The CLI prints the same Markdown you get in `note.markdown`.

```md
# Midnight ferry

Bring the [map](https://example.org/map).
```

## Blood library

The [`markula` package](https://github.com/magimetal/markula/tree/main/packages/markula) powers the CLI. It runs offline with `caps: []` and works alongside Blood’s `html` and `http` packages.

### Add it to your project

The library runs in memory and doesn’t pull in the MCP server. For [Blood 0.0.27](https://github.com/anomalyco/blood/releases/tag/v0.0.27), install the published alpha.3:

```sh
blood pkg add github:magimetal/markula --tag v0.1.0-alpha.3 --path packages/markula
```

For Blood 0.0.30, pin a commit from `main` that uses that toolchain. The [package guide](https://github.com/magimetal/markula/tree/main/packages/markula#install) includes a complete `package.blood` and a runnable example.

### Extract an article

Pass UTF-8 HTML and, optionally, the page’s original URL.

- `markula.extract(page)` keeps relative links.
- `markula.extract(page, url)` resolves them against the supplied HTTP(S) URL. A valid `<base href>` takes precedence.

The result is a `markula.Note`. Read the article from `note.markdown`. The [metadata fields](#json-for-scripts) `title`, `author`, `published` and `url` are optional strings. Missing values are `.None`.

The `?` in the [example](#first-bite) propagates `markula.Problem` to the caller. Its `message` explains the error, such as an invalid base URL, an empty article or a page over the 200,000-node limit.

## Command line

You can read static pages without Python, Node.js or a browser. Fetching URLs requires `curl`.

### Install

#### From source

Install [Blood 0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30) and Git. On macOS arm64, use Apple Clang 17+ or upstream Clang 18+. On Linux arm64, use Clang 18+ (Debian 12: `clang-19` and `lld-19`). Linux x86_64 still needs Clang 16+. Set `BLOOD_CC` if Blood should use a specific compiler.

If you’ve already cloned Markula, skip the first two lines.

```sh
git clone https://github.com/magimetal/markula.git
cd markula
blood pkg fetch
blood build -o ./markula
mkdir -p "$HOME/.local/bin"
ln -s "$PWD/markula" "$HOME/.local/bin/markula"
```

The symlink points into this checkout. Skip the last two lines to use `./markula` directly.

#### From a prerelease archive

Download the [v0.1.0-alpha.3](https://github.com/magimetal/markula/releases/tag/v0.1.0-alpha.3) archive and its `.sha256` file to the same directory. You won’t need Blood.

| Platform | Downloads | Compatibility |
|---|---|---|
| Apple Silicon, macOS 15+ | [macOS archive](https://github.com/magimetal/markula/releases/download/v0.1.0-alpha.3/markula-0.1.0-alpha.3-macos-arm64.tar.gz) · [SHA-256](https://github.com/magimetal/markula/releases/download/v0.1.0-alpha.3/markula-0.1.0-alpha.3-macos-arm64.tar.gz.sha256) | Signed with Developer ID and notarized by Apple. First launch may need internet access. Local builds use ad hoc signing. |
| Linux x86_64, glibc | [Linux archive](https://github.com/magimetal/markula/releases/download/v0.1.0-alpha.3/markula-0.1.0-alpha.3-linux-x86_64.tar.gz) · [SHA-256](https://github.com/magimetal/markula/releases/download/v0.1.0-alpha.3/markula-0.1.0-alpha.3-linux-x86_64.tar.gz.sha256) | Tested on Ubuntu 24.04 under x86_64 emulation only. No musl build. |

Run this in the download directory to verify the checksum and install Markula. It also updates the symlink from a standard alpha.1 or alpha.2 archive install.

```sh
(
  set -e
  case "$(uname -sm)" in
    'Darwin arm64') platform=macos-arm64 ;;
    'Linux x86_64') platform=linux-x86_64 ;;
    *) echo 'No archive for this platform' >&2; exit 1 ;;
  esac
  name=markula-0.1.0-alpha.3-$platform
  if command -v sha256sum >/dev/null; then
    sha256sum -c "$name.tar.gz.sha256"
  else
    shasum -a 256 -c "$name.tar.gz.sha256"
  fi
  mkdir -p "$HOME/.local/bin" "$HOME/.local/lib"
  tar -xzf "$name.tar.gz" -C "$HOME/.local/lib"
  bin="$HOME/.local/bin/markula"
  case "$(readlink "$bin" 2>/dev/null || true)" in
    "$HOME/.local/lib/markula-0.1.0-alpha."[123]"-$platform/markula")
      ln -sfn "$HOME/.local/lib/$name/markula" "$bin" ;;
    *) ln -s "$HOME/.local/lib/$name/markula" "$bin" ;;
  esac
)
```

#### Verify the install

```sh
export PATH="$HOME/.local/bin:$PATH"
markula --version
markula --help
```

If `~/.local/bin` isn’t on your `PATH`, add the `export` line to `~/.zshrc` or `~/.bashrc`.

- To **upgrade from source**, update the checkout and run `blood pkg fetch`. When you change Blood versions, run `blood load .` once from the checkout root to rebuild the local store. Then run `blood build -o ./markula`. For a trusted older checkout, select its toolchain explicitly for these commands, for example `BLOOD_TOOLCHAIN=0.0.29`.
- To **upgrade a custom archive install**, verify and extract the new version, then point the symlink at the new executable.
- To **uninstall**, remove the `~/.local/bin/markula` symlink and, for archive installs, the versioned directory under `~/.local/lib/`.

### One page at a time

```sh
markula article.html
markula - < article.html
markula 'https://go.dev/blog/go1.22' > go1.22.md
markula --base https://example.org/notes/ saved.html
```

Markula reads UTF-8 HTML and writes Markdown to stdout. Use `-` for stdin. Files and stdin stay offline. To resolve relative links in saved HTML, give `--base` the original URL.

Diagnostics go to stderr. Markula exits with `0` on success, `1` for read, fetch or extraction errors (including [empty pages](fixtures/shell.html)), or `2` for invalid arguments.

#### Fetching a URL

Fetch only pages you’re allowed to read. Markula uses `curl` 7.63+ with HTTPS and compression support. It resolves links against the final URL or a valid `<base href>`. It doesn’t follow article links, fetch assets or run scripts.

- HTTP(S) only. Markula verifies TLS certificates and pins each connection to a public IPv4 address. It rejects URLs with credentials, ignores proxies and won’t retry denials or rate limits.
- Up to four redirects, four seconds to connect, eight seconds per hop and ten seconds overall. DNS lookups can take longer.
- Up to 5 MiB per decoded response. The final response must be HTTP 200 with UTF-8 `text/html` or `application/xhtml+xml`.

Don’t expose this CLI as a service for untrusted URLs.

### JSON for scripts

`markula --json fixtures/post.html` prints the [sample article](fixtures/post.html) as one line of JSON, expanded here for readability.

```json
{
  "markdown": "# Midnight ferry\n\nThe café opens at dusk & the last ferry leaves at midnight.\n\nBring the [castle map](/maps/castle).\n",
  "title": "Midnight ferry",
  "author": null,
  "published": null,
  "url": null
}
```

`markdown` matches the plain output, including the final newline. Missing metadata is `null`.

| Field | Source, in order of preference |
|---|---|
| `title` | Article H1, then Open Graph, then `<title>`. Linked mastheads and numbered chapters get less weight. |
| `author` | `author`, then `article:author` |
| `published` | `article:published_time`, then a generic date. Markula keeps the original format. |
| `url` | HTTP(S) canonical URL, then the final URL or `--base`. Never a local path. |

## MCP server

`markula mcp` runs a local [Model Context Protocol](https://modelcontextprotocol.io/) server over stdin and stdout. It’s built into the Blood executable. [Install the CLI](#install) from v0.1.0-alpha.3 or later.

With `markula` on your PATH, connect it to Codex in one command.

```sh
codex mcp add markula -- markula mcp
```

For clients that use `mcpServers`, add this to the client configuration. Use the full path to the executable if the client can’t find it.

```json
{
  "mcpServers": {
    "markula": { "command": "markula", "args": ["mcp"] }
  }
}
```

**Offline mode** runs as `markula mcp --offline`. Set `"args": ["mcp", "--offline"]` to remove the fetch tool entirely.

### MCP tools

| Tool | Example arguments |
| --- | --- |
| `markula_extract` | `{"html":"<p>Bring the <a href='/map'>map</a>.</p>","base_url":"https://example.org/"}` |
| `markula_fetch` | `{"url":"https://go.dev/blog/go1.22"}` |

Extraction stays offline. The optional `base_url` resolves links. Fetching uses `curl` and the [same URL rules and timeouts as the CLI](#fetching-a-url). Neither tool can read local files, send credentials, run JavaScript or crawl.

Both return Markdown as text and the [five JSON fields](#json-for-scripts) in `structuredContent`. Treat page text as untrusted input. Markula limits HTML and the encoded note to 5 MiB each, URL arguments to 8 KiB and each incoming message to 16 MiB.

## Benchmarks

In the [alpha.2 comparison](https://github.com/magimetal/markula/blob/v0.1.0-alpha.2/PRERELEASE.md#what-changed-on-32-saved-pages), peak memory fell from 18.89 to 15.58 MiB. Both versions produced identical Markdown and JSON on all 32 pages. The chart below shows the original alpha.1 run.

<p align="center">
  <img src="assets/markula-benchmarks.webp" width="820" alt="Markula used less time and memory than Defuddle and kept 20 more text snippets. Full results follow.">
</p>

We tested Markula v0.1.0-alpha.1 and [Defuddle](https://github.com/kepano/defuddle) 0.19.4 on **32 saved HTML pages**. Markula had a lower median runtime and lower peak memory use on every page.

| Static CLI results | Markula | Defuddle |
|---|---:|---:|
| Median time per page | 3.56 ms | 179.88 ms |
| Peak memory (RSS) | 18.92 MiB | 307.89 MiB |
| Required text snippets kept | 94/96 | 74/96 |
| Unwanted phrases kept | 3/24 | 6/24 |
| Pages passing the formatting check | 31/32 | 28/32 |
| Matching titles | 26/32 | 19/32 |
| Sampled link destinations preserved | 7/7 | 3/7 |
| Sampled internal links with working anchors | 3/3 | 0/3 |
| Failed commands | 0/32 | 1/32 |

Markula opened the Go 1.22 post with “Go 1.22 is released!” while Defuddle led with “The Go Blog”. Defuddle handled the Git book better, dropping a chapter menu that Markula kept.

Both missed the quotes on [Quotes to Scrape](https://quotes.toscrape.com/js/). Markula exited successfully with just a title and login link. `--render` recovered the quotes.

On an Apple M5 Pro (macOS 27.0.1), we ran each CLI once per page to warm up, then timed ten fresh processes. We took the median time for each page, then the median across pages. Memory is the highest peak RSS. Timings include startup but exclude networking and rendering.

We checked three snippets and one formatting feature per page, plus selected phrases and links. The sample skews toward technical docs, so these scores don’t generalize to the web. [Independent review is pending](https://github.com/magimetal/markula/issues/3).

[Alpha.1 results](https://github.com/magimetal/markula/releases/tag/v0.1.0-alpha.1) · [Test cases](https://github.com/magimetal/markula/blob/main/bench/probes.tsv) · [Method and earlier results](https://github.com/magimetal/markula/blob/main/bench/README.md)

## Optional network modes

For `crawl`, `--render` and `--bearer`, install Python 3.11+ on macOS or Linux and keep [`markula_net.py`](markula_net.py) beside the executable.

All three check `robots.txt`, stay on the same origin and require public IPv4 and uncompressed responses. They wait at least one second between requests, honor longer crawl delays and stop on access denials, rate limits or `Retry-After`.

Markula never imports browser profiles or cookies. Stop at logins, paywalls and CAPTCHAs.

### Crawl a site (experimental)

```sh
markula crawl https://example.org/ --depth 2 --max-pages 25 --json
markula crawl https://example.org/ --output ./articles --sitemap
```

The crawler follows links breadth-first, starting at depth zero. It skips JavaScript, `noindex` pages and `nofollow` links. `--sitemap` reads the first eligible same-origin XML sitemap and skips indexes.

Markula separates notes with a horizontal rule. Use `--json` for one object per line or `--output` for numbered Markdown files. It won’t overwrite files. Ctrl-C preserves completed notes.

| Option | Default | Maximum |
|---|---:|---:|
| `--depth` | 1 | 5 |
| `--max-pages` | 10 attempts | 100 attempts |
| `--timeout` | 90 s | 600 s |
| `--max-bytes` | 20971520 (20 MiB) | 104857600 (100 MiB) |

Each response is limited to 5 MiB. Redirects, `robots.txt` and sitemap requests don’t count toward `--max-pages`.

For `robots.txt`, the crawler uses the `Markula` group or falls back to `*`. The longest match wins, with ties going to `Allow`. A 404 or 410 permits crawling. Other errors fetching `robots.txt` stop the crawl.

### Render JavaScript (experimental)

Use an installed copy of Chrome or Chromium. Set up [Playwright](https://playwright.dev/python/) once and activate the environment each time you use `--render`.

```sh
python3 -m venv "$HOME/.local/share/markula-venv"
. "$HOME/.local/share/markula-venv/bin/activate"
python3 -m pip install 'playwright==1.66.1'
markula --render 'https://quotes.toscrape.com/js/' --timeout 20
```

Markula opens a fresh headless browser, checks for loading messages and busy regions, and waits for 450 ms of stable text. It can miss late updates, lazy-loaded content, shadow DOM and anything that needs interaction or third-party assets.

- Quote URLs with hash routes. Only the browser sees the fragment.
- `--timeout` defaults to 20 seconds (maximum 60). Cleanup can take two more seconds.
- The 24-request limit covers the page and same-origin GETs for scripts, styles and data. Redirects and policy checks are extra. Markula blocks service workers, downloads and WebSockets.

Rendering runs the site’s code. Use it only on pages you trust.

### Bearer tokens

If an HTTPS endpoint accepts bearer tokens and returns HTML, pipe a short-lived, read-only token from a secret manager into `markula --bearer https://example.org/private/note`. The token goes only to that origin, never to `robots.txt`, the crawler or a browser.

Keep credentials out of arguments, URLs, saved pages and reports. Treat the note as private.

## Programs Markula starts

Markula starts child processes with your user account’s access. Use a trusted `PATH` and keep your Markula installation directory under your control.

- `curl`: `markula URL` and the MCP tool `markula_fetch` use it to [fetch a static page](#fetching-a-url).
- `python3` and `markula`: `markula crawl`, `markula --render` and `markula --bearer` start `python3` with [the network helper](#optional-network-modes), `markula_net.py`. The helper runs the same `markula` executable to convert HTML from stdin.
- Playwright’s Node.js driver and Chrome or Chromium: Only [`markula --render`](#render-javascript-experimental) starts these through the network helper.

To avoid all child processes, use the [Blood library](#blood-library), [pass a file or HTML on stdin](#one-page-at-a-time), or run [`markula mcp --offline`](#mcp-server). The `markula_extract` tool starts no child processes in either MCP mode.

## Known limits

Check the last paragraph against the original. On pages with several stories, Markula can pick the wrong one. If JavaScript loads the article, static extraction may return just a heading.

Complex tables, formulas and nested styles can lose formatting. Markula skips images without alt text. Viewers that strip inline HTML can break links to preserved IDs and named anchors.

All modes reject pages cut short by the 200,000-node parser limit.

## Agent skill

Copy [`skills/markula`](skills/markula/SKILL.md) into your agent’s skills directory and put `markula` on its `PATH`. The skill helps agents choose an input and check the result.

## Tests

The [CLI tests](https://github.com/magimetal/markula/blob/main/scripts/test-cli.sh) check exact output, HTTP limits, exit codes and errors. Local tests use `curl` and Python’s standard library. Leave `MARKULA_TEST_ORIGIN` unset outside the loopback tests.

```sh
blood pkg fetch
blood test
blood check
blood lint
blood build -o ./markula
./scripts/test-cli.sh
python3 scripts/test-mcp.py
python3 scripts/test-network.py

# Test the committed library in two standalone Blood projects
sh scripts/check-package-distribution.sh HEAD

# Optional browser tests (Playwright and Chrome)
python3 scripts/test-network.py --render

# Optional public HTTPS and local TLS tests (OpenSSL)
python3 scripts/live.py
```

[Blood’s `html` package](https://github.com/anomalyco/blood/tree/v0.0.30/pkg/html) decodes character references, checks link schemes and escapes anchor IDs. Markula builds the document tree with a [UTF-8 parser adapted from Blood Browser](https://github.com/magimetal/markula/blob/main/vendor/blood-browser/VENDOR.md).

## License

[MIT](LICENSE) · [Third-party notices](THIRD-PARTY-NOTICES.md) · [Changelog](CHANGELOG.md)
