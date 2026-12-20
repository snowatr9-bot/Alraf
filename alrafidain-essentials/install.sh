#!/usr/bin/env bash
# Creates ./venv and installs requirements. Offline: put wheels in ./wheels.  SNOW_PYTHON=/path/to/python overrides the interpreter.
set -u
cd "$(dirname "$0")"
PY="${SNOW_PYTHON:-}"
if [ -z "$PY" ]; then for c in python3.13 python3 python; do command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)' && PY="$c" && break; done; fi
[ -n "$PY" ] || { echo "[FAIL] Python 3.11+ not found. Install Python 3.13 and run install.sh again."; exit 1; }
echo "Using: $PY"
[ -x venv/bin/python ] || "$PY" -m venv venv || { echo "[FAIL] could not create venv (on Debian/Ubuntu: sudo apt install python3-venv)"; exit 1; }
if [ -d wheels ]; then venv/bin/python -m pip install --no-index --find-links wheels -r requirements.txt; else venv/bin/python -m pip install -r requirements.txt; fi \
  || { echo "[FAIL] installing requirements failed (see messages above)"; exit 1; }
echo ok > venv/.installed
venv/bin/python -m snowfx doctor || { echo "[FAIL] self-check found problems"; exit 1; }
echo "Installed. Start with ./start.sh"
