"""Frozen-app entry point: imports the package so its relative imports resolve (running taxora/__main__.py as a script fails)."""
import os
import sys

# A windowed PyInstaller build has no console streams. Give the CLI code safe
# sinks instead of crashing when it writes help, version or error text.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from taxora.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
