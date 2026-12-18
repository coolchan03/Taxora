"""Where the downloaded official reference files (IRS and state PDFs) live.

They are never committed (`/references/` is gitignored). The folder is, in order:
the TAXORA_REFERENCES environment variable; Alex's working copy at
D:\\AI Projects\\Taxora\\references when it exists; otherwise `references/` in this
repository checkout. Every file is still checked against its SHA-256 pin before use.
"""
import os
from pathlib import Path

WINDOWS_ROOT = Path(r"D:\AI Projects\Taxora\references")
REPO_ROOT = Path(__file__).resolve().parent.parent / "references"


def reference_root():
    configured = os.environ.get("TAXORA_REFERENCES")
    if configured:
        return Path(configured)
    if WINDOWS_ROOT.exists():
        return WINDOWS_ROOT
    return REPO_ROOT


def reference_path(*parts):
    """reference_path("federal", "irs", "2025", "f1120h--2025.pdf")"""
    return reference_root().joinpath(*parts)
