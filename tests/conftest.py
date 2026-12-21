"""Shared test setup: make sure the gitignored .artifacts scratch folder exists."""
from pathlib import Path

Path(__file__).resolve().parents[1].joinpath(".artifacts").mkdir(exist_ok=True)
