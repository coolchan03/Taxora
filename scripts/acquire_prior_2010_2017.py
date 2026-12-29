"""Download and pin the official IRS 2010-2017 Form 1040 core PDFs.

Files are downloaded from https://www.irs.gov/pub/irs-prior/ into the gitignored
references/federal/irs/<year>/ folder.  A file is pinned only after its first
page header shows the requested tax year and the SHA-256 is computed from the
downloaded bytes.  The committed manifest is data/irs-2010-2017-pdf-sha256.json;
the PDFs themselves are never committed.

Core set (same scope as the 2018-2023 pin manifest): Form 1040, Schedule B,
Schedule C, Schedule SE, and their instructions where IRS publishes a separate
file.  Instructions for Schedule B exist as a separate PDF only for 2017.

Usage:
  python3 scripts/acquire_prior_2010_2017.py            # download missing, write manifest
  python3 scripts/acquire_prior_2010_2017.py --verify   # verify local files against manifest
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "references" / "federal" / "irs"
MANIFEST = ROOT / "data" / "irs-2010-2017-pdf-sha256.json"
BASE = "https://www.irs.gov/pub/irs-prior/"
YEARS = tuple(range(2010, 2018))
UA = "Taxora-reference-fetch/1.0 (public IRS forms; no taxpayer data)"
FORMS = ("f1040", "f1040sb", "f1040sc", "f1040sse")
INSTRUCTIONS = ("i1040gi", "i1040sc", "i1040sse")
OPTIONAL_INSTRUCTIONS = ("i1040sb",)  # separate PDF only from 2017


def _printed_year(path: Path) -> int | None:
    """Read the tax year printed near the top of page 1 (requires PyMuPDF)."""
    import pymupdf

    doc = pymupdf.open(str(path))
    if not len(doc):
        return None
    text = " ".join(doc[0].get_text().split())
    head = text[:500]
    m = re.search(r"1040 INSTRUCTIONS\s+(20\d\d)", head)
    if m:
        return int(m.group(1))
    years = [int(y) for y in re.findall(r"(?<!\d)(20\d\d)(?!\d)", head)]
    return years[0] if years else None


def _note(path: Path, year: int) -> str | None:
    """Return a problem text when the file is not the requested official year."""
    if not path.is_file() or path.stat().st_size < 20000 or not path.read_bytes().startswith(b"%PDF"):
        return "not a PDF"
    got = _printed_year(path)
    if got != year:
        return f"printed year {got!r} != {year}"
    return None


def _fetch(url: str, target: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    data = urllib.request.urlopen(req, timeout=120).read()
    if not data.startswith(b"%PDF"):
        raise ValueError("response is not a PDF")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def acquire() -> dict:
    records, skipped = [], []
    for year in YEARS:
        names = [f"{form}--{year}.pdf" for form in FORMS + INSTRUCTIONS + OPTIONAL_INSTRUCTIONS]
        for name in names:
            url = BASE + name
            target = DEST / str(year) / name
            if target.is_file() and _note(target, year) is None:
                pass
            else:
                try:
                    _fetch(url, target)
                except Exception as exc:
                    if name.startswith(OPTIONAL_INSTRUCTIONS):
                        skipped.append({"file": name, "reason": f"not available: {exc}"})
                        continue
                    raise SystemExit(f"{name}: download failed: {exc}")
                problem = _note(target, year)
                if problem:
                    target.unlink(missing_ok=True)
                    if name.startswith(OPTIONAL_INSTRUCTIONS):
                        skipped.append({"file": name, "reason": problem})
                        continue
                    raise SystemExit(f"{name}: downloaded file rejected: {problem}")
            data = target.read_bytes()
            records.append({
                "file": name, "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(), "url": url,
            })
    manifest = {
        "archive": "federal/irs/2010-2017",
        "note": ("SHA-256 of official IRS PDFs downloaded from irs.gov/pub/irs-prior "
                 "on 2026-12-29 (2010-2017 Form 1040 core set). Each file's first-page "
                 "header was checked for the requested tax year. PDFs are not committed."),
        "files": records,
        "skipped": skipped,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def verify(manifest: dict) -> list[str]:
    problems = []
    for item in manifest["files"]:
        year = int(re.search(r"--(\d{4})\.pdf$", item["file"]).group(1))
        path = DEST / str(year) / item["file"]
        if not path.is_file():
            problems.append(f"missing: {item['file']}")
            continue
        data = path.read_bytes()
        if len(data) != item["bytes"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
            problems.append(f"hash mismatch: {item['file']}")
        note = _note(path, year)
        if note:
            problems.append(f"{item['file']}: {note}")
        if not item["url"].startswith("https://www.irs.gov/"):
            problems.append(f"non-official url: {item['file']}")
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    if args.verify:
        if not MANIFEST.is_file():
            raise SystemExit("manifest is missing")
        problems = verify(json.loads(MANIFEST.read_text(encoding="utf-8")))
        if problems:
            raise SystemExit("\n".join(problems))
        print("verified", len(json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]), "PDFs")
        return 0
    manifest = acquire()
    problems = verify(manifest)
    if problems:
        raise SystemExit("\n".join(problems))
    print("pinned", len(manifest["files"]), "PDFs;", len(manifest["skipped"]), "optional files skipped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
