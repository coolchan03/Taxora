"""Build taxora/tax_table_2024.py from the official 2024 Form 1040 instructions.

Usage (the PDF is fetched by the operator, never committed):
    curl -o i1040gi--2024.pdf https://www.irs.gov/pub/irs-prior/i1040gi--2024.pdf
    python scripts/build_tax_table_2024.py i1040gi--2024.pdf

Uses PyMuPDF word positions. The script refuses a PDF whose SHA-256 differs from
the pinned one, parses every row of the 2024 Tax Table (pages 64-75), checks the
rows are contiguous from $0 to $100,000, and writes the module with a digest.
Row: (at least, but less than, single, married filing jointly, married filing
separately, head of household) in whole dollars.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

PDF_SHA256 = "0ae53ed5020d69e6571d40cd7955b7735f44a28df483626d128628d2810e93d4"
NUMBER = re.compile(r"^\d[\d,]*$")


def n(text):
    return int(text.replace(",", ""))


def parse(pdf):
    import pymupdf
    doc = pymupdf.open(pdf)
    rows, pages = [], []
    for page_index in range(doc.page_count):
        text = doc[page_index].get_text()
        flat = " ".join(text.split())
        if page_index >= 60 and "2024 Tax Table" in flat and "Your tax is" in flat:
            pages.append(page_index + 1)
    if not pages or pages != list(range(pages[0], pages[-1] + 1)):
        raise SystemExit(f"2024 Tax Table pages are not contiguous: {pages}")
    for page_index in pages:
        page = doc[page_index - 1]
        # The table prints up to three column blocks across the page that are
        # not always aligned to the same baseline; cluster each block first.
        blocks = {0: [], 1: [], 2: []}
        for x0, y0, x1, y1, word, *_ in page.get_text("words"):
            if 40 <= x0 <= 580 and NUMBER.match(word):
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


def main(pdf, out="taxora/tax_table_2024.py"):
    digest = hashlib.sha256(Path(pdf).read_bytes()).hexdigest()
    if digest != PDF_SHA256:
        raise SystemExit(f"i1040gi--2024.pdf SHA-256 {digest} is not the pinned revision.")
    table, pages = parse(pdf)
    sha = hashlib.sha256(json.dumps(table, separators=(",", ":")).encode()).hexdigest()
    lines = ['"""Exact published IRS 2024 tax table; do not edit manually.',
             "",
             "Source: 2024 Instructions for Form 1040, pages 64-75",
             "(https://www.irs.gov/pub/irs-prior/i1040gi--2024.pdf). Built by",
             "scripts/build_tax_table_2024.py.",
             '"""',
             'SOURCE = "https://www.irs.gov/pub/irs-prior/i1040gi--2024.pdf"',
             f'PDF_SHA256 = "{digest}"',
             f'TABLE_SHA256 = "{sha}"',
             "TABLE = ("]
    lines += [f"    {row!r}," for row in table]
    lines += [")", ""]
    Path(out).write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(table)} rows, pages {pages[0]}-{pages[-1]}, sha256 {sha}")


if __name__ == "__main__":
    main(*sys.argv[1:])
