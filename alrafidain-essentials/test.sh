#!/usr/bin/env bash
cd "$(dirname "$0")"; PYBIN="${SNOW_PYTHON:-venv/bin/python}"
"$PYBIN" -m snowfx selftest > test-results.txt 2>&1; "$PYBIN" -m pytest -q >> test-results.txt 2>&1; "$PYBIN" tests/hardening/check_api.py >> test-results.txt 2>&1
grep -E "passed|failed|error" test-results.txt | tail -5; echo "Full results: test-results.txt"
