"""Second, independent check of the 2010-2023 year values against each year's own IRS PDFs.

Usage: python scripts/verify_prior_years_pdftotext.py DIR [YEAR ...]
DIR holds i1040gi--YEAR.pdf, f1040--YEAR.pdf and f1040sse--YEAR.pdf from https://www.irs.gov/pub/irs-prior/ (never
committed); each must match its SHA-256 in data/irs-2018-2023-pdf-sha256.json or
data/irs-2010-2017-pdf-sha256.json. The 2018-2023 Tax Tables in taxora/prior_years/table_YYYY.py were built
with PyMuPDF (scripts/build_prior_tax_tables.py); this script reads the same PDFs with poppler's pdftotext, a
different text extractor (the 2010-2017 tables were built with pdftotext and checked against the Tax Rate
Schedules by scripts/build_early_tax_tables.py), and compares:

- every Tax Table row it can read (the two smallest rows, $5-$15 and $15-$25, are split across
  lines in the PDF and are checked by the year's unit tests instead);
- the Tax Computation Worksheet sections A-D (income over, rate, subtraction);
- the Qualified Dividends and Capital Gain Tax Worksheet lines 6 and 13 amounts;
- the standard deductions printed in the Form 1040 margin;
- the exemption amount (2010-2017; with the Deduction for Exemptions Worksheet thresholds for 2013-2017)
  and the Schedule SE line 10 social security rate;
- the Schedule SE amounts (f1040sse--YEAR.pdf): the social security wage base (line 8a text), the
  optional methods maximum (line 15 text) and the farm and nonfarm optional method tests.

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
    out = {}
    for span in ("2010-2017", "2018-2023"):
        out.update({f["file"]: f["sha256"] for f in json.loads((ROOT / f"data/irs-{span}-pdf-sha256.json").read_text())["files"]})
    return out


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
            # A block heading (such as "1,000" or "2,000") can sit inside a row's text line: walk the numbers and
            # skip any one that does not start a whole row.
            found, k = [], 0
            while k + 6 <= len(nums):
                r = tuple(nums[k:k + 6])
                if r[0] < r[1] <= 100000 and r[1] - r[0] in (5, 10, 25, 50) and max(r[2:]) <= r[1]:
                    found.append(r)
                    k += 6
                else:
                    k += 1
            for r in found:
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
        # A row can wrap onto a second line (2013 and earlier), so the match runs across lines up to the next "×".
        rows = re.findall(r"(?:At least|Over)\s+\$([\d,.]*\d)[^×]*?×\s*([\d.]+)%.*?" + MONEY, part, re.S)
        # The 2018 worksheet prints "Over $500.000" in Section A; a period before three final digits is read
        # as a thousands separator.
        out[status] = tuple((int(_n(re.sub(r"\.(?=\d{3}$)", ",", a))), Decimal(b), _n(c)) for a, b, c in rows)
    return out


def qdcgt(text):
    zero = re.search(r"\$([\d,]+) if single or married filing separately,\s*\$([\d,]+) if married filing "
                     r"jointly or qualifying[^,]*,[^\$]*\$([\d,]+) if head of household", text, re.S)
    fifteen = re.search(r"\$([\d,]+) if single,\s*\$([\d,]+) if married filing separately,[^\$]*\$([\d,]+) if "
                        r"married filing jointly or qualifying[^,]*,[^\$]*\$([\d,]+) if head of household", text, re.S)
    if not zero:
        raise SystemExit("QDCGT worksheet amounts not found")
    z = [_n(x) for x in zero.groups()]
    out = {"zero_top": {"single": z[0], "mfs": z[0], "mfj": z[1], "qss": z[1], "hoh": z[2]}, "fifteen_top": None}
    if fifteen:                                 # 2013 on; 2010-2012 have no 20% amount
        f = [_n(x) for x in fifteen.groups()]
        out["fifteen_top"] = {"single": f[0], "mfs": f[1], "mfj": f[2], "qss": f[2], "hoh": f[3]}
    return out


def standard_deduction(form_text):
    i = form_text.find("Deduction for")
    if i < 0:                                   # 2016 and 2017: "Standard Deduction ... All others:"
        i = form_text.find("All others:")
    amounts = re.findall(r"^\s*\$([\d,]+)\s", form_text[i:i + 3000], re.M)[:3]
    if len(amounts) != 3:
        raise SystemExit("Form 1040 standard deduction margin not found")
    a = [_n(x) for x in amounts]
    return {"single": a[0], "mfs": a[0], "mfj": a[1], "qss": a[1], "hoh": a[2]}


def schedule_se(text):
    def one(pattern):
        m = re.search(pattern, text, re.S)
        if not m:
            raise SystemExit(f"Schedule SE text not found: {pattern}")
        return _n(m.group(1))
    return {"wage_base": one(r"If \$([\d,]+) or more, skip lines?\s+8b"),
            "optional_max": one(r"two-thirds \(2/3\) of gross farm income\d? \(not less than zero\) or \$([\d,]+)"),
            "farm_gross_limit": one(r"gross farm income\d? (?:wasn.t|was not) more\s+than\s+\$([\d,]+)"),
            "profit_limit": one(r"net farm profits\d? were less than \$([\d,]+)")}


def exemptions(text):
    i = text.rfind("Deduction for Exemptions Worksheet")
    block = text[i:i + 4000]
    amount = re.search(r"Multiply \$([\d,]+) by the total number of exemptions", block)
    t = {k: re.search(pat + r"\s*\$([\d,]+)", block, re.S)
         for k, pat in (("single", r"Single\s*—"), ("mfj", r"widow\(er\)—"), ("mfs", r"Married filing separately—"),
                        ("hoh", r"Head of household—"))}
    if not amount or not all(t.values()):
        raise SystemExit("Deduction for Exemptions Worksheet not found")
    th = {k: _n(m.group(1)) for k, m in t.items()}
    th["qss"] = th["mfj"]
    return {"amount": _n(amount.group(1)), "threshold": th}


def schedule_a_d(sa_text, sd_instructions):
    """Schedule A line 3 rate and line 5e limits; Schedule D Tax Worksheet lines 15, 19 (2018: 18b) and 26."""
    flat = re.sub(r"\s+", " ", sa_text)
    out = {"medical_rate": Decimal(re.search(r"Multiply line 2 by ([\d.]+)%", flat).group(1)) / 100}
    m = re.search(r"smaller of line 5d or \$([\d,]+) \(\$([\d,]+) if married filing separately\)", flat)
    out["salt_cap"], out["salt_cap_mfs"] = _n(m.group(1)), _n(m.group(2))
    out["mortgage_insurance"] = "Mortgage insurance premiums" in flat
    t = sd_instructions[sd_instructions.index("Schedule D Tax Worksheet                "):]
    t = t[:16000]

    def amounts(n, ahead):
        m = re.search(r"\n\s*%s\.\s+Enter(.*?)\n\s*%s\." % (n, ahead), t, re.S)
        return [_n(x) for x in re.findall(r"\$([\d,]+)", m.group(1))]
    z = amounts(15, 16)
    out["zero_top"] = {"single": z[0], "mfs": z[0], "mfj": z[1], "qss": z[1], "hoh": z[2]}
    if re.search(r"\n\s*18a\.", t):              # 2018: 18b is "smaller of line 1 or $X ($Y if MFJ or QW)"
        b = [_n(x) for x in re.findall(r"smaller of line 1 or \$([\d,]+)\s*\(\$([\d,]+)", t)[0]]
        out["worksheet_bracket"] = {"single": b[0], "mfs": b[0], "hoh": b[0], "mfj": b[1], "qss": b[1]}
        f = amounts(24, 25)
    else:
        b = amounts(19, 20)
        out["worksheet_bracket"] = {"single": b[0], "mfs": b[0], "mfj": b[1], "qss": b[1], "hoh": b[2]}
        f = amounts(26, 27)
    out["fifteen_top"] = {"single": f[0], "mfs": f[1], "mfj": f[2], "qss": f[2], "hoh": f[3]}
    return out


def form6251(form_text, instructions_raw):
    """Form 6251 lines 7/18/39 bracket and subtraction, Part III lines 19 and 25, and the
    i6251 Exemption Worksheet lines 1 and 3 and line 4 married filing separately amounts."""
    out = {}
    br = set(re.findall(r"\$([\d,]+) or less \(\$([\d,]+) or less if married filing separately\), multiply line "
                        r"(?:6|17|12) by 26% \(0\.26\)\. Otherwise, multiply line (?:6|17|12) by 28% \(0\.28\) and "
                        r"subtract \$([\d,]+) \(\$([\d,]+) if married filing separately\)", re.sub(r"\s+", " ", form_text)))
    if len(br) != 1:
        raise SystemExit(f"Form 6251 brackets read {br}")
    b = [_n(x) for x in br.pop()]
    out["bracket"] = {"single": b[0], "hoh": b[0], "mfj": b[0], "qss": b[0], "mfs": b[1]}
    out["subtract"] = {"single": b[2], "hoh": b[2], "mfj": b[2], "qss": b[2], "mfs": b[3]}
    i = re.sub(r"\s+", " ", instructions_raw)
    w = i[i.index("Exemption Worksheet—"):]

    def three(start, end):
        m = re.search(start + r"(.*?)" + end, w)
        return [_n(x) for x in re.findall(r"\$([\d,]+)", m.group(1))]
    e1, e3 = three(r"1\. Enter", r"2\. Enter"), three(r"3\. Enter", r"4\. Subtract")
    out["exemption"] = {"single": e1[0], "hoh": e1[0], "mfj": e1[1], "qss": e1[1], "mfs": e1[2]}
    out["phase_start"] = {"single": e3[0], "hoh": e3[0], "mfj": e3[1], "qss": e3[1], "mfs": e3[2]}
    if not re.search(r"5\. Multiply line 4 by 25%", w):
        raise SystemExit("Exemption Worksheet line 5 is not 25%")
    m = re.search(r"separately and line 4 is more than \$([\d,]+), you must include an additional amount on line 4\. "
                  r"If line 4 is \$[\d,]+ or more, include an additional \$([\d,]+)\. Otherwise, include 25% of", i)
    out["mfs_extra_start"], out["mfs_extra_cap"] = _n(m.group(1)), _n(m.group(2))
    t = form_text

    def block(num, nxt):
        m = re.search(r"\n\s*%d\s+Enter:?(.*?)\n\s*%d\s" % (num, nxt), t, re.S)
        return {who.strip(): _n(amt) for amt, who in re.findall(r"\$([\d,]+) if ([a-z ()]+?)(?:,|;|\.| or\n|\n|$)",
                                                                  m.group(1))}
    p19, p25 = block(19, 20), block(25, 26)
    joint = [k for k in p19 if k.startswith("married filing jointly")][0]
    out["zero_top"] = {"single": p19["single or married filing separately"], "mfs": p19["single or married filing separately"],
                       "mfj": p19[joint], "qss": p19[joint], "hoh": p19["head of household"]}
    out["fifteen_top"] = {"single": p25["single"], "mfs": p25["married filing separately"], "mfj": p25[joint],
                          "qss": p25[joint], "hoh": p25["head of household"]}
    return out


def check(directory, year):
    pins = _pins()
    texts = {}
    for name in (f"i1040gi--{year}.pdf", f"f1040--{year}.pdf", f"f1040sse--{year}.pdf"):
        pdf = Path(directory) / name
        if hashlib.sha256(pdf.read_bytes()).hexdigest() != pins[name]:
            raise SystemExit(f"{name} does not match its pinned SHA-256")
        texts[name.split("--")[0]] = _text(pdf)
    data = importlib.import_module(f"taxora.prior_years.y{year}").DATA
    table = importlib.import_module(f"taxora.prior_years.table_{year}").TABLE
    problems = []
    rows = table_rows(texts["i1040gi"], year)
    have = {r[0]: tuple(r) for r in table}
    unread = sorted(k for k in have if k not in rows)
    problems += [f"table row {k}: {have[k]} vs {rows[k]}" for k in have if k in rows and rows[k] != have[k]]
    problems += [f"extra row {k}" for k in rows if k not in have]
    if unread not in ([], [5, 15], [0, 5], [0, 5, 15]):
        problems.append(f"unread table rows {unread[:10]}")
    comp = computation(texts["i1040gi"], year)
    for status, rows_ in comp.items():
        mine = tuple((int(o), Decimal(str(r)), Decimal(s)) for o, r, s in data["computation"][status])
        if rows_ != mine:
            problems.append(f"computation {status}: {mine} vs {rows_}")
    for key, by in qdcgt(texts["i1040gi"]).items():
        if by is None or data[key] is None:
            if by != data[key]:
                problems.append(f"{key}: {data[key]} vs {by}")
            continue
        for status, v in by.items():
            if data[key][status] != v:
                problems.append(f"{key} {status}: {data[key][status]} vs {v}")
    rate = Decimal(data["se"].get("ss_rate", "0.124")) * 100
    if not re.search(r"Multiply the smaller of line 6 or line 9 by " + re.escape(f"{rate.normalize()}%"), texts["f1040sse"]):
        problems.append(f"Schedule SE line 10 rate {rate}% not found")
    for key, v in schedule_se(texts["f1040sse"]).items():
        if data["se"][key] != v:
            problems.append(f"Schedule SE {key}: {data['se'][key]} vs {v}")
    if data.get("exemptions") and data["exemptions"]["threshold"] is None:
        m = re.search(r"Exemptions\. Multiply \$([\d,]+) by the number on line 6d", texts["f1040"])
        if not m or _n(m.group(1)) != data["exemptions"]["amount"]:
            problems.append(f"exemption amount {data['exemptions']['amount']} vs {m and m.group(1)}")
    elif data.get("exemptions"):
        ex = data["exemptions"]
        found = exemptions(texts["i1040gi"])
        if found["amount"] != ex["amount"]:
            problems.append(f"exemption amount: {ex['amount']} vs {found['amount']}")
        for status, v in found["threshold"].items():
            if ex["threshold"][status] != v:
                problems.append(f"exemption threshold {status}: {ex['threshold'][status]} vs {v}")
    try:
        printed = standard_deduction(texts["f1040"])
    except SystemExit:      # 2010 prints no amounts in the Form 1040 margin: use the i1040gi worksheet line 1
        m = re.search(r"separately—\$([\d,]+)\s.*?widow\(er\)—\$([\d,]+)\s.*?Head of household—\$([\d,]+)",
                      texts["i1040gi"][texts["i1040gi"].rfind("Standard Deduction Worksheet"):], re.S)
        printed = {"single": _n(m.group(1)), "mfs": _n(m.group(1)), "mfj": _n(m.group(2)), "qss": _n(m.group(2)),
                   "hoh": _n(m.group(3))}
    for status, v in printed.items():
        if data["deduction"]["basic"][status] != v:
            problems.append(f"standard deduction {status}: {data['deduction']['basic'][status]} vs {v}")
    if data.get("schedule_a"):
        extra = {}
        for name in (f"f1040sa--{year}.pdf", f"i1040sd--{year}.pdf"):
            pdf = Path(directory) / name
            if hashlib.sha256(pdf.read_bytes()).hexdigest() != pins[name]:
                raise SystemExit(f"{name} does not match its pinned SHA-256")
            extra[name.split("--")[0]] = _text(pdf)
        found = schedule_a_d(extra["f1040sa"], extra["i1040sd"])
        for key in ("medical_rate", "salt_cap", "salt_cap_mfs", "mortgage_insurance"):
            if data["schedule_a"][key] != found[key]:
                problems.append(f"Schedule A {key}: {data['schedule_a'][key]} vs {found[key]}")
        for key, where in (("zero_top", data), ("fifteen_top", data),
                           ("worksheet_bracket", data["schedule_d"])):
            for status, v in found[key].items():
                if where[key][status] != v:
                    problems.append(f"Schedule D worksheet {key} {status}: {where[key][status]} vs {v}")
    if data.get("schedule_e"):
        pdf = Path(directory) / f"f1040se--{year}.pdf"
        if hashlib.sha256(pdf.read_bytes()).hexdigest() != pins[pdf.name]:
            raise SystemExit(f"{pdf.name} does not match its pinned SHA-256")
        m = re.search(r"41 Total income or \(loss\)\. Combine lines 26, 32, 37, 39, and 40\. Enter the result here and on "
                      r"Schedule 1 \(Form 1040(?: or 1040-SR)?\), line (\d+)", re.sub(r"\s+", " ", _text(pdf)))
        if not m or data["schedule_e"]["to"] != (1, m.group(1)):
            problems.append(f"Schedule E line 41 goes to {m and m.group(1)}, not {data['schedule_e']['to']}")
    if data.get("amt"):
        for name in (f"f6251--{year}.pdf", f"i6251--{year}.pdf"):
            pdf = Path(directory) / name
            if hashlib.sha256(pdf.read_bytes()).hexdigest() != pins[name]:
                raise SystemExit(f"{name} does not match its pinned SHA-256")
        found = form6251(_text(Path(directory) / f"f6251--{year}.pdf"),
                         subprocess.run(["pdftotext", str(Path(directory) / f"i6251--{year}.pdf"), "-"],
                                        capture_output=True, text=True, check=True).stdout)
        for key, v in found.items():
            mine = data[key] if key in ("zero_top", "fifteen_top") else data["amt"][key]
            if mine != v:
                problems.append(f"Form 6251 {key}: {mine} vs {v}")
    print(f"{year}: {len(rows)} of {len(table)} table rows read and equal; computation, QDCGT, standard "
          f"deduction, Schedule SE{', Schedules A, D, E, Form 6251' if data.get('schedule_a') else ''} {'match' if not problems else 'DIFFER'}" + "".join(f"\n  {p}" for p in problems))
    return not problems


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    years = [int(y) for y in argv[1:]] or [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023]
    ok = all([check(argv[0], y) for y in years])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
