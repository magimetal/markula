<p align="center">
  <img src="assets/markula.webp" width="820" alt="Markula — a vampire bat carrying a page marked with a Markdown heading symbol">
</p>
<p align="center"><strong>A Markdown vampire written in <a href="https://github.com/anomalyco/blood">Blood</a>.</strong></p>

Markula turns the useful part of an HTML page into Markdown. Give it a file, pipe in HTML or fetch one page. It keeps headings, links, lists, code, quotations, emphasis, simple tables, illustrated figures, definitions and footnotes. Ordinary extraction needs no browser or JavaScript runtime.

## First bite

**v0.1.0-alpha.1** is a prerelease. Choose the archive and its matching `.sha256` file from [GitHub Releases](https://github.com/magimetal/markula/releases):

- `macos-arm64` — Apple Silicon, macOS 15+. **Not Developer ID signed or notarized.** Gatekeeper may block it. Build from source if you can't verify or run the download.
- `linux-x86_64` — glibc Linux, tested on Ubuntu 24.04 under x86_64 emulation. Not a musl build.

From the download directory, choose your platform and verify the archive before extracting:

```sh
platform=macos-arm64  # or linux-x86_64
name=markula-0.1.0-alpha.1-$platform
shasum -a 256 -c "$name.tar.gz.sha256"  # Linux: sha256sum -c "$name.tar.gz.sha256"
# Continue only if verification succeeded.
mkdir -p "$HOME/.local/bin" "$HOME/.local/lib"
tar -xzf "$name.tar.gz" -C "$HOME/.local/lib"
ln -s "$HOME/.local/lib/$name/markula" "$HOME/.local/bin/markula"
export PATH="$HOME/.local/bin:$PATH"
markula --version
printf '<article><p>First bite.</p></article>' | markula -
```

Keep the archive contents together. The optional Python adapter lives beside the executable. To upgrade, verify and extract the new version, then replace **only the symlink you created** with one pointing at the new directory. To remove Markula, delete that symlink and its versioned directory under `~/.local/lib/`. Your saved notes are separate.

### Agent skill

The [Markula skill](skills/markula/SKILL.md) teaches agents how to choose an input, check the extracted note and use the optional network modes. Copy the `skills/markula` folder from the checkout or release archive into your agent’s skills directory. Keep `markula` on the agent’s PATH.

### Build from source

Install [Blood 0.0.22](https://github.com/anomalyco/blood/releases/tag/v0.0.22). From the repository root, fetch the pinned dependencies and build Markula:

```sh
blood pkg fetch
blood build -o ./markula
```

Pass a UTF-8 HTML file or use `-` for standard input. Run `./markula --help` for usage. For an archive installation, use `markula` instead of `./markula` in the examples below.

```sh
./markula fixtures/post.html
./markula - < fixtures/post.html
```

Both commands turn [this page](fixtures/post.html) into exactly this Markdown:

```md
# Midnight ferry

The café opens at dusk & the last ferry leaves at midnight.

Bring the [castle map](/maps/castle).
```

The heading lives inside an article header. Strip every header and the title disappears. The [guide](fixtures/guide.html) has a different trap: the sidebar and the useful part both look like lists of links. Markula weighs the surrounding prose and structure, then renders the selected section. The [result](fixtures/guide.md) keeps both format links, the indented shell command and the warning below it.

## One page at a time

```sh
./markula https://example.org/
./markula --json https://example.org/
```

File and stdin inputs stay offline and keep relative links. For same-document links, Markula keeps referenced HTML IDs and named anchors in the note. Markdown viewers that strip inline HTML may discard those targets. URL input uses system `curl` (7.63+ with HTTPS and compression support) with certificate verification. Markula checks each redirect and resolves links against the final URL or a valid HTML `<base href>`. This mode never follows article links, loads assets or runs scripts.

- HTTP(S) only, no embedded credentials. At most four redirects, four seconds to connect, eight seconds per hop and ten seconds total for the transfers.
- Up to 5 MiB per decoded response. The final response must be HTTP 200, UTF-8 and `text/html` or `application/xhtml+xml`. All input modes reject documents cut off by the 200,000-node parser limit.
- Use URLs you have permission to read. Markula stops on HTTP denials and rate limits without retrying. Connections use public IPv4 addresses pinned after DNS resolution, including redirects. Proxies are disabled. The system resolver itself may take longer than the transfer budget. This is a local CLI, not a sandbox for arbitrary URLs.

Success exits 0. Read, fetch and extraction errors (including [empty pages](fixtures/shell.html)) exit 1. Invalid arguments exit 2. Diagnostics go to stderr instead of the note.

## JSON for scripts

```sh
./markula --json fixtures/post.html
./markula --json - < fixtures/post.html
```

Each command writes one compact JSON object and a newline:

```json
{"markdown":"# Midnight ferry\n\nThe café opens at dusk & the last ferry leaves at midnight.\n\nBring the [castle map](/maps/castle).\n","title":"Midnight ferry","author":null,"published":null,"url":null}
```

Decoded `markdown` matches the normal output, including the final newline. Missing fields are `null`. Markula normally takes the article H1 before Open Graph or the document title. It discounts linked mastheads and numbered chapter headings. A named author takes precedence over `article:author`. Markula prefers `article:published_time` over a generic date and leaves the original date format intact. A valid HTTP(S) canonical link wins over the final fetched URL. A local path is never a source URL.

## Saved pages and optional network modes

For an article you can access, save its HTML or export the rendered document from your browser. Use `--base` to resolve links without making any requests:

```sh
./markula --base https://example.org/notes/ saved.html
./markula --json --base https://example.org/notes/ - < exported-dom.html
```

Only the modes below need the sibling [network adapter](markula_net.py) and Python 3.11+ on macOS or Linux. Install the adapter beside the executable. It sends HTML and the final URL back through the same Blood extractor. These modes fetch robots.txt first, follow only same-origin redirects, request uncompressed responses and reject unexpected encodings. Use only authorized URLs. Stop if a site requires login, payment, or a CAPTCHA. No browser profiles or cookie jars are imported.

### A small crawl (experimental)

```sh
./markula crawl https://example.org/ --depth 2 --max-pages 25 --json
./markula crawl https://example.org/ --output ./articles --sitemap
```

A single breadth-first queue follows same-origin links. Default output is Markdown separated by horizontal rules. `--json` streams one note per line; `--output` creates numbered Markdown files and won't overwrite existing files. Ctrl-C leaves completed notes in place. The start page has depth zero. Defaults (maximums):

- `--depth 1` (5), `--max-pages 10` (100 attempts), `--timeout 90` (600 seconds), `--max-bytes 20971520` (100 MiB total body budget, 5 MiB per response). Robots, sitemap and redirects use extra requests, not page slots.
- At least one second between requests. Longer crawl delays are honored. Access denial, rate limiting or Retry-After stops the session instead of retrying. A missing robots.txt (404/410) permits crawling; policy fetch failures stop it. Rules use the Markula product token, wildcard fallback, longest matches and allow on ties. The crawler skips noindex pages and nofollow links. `--sitemap` tries the first declared same-origin XML URL set, not recursive indexes.

### Pages that need JavaScript (experimental)

Install Python [Playwright](https://playwright.dev/python/) (tested with 1.66.1) in an active virtual environment **outside the checkout**. Use an existing Chrome or Chromium installation. No browser is downloaded by Markula.

```sh
./markula --render https://quotes.toscrape.com/js/ --timeout 20
```

Each invocation starts a fresh headless session. Hash routes are preserved for browser navigation but never sent to the server. Markula waits for at least 450 ms of stable text and checks for visible busy regions within the content. A loading placeholder alone is not enough. This is a heuristic: delayed updates without a loading indicator can still arrive too late. The operation timeout defaults to 20 seconds (max 60). Browser cleanup has up to two more seconds. Only same-origin GETs for scripts, styles and data are served, through the checked adapter. The request budget is 24 intercepted requests including the document, plus policy and redirect hops. Service workers, downloads and WebSockets aren't needed. Remote code still runs: don't use this as an isolation boundary for hostile sites. Third-party assets, long-running apps, shadow roots, interaction and lazy loading can all affect completeness.

### Authorized HTTPS integration

If an API explicitly supports bearer authentication and returns HTML, pipe a short-lived, read-only token from a secret manager into `./markula --bearer https://example.org/private/note`. The token goes only to the requested HTTPS origin, never to robots.txt, a browser or the crawler. Don't put credentials in arguments, URLs, snapshots or reports. Treat the resulting note as private. A site may include sensitive data in its response.

## License

Markula is released under the [MIT License](LICENSE). See the [changelog](CHANGELOG.md) and [third-party notices](THIRD-PARTY-NOTICES.md).

## Known limits

[Defuddle](https://github.com/kepano/defuddle) inspired Markula. The [comparison](bench/README.md) for [#3](https://github.com/magimetal/markula/issues/3) includes reproducible CLI measurements, not independent human review. Page selection is heuristic. Multi-story layouts can leak menus or lose context. Markdown can't represent every table span, layout, formula, or nested inline style. Images require alt text. Static mode can return a shell for a script-driven article. Inspect the end of important notes.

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

The [CLI tests](scripts/test-cli.sh) check byte-for-byte output, JSON, HTTP limits, exit codes and diagnostics. The package pins the pure Blood [HTML parser](https://github.com/context-dot-dev/blood-browser/tree/b19ecb0e0e1c3501ef0f910569a9e6e826faf8fb/pkg/html) and DOM types from Blood Browser.
