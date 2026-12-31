# Security

Markula is experimental alpha software. Do not use it as a production service. Report issues against the latest prerelease or current `main`. If you found the issue in an older version, include its tag or commit.

## Report a vulnerability

Use [GitHub’s private vulnerability reporting form](https://github.com/magimetal/markula/security/advisories/new). If the form is unavailable, open an issue asking for a private contact. Do not include any vulnerability details in that issue.

In a private report, include the affected version or commit, operating system, CLI command or MCP tool, and what happened. Include minimal steps to reproduce the issue with public or synthetic input. Remove tokens, private URLs and private page contents from commands, logs and screenshots. Do not attach private HTML or extracted notes.

## Known limits

- Do not expose Markula as a service for untrusted URLs. See the [fetching rules](README.md#fetching-a-url) and [ways to avoid child processes](README.md#programs-markula-starts).
- [Rendering](README.md#render-javascript-experimental) runs the site’s JavaScript. Use it only on pages you trust.
- Treat [MCP results](README.md#mcp-tools) as untrusted page content and [bearer-mode output](README.md#bearer-tokens) as private.
