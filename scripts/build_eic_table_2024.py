"""Build taxora/eic_table_2024.py from the official 2024 Form 1040 instructions.

Usage (the PDF is fetched by the operator, never committed):
    curl -o i1040gi--2024.pdf https://www.irs.gov/pub/irs-prior/i1040gi--2024.pdf
    python scripts/build_eic_table_2024.py i1040gi--2024.pdf

Uses PyMuPDF word positions (no poppler needed). The script refuses a PDF whose
SHA-256 differs from the pinned one, parses every "At least / But less than" row
of the 2024 EIC Table (pages 46-56), checks the rows are contiguous from $1 to the
last completed phase-out, resolves each footnote cell (*, **, ***) from the
footnote text, and writes the module with a digest of the table.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

PDF_SHA256 = "0ae53ed5020d69e6571d40cd7955b7735f44a28df483626d128628d2810e93d4"
TOKEN = re.compile(r"^(\d{1,3}(?:,\d{3})*|\*{1,3})$")
NOTE = re.compile(r"at least \$([\d,]+) but less than \$([\d,]+), and you have (no|one|two|three) "
                  r"qualifying child(?:ren)? who ha(?:s|ve)(?: a)? valid SSNs?,? your credit is \$(\d+)\.")
KIDS = {"no": 0, "one": 1, "two": 2, "three": 3}


def n(text):
    return int(text.replace(",", ""))


def parse(pdf):
    import pymupdf
    doc = pymupdf.open(pdf)
    rows, notes_text = [], []
    for page_index in range(doc.page_count):
        page = doc[page_index]
        text = page.get_text()
        if page_index < 40 or "Earned Income Credit (EIC) Table" not in text:
            continue
        notes_text.append(text)
        lines = {}
        for x0, y0, x1, y1, word, *_ in page.get_text("words"):
            lines.setdefault(round(y0 * 2) / 2, []).append((x0, word))
        for y in sorted(lines):
            tokens = [w for _, w in sorted(lines[y]) if TOKEN.match(w)]
            # A page has two side-by-side tables: 20 tokens are two full rows
            # (range + 8 credit columns each); 10 tokens are one full row.
            if len(tokens) == 20:
                for half in (tokens[:10], tokens[10:]):
                    if half[0][0].isdigit() and half[1][0].isdigit():
                        rows.append(tuple(half))
            elif len(tokens) == 10 and tokens[0][0].isdigit() and tokens[1][0].isdigit():
                rows.append(tuple(tokens))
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


def main(pdf, out="taxora/eic_table_2024.py"):
    digest = hashlib.sha256(Path(pdf).read_bytes()).hexdigest()
    if digest != PDF_SHA256:
        raise SystemExit(f"i1040gi--2024.pdf SHA-256 {digest} is not the pinned revision.")
    table, footnotes = parse(pdf)
    sha = hashlib.sha256(json.dumps([table, footnotes], separators=(",", ":")).encode()).hexdigest()
    lines = ['"""Exact 2024 Earned Income Credit (EIC) Table; generated, do not edit manually.',
             "",
             "Source: 2024 Instructions for Form 1040, pages 46-56",
             "(https://www.irs.gov/pub/irs-prior/i1040gi--2024.pdf). Built by",
             "scripts/build_eic_table_2024.py. Row: (at least, but less than, then the credit in whole dollars",
             "for single/HOH/QSS/MFS with 0, 1, 2, 3+ children, then MFJ with 0, 1, 2, 3+ children).",
             "FOOTNOTES rows: (row at least, column 0-7, amount at or above which no credit, credit below it).",
             '"""',
             'SOURCE = "https://www.irs.gov/pub/irs-prior/i1040gi--2024.pdf"',
             f'PDF_SHA256 = "{digest}"',
             f'TABLE_SHA256 = "{sha}"',
             "TABLE = ("]
    lines += [f"    {row!r}," for row in table]
    lines += [")", "FOOTNOTES = ("]
    lines += [f"    {row!r}," for row in footnotes]
    lines += [")", ""]
    Path(out).write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(table)} rows, {len(footnotes)} footnotes, sha256 {sha}")


if __name__ == "__main__":
    main(*sys.argv[1:])
