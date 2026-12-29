# Markula v0.1.0-alpha.1

A Markdown vampire written in Blood. This first alpha turns HTML into Markdown or JSON from a file, stdin or a URL. Static extraction needs no browser or Python. It keeps headings, links, lists, code, quotations, simple tables, figures and footnotes.

## Downloads

- **macOS arm64** — Apple Silicon, macOS 15+. Verify the executable’s Developer ID Application signature (Teragon Technologies LLC, team `875MNH5UWQ`) and Apple notarization online. Standalone executables cannot carry a stapled ticket.
- **Linux x86_64** — glibc build tested on Ubuntu 24.04 under x86_64 emulation, not on native x86_64 hardware. No musl build.

Download the matching archive and its `.sha256` file. In the download directory:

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
  export PATH="$HOME/.local/bin:$PATH"
  markula --version
  printf '<article><p>First bite.</p></article>' | markula -
)
```

Each archive includes the MIT license and an agent skill at `skills/markula/SKILL.md`. Keep the adapter beside the executable. Fetching a URL requires curl. **Rendering and crawling are experimental** and require Python 3.11+. Rendering also requires Playwright and an installed Chromium-compatible browser. Neither downloads a browser. Use only pages you're authorized to read.

## What we measured

On 32 saved development pages, Markula retained 94/96 text probes, leaked 3/24 unwanted phrases, matched 26/32 titles and preserved 7/7 sampled destinations, including 3/3 working internal targets. One static result missed late content on a JavaScript page. These automated checks are not independent human review or an accuracy estimate for the wider web.

| Static CLI | Median wall time | Maximum peak RSS |
|---|---:|---:|
| Markula v0.1.0-alpha.1 | 3.56 ms | 18.92 MiB |
| Markula 1bff0ba | 3.36 ms | 18.91 MiB |
| Defuddle 0.19.4 | 179.88 ms | 307.89 MiB |

Apple M5 Pro, macOS 27.0.1. One warmup and ten fresh processes per tool per page on identical HTML. Times are medians of page medians, including startup but excluding network and rendering. See the [benchmark method and probes](https://github.com/magimetal/markula/tree/v0.1.0-alpha.1/bench). The tables checked into that directory describe an earlier run.

Check important notes against the source. Multi-story layouts can confuse selection, complex tables can lose structure, and viewers that strip HTML may break internal links. Network modes require public IPv4. Rendering may miss late content or apps that depend on third-party assets or interaction.
