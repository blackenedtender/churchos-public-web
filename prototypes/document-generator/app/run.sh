#!/usr/bin/env bash
# Mac/Linux launcher: creates a venv on first run, then starts the app.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install --quiet -r requirements.txt

echo "Starting on http://127.0.0.1:5000 — press Ctrl+C to stop."
python3 app.py
