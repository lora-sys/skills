#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if command -v rtk >/dev/null 2>&1; then
  RTK=(rtk)
else
  RTK=()
fi

SKIP_INSTALL=0
while (($#)); do
  case "$1" in
    --skip-install)
      SKIP_INSTALL=1
      shift
      ;;
    --base)
      BASE_REF="$2"
      shift 2
      ;;
    -h|--help)
      printf 'Usage: %s [--skip-install] [--base <ref>]\n' "$0"
      printf 'Checks the toolchain, tests, and changed documents.\n'
      exit 0
      ;;
    *)
      printf 'Unknown argument: %s\n' "$1" >&2
      exit 2
      ;;
  esac
done

BASE_REF="${BASE_REF:-origin/main}"
BASE_SHA="$(git merge-base "$BASE_REF" HEAD)"
for name in vale lychee actionlint; do
  if ! command -v "$name" >/dev/null 2>&1; then
    printf 'Missing %s. Install it with: brew install %s\n' "$name" "$name" >&2
    exit 1
  fi
  expected="$(python3 -c 'import json, sys; print(json.load(open("tools/ci-tool-versions.json"))[sys.argv[1]])' "$name")"
  actual="$("$name" --version | head -n 1)"
  if [[ "$actual" != *"$expected"* ]]; then
    printf '%s version mismatch: expected %s, got %s\n' "$name" "$expected" "$actual" >&2
    exit 1
  fi
done

if ((SKIP_INSTALL == 0)); then
  "${RTK[@]}" npm ci --prefix skills/doc-guard
  "${RTK[@]}" python3 -m pip install -r skills/doc-guard/requirements.txt
  (cd skills/doc-guard && "${RTK[@]}" vale sync)
fi

"${RTK[@]}" actionlint .github/workflows/*.yml
"${RTK[@]}" python3 tools/sync_oil_companions.py

"${RTK[@]}" python3 -m unittest discover -s skills/doc-guard/tests -q
"${RTK[@]}" python3 -m unittest discover -s tools -q

"${RTK[@]}" python3 tools/doc_guard_baseline.py --base-sha "$BASE_SHA"

printf 'doc-guard CI: all checks passed\n'
