# Changelog

## 0.1.0-alpha.1 — first prerelease

- Extract Markdown or JSON from UTF-8 HTML files, stdin and HTTP(S) pages.
- Preserve headings, quotations, lists, code, tables, figures, internal links and footnotes, including notes referenced from article headings and other notes.
- Resolve links from a supplied base URL or the final fetched URL. Support authorized bearer-token input over HTTPS.
- Offer experimental, opt-in Chromium rendering and bounded same-origin crawling through the optional Python adapter.
- Include macOS arm64 and Linux x86_64 archives, checksums, a `--version` command and an [agent skill](skills/markula/SKILL.md).
