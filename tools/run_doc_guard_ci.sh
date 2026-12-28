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
      printf 'Runs the same dependency, test, backlog, document, and article checks as doc-guard CI.\n'
      exit 0
      ;;
    *)
      printf 'Unknown argument: %s\n' "$1" >&2
      exit 2
      ;;
  esac
done

BASE_REF="${BASE_REF:-origin/main}"
BASE_SHA="$(git rev-parse "$BASE_REF")"
VALE_VERSION="$(python3 -c 'import json; print(json.load(open("tools/ci-tool-versions.json"))["vale"])')"
LYCHEE_VERSION="$(python3 -c 'import json; print(json.load(open("tools/ci-tool-versions.json"))["lychee"])')"
ACTIONLINT_VERSION="$(python3 -c 'import json; print(json.load(open("tools/ci-tool-versions.json"))["actionlint"])')"

check_version() {
  local name="$1"
  local expected="$2"
  local actual
  actual="$("$name" --version | head -n 1)"
  if [[ "$actual" != *"$expected"* ]]; then
    printf '%s version mismatch: expected %s, got %s\n' "$name" "$expected" "$actual" >&2
    exit 1
  fi
}

if ((SKIP_INSTALL == 0)); then
  "${RTK[@]}" npm ci --prefix skills/doc-studio
  "${RTK[@]}" python3 -m pip install -r skills/doc-studio/requirements.txt
  "${RTK[@]}" python3 -m pip install -r skills/doc-guard/requirements.txt
  if ! command -v vale >/dev/null 2>&1; then
    printf 'Vale is required. Install it with: brew install vale\n' >&2
    exit 1
  fi
  if ! command -v lychee >/dev/null 2>&1; then
    printf 'lychee is required. Install it with: brew install lychee\n' >&2
    exit 1
  fi
  if ! command -v actionlint >/dev/null 2>&1; then
    printf 'actionlint is required. Install it with: brew install actionlint\n' >&2
    exit 1
  fi
  (cd skills/doc-studio && "${RTK[@]}" vale sync)
fi

check_version vale "$VALE_VERSION"
check_version lychee "$LYCHEE_VERSION"
check_version actionlint "$ACTIONLINT_VERSION"

"${RTK[@]}" actionlint .github/workflows/*.yml
"${RTK[@]}" python3 tools/sync_oil_companions.py

"${RTK[@]}" python3 -m unittest discover -s skills/doc-guard/tests -v
"${RTK[@]}" python3 -m unittest discover -s skills/doc-studio/tests -v
"${RTK[@]}" python3 -m unittest discover -s tools -p 'test_*.py' -q

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

"${RTK[@]}" python3 skills/doc-guard/scripts/legacy_report.py --output "$TMP_DIR/legacy.json"
"${RTK[@]}" diff -u trace-evals/doc-guard-legacy.json "$TMP_DIR/legacy.json"

{
  "${RTK[@]}" git diff --name-only --diff-filter=ACDMR "$BASE_REF"...HEAD -- '*.md' '*.txt' 'NOTICE' '*.json' '*.csv'
  "${RTK[@]}" git diff --name-only --diff-filter=ACDMR -- '*.md' '*.txt' 'NOTICE' '*.json' '*.csv'
  "${RTK[@]}" git ls-files --others --exclude-standard -- '*.md' '*.txt' 'NOTICE' '*.json' '*.csv'
} | sort -u > "$TMP_DIR/files"

files=()
while IFS= read -r file; do
  files+=("$file")
done < "$TMP_DIR/files"

if ((${#files[@]} == 0)); then
  printf 'doc-guard CI: no changed documents\n'
  exit 0
fi

"${RTK[@]}" python3 tools/doc_guard_baseline.py --base-sha "$BASE_SHA" --baseline trace-evals/doc-guard-baseline.json --format json "${files[@]}"

printf 'doc-guard CI: all checks passed\n'
