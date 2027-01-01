# markula

Turn UTF-8 HTML into a Markdown note and page metadata. The library runs entirely in memory with `caps: []`. Your application supplies the HTML.

## Install

Add [alpha.4](https://github.com/magimetal/markula/releases/tag/v0.1.0-alpha.4) to a Blood 0.0.30 project. The package has no MCP dependencies.

```sh
blood pkg add github:magimetal/markula --tag v0.1.0-alpha.4 --path packages/markula
```

If you’re on Blood 0.0.27, use [alpha.3](https://github.com/magimetal/markula/releases/tag/v0.1.0-alpha.3). On Blood 0.0.26, use [alpha.2](https://github.com/magimetal/markula/releases/tag/v0.1.0-alpha.2).

### Pin a commit for Blood 0.0.30

Save this as `package.blood` in an empty directory, or copy the `Dep` into an existing package. Replace `FULL_COMMIT_SHA` with the full SHA of a [Markula commit](https://github.com/magimetal/markula/commits/main/packages/markula) that uses Blood 0.0.30, then run `blood pkg lock`.

```blood
Package {
    name: "demo"
    entry: "demo.main"
    toolchain: "0.0.30"
    caps: []
    deps: [
        Dep { name: "markula", source: .Git {
            url: "https://github.com/magimetal/markula.git"
            rev: "FULL_COMMIT_SHA"
            path: "packages/markula"
        }, caps: [] }
    ]
}
```

## Example

Save this as `main.blood` and run `blood run`. The example exits with status zero if the title and Markdown match.

```blood
namespace demo

pub fn main() -> u8 {
    let page = "<article><h1>Midnight ferry</h1><p>Bring the <a href='../map'>map</a>.</p></article>"
    let .Ok(note) = try markula.extract(page, "https://example.org/notes/") else { return 1 }
    if note.title != .Some("Midnight ferry") { return 2 }
    if note.markdown != "# Midnight ferry\n\nBring the [map](https://example.org/map).\n" { return 3 }
    0
}
```

`markula.extract(page)` keeps relative links. Pass an HTTP(S) base URL to resolve them offline. A valid HTML `<base href>` takes precedence when you supply a URL.

The returned `markula.Note` contains `markdown` and four optional strings, `title`, `author`, `published` and `url`. A canonical URL takes precedence over the supplied URL. Missing values are `.None`.

Extraction fails with `markula.Problem` if the base URL is invalid, the page has no readable content or the parser hits its node limit. Its `message` explains why.

[MIT license](LICENSE) · [Third-party notices](../../THIRD-PARTY-NOTICES.md)
