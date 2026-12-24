#!/usr/bin/env python3
"""Read the printed captions of the 2018-2024 entry lines into data/prior_year_captions.json.

Usage: python3 scripts/build_prior_captions.py <folder with the pinned IRS PDFs> [YEAR ...]
With years, only those years are read and the other years in the file are kept.

Needs poppler's pdftotext. Every PDF must match data/irs-2018-2023-pdf-sha256.json or data/irs-2024-pdf-sha256.json. A line whose caption cannot be read
stops the run: it is then typed from the PDF into TYPED below, never guessed.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from taxora.prior_years import engine, screens  # noqa: E402

OUT = ROOT / "data" / "prior_year_captions.json"
MARGIN = {"1040": 85}   # points of side notes left of the line numbers
START = re.compile(r"^[ )]{0,20}(\d{1,2}[a-z]?(?=\s+[A-Z0-9])|[a-z](?=\s*[A-Z0-9]))\s*(\S.*)$")
LEADERS = re.compile(r"(\s\.)+(?=\s|$)|\s?▶|(?<=\s)[(](?=\s)|\s[)](?=\s|$)")

# Typed from the PDFs: two columns, check boxes or wrapped side notes keep the words apart.
_PART_II = {"9": "Car and truck expenses (see instructions)", "10": "Commissions and fees", "11": "Contract labor (see instructions)",
            "13": "Depreciation and section 179 expense deduction (not included in Part III) (see instructions)",
            "14": "Employee benefit programs (other than on line 19)", "15": "Insurance (other than health)",
            "16a": "Interest (see instructions): Mortgage (paid to banks, etc.)", "16b": "Interest (see instructions): Other",
            "17": "Legal and professional services", "18": "Office expense (see instructions)",
            "19": "Pension and profit-sharing plans", "20a": "Rent or lease (see instructions): Vehicles, machinery, and equipment",
            "20b": "Rent or lease (see instructions): Other business property", "21": "Repairs and maintenance",
            "22": "Supplies (not included in Part III)", "23": "Taxes and licenses", "24a": "Travel",
            "24b": "Deductible meals (see instructions)", "25": "Utilities", "26": "Wages (less employment credits)",
            "30": "Expenses for business use of your home. Do not report these expenses elsewhere"}
TYPED = {
    **{(year, "sc"): {**_PART_II, "24a": "Travel, meals, and entertainment: Travel",
                      "24b": "Travel, meals, and entertainment: Deductible meals and entertainment (see instructions)"}
       for year in (2010, 2011, 2012, 2013, 2014, 2015, 2016)},
    **{(year, "1040"): {"9b": "Qualified dividends", "15a": "IRA distributions", "15b": "IRA distributions: taxable amount",
                        "24": "Certain business expenses of reservists, performing artists, and fee-basis government "
                              "officials. Attach Form 2106 or 2106-EZ"} for year in (2013, 2014, 2015)},
    **{(year, "1040"): {"9b": "Qualified dividends", "15a": "IRA distributions", "15b": "IRA distributions: taxable amount",
                        "18": "Farm income or (loss). Attach Schedule F", "19": "Unemployment compensation",
                        "24": "Certain business expenses of reservists, performing artists, and fee-basis government "
                              "officials. Attach Form 2106 or 2106-EZ"} for year in (2011, 2012)},
    (2010, "1040"): {"9b": "Qualified dividends", "15a": "IRA distributions", "15b": "IRA distributions: taxable amount",
                     "18": "Farm income or (loss). Attach Schedule F", "19": "Unemployment compensation",
                     "24": "Certain business expenses of reservists, performing artists, and fee-basis government "
                           "officials. Attach Form 2106 or 2106-EZ",
                     "59": "Form(s) W-2, box 9; Schedule H; Form 5405, line 16"},
    (2016, "1040"): {"9b": "Qualified dividends", "15a": "IRA distributions", "15b": "IRA distributions: taxable amount",
                     "24": "Certain business expenses of reservists, performing artists, and fee-basis government "
                           "officials. Attach Form 2106 or 2106-EZ"},
    (2017, "sc"): {**_PART_II, "24a": "Travel, meals, and entertainment: Travel",
                   "24b": "Travel, meals, and entertainment: Deductible meals and entertainment (see instructions)"},
    (2017, "1040"): {"9b": "Qualified dividends", "15a": "IRA distributions", "15b": "IRA distributions: taxable amount",
                     "24": "Certain business expenses of reservists, performing artists, and fee-basis government "
                           "officials. Attach Form 2106 or 2106-EZ"},
    **{(year, "sc"): _PART_II for year in range(2018, 2023)},
    (2023, "sc"): {**_PART_II, "27b": "Energy efficient commercial bldgs deduction (attach Form 7205)"},
    (2018, "s3"): {"54": "Other credits from Form: a 3800 b 8801 c"},
    (2018, "s5"): {"74": "Credits from Form: a 2439 b Reserved c 8885 d"},
    (2018, "1040"): {"12a": "Child tax credit/credit for other dependents",
                     "11": "Tax. Add any amount from Schedule 2", "11a": "Tax (see inst.)", "12": "Add any amount from Schedule 3 to line 12a",
                     "22": "Amount you owe. Subtract line 18 from line 15",
                     "9": "Qualified business income deduction (see instructions)",
                     "16": "Federal income tax withheld from Forms W-2 and 1099", "17a": "Refundable credits: EIC (see inst.)",
                     "17b": "Refundable credits: Sch. 8812", "17c": "Refundable credits: Form 8863"},
    (2019, "1040"): {"6": "Capital gain or (loss). Attach Schedule D if required. If not required, check here"},
    (2020, "1040"): {"10b": "Charitable contributions if you take the standard deduction. See instructions",
                     "30": "Recovery rebate credit. See instructions"},
}


def text_of(pdf, margin):
    crop = ["-x", str(margin), "-y", "0", "-W", "612", "-H", "792"] if margin else []
    return subprocess.run(["pdftotext", "-layout", *crop, str(pdf), "-"], check=True, capture_output=True, text=True).stdout


def captions(text):
    """{line: caption}. A caption runs from its line number to the amount box, over as many printed rows as it takes."""
    out, number, line = {}, "", None
    for raw in text.splitlines():
        row = LEADERS.sub("  ", raw).rstrip()
        found = START.match(row)
        if found:
            label, rest = found.groups()
            if label[0].isdigit():
                number, line = re.match(r"\d+", label).group(), label
            else:
                line = number + label
            pieces = re.split(r"\s{2,}", rest.strip())
            sub = re.match(r"^([a-z])\s+([A-Z].*)$", rest)
            if label.isdigit() and sub:                      # "11 a Tax ..."
                line, pieces = label + sub.group(1), re.split(r"\s{2,}", sub.group(2).strip())
            done = False
        elif line and row.strip() and not done:
            pieces = re.split(r"\s{2,}", row.strip())
        else:
            continue
        words = []
        for piece in pieces:
            second = re.match(r"^([a-z])\s+([A-Z].*)$", piece)
            if second and words:                             # the right-hand column of the same row: "2a ... 2a  b Taxable interest"
                out.setdefault(number + second.group(1), second.group(2).strip())
                done = True
                break
            if re.fullmatch(r"\d{1,2}[a-z]?", piece):       # the number beside the amount box ends the caption
                done = True
                if piece == line:
                    continue
                break
            words.append(piece)
        if words and line:
            joined = " ".join(words)
            out[line] = f"{out[line]} {joined}" if line in out and not found else out.get(line, joined)
    return {k: re.sub(r"\s+", " ", v).strip().removesuffix(" " + k) for k, v in out.items()}


def main(folder, *years):
    pins = {f["file"]: f["sha256"] for span in ("2010-2017", "2018-2023", "2024")
            for f in json.loads((ROOT / f"data/irs-{span}-pdf-sha256.json").read_text())["files"]}
    result, missing = (json.loads(OUT.read_text(encoding="utf-8")) if years else {}), []
    for year in (tuple(int(y) for y in years) or (*engine.YEARS, 2024)):
        result[str(year)] = {}
        for form, lines in screens.entry_lines(year).items():
            name = f"f{form if form.startswith('1040') else '1040' + form}--{year}.pdf"
            pdf = Path(folder) / name
            if hashlib.sha256(pdf.read_bytes()).hexdigest() != pins[name]:
                raise SystemExit(f"{name} does not match the pinned SHA-256.")
            margin = 100 if year == 2018 and form in ("s1", "s2", "s3", "s4", "s5") else MARGIN.get(form)
            found = {**captions(text_of(pdf, margin)), **TYPED.get((year, form), {})}
            if form == "1040":
                found.update({k: "Federal income tax withheld from: " + v for k, v in found.items() if k in ("25a", "25b", "25c")})
                found = screens.name_taxable_amounts(found)
            totals = [t for t in screens.total_lines(year).get(form, ()) if len(found.get(t, "")) > 3]     # totals are shown, not entered
            result[str(year)][form] = {line: found.get(line, "").rstrip(":") for line in [*lines, *totals]}
            missing += [f"{year} {form} {line}" for line in lines if len(found.get(line, "")) < 4]
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if missing:
        raise SystemExit("No caption read for: " + ", ".join(missing))


if __name__ == "__main__":
    main(sys.argv[1], *sys.argv[2:])
