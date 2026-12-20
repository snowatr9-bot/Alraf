#!/usr/bin/env bash
cd "$(dirname "$0")"; "${SNOW_PYTHON:-venv/bin/python}" -m snowfx diagnostics --data ./snowfx-data --out diagnostics.json && echo "diagnostics.json written (no evidence content, passwords or tokens)"
