#!/bin/bash
# Run on the trusted Azure signing agent after the release build and tests.
set -euo pipefail
cd "$(dirname "$0")/.."

: "${SIGNING_KEYCHAIN:?Missing temporary signing keychain}"
: "${NOTARY_KEY_PATH:?Missing notarization key}"
: "${APPLE_API_KEY_ID:?Missing key ID}" "${APPLE_API_ISSUER_ID:?Missing issuer ID}"
: "${BUILD_ARTIFACTSTAGINGDIRECTORY:?Missing Azure artifact directory}"
expected='Developer ID Application: Teragon Technologies LLC (875MNH5UWQ)'
if [[ "$APPLE_TEAM_ID" != 875MNH5UWQ || "$DEVELOPER_ID_APPLICATION" != "$expected" ||
      "$APPLE_SIGNING_IDENTITY" != "$expected" ]]; then
    echo 'Unexpected Developer ID Application identity or team.' >&2
    exit 1
fi

stage=$(mktemp -d "${AGENT_TEMPDIRECTORY:?}/markula.XXXXXX")
trap 'rm -rf "$stage"' EXIT
requirement='anchor apple generic and certificate leaf[field.1.2.840.113635.100.6.1.13] exists and certificate leaf[subject.OU] = "875MNH5UWQ" and identifier "com.magimetal.markula"'
requirement+=" and certificate leaf[subject.CN] = \"$expected\""
codesign --force --options runtime --timestamp --identifier com.magimetal.markula \
    --sign "$DEVELOPER_ID_APPLICATION" --keychain "$SIGNING_KEYCHAIN" ./markula
codesign --verify --strict -R="$requirement" ./markula

# Apple accepts a ZIP for submission, not our distribution tarball. A standalone
# Mach-O cannot be stapled, so check the online ticket on the extracted bytes.
ditto -c -k --norsrc ./markula "$stage/upload.zip"
xcrun notarytool submit "$stage/upload.zip" --key "$NOTARY_KEY_PATH" \
    --key-id "$APPLE_API_KEY_ID" --issuer "$APPLE_API_ISSUER_ID" \
    --wait --timeout 30m --output-format json > "$stage/notary.json"
if [[ $(plutil -extract status raw -o - "$stage/notary.json") != Accepted ]]; then
    echo 'Apple did not accept the submission. Check the notary log for this ID:' >&2
    plutil -extract id raw -o - "$stage/notary.json" >&2
    exit 1
fi

python3 scripts/release.py
name="markula-$(./markula --version | cut -d' ' -f2)-macos-arm64"
archive="$name.tar.gz"
(cd build/dist && shasum -a 256 -c "$archive.sha256")
tar -xzf "build/dist/$archive" -C "$stage"
cmp ./markula "$stage/$name/markula"
codesign --verify --strict --check-notarization -R="$requirement" "$stage/$name/markula"
cp "build/dist/$archive" "build/dist/$archive.sha256" "$BUILD_ARTIFACTSTAGINGDIRECTORY/"
