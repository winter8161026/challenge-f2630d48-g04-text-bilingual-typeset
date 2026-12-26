#!/usr/bin/env python3
"""g04text entry point (importable + runnable).

Run from the package root:

    python scripts/g04text.py correct /input/case.json --work /app/work --out /app/output
"""
import sys

from g04text.cli import main

if __name__ == "__main__":
    sys.exit(main())
