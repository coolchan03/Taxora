"""Build taxora/eic_table_2025.py from the official 2025 Form 1040 instructions.

Usage (the PDF is fetched by the operator, never committed):
    curl -o i1040gi--2025.pdf https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf
    pdftotext -layout i1040gi--2025.pdf i1040gi--2025.txt
    python scripts/build_eic_table_2025.py i1040gi--2025.pdf i1040gi--2025.txt

The script refuses a PDF whose SHA-256 differs from the pinned one, parses every
"At least / But less than" row of the 2025 EIC Table (pages 49-59), checks the rows
are contiguous from $1 to the last completed phase-out, resolves each footnote cell
(*, **, ***) from the footnote text, and writes the module with a digest of the table.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

PDF_SHA256 = "482e9c487c608f1bbeaceef35bc3c0933e8b35443cfff447e4279d590468364a"
TOKEN = re.compile(r"(?<![\w.$])(\d{1,3}(?:,\d{3})*|\*{1,3})(?![\w.])")
NOTE = re.compile(r"(\*{1,3})\s+If the amount you are looking up from the worksheet is at least \$([\d,]+) but less "
                  r"than \$([\d,]+), and you have (no|one|two|three) qualifying child(?:ren)? who ha(?:s|ve)(?: a)? valid "
                  r"SSNs?, your credit is \$(\d+)\.")
KIDS = {"no": 0, "one": 1, "two": 2, "three": 3}


def n(text):
    return int(text.replace(",", ""))


def parse(text):
    start = text.index("2025 Earned Income Credit (EIC) Table")
    end = text.index("$68,675 or more", start)
    end = text.index("\n", text.index("the credit.", end))
    block = text[start:end]
    rows = []
    for line in block.splitlines():
        t = TOKEN.findall(line)
        if len(t) in (10, 20) and t[0][0].isdigit() and t[1][0].isdigit():
            rows.extend(tuple(t[i:i + 10]) for i in range(0, len(t), 10))
    rows.sort(key=lambda r: n(r[0]))
    flat = re.sub(r"\s+", " ", block)
    notes = [(len(s), n(a), n(b), KIDS[k], int(c)) for s, a, b, k, c in NOTE.findall(flat)]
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
                match = [x for x in notes if x[0] == len(cell) and x[1] == lo and x[3] == kids]
                if len(match) != 1:
                    raise SystemExit(f"Unmatched EIC footnote {cell} at {lo} column {col}")
                _, _, cutoff, _, credit = match[0]
                footnotes.append((lo, col, cutoff, credit))
                cells.append(credit)
            else:
                cells.append(n(cell))
        table.append((lo, hi, *cells))
    if len(footnotes) != len(notes):
        raise SystemExit("Some EIC footnotes had no starred cell.")
    return tuple(table), tuple(sorted(footnotes))


def main(pdf, txt, out="taxora/eic_table_2025.py"):
    digest = hashlib.sha256(Path(pdf).read_bytes()).hexdigest()
    if digest != PDF_SHA256:
        raise SystemExit(f"i1040gi--2025.pdf SHA-256 {digest} is not the pinned revision.")
    table, footnotes = parse(Path(txt).read_text(encoding="utf-8"))
    sha = hashlib.sha256(json.dumps([table, footnotes], separators=(",", ":")).encode()).hexdigest()
    lines = ['"""Exact 2025 Earned Income Credit (EIC) Table; generated, do not edit manually.',
             "",
             "Source: 2025 Instructions for Form 1040, pages 49-59",
             "(https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf). Built by",
             "scripts/build_eic_table_2025.py. Row: (at least, but less than, then the credit in whole dollars",
             "for single/HOH/QSS/MFS with 0, 1, 2, 3+ children, then MFJ with 0, 1, 2, 3+ children).",
             "FOOTNOTES rows: (row at least, column 0-7, amount at or above which no credit, credit below it).",
             '"""',
             f'SOURCE = "https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf"',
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
