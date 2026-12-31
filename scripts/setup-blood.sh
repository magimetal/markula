#!/bin/bash
# Azure Pipelines: use the agent's toolchain or install into this job's temp directory.
set -euo pipefail
export BLOOD_TOOLCHAIN_AUTO=0
version=0.0.29
sha256=f9d08c66232ecf20ac9b57653e9556fd1f21e956e72cae2ba7cf829e303e7e86

grep -Fq "toolchain: \"$version\"" workspace.blood || {
    echo 'Update the CI version and archive checksum to match workspace.blood.' >&2
    exit 1
}

if command -v blood >/dev/null && installed=$(blood --version 2>/dev/null) &&
    [[ "$installed " == "blood $version "* ]]; then
    echo "Using installed Blood $version"
    exit 0
fi

archive="blood-$version-macos-arm64.tar.gz"
url="https://github.com/anomalyco/blood/releases/download/v$version/$archive"
dir=$(mktemp -d "${AGENT_TEMPDIRECTORY:?Missing Azure agent temp directory}/blood.XXXXXX")
curl -fsSL --proto '=https' --retry 3 --max-time 180 -o "$dir/$archive" "$url"
(
    cd "$dir"
    printf '%s  %s\n' "$sha256" "$archive" | shasum -a 256 -c -
    tar -xzf "$archive"
    rm "$archive"
    # Azure must be able to remove the read-only store at job cleanup.
    find std-store -type d -exec chmod u+w {} +
)
[[ -x "$dir/blood" && -s "$dir/std-store/sysroot.k2" ]]
installed=$("$dir/blood" --version)
[[ "$installed " == "blood $version "* ]]
echo "Using downloaded Blood $version"
echo "##vso[task.prependpath]$dir"
