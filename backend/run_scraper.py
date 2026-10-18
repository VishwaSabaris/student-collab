#!/usr/bin/env python3
"""Convenient entrypoint to run Devpost and Unstop scrapers."""

import sys
from pathlib import Path

# Add backend directory to sys.path
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scrapers.runner import main

if __name__ == "__main__":
    raise SystemExit(main())
