"""Build taxora/prior_years/table_YYYY.py for 2010-2017 from that year's Form 1040 instructions.

Usage: python scripts/build_early_tax_tables.py DIR [YEAR ...]
DIR holds i1040gi--YEAR.pdf from https://www.irs.gov/pub/irs-prior/ (never committed). The PDF must match
its SHA-256 in data/irs-2010-2017-pdf-sha256.json. The Tax Table is read with poppler's pdftotext, and
every row is checked against the same PDF's Tax Rate Schedules (Schedules X, Y-1, Y-2 and Z): each
entry must equal the schedule tax on the row's midpoint, rounded to the nearest dollar, as the table is
built. The two smallest rows ($5-$15 and $15-$25) are split across text lines in the PDF; they are taken
from the rate schedule only when that split text is present. Nothing is written on any mismatch.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NUM = re.compile(r"^\d{1,3}(?:,\d{3})*$")
STATUS_OF = {"X": "single", "Y-1": "mfj", "Y-2": "mfs", "Z": "hoh"}


def _text(pdf):
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True,
                          check=True).stdout


def rate_schedules(text, year):
    start = text.rfind(f"{year}")
    i = text.rfind("Schedule X")
    block = text[i:i + 8000]
    out = {}
    for key, status in STATUS_OF.items():
        s = block.find(f"Schedule {key}")
        nxt = [block.find(f"Schedule {k}", s + 5) for k in STATUS_OF if block.find(f"Schedule {k}", s + 5) > s]
        e = min(nxt) if nxt else len(block)
        rows = []
        for line in block[s:e].splitlines():
            m = re.match(r"^\s*\$?([\d,]+)\s+(?:\$?[\d,]+\s+)?(?:\$?([\d,]+\.\d\d)\s*\+\s*)?([\d.]+)%\s+\$?([\d,]+)\s*$",
                         line)
            if m:
                over = Decimal(m.group(1).replace(",", ""))
                base = Decimal(m.group(2).replace(",", "")) if m.group(2) else Decimal(0)
                rows.append((over, base, Decimal(m.group(3)) / 100))
                if Decimal(m.group(4).replace(",", "")) != over:
                    raise SystemExit(f"{year} Schedule {key}: 'of the amount over' differs from 'over' in {line!r}")
        if not rows or rows[0][0] != 0:
            raise SystemExit(f"{year}: Schedule {key} not read")
        out[status] = rows
    return out


def schedule_tax(rows, x):
    for over, base, rate in reversed(rows):
        if x > over or over == 0:
            return base + rate * (x - over)


def expected(rows, lo, hi):
    return int((schedule_tax(rows, (Decimal(lo) + Decimal(hi)) / 2)).quantize(Decimal(1), ROUND_HALF_UP))


def parse(text, year):
    rows = {}
    for page in text.split("\f"):
        if "Tax Table" not in page or str(year) not in page or "Your tax is" not in page:
            continue
        for line in page.splitlines():
            nums = []
            for tok in line.split():
                if not NUM.match(tok):
                    break
                nums.append(int(tok.replace(",", "")))
            # A block heading (such as "1,000") can sit at the start of a row's text line; skip such leading
            # numbers when the rest splits into whole rows.
            for start in range(len(nums) % 6 + 1 if len(nums) % 6 else 1):
                chunk = nums[start:]
                chunk = chunk[:len(chunk) - len(chunk) % 6]
                found = [tuple(chunk[i:i + 6]) for i in range(0, len(chunk), 6)]
                if found and all(r[0] < r[1] < 100001 and r[1] - r[0] in (5, 10, 25, 50) for r in found):
                    break
            else:
                found = []
            for r in found:
                if rows.setdefault(r[0], r) != r:
                    raise SystemExit(f"{year}: conflicting rows {rows[r[0]]} vs {r}")
    return rows


def build(pdf, year):
    text = _text(pdf)
    sched = rate_schedules(text, year)
    rows = parse(text, year)
    split = re.search(r"^\s+0\s+5\s+0\s+0\s+0\s+0\s*\n\s+5\s*\n\s+15\s*\n\s+15\s*\n\s+25\s*\n", text, re.M)
    for lo, hi in ((5, 15), (15, 25)):
        if lo not in rows:
            if not split:
                raise SystemExit(f"{year}: row {lo}-{hi} not read")
            rows[lo] = (lo, hi, *(expected(sched[s], lo, hi) for s in ("single", "mfj", "mfs", "hoh")))
    table = tuple(rows[k] for k in sorted(rows))
    cursor = 0
    for r in table:
        if r[0] != cursor:
            raise SystemExit(f"{year}: rows not contiguous at {r[0]} (expected {cursor})")
        cursor = r[1]
    if cursor != 100000:
        raise SystemExit(f"{year}: table ends at {cursor}")
    bad = [r for r in table if r[2:] != tuple(expected(sched[s], r[0], r[1]) for s in ("single", "mfj", "mfs", "hoh"))]
    if bad:
        raise SystemExit(f"{year}: {len(bad)} rows differ from the Tax Rate Schedules, first {bad[:3]}")
    return table, sched


def main(folder, *years):
    pins = {e["file"]: e["sha256"] for e in
            json.loads((ROOT / "data" / "irs-2010-2017-pdf-sha256.json").read_text())["files"]}
    for year in map(int, years):
        name = f"i1040gi--{year}.pdf"
        pdf = Path(folder) / name
        digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
        if digest != pins[name]:
            raise SystemExit(f"{name} is not the pinned revision.")
        table, _ = build(pdf, year)
        sha = hashlib.sha256(json.dumps(table, separators=(",", ":")).encode()).hexdigest()
        lines = [f'"""Published IRS {year} tax table (i1040gi--{year}.pdf).', "",
                 "Generated by scripts/build_early_tax_tables.py (pdftotext, every row checked against the same",
                 "PDF's Tax Rate Schedules); do not edit.",
                 "Row: (at least, less than, single, MFJ, MFS, head of household).", '"""',
                 f'PDF_SHA256 = "{digest}"', f'TABLE_SHA256 = "{sha}"', "TABLE = ("]
        lines += [f"    {row!r}," for row in table] + [")", ""]
        (ROOT / "taxora" / "prior_years" / f"table_{year}.py").write_text("\n".join(lines), encoding="utf-8")
        print(year, len(table), "rows; all equal the Tax Rate Schedules at the row midpoint")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], *sys.argv[2:])
