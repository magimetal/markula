# Preparing a Markula prerelease

Use the same clean source revision and committed `package.lock` on both build hosts. Wait for approval before publishing. Both archives must include the MIT `LICENSE`, third-party notices and `skills/markula/SKILL.md`.

1. Match the version in `package.blood`, `packages/markula/package.blood`, `main.blood` and `markula_net.py` (no leading v). Update the changelog, README and [prerelease draft](PRERELEASE.md).
2. Use [Blood 0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30), Python 3.12+, Git and curl. Verify the compiler archive against the release checksums. Build on macOS arm64 (deployment target 15) with Apple Clang 17+ or upstream Clang 18+. Build on Ubuntu 24.04 x86_64 with Clang 18. The [Linux compiler](https://github.com/anomalyco/blood/blob/v0.0.30/README.md#get-started) needs glibc 2.27+ and a CPU at least as recent as Intel Haswell or AMD Zen. Use `BLOOD_CPU=generic` for the Linux executable.
3. For Linux or local checks, run the commands below. A local macOS build is **ad-hoc only**. Never distribute it in place of the signed Azure artifact.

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
python3 scripts/test-mcp.py
python3 scripts/test-network.py
sh scripts/check-package-distribution.sh HEAD
python3 scripts/release.py
(cd build/dist && if command -v sha256sum >/dev/null; then sha256sum -c *.sha256; else shasum -a 256 -c *.sha256; fi)
```

The distribution check tests the library from the committed revision in two standalone Blood projects, one offline and one with Blood’s HTML and HTTP packages. The packager takes the freshly built executable and an explicit file list. It fixes archive order, paths, modes, owner and timestamps, then extracts into a temporary directory and tests a symlink install, version, JSON, offline MCP extraction and sibling adapter discovery. Repeat packaging and compare hashes on the same host. This checks repeatability for identical inputs on that host.

4. Separately run `python3 scripts/test-network.py --render` with installed Chrome and Playwright, `python3 scripts/live.py` with OpenSSL, and the [benchmark checks](bench/README.md) against the existing development snapshots only. Do not open the eight holdouts or count automated checks as human review.
5. For macOS, use the signing workflow below. Collect only the two final archives and their individual checksums in a clean `build/dist/`, then run `(cd build/dist && cat *.tar.gz.sha256 > SHA256SUMS && shasum -a 256 -c SHA256SUMS)`. Check both installations outside the checkout. Signing adds a secure timestamp, so a fresh signing run changes the macOS checksum. Never reuse the local build's hash.

## Sign the macOS CLI

The manual [Azure pipeline](azure-pipelines.yml) runs only for `magimetal/markula` on `refs/heads/main`. It uses the same Developer ID Application identity as Three-Finger Middle: **Teragon Technologies LLC (875MNH5UWQ)**. Markula has its own identifier, `com.magimetal.markula`. No tag is required. This job neither tags nor publishes to GitHub.

- Use the trusted Apple Silicon `k8s-mac` pool with Xcode command line tools (Apple Clang 17+), `notarytool` and Python 3.12+. The bootstrap checks Blood's pinned archive checksum if it needs to install the compiler.
- Authorize only `markula-release` for the GitHub connection, pool, `Teragon-Apple-Distribution` group and both Secure Files. Require approval and protected branch checks on the resources themselves: Azure may provision credentials before the first script runs. Never enable open access or sign PR builds.
- Run `markula-release` manually on the reviewed main revision. For `certificateFile` and `apiKeyFile`, enter the same Secure File names or IDs as `magi-tfm-blood-release` (Developer ID .p12 and App Store Connect .p8). Do not enter credentials or variable macros. Azure resolves file references before the group loads. The group supplies `APPLE_SIGNING_IDENTITY`, `APPLE_TEAM_ID`, secret `APPLE_CERTIFICATE_PASSWORD`, `APPLE_API_KEY_ID` and `APPLE_API_ISSUER_ID`.
- The job uses a temporary keychain, signs the native executable with hardened runtime and a timestamp, and submits it to Apple in a temporary ZIP. A standalone Mach-O cannot be stapled. After Apple accepts it, the job packages the signed bytes, extracts the tarball, checks the signature and online ticket, and saves the archive and checksum as the run's **macOS** artifact.
- Download that artifact, keeping the inner tarball intact. Confirm the run's commit matches Linux's. On a second online Mac, extract and run `codesign --verify --strict --check-notarization ./markula` and `./markula --version`. The signature covers the executable, not the Python adapter or other files. Check the entire archive against its checksum before installation.
