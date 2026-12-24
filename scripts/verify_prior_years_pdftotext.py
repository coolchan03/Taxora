"""Second, independent check of the 2018-2023 year values against each year's own IRS PDFs.

Usage: python scripts/verify_prior_years_pdftotext.py DIR [YEAR ...]
DIR holds i1040gi--YEAR.pdf and f1040--YEAR.pdf from https://www.irs.gov/pub/irs-prior/ (never
committed); each must match its SHA-256 in data/irs-2018-2023-pdf-sha256.json. The Tax Tables in
taxora/prior_years/table_YYYY.py were built with PyMuPDF (scripts/build_prior_tax_tables.py); this
script reads the same PDFs with poppler's pdftotext, a different text extractor, and compares:

- every Tax Table row it can read (the two smallest rows, $5-$15 and $15-$25, are split across
  lines in the PDF and are checked by the year's unit tests instead);
- the Tax Computation Worksheet sections A-D (income over, rate, subtraction);
- the Qualified Dividends and Capital Gain Tax Worksheet lines 6 and 13 amounts;
- the standard deductions printed in the Form 1040 margin.

Prints one line per year and exits 1 on any mismatch. Needs pdftotext (poppler-utils).
"""
from __future__ import annotations

import hashlib
import importlib
import json
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

NUM = re.compile(r"^\d{1,3}(?:,\d{3})*$")
MONEY = r"\$\s?([\d,]+(?:\.\d\d)?)"


def _n(s):
    return Decimal(s.replace(",", ""))


def _text(pdf):
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True,
                          check=True).stdout


def _pins():
    files = json.loads((ROOT / "data/irs-2018-2023-pdf-sha256.json").read_text())["files"]
    return {f["file"]: f["sha256"] for f in files}


def table_rows(text, year):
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
            nums = nums[:len(nums) - len(nums) % 6]
            for i in range(0, len(nums), 6):
                r = tuple(nums[i:i + 6])
                if r[0] < r[1]:
                    rows[r[0]] = r
    return rows


def computation(text, year):
    start = text.rfind(f"{year} Tax Computation Worksheet")
    if start < 0:
        raise SystemExit(f"{year}: Tax Computation Worksheet not found")
    block = text[start:start + 12000]
    out = {}
    for status, letter in (("single", "A"), ("mfj", "B"), ("mfs", "C"), ("hoh", "D")):
        s = block.find(f"Section {letter}")
        e = block.find(f"Section {chr(ord(letter) + 1)}", s + 1)
        part = block[s:e if e > 0 else None]
        rows = re.findall(r"(?:At least|Over)\s+\$([\d,.]*\d).*?×\s*(\d+)%.*?" + MONEY, part)
        # The 2018 worksheet prints "Over $500.000" in Section A; a period before three final digits is read
        # as a thousands separator.
        out[status] = tuple((int(_n(re.sub(r"\.(?=\d{3}$)", ",", a))), int(b), _n(c)) for a, b, c in rows)
    return out


def qdcgt(text):
    zero = re.search(r"\$([\d,]+) if single or married filing separately,\s*\$([\d,]+) if married filing "
                     r"jointly or qualifying[^,]*,[^\$]*\$([\d,]+) if head of household", text, re.S)
    fifteen = re.search(r"\$([\d,]+) if single,\s*\$([\d,]+) if married filing separately,[^\$]*\$([\d,]+) if "
                        r"married filing jointly or qualifying[^,]*,[^\$]*\$([\d,]+) if head of household", text, re.S)
    if not zero or not fifteen:
        raise SystemExit("QDCGT worksheet amounts not found")
    z = [_n(x) for x in zero.groups()]
    f = [_n(x) for x in fifteen.groups()]
    return {"zero_top": {"single": z[0], "mfs": z[0], "mfj": z[1], "qss": z[1], "hoh": z[2]},
            "fifteen_top": {"single": f[0], "mfs": f[1], "mfj": f[2], "qss": f[2], "hoh": f[3]}}


def standard_deduction(form_text):
    i = form_text.find("Deduction for")
    amounts = re.findall(r"^\s*\$([\d,]+)\s", form_text[i:i + 3000], re.M)[:3]
    if len(amounts) != 3:
        raise SystemExit("Form 1040 standard deduction margin not found")
    a = [_n(x) for x in amounts]
    return {"single": a[0], "mfs": a[0], "mfj": a[1], "qss": a[1], "hoh": a[2]}


def check(directory, year):
    pins = _pins()
    texts = {}
    for name in (f"i1040gi--{year}.pdf", f"f1040--{year}.pdf"):
        pdf = Path(directory) / name
        if hashlib.sha256(pdf.read_bytes()).hexdigest() != pins[name]:
            raise SystemExit(f"{name} does not match its pinned SHA-256")
        texts[name[0]] = _text(pdf)
    data = importlib.import_module(f"taxora.prior_years.y{year}").DATA
    table = importlib.import_module(f"taxora.prior_years.table_{year}").TABLE
    problems = []
    rows = table_rows(texts["i"], year)
    have = {r[0]: tuple(r) for r in table}
    unread = sorted(k for k in have if k not in rows)
    problems += [f"table row {k}: {have[k]} vs {rows[k]}" for k in have if k in rows and rows[k] != have[k]]
    problems += [f"extra row {k}" for k in rows if k not in have]
    if unread not in ([5, 15], [0, 5], [0, 5, 15]):
        problems.append(f"unread table rows {unread[:10]}")
    comp = computation(texts["i"], year)
    for status, rows_ in comp.items():
        mine = tuple((int(o), int(r), Decimal(s)) for o, r, s in data["computation"][status])
        if rows_ != mine:
            problems.append(f"computation {status}: {mine} vs {rows_}")
    for key, by in qdcgt(texts["i"]).items():
        for status, v in by.items():
            if data[key][status] != v:
                problems.append(f"{key} {status}: {data[key][status]} vs {v}")
    for status, v in standard_deduction(texts["f"]).items():
        if data["deduction"]["basic"][status] != v:
            problems.append(f"standard deduction {status}: {data['deduction']['basic'][status]} vs {v}")
    print(f"{year}: {len(rows)} of {len(table)} table rows read and equal; computation, QDCGT and standard "
          f"deduction {'match' if not problems else 'DIFFER'}" + "".join(f"\n  {p}" for p in problems))
    return not problems


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    years = [int(y) for y in argv[1:]] or [2018, 2019, 2020, 2021, 2022, 2023]
    ok = all([check(argv[0], y) for y in years])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
