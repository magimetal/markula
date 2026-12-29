<p align="center">
  <img src="assets/markula.webp" width="820" alt="Markula — a vampire bat carrying a page marked with a Markdown heading symbol">
</p>
<p align="center"><strong>A Markdown vampire written in <a href="https://github.com/anomalyco/blood">Blood</a>.</strong></p>

Markula turns the useful part of an HTML page into Markdown. Give it a file, pipe in HTML or fetch one page. It keeps headings, paragraphs, links, lists and code without a browser or JavaScript runtime.

## First bite

Install [Blood 0.0.22](https://github.com/anomalyco/blood/releases/tag/v0.0.22). From the repository root, fetch the pinned dependencies and build Markula:

```sh
blood pkg fetch
blood build -o ./markula
```

Pass a UTF-8 HTML file or use `-` for standard input. Run `./markula --help` for usage.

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

File and stdin inputs stay offline and keep relative links. URL input uses system `curl` (7.63+ with HTTPS and compression support) with certificate verification. Markula checks each redirect and resolves links against the final URL or a valid HTML `<base href>`. It never follows links, loads assets or runs scripts.

- HTTP(S) only, no embedded credentials. At most four redirects, four seconds to connect, eight seconds per hop and ten seconds total for the transfers.
- Up to 5 MiB per decoded response. The final response must be HTTP 200, UTF-8 and `text/html` or `application/xhtml+xml`. All input modes reject documents cut off by the 200,000-node parser limit.
- Use URLs you have permission to read. Markula stops on access denials and rate limits without retrying. It is a local CLI, not a sandbox for URLs submitted by others. Redirects can reach addresses accessible to your machine.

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

Decoded `markdown` matches the normal output, including the final newline. Missing fields are `null`. The first visible H1 takes precedence over Open Graph and the document title. A named author takes precedence over `article:author`. Markula prefers `article:published_time` over a generic date and leaves the original date format intact. A valid HTTP(S) canonical link wins over the final fetched URL. A local path is never a source URL.

## Roadmap and limits

Markula now supports [offline input](https://github.com/magimetal/markula/issues/1), [documentation pages](https://github.com/magimetal/markula/issues/2), [JSON](https://github.com/magimetal/markula/issues/4) and [single-page fetching](https://github.com/magimetal/markula/issues/5). Crawling and batch fetching remain out of scope.

[Defuddle](https://github.com/kepano/defuddle) inspired Markula. The [local comparison](bench/README.md) for [#3](https://github.com/magimetal/markula/issues/3) records what each tool kept, missed and cost on the same inputs. Markula targets readable notes, not full layout fidelity. It can pick the wrong section on multi-story pages, flatten quotes or tables, and miss content that requires JavaScript.

## Tests

The integration suite uses Python 3’s standard library and curl. Its HTTP server binds to loopback only. Neither Python nor Node.js is part of the Markula runtime.

```sh
blood pkg fetch
blood test
blood check
blood lint
blood build -o ./markula
./scripts/test-cli.sh
```

The [CLI tests](scripts/test-cli.sh) check byte-for-byte output, JSON, HTTP limits, exit codes and diagnostics. The package pins the pure Blood [HTML parser](https://github.com/context-dot-dev/blood-browser/tree/b19ecb0e0e1c3501ef0f910569a9e6e826faf8fb/pkg/html) and DOM types from Blood Browser.
