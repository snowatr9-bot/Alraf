#!/usr/bin/env python3
"""Command-line wrapper; the implementation lives in snowfx/detectors/fileverify.py (so the application itself can use it).
usage: verify_detector_files.py manifest.json files_root   (exit 0 verified, 1 failed, 2 malformed manifest/usage)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from snowfx.detectors.fileverify import *                                                  # noqa: E402,F401,F403
from snowfx.detectors.fileverify import HEX64, ROLES, UNSAFE, _open_safely, main            # noqa: E402,F401

if __name__ == "__main__":
    sys.exit(main())
