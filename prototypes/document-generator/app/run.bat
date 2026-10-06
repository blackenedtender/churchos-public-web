@echo off
REM Windows launcher: creates a venv on first run, then starts the app.
cd /d "%~dp0"

if not exist ".venv" (
  python -m venv .venv
)
call .venv\Scripts\activate.bat
pip install --quiet -r requirements.txt

echo Starting on http://127.0.0.1:5000 — press Ctrl+C to stop.
python app.py
