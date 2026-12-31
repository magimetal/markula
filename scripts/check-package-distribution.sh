#!/bin/sh
set -eu

root=$(git rev-parse --show-toplevel)
rev=$(git -C "$root" rev-parse --verify "${1:-HEAD}^{commit}")
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT

# Exercise Git resolution from a committed revision without publishing it.
git clone --quiet --local --no-checkout "$root" "$scratch/source"
git -C "$root" show "$rev:packages/markula/README.md" > "$scratch/README.md"
export BLOOD_PKG_ALLOW_LOCAL=1

read_example() {
    awk -v heading="## $1" '
        /^## / { section = ($0 == heading) }
        section && /^```blood$/ { block = 1; next }
        block && /^```$/ { exit }
        block { print }
    ' "$scratch/README.md"
}

mkdir "$scratch/demo" "$scratch/with-http"
cd "$scratch/demo"
url=$(printf '%s\n' "file://$scratch/source" | sed 's/[\\&|]/\\&/g')
read_example Install | sed -e "s|https://github.com/magimetal/markula.git|$url|g" \
    -e "s|FULL_COMMIT_SHA|$rev|g" > package.blood
read_example Example > main.blood
test -s package.blood && test -s main.blood || exit 1
blood pkg lock
blood check
blood run --release

# Blood's HTTP client depends on its own html package. Both must resolve together.
cd "$scratch/with-http"
cat > main.blood <<'EOF'
namespace demo

pub fn main() -> u8 {
    let title = "Salt & pepper"
    let response = http.Response.html(200, html"<article><h1>$title</h1></article>")
    let .Text(page) = response.body else { return 1 }
    let .Ok(note) = try markula.extract(page) else { return 2 }
    if note.title != .Some(title) { return 3 }
    0
}
EOF
cat > package.blood <<EOF
Package {
    name: "demo"
    entry: "demo.main"
    toolchain: "0.0.29"
    deps: [
        Dep { name: "markula", source: .Git { url: "file://$scratch/source", rev: "$rev", path: "packages/markula" }, caps: [] }
        Dep { name: "html", source: .Blood, caps: [] }
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
    grants: [
        Grant { source: .Blood, via: ["http", "schedule"], caps: [.Clock] }
        Grant { source: .Blood, via: ["http", "tls"], caps: [.Fs] }
        Grant { source: .Blood, via: ["http", "tls.io"], caps: [.Fs, .Net] }
    ]
}
EOF
blood pkg lock
blood check
blood run --release
