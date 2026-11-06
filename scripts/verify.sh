#!/usr/bin/env bash
# Full local verification: tests, gate twice (byte-identical), selftest, shellcheck.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT/src" PYTHONDONTWRITEBYTECODE=1
TMP="$(mktemp -d)"  # system temp dir; the OS reclaims it

python3 -P -m pytest -q -p no:cacheprovider
python3 -P -m ate.gate --out "$ROOT/results.json"
python3 -P -m ate.gate --out "$TMP/results.json"
cmp "$ROOT/results.json" "$TMP/results.json"
echo "results.json byte-identical across two gate runs"
python3 -P -m ate.gate --selftest
shellcheck "$ROOT/scripts/verify.sh"
echo "shellcheck rc=0"
echo GREEN
