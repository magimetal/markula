# Changelog

## 0.1.0-alpha.4 — Blood 0.0.30

- Build the CLI and library with Blood 0.0.30 and its matching first-party packages. The CLI, MCP tools and library API are unchanged.
- Document the Clang requirements, how to rebuild the local Blood store, and how to report a security issue.

## 0.1.0-alpha.3 — Native MCP server

- Run a local MCP server with `markula mcp`. Extract supplied HTML or fetch a public page. Add `--offline` to disable fetching.
- Build the CLI and library with Blood 0.0.27 and its matching `html` package.
- Use Blood’s HTML package to check link schemes while keeping Markula’s protections against embedded credentials and double-decoded character references.

## 0.1.0-alpha.2 — Blood library

- Use [Markula as a Blood library](https://github.com/magimetal/markula/tree/v0.1.0-alpha.2/packages/markula). Call `markula.extract(html, base_url)` for Markdown and metadata without file or network access.
- Build with Blood 0.0.26. Markula now uses Blood’s `html` package for character references and anchor IDs. It can share a project with Blood’s `http` client.
- Reserve space for large HTML documents up front. Peak memory fell from 18.89 MiB to 15.58 MiB on the [32-page benchmark](https://github.com/magimetal/markula/blob/v0.1.0-alpha.2/PRERELEASE.md#what-changed-on-32-saved-pages).
- Keep the CLI’s inputs, flags and JSON fields unchanged.

## 0.1.0-alpha.1 — first prerelease

- Extract Markdown or JSON from UTF-8 HTML files, stdin and HTTP(S) pages.
- Preserve headings, quotations, lists, code, tables, figures, internal links and footnotes, including notes referenced from article headings and other notes.
- Resolve links from a supplied base URL or the final fetched URL. Support authorized bearer-token input over HTTPS.
- Offer experimental, opt-in Chromium rendering and bounded same-origin crawling through the optional Python adapter.
- Include macOS arm64 and Linux x86_64 archives, checksums, a `--version` command and an [agent skill](skills/markula/SKILL.md).
