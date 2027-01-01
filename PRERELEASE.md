# Markula v0.1.0-alpha.4

This prerelease moves the CLI and library to Blood 0.0.30 and its matching first-party packages. The CLI flags, Markdown and JSON output formats, MCP tools and library API are unchanged.

The [source build instructions](https://github.com/magimetal/markula/tree/v0.1.0-alpha.4#from-source) explain the Clang requirements. If you upgrade a source checkout, [rebuild the local Blood store](https://github.com/magimetal/markula/tree/v0.1.0-alpha.4#verify-the-install). The README lists the [programs Markula starts](https://github.com/magimetal/markula/tree/v0.1.0-alpha.4#programs-markula-starts). The [security policy](https://github.com/magimetal/markula/blob/v0.1.0-alpha.4/SECURITY.md) explains how to report a security issue.

## Install or upgrade

Download the archive for your platform and its matching `.sha256` file. You don’t need Blood to run the CLI or server.

- **macOS arm64** requires Apple Silicon and macOS 15 or later. Teragon Technologies LLC signs the executable with Developer ID. Apple’s notarization check may need internet access on first launch.
- **Linux x86_64** requires glibc. The archive is built for Ubuntu 24.04 x86_64.

Run this in the download directory. It verifies the checksum and upgrades a standard alpha.1, alpha.2 or alpha.3 symlink.

```sh
(
  set -e
  case "$(uname -sm)" in
    'Darwin arm64') platform=macos-arm64 ;;
    'Linux x86_64') platform=linux-x86_64 ;;
    *) echo 'No archive for this platform' >&2; exit 1 ;;
  esac
  name=markula-0.1.0-alpha.4-$platform
  if command -v sha256sum >/dev/null; then
    sha256sum -c "$name.tar.gz.sha256"
  else
    shasum -a 256 -c "$name.tar.gz.sha256"
  fi
  mkdir -p "$HOME/.local/bin" "$HOME/.local/lib"
  tar -xzf "$name.tar.gz" -C "$HOME/.local/lib"
  bin="$HOME/.local/bin/markula"
  case "$(readlink "$bin" 2>/dev/null || true)" in
    "$HOME/.local/lib/markula-0.1.0-alpha."[1234]"-$platform/markula")
      ln -sfn "$HOME/.local/lib/$name/markula" "$bin" ;;
    *) ln -s "$HOME/.local/lib/$name/markula" "$bin" ;;
  esac
  "$bin" --version
)
```

Add `$HOME/.local/bin` to your PATH if needed. Keep `markula_net.py` beside the executable for the optional CLI network modes.

## Use the Blood library

Use Blood 0.0.30 and add the library to your project:

```sh
blood pkg add github:magimetal/markula --tag v0.1.0-alpha.4 --path packages/markula
```

The [library](https://github.com/magimetal/markula/tree/v0.1.0-alpha.4/packages/markula) still needs no file or network access. MCP dependencies stay in the CLI.

[Changes since v0.1.0-alpha.3](https://github.com/magimetal/markula/compare/v0.1.0-alpha.3...v0.1.0-alpha.4)
