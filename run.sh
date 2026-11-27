#!/usr/bin/env bash
# One command: from a fresh copy, generate the fake data, train and test.
# Offline, Python 3.10+, standard library only. No capture software needed.
set -euo pipefail
cd "$(dirname "$0")"
if ! ls recordings/*.jsonl >/dev/null 2>&1; then
  echo "[1/2] generating fake recordings (two input styles, 8 personas) ..."
  python3 generate.py
else
  echo "[1/2] recordings present, skipping generation"
fi
echo "[2/2] training + testing (offline) ..."
python3 train_test.py
