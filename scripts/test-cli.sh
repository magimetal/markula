#!/bin/sh
# Run against the binary produced by blood build -o ./markula.
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

run() {
    expected=$1
    shift
    status=0
    ./markula "$@" >"$tmp/out" 2>"$tmp/err" || status=$?
    if [ "$status" -ne "$expected" ]; then
        echo "markula $*: expected exit $expected, got $status" >&2
        cat "$tmp/err" >&2
        exit 1
    fi
    if [ "$expected" -eq 0 ]; then
        test ! -s "$tmp/err"
    else
        test ! -s "$tmp/out"
        test -s "$tmp/err"
    fi
}

run 0 fixtures/post.html
diff -u fixtures/post.md "$tmp/out"
run 0 - < fixtures/post.html
diff -u fixtures/post.md "$tmp/out"
for page in guide pier tide lantern; do
    run 0 "fixtures/$page.html"
    diff -u "fixtures/$page.md" "$tmp/out"
done
run 0 bench/dispatch.html
diff -u bench/dispatch.md "$tmp/out"
run 0 --version
version=$(sed -n 's/^ *version: "\(.*\)"/\1/p' package.blood)
test -n "$version" && test "$(cat "$tmp/out")" = "markula $version"
run 2 --version extra
run 0 --help
grep -q 'Usage: markula' "$tmp/out"

run 1 fixtures/shell.html
grep -q 'no readable content' "$tmp/err"
run 1 "$tmp/missing.html"
grep -q 'missing.html' "$tmp/err"
printf '\377' > "$tmp/invalid.html"
run 1 "$tmp/invalid.html"
grep -q 'UTF-8' "$tmp/err"
run 1 - < "$tmp/invalid.html"
grep -q 'UTF-8' "$tmp/err"

run 0 mcp --help
grep -q -- '--offline' "$tmp/out"
run 2 --json mcp </dev/null
run 2 mcp --json </dev/null
run 2 mcp --offline --offline </dev/null
run 2 mcp fixtures/post.html </dev/null

run 2 crawl
grep -qi 'usage' "$tmp/err"
run 2 crawl https://example.org --max-pages 0
grep -q 'max-pages' "$tmp/err"
run 2 crawl https://example.org --output notes --json
grep -q 'output' "$tmp/err"
run 2 --bad-flag
grep -q 'bad-flag' "$tmp/err"
run 2 </dev/null
run 2 one two
run 2 --json
run 2 --json --bad-flag
python3 scripts/test-pages.py
echo 'CLI tests passed.'
