# Markula v0.1.0-alpha.2

**Markula is now a Blood library as well as a CLI.** Extract Markdown, title, author, publication date and canonical URL from HTML in memory. The library needs no file or network access.

## Add Markula to a Blood project

Run this in your Blood 0.0.26 project directory.

```sh
blood pkg add github:magimetal/markula --tag v0.1.0-alpha.2 --path packages/markula
```

```blood
let page = "<article><h1>Midnight ferry</h1><p>Bring the <a href='/map'>map</a>.</p></article>"
let note = markula.extract(page, "https://example.org/notes/")?
```

Read the article from `note.markdown`. Omit the URL to keep links relative. See the [runnable example](https://github.com/magimetal/markula/tree/v0.1.0-alpha.2/packages/markula#example).

The CLI uses the same library. Its flags and JSON fields are unchanged. Blood’s `html` package now handles character references and anchor IDs, so you can use Markula alongside Blood’s `http` client.

## Install the CLI

Download your platform’s archive and matching `.sha256` file from the release assets. The CLI runs without Blood.

- **macOS arm64** requires Apple Silicon and macOS 15 or later. Teragon Technologies LLC signs the executable with Developer ID. Apple notarization checks may need internet access on first launch.
- **Linux x86_64** requires glibc. We tested on Ubuntu 24.04 under x86_64 emulation.

In the download directory, verify the archive before extracting it.

```sh
(
  set -e
  case "$(uname -sm)" in
    'Darwin arm64') platform=macos-arm64 ;;
    'Linux x86_64') platform=linux-x86_64 ;;
    *) echo 'No archive for this platform' >&2; exit 1 ;;
  esac
  name=markula-0.1.0-alpha.2-$platform
  if command -v sha256sum >/dev/null; then
    sha256sum -c "$name.tar.gz.sha256"
  else
    shasum -a 256 -c "$name.tar.gz.sha256"
  fi
  mkdir -p "$HOME/.local/lib" "$HOME/.local/bin"
  tar -xzf "$name.tar.gz" -C "$HOME/.local/lib"
  bin="$HOME/.local/bin/markula"
  if [ "$(readlink "$bin" 2>/dev/null || true)" = "$HOME/.local/lib/markula-0.1.0-alpha.1-$platform/markula" ]; then
    ln -sfn "$HOME/.local/lib/$name/markula" "$bin"
  else
    ln -s "$HOME/.local/lib/$name/markula" "$bin"
  fi
  "$HOME/.local/bin/markula" --version
)
```

This also upgrades the symlink from the standard alpha.1 archive install. Keep `markula_net.py` beside the executable. Fetching a URL requires curl. [Rendering and crawling](https://github.com/magimetal/markula/tree/v0.1.0-alpha.2#optional-network-modes) remain experimental.

## What changed on 32 saved pages

Alpha.2 and alpha.1 produced byte-identical Markdown and JSON on all 32 pages. Peak memory fell about 18%. Median runtime rose by about 0.1 ms.

| Static CLI | Median time per page | Peak RSS |
| --- | ---: | ---: |
| Markula alpha.2 | 3.505 ms | 15.58 MiB |
| Markula alpha.1 | 3.41 ms | 18.89 MiB |
| Defuddle 0.19.4 | 171.48 ms | 305.59 MiB |

We tested a local release build on an Apple M5 Pro running macOS 27.0.1. After one warmup we timed ten fresh processes per tool per page. Times include startup and exclude networking and rendering. We report the median of the page medians and the highest peak RSS.

Both Markula versions kept 94 of 96 text snippets. The [development sample](https://github.com/magimetal/markula/tree/v0.1.0-alpha.2/bench) skews toward technical pages. Independent review is still pending.
