# Markula v0.1.0-alpha.3

**Markula now speaks MCP.** Give your agent a web page and get back Markdown, a title, author, publication date and URL. The native server runs over stdio in the same executable as the CLI.

## Connect an agent

Once Markula is on your PATH, add it to Codex with one command.

```sh
codex mcp add markula -- markula mcp
```

- `markula_extract` reads HTML you supply. Include `base_url` to resolve relative links offline.
- `markula_fetch` reads one public HTTP(S) page using curl and the CLI’s redirect, time and size limits.

For offline use, start the server with `markula mcp --offline`. Only the extraction tool is available. Both tools return Markdown and the same structured fields as `--json`.

[Client configuration and example calls](https://github.com/magimetal/markula/tree/v0.1.0-alpha.3#mcp-server)

## Install or upgrade

Download the archive for your platform and its matching `.sha256` file. You don’t need Blood to run the CLI or server.

- **macOS arm64** requires Apple Silicon and macOS 15 or later. Teragon Technologies LLC signs the executable with Developer ID. Apple’s notarization check may need internet access on first launch.
- **Linux x86_64** requires glibc. We tested on Ubuntu 24.04 under x86_64 emulation.

Run this in the download directory. It verifies the checksum and upgrades the standard alpha.1 or alpha.2 symlink.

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
  "$bin" --version
)
```

Add `$HOME/.local/bin` to your PATH if needed. Keep `markula_net.py` beside the executable for the optional CLI network modes.

## Use the Blood library

```sh
blood pkg add github:magimetal/markula --tag v0.1.0-alpha.3 --path packages/markula
```

This release uses Blood 0.0.27 and its HTML package for link scheme checks. [The library](https://github.com/magimetal/markula/tree/v0.1.0-alpha.3/packages/markula) still needs no file or network access. MCP dependencies stay in the CLI.

## Verification

The CLI matched alpha.2 on all 32 saved development pages in Markdown, JSON and JSON with a base URL. The MCP server returned the same Markdown and metadata as the CLI in 160 consecutive calls across those pages.

[Full changelog](https://github.com/magimetal/markula/compare/v0.1.0-alpha.2...v0.1.0-alpha.3)
