"""Build taxora/tax_table_2026.py from official 2026 Publication 1040.

Usage (the PDF is fetched by scripts/acquire_2026_references.py, never committed):
    python scripts/build_tax_table_2026.py [p1040--2026.pdf]

The 2026 Form 1040 instructions (i1040gi) were not posted as of December 2026, so
the 2026 tax table comes from the official 2026 Publication 1040 ("Tax and Earned
Income Credit Tables", pages 2-13). Uses PyMuPDF word positions. The script refuses
a PDF whose SHA-256 differs from the pinned 2026 manifest, parses every row of the
2026 Tax Table, checks the rows are contiguous from $0 to $100,000, and writes the
module with a digest.
Row: (at least, but less than, single, married filing jointly, married filing
separately, head of household) in whole dollars.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "irs-2026-pdf-sha256.json"
SOURCE = "https://www.irs.gov/pub/irs-pdf/p1040.pdf"
NUMBER = re.compile(r"^\d[\d,]*$")


def n(text):
    return int(text.replace(",", ""))


def pinned_sha():
    data = json.loads(MANIFEST.read_text())
    entry = next(f for f in data["files"] if f["file"] == "p1040--2026.pdf")
    return entry["sha256"]


def parse(pdf):
    import pymupdf
    doc = pymupdf.open(pdf)
    rows, pages = [], []
    for page_index in range(1, 13):
        page = doc[page_index]
        text = " ".join(page.get_text().split())
        if "Tax Table" in text and "If line 15" in text:
            pages.append(page_index + 1)
    if len(pages) != 12 or pages != list(range(2, 14)):
        raise SystemExit(f"2026 Tax Table pages are not 2-13: {pages}")
    for page_index in pages:
        page = doc[page_index - 1]
        blocks = {0: [], 1: [], 2: []}
        for x0, y0, x1, y1, word, *_ in page.get_text("words"):
            if 30 <= x0 <= 600 and NUMBER.match(word):
                block = 0 if x0 < 220 else (1 if x0 < 390 else 2)
                blocks[block].append((y0, x0, word))
        for block in blocks.values():
            block.sort()
            lines, current = [], []
            for y, x, word in block:
                if current and y - current[-1][0] > 0.6:
                    lines.append(current)
                    current = []
                current.append((y, x, word))
            if current:
                lines.append(current)
            for line in lines:
                tokens = [w for _, _, w in sorted(line, key=lambda item: item[1])]
                if len(tokens) != 6:
                    continue
                lo, hi, *cols = (n(t) for t in tokens)
                if not (lo <= 100000 and hi - lo in (5, 10, 25, 50)):
                    continue
                rows.append((lo, hi, *cols))
    unique = {}
    for row in rows:
        key = (row[0], row[1])
        if key in unique and unique[key] != row:
            raise SystemExit(f"Conflicting tax table rows for {key}: {unique[key]} vs {row}")
        unique[key] = row
    rows = [unique[key] for key in sorted(unique)]
    cursor = 0
    for row in rows:
        if row[0] != cursor:
            raise SystemExit(f"Tax table rows not contiguous at {row[0]} (expected {cursor})")
        cursor = row[1]
    if cursor != 100000:
        raise SystemExit(f"Tax table ends at {cursor}, expected 100000")
    return tuple(rows), tuple(pages)


def main(argv):
    pdf = Path(argv[0]) if argv else ROOT / "references" / "federal" / "irs" / "2026" / "p1040--2026.pdf"
    out = ROOT / "taxora" / "tax_table_2026.py"
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    expected = pinned_sha()
    if digest != expected:
        raise SystemExit(f"p1040--2026.pdf SHA-256 {digest} is not the pinned revision.")
    table, pages = parse(pdf)
    sha = hashlib.sha256(json.dumps(table, separators=(",", ":")).encode()).hexdigest()
    lines = ['"""Exact published IRS 2026 tax table; do not edit manually.',
             "",
             "Source: Publication 1040 (2026), Tax and Earned Income Credit Tables, pages 2-13",
             "(https://www.irs.gov/pub/irs-pdf/p1040.pdf). Built by",
             "scripts/build_tax_table_2026.py.",
             '"""',
             'SOURCE = "https://www.irs.gov/pub/irs-pdf/p1040.pdf"',
             f'PDF_SHA256 = "{digest}"',
             f'TABLE_SHA256 = "{sha}"',
             "TABLE = ("]
    lines += [f"    {row!r}," for row in table]
    lines += [")", ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(table)} rows, pages {pages[0]}-{pages[-1]}, sha256 {sha}")


if __name__ == "__main__":
    main(sys.argv[1:])
