# Markula v0.1.0-alpha.2 (draft)

You can now use Markula directly in a Blood 0.0.26 project. Pass HTML to `markula.extract` and get Markdown, title, author, publication date and URL. Supply a base URL to resolve relative links. The library runs offline with no system permissions.

[Install the library and run the example](https://github.com/magimetal/markula/tree/main/packages/markula). Pin the Git dependency to the full commit you want to use.

The CLI uses the same library. Its commands and JSON fields stay the same. Blood’s `html` package handles character references, so you can also use Markula alongside Blood’s `http` client.

The [published downloads and benchmark results](https://github.com/magimetal/markula/releases/tag/v0.1.0-alpha.1) are for alpha.1.
