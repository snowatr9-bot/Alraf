#!/usr/bin/env bash
cd "$(dirname "$0")"; "${SNOW_PYTHON:-venv/bin/python}" -m snowfx stop --data ./snowfx-data
