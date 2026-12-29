# Preparing a Markula prerelease

Use the same clean source revision and committed `package.lock` on both build hosts. Wait for approval before publishing. Both archives must include the MIT `LICENSE`, third-party notices and `skills/markula/SKILL.md`.

1. Match the version in `package.blood`, `main.blood` and `markula_net.py` (no leading v). Update the changelog, README and [prerelease draft](PRERELEASE.md).
2. Use [Blood 0.0.22](https://github.com/anomalyco/blood/releases/tag/v0.0.22), Clang 16+, Python 3.12+, git and curl. Check Blood's archive against its upstream checksum. Build on macOS arm64 (deployment target 15) and Ubuntu 24.04 x86_64 with Clang 18. The Linux **compiler** needs x86-64-v3. Use generic code generation for the Linux **executable**.
3. From the repository root on each host:

```sh
set -eu
case "$(uname -sm)" in
  'Linux x86_64') export BLOOD_CPU=generic ;;
  'Darwin arm64') export MACOSX_DEPLOYMENT_TARGET=15.0 ;;
  *) exit 1 ;;
esac
blood pkg fetch
blood test --release --guard
blood check
blood lint
blood build --release --frozen -o ./markula
./scripts/test-cli.sh
python3 scripts/test-network.py
python3 scripts/release.py
(cd build/dist && if command -v sha256sum >/dev/null; then sha256sum -c *.sha256; else shasum -a 256 -c *.sha256; fi)
```

The packager takes the freshly built executable and an explicit file list. It fixes archive order, paths, modes, owner and timestamps, then extracts into a temporary directory and tests a symlink install, version, JSON and sibling adapter discovery. Repeat packaging and compare hashes on the same host. This checks repeatability for identical inputs, not bit-identical compiler output across different toolchains.

4. Separately run `python3 scripts/test-network.py --render` with installed Chrome and Playwright, `python3 scripts/live.py` with OpenSSL, and the [benchmark checks](bench/README.md) against the existing development snapshots only. Do not open the eight holdouts or count automated checks as human review.
5. Collect the two `.tar.gz` archives and their `.sha256` files in `build/dist/`. Validate each on its target host, including running from outside the checkout. Keep macOS's ad-hoc signature limitation and the actual Linux test environment in the release notes. Checksums detect corruption, not publisher identity. The script does not create a tag or GitHub release.
