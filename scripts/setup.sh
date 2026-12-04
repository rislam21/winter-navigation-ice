#!/usr/bin/env bash
# First-time setup on macOS/Linux
set -e
cd "$(dirname "$0")/.."
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements-dev.txt
echo "Setup done. Next: bash scripts/update_data.sh"
