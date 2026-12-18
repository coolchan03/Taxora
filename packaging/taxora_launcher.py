"""Frozen-app entry point: imports the package so its relative imports resolve (running taxora/__main__.py as a script fails)."""
from taxora.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
