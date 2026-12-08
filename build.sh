#!/usr/bin/env bash
# Usage: ./build.sh [MAJOR.MINOR.PATCH]
# Sets the version (default: the next patch version), commits it and tags the commit as vMAJOR.MINOR.PATCH.
set -euo pipefail

fail() {
	echo "error: $*" >&2
	exit 1
}

(($# <= 1)) || fail "usage: $0 [MAJOR.MINOR.PATCH]"
cd "$(dirname "$0")"

if ! git diff --quiet || ! git diff --cached --quiet; then
	fail "commit or stash the changes to tracked files first"
fi

current=$(uv version --short)
next=${1:-$(uv version --bump patch --dry-run --short)}

[[ $next =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "$next is not MAJOR.MINOR.PATCH in digits"
if [[ $next == "$current" || $(printf '%s\n' "$current" "$next" | sort -V | tail -n 1) != "$next" ]]; then
	fail "$next is not greater than the current version $current"
fi
if git rev-parse -q --verify "refs/tags/v$next" >/dev/null; then
	fail "the tag v$next exists"
fi

uv version "$next" --no-sync
pre-commit run --files pyproject.toml uv.lock >/dev/null || true
git add pyproject.toml uv.lock
git commit -m "Set the version to $next"
git tag -a "v$next" -m "scholarfs $next"
echo "Tagged v$next. Publish with: git push origin HEAD v$next" >&2
