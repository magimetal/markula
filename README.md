<p align="center">
  <img src="assets/markula.webp" width="820" alt="Markula — a vampire bat carrying a page marked with a Markdown heading symbol">
</p>
<p align="center"><strong>A Markdown vampire written in <a href="https://github.com/anomalyco/blood">Blood</a>.</strong></p>

Markula turns the useful part of a saved web page into Markdown. It keeps headings, paragraphs and links, including relative links. It works offline and never runs scripts or fetches resources.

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

The heading lives inside a `<header>`. Strip every header and the title disappears. Markula looks for prose in `<main>` and `<article>`, keeping the article header and skipping navigation, sidebars, common ad containers and footers.

Markula writes Markdown to stdout and exits 0 on success. If it can’t read the input or finds [no readable content](fixtures/shell.html), it writes a diagnostic to stderr, leaves stdout empty and exits 1. Invalid arguments exit 2.

## Roadmap

The [guide](fixtures/guide.html) is next. It poses a different problem. Its most useful section is a list of links, just like the sidebar. The [expected output](fixtures/guide.md) keeps the links, the indented shell command and the warning below it.

1. [Read a file or stdin](https://github.com/magimetal/markula/issues/1) and print Markdown. **Done.**
2. [Handle messier pages](https://github.com/magimetal/markula/issues/2) while preserving code, lists and links.
3. [Compare with Defuddle](https://github.com/magimetal/markula/issues/3) on identical saved pages. Count omissions and leaked clutter separately. Measure runtime and peak memory.
4. [Add JSON metadata](https://github.com/magimetal/markula/issues/4) for scripts.
5. [Read a single URL](https://github.com/magimetal/markula/issues/5) with time, size and redirect limits.

Markula takes inspiration from [Defuddle](https://github.com/kepano/defuddle). The goal is to keep more of the right content with less time and memory. The comparison will show where that holds up.

Crawling is outside the first release. Any future batch mode should respect robots.txt and access restrictions, pace requests per host and cache responses.

## Tests

After fetching the dependencies, run:

```sh
blood test
blood check
blood lint
blood build -o ./markula
./scripts/test-cli.sh
```

The [CLI tests](scripts/test-cli.sh) compare file and stdin output with [post.md](fixtures/post.md) byte for byte. They also check help, exit codes and diagnostics.

The [smoke test](parser_tests.blood) checks malformed HTML and entity decoding. The package pins the [HTML parser](https://github.com/context-dot-dev/blood-browser/tree/b19ecb0e0e1c3501ef0f910569a9e6e826faf8fb/pkg/html) and its DOM types from Blood Browser. Parsing requires no browser process or JavaScript runtime.
