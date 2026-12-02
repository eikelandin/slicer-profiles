#!/usr/bin/env bash
# Build the release files of the current commit into dist/: the preset zips (no printer addresses), NOTICE.md,
# manifest.json with its schema, and SHA256SUMS. Two runs on one commit give identical files.
#   scripts/release.sh v0.2.0
# Builds from the stock tree pinned in upstream.lock.toml, fetched by src/fetch.py (network on the first run).
# The release workflow (.github/workflows/release.yml) runs it for each release and attaches dist/ to it.
set -euo pipefail
# The version only: publishing is the release workflow's step.
[[ $# -eq 1 ]] || { echo "usage: scripts/release.sh vX.Y.Z" >&2; exit 64; }
version=$1
[[ "$version" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "version must look like v1.2.3" >&2; exit 64; }
cd "$(dirname "$0")/.."
commit=$(git rev-parse HEAD)
epoch=$(git log -1 --format=%ct)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/w"
git archive "$commit" | tar -x -C "$tmp/w"
# Everything below runs from the archive of the commit, never from the working tree, and from the stock tree
# pinned in its upstream.lock.toml, which is what manifest.json records: no override, no installed slicer.
unset FILAMEND_BAMBU
uv run --project "$tmp/w" --locked --no-dev python "$tmp/w/src/fetch.py" >/dev/null
(cd "$tmp/w" && scripts/build.sh --no-install >/dev/null)
uv run --project "$tmp/w" --locked --no-dev python "$tmp/w/src/lint.py" "$tmp/w/out"
rm -rf dist
uv run --project "$tmp/w" --locked --no-dev python "$tmp/w/src/release.py" "$version" "$commit" "$epoch" "$tmp/w/out" dist
ls -l dist
