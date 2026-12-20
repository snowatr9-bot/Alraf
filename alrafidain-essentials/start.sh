#!/usr/bin/env bash
cd "$(dirname "$0")"
PYBIN="${SNOW_PYTHON:-venv/bin/python}"
[ -x "$PYBIN" ] || { echo "First run: installing ..."; ./install.sh || exit 1; PYBIN=venv/bin/python; }
"$PYBIN" -m snowfx start --data ./snowfx-data --port "${SNOW_PORT:-8000}" "$@" || { echo "[FAIL] Al-Rafidain Essentials did not start; reason above. Log: snowfx-data/logs/snowfx.log"; exit 1; }
