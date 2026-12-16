#!/bin/bash
# Planted-failure demo for the README first screen: runs on a scratch copy or a temp file,
# never edits the tree. Expected exit code: 1.
sed 's/"order_met": 0.60/"order_met": 0.99/' thresholds.json > "${TMPDIR:-/tmp}/ate-th.json" && PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -P -m ate.gate --thresholds "${TMPDIR:-/tmp}/ate-th.json" --out "${TMPDIR:-/tmp}/ate-res.json"
