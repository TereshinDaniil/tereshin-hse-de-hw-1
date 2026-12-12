#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -f .env ]]; then
  set -a
  source .env
  set +a
fi
if [[ ! -x .venv/bin/python ]]; then
  "${PYTHON:-python3.12}" -m venv .venv
fi
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python src/mart.py b
exec .venv/bin/python src/dashboard.py
