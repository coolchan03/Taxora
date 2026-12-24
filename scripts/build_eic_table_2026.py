"""Build taxora/eic_table_2026.py from official 2026 Publication 1040.

Usage (the PDF is fetched by scripts/acquire_2026_references.py, never committed):
    python scripts/build_eic_table_2026.py [p1040--2026.pdf]

The 2026 Form 1040 instructions (i1040gi) were not posted as of December 2026, so
the 2026 EIC Table comes from the official 2026 Publication 1040 ("Tax and Earned
Income Credit Tables", pages 16-27). Uses PyMuPDF word positions (no poppler
needed). The script refuses a PDF whose SHA-256 differs from the pinned 2026
manifest, parses every "At least / But less than" row of the 2026 EIC Table,
checks the rows are contiguous from $1 to the last completed phase-out, resolves
each footnote cell (*, **, ***) from the footnote text, and writes the module with
a digest of the table.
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
TOKEN = re.compile(r"^(\d{1,3}(?:,\d{3})*|\*{1,3})$")
NOTE = re.compile(r"at least \$([\d,]+) but less than \$([\d,]+), and you have (no|one|two|three) "
                  r"qualifying child(?:ren)? who ha(?:s|ve)(?: a)? valid SSNs?,? your credit is \$(\d+)\.")
KIDS = {"no": 0, "one": 1, "two": 2, "three": 3}


def n(text):
    return int(text.replace(",", ""))


def pinned_sha():
    data = json.loads(MANIFEST.read_text())
    entry = next(f for f in data["files"] if f["file"] == "p1040--2026.pdf")
    return entry["sha256"]


def parse(pdf):
    import pymupdf
    doc = pymupdf.open(pdf)
    rows, notes_text = [], []
    pages = []
    for page_index in range(15, 27):
        page = doc[page_index]
        text = page.get_text()
        flat_page = " ".join(text.split())
        if "Earned Income Credit (EIC) Table" not in flat_page and "If the amount you are looking up" not in flat_page:
            continue
        pages.append(page_index + 1)
        notes_text.append(text)
        lines = {}
        for x0, y0, x1, y1, word, *_ in page.get_text("words"):
            lines.setdefault(round(y0 * 2) / 2, []).append((x0, word))
        for y in sorted(lines):
            tokens = [w for _, w in sorted(lines[y]) if TOKEN.match(w)]
            if len(tokens) == 20:
                for half in (tokens[:10], tokens[10:]):
                    if half[0][0].isdigit() and half[1][0].isdigit():
                        rows.append(tuple(half))
            elif len(tokens) == 10 and tokens[0][0].isdigit() and tokens[1][0].isdigit():
                rows.append(tuple(tokens))
    if pages != list(range(16, 28)):
        raise SystemExit(f"2026 EIC Table pages are not 16-27: {pages}")
    unique = {}
    for row in rows:
        unique[(n(row[0]), n(row[1]))] = row
    rows = [unique[key] for key in sorted(unique)]
    flat = re.sub(r"\s+", " ", " ".join(notes_text))
    notes = [(n(a), n(b), KIDS[k], int(c)) for a, b, k, c in NOTE.findall(flat)]
    cursor, table, footnotes = 1, [], []
    for r in rows:
        lo, hi = n(r[0]), n(r[1])
        if lo != cursor or hi != (50 if lo == 1 else lo + 50):
            raise SystemExit(f"EIC table rows not contiguous at {lo}")
        cursor = hi
        cells = []
        for col, cell in enumerate(r[2:]):
            if cell.startswith("*"):
                kids = col % 4
                match = [x for x in notes if x[0] == lo and x[2] == kids]
                if len(match) != 1:
                    raise SystemExit(f"Unmatched EIC footnote {cell} at {lo} column {col}")
                _, cutoff, _, credit = match[0]
                footnotes.append((lo, col, cutoff, credit))
                cells.append(credit)
            else:
                cells.append(n(cell))
        table.append((lo, hi, *cells))
    if len(footnotes) != len(notes):
        raise SystemExit("Some EIC footnotes had no starred cell.")
    return tuple(table), tuple(sorted(footnotes))


def main(argv):
    pdf = Path(argv[0]) if argv else ROOT / "references" / "federal" / "irs" / "2026" / "p1040--2026.pdf"
    out = ROOT / "taxora" / "eic_table_2026.py"
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    expected = pinned_sha()
    if digest != expected:
        raise SystemExit(f"p1040--2026.pdf SHA-256 {digest} is not the pinned revision.")
    table, footnotes = parse(pdf)
    sha = hashlib.sha256(json.dumps([table, footnotes], separators=(",", ":")).encode()).hexdigest()
    lines = ['"""Exact 2026 Earned Income Credit (EIC) Table; generated, do not edit manually.',
             "",
             "Source: Publication 1040 (2026), Tax and Earned Income Credit Tables, pages 16-27",
             "(https://www.irs.gov/pub/irs-pdf/p1040.pdf). Built by",
             "scripts/build_eic_table_2026.py. Row: (at least, but less than, then the credit in whole dollars",
             "for single/HOH/QSS/MFS with 0, 1, 2, 3+ children, then MFJ with 0, 1, 2, 3+ children).",
             "FOOTNOTES rows: (row at least, column 0-7, amount at or above which no credit, credit below it).",
             '"""',
             'SOURCE = "https://www.irs.gov/pub/irs-pdf/p1040.pdf"',
             f'PDF_SHA256 = "{digest}"',
             f'TABLE_SHA256 = "{sha}"',
             "TABLE = ("]
    lines += [f"    {row!r}," for row in table]
    lines += [")", "FOOTNOTES = ("]
    lines += [f"    {row!r}," for row in footnotes]
    lines += [")", ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(table)} rows, {len(footnotes)} footnotes, sha256 {sha}")


if __name__ == "__main__":
    main(sys.argv[1:])
