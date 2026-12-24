"""Form 8801 (2025), Credit for Prior Year Minimum Tax, individuals/estates/trusts: Part I (lines 1-15, "All others" rate
path on line 11), Part II (lines 16-26) and Part III (lines 27-55, from the entered prior-year worksheet amounts).

Sources (pinned): f8801--2025 (printed 2025 form, Created 11/12/25) and i8801, data/irs-v1-sources-sha256.json.
  line 4 = 1 + 2 - 3 (zero or less: line 15 = 0, go to Part II); line 5 = 133,300 (MFJ/QSS), 85,700 (single/HOH),
  66,650 (MFS), 29,900 (estate/trust); line 6 = 1,218,700 (MFJ/QSS), 609,350 (single/HOH/MFS), 99,700 (estate/trust);
  line 7 = 4 - 6 (not below zero); line 8 = 25% of 7; line 9 = 5 - 8 (not below zero); line 10 = 4 - 9 (zero: line 15 = 0);
  line 11 = 26% of line 10 when line 10 is 232,600 or less (116,300 MFS), else 28% of line 10 less 4,652 (2,326 MFS);
  line 13 = 11 - 12; line 15 = 13 - 14 (not below zero); line 18 = 16 - 17 (negative allowed); line 21 = 18 + 19 + 20
  (zero or less: stop, no credit, no carryforward change is figured here); line 24 = 22 - 23 (not below zero);
  line 25 = smaller of 21 and 24; line 26 = 21 - 25.
Refused (ValueError): Part III required without its entered amounts; Form 2555 for the prior year (Foreign Earned Income
Tax Worksheet); MFS with line 4 above 875,950; Form 1040-NR line 10 special rule; unknown 2024
filing status; line 21 of zero or less (see the instructions); an unreviewed input.
Entered, not computed: lines 1, 2, 3, 12, 14, 16, 19, 20, 22 and 23 (from the 2024 Form 6251/Schedule I, 2024 Form 8801 and
2025 tax computation).
Not built: Form 1041 line 1 special rules, the prior-year foreign earned income path.

tax_year=2026: f8801--2026.pdf (sha256 782d879f1d6e...), i8801--2026.pdf (sha256 c696800b2b19...). The prior year is 2025, so status_2024 holds
the 2025 filing status and the entered amounts come from the 2025 Form 6251 and 2025 Form 8801. Line 5 = 137,000 / 88,100 /
68,500 / 30,700; line 6 = 1,252,700 / 626,350 / 102,500; line 11 = 26% to 239,100 (119,550 MFS), else 28% less 4,782 (2,391);
MFS line 4 above 900,350 adds 25% of the excess, at most 68,500 (added for 2026 only).
"""
import re
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.money import CENT, money

FORM = "Form 8801"
ZERO = Decimal("0.00")
LINE5 = {"mfj": Decimal(133300), "qss": Decimal(133300), "single": Decimal(85700), "hoh": Decimal(85700),
         "mfs": Decimal(66650), "estate_trust": Decimal(29900)}
LINE6 = {"mfj": Decimal(1218700), "qss": Decimal(1218700), "single": Decimal(609350), "hoh": Decimal(609350),
         "mfs": Decimal(609350), "estate_trust": Decimal(99700)}

LINE5_2026 = {"mfj": Decimal(137000), "qss": Decimal(137000), "single": Decimal(88100), "hoh": Decimal(88100),
              "mfs": Decimal(68500), "estate_trust": Decimal(30700)}
LINE6_2026 = {"mfj": Decimal(1252700), "qss": Decimal(1252700), "single": Decimal(626350), "hoh": Decimal(626350),
              "mfs": Decimal(626350), "estate_trust": Decimal(102500)}


def _m(label, v, signed=False):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0 and not signed:
        match = re.search(r"\bline\s+([0-9]+[A-Za-z]?)", label)
        line = match.group(1) if match else "n/a"
        raise refuse(FORM, line, f"Form 8801 {label} cannot be negative.",
                     f"Enter Form 8801 {label} as zero or a positive amount.")
    return m


def _c(x):
    return x.quantize(CENT, rounding="ROUND_HALF_UP")


PART3 = {
    # Form 8801 lines 34 and 40 for the prior year's filing status, and the line 33/54 26% bracket (cap, subtraction).
    2025: {"34": {"mfj": 94050, "qss": 94050, "single": 47025, "mfs": 47025, "hoh": 63000, "estate_trust": 3150},
           "40": {"single": 518900, "mfs": 291850, "mfj": 583750, "qss": 583750, "hoh": 551350, "estate_trust": 15450},
           "bracket": (232600, 4652)},
    2026: {"34": {"mfj": 96700, "qss": 96700, "single": 48350, "mfs": 48350, "hoh": 64750, "estate_trust": 3250},
           "40": {"single": 533400, "mfs": 300000, "mfj": 600050, "qss": 600050, "hoh": 566700, "estate_trust": 15900},
           "bracket": (239100, 4782)},
}


def _amt_rate(x, mfs, year):
    cap, sub = (Decimal(v) for v in PART3[year]["bracket"])
    if mfs:
        cap, sub = cap / 2, sub / 2
    return _c(x * Decimal("0.26")) if x <= cap else _c(x * Decimal("0.28")) - sub


def part_iii(*, line27, status, part3, tax_year=2025):
    """Form 8801 Part III, lines 27-55 (f8801 2025 and 2026, page 3-4). `part3` holds the prior-year amounts the form
    asks for: line28 (Qualified Dividends and Capital Gain Tax Worksheet line 4, Schedule D Tax Worksheet line 13 or
    Schedule D (Form 1041) line 26, as refigured for the AMT), used_qdcgt_worksheet (True skips line 29 and puts line 28
    on line 30), line29 (Schedule D line 19) and sdtw_line10 (Schedule D Tax Worksheet line 10) otherwise, line35 and
    line42 (as the form and the i8801 Line 35 and Line 42 instructions say)."""
    if not isinstance(part3, dict) or not set(part3) <= {"line28", "used_qdcgt_worksheet", "line29", "sdtw_line10",
                                                          "line35", "line42"}:
        raise refuse(FORM, "Part III", "Form 8801 Part III takes line28, used_qdcgt_worksheet, line29, sdtw_line10, "
                     "line35 and line42.", "Enter the prior-year worksheet amounts the Part III lines name.")
    q = part3.get("used_qdcgt_worksheet")
    if type(q) is not bool:
        raise refuse(FORM, "28", "Form 8801 Part III: say whether the prior-year tax used the Qualified Dividends and "
                     "Capital Gain Tax Worksheet (used_qdcgt_worksheet).", "Set used_qdcgt_worksheet to True or False.")
    mfs = status == "mfs"
    year = PART3[tax_year]
    l = {"27": line27, "28": _m("line 28", part3.get("line28", "0"))}
    if q:
        if part3.get("line29") is not None or part3.get("sdtw_line10") is not None:
            raise refuse(FORM, "29", "Form 8801 line 29 is skipped with the Qualified Dividends and Capital Gain Tax "
                         "Worksheet.", "Leave line29 and sdtw_line10 out.")
        l["29"] = None
        l["30"] = l["28"]
    else:
        if part3.get("sdtw_line10") is None:
            raise refuse(FORM, "30", "Form 8801 line 30 needs the prior-year Schedule D Tax Worksheet line 10.",
                         "Enter sdtw_line10.")
        l["29"] = _m("line 29", part3.get("line29", "0"))
        l["30"] = min(l["28"] + l["29"], _m("Schedule D Tax Worksheet line 10", part3["sdtw_line10"]))
    l["31"] = min(l["27"], l["30"])
    l["32"] = l["27"] - l["31"]
    l["33"] = _amt_rate(l["32"], mfs, tax_year)
    l["34"] = Decimal(year["34"][status])
    l["35"] = max(ZERO, _m("line 35", part3.get("line35", "0"), True))
    l["36"] = max(ZERO, l["34"] - l["35"])
    l["37"] = min(l["27"], l["28"])
    l["38"] = min(l["36"], l["37"])
    l["39"] = l["37"] - l["38"]
    l["40"] = Decimal(year["40"][status])
    l["41"] = l["36"]
    l["42"] = max(ZERO, _m("line 42", part3.get("line42", "0"), True))
    l["43"] = l["41"] + l["42"]
    l["44"] = max(ZERO, l["40"] - l["43"])
    l["45"] = min(l["39"], l["44"])
    l["46"] = _c(l["45"] * Decimal("0.15"))
    l["47"] = l["38"] + l["45"]
    l["49"] = l["52"] = ZERO
    if l["47"] != l["27"]:
        l["48"] = l["37"] - l["47"]
        l["49"] = _c(l["48"] * Decimal("0.20"))
        if l["29"]:
            l["50"] = l["32"] + l["47"] + l["48"]
            l["51"] = l["27"] - l["50"]
            l["52"] = _c(l["51"] * Decimal("0.25"))
    l["53"] = l["33"] + l["46"] + l["49"] + l["52"]
    l["54"] = _amt_rate(l["27"], mfs, tax_year)
    l["55"] = min(l["53"], l["54"])
    return l


def credit(*, status_2024, line1, line2, line3, line12, line14, line16, line19, line20, line22, line23,
           part3_required=False, form_1040nr=False, reviewed, tax_year=2025, part3=None, form2555_prior=False):
    """line1 may be negative; lines 3 (the NOL deduction) is entered as a positive amount and subtracted."""
    if type(tax_year) is not int or tax_year not in (2025, 2026):
        raise refuse(FORM, "n/a", "Form 8801 is built for 2025 and 2026.", "Use tax year 2025 or 2026.")
    prior = tax_year - 1
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 8801 requires an explicitly reviewed input set.",
                     f"Review the {prior} Form 6251 and Form 8801 figures with the taxpayer, then mark the input set reviewed.")
    if status_2024 not in LINE5:
        raise refuse(FORM, "n/a", f"Form 8801 {prior} filing status must be one of " + ", ".join(sorted(LINE5)) + ".",
                     f"Enter the {prior} filing status as mfj, qss, single, hoh, mfs or estate_trust.")
    if part3_required and part3 is None:
        raise refuse(FORM, "Part III", "Form 8801 Part III (maximum capital gains rates) is required: give part3 with the "
                     "prior-year worksheet amounts.",
                     "Enter part3 (lines 28, 29 or the Qualified Dividends and Capital Gain Tax Worksheet answer, 30, 35 and 42).")
    if form2555_prior:
        raise refuse(FORM, "11", "Form 8801 with a prior-year Form 2555 needs the instructions' Foreign Earned Income Tax "
                     "Worksheet, which isn't built.", "Figure line 11 by hand with that worksheet.")
    if form_1040nr:
        raise refuse(FORM, "10", "Form 8801 line 10 special rule for Form 1040-NR filers is not built.",
                     "Review the Form 1040-NR line 10 special rule by hand; this path is not built.")
    mfs = status_2024 == "mfs"
    l1, l2, l3 = _m("line 1", line1, True), _m("line 2", line2, True), _m("line 3", line3)
    l4 = l1 + l2 - l3
    if tax_year == 2026 and mfs and l4 > Decimal(900350):
        l4 += min(_c((l4 - Decimal(900350)) * Decimal("0.25")), Decimal(68500))
    r = {"line4": l4, "tax_year": tax_year}
    if tax_year == 2025 and mfs and l4 > Decimal(875950):
        raise refuse(FORM, "4", "Form 8801 line 4: married filing separately above $875,950 needs the instructions' rule.",
                     "Use the instructions' worksheet for a married-filing-separately line 4 above $875,950, or correct line 4.")
    l15 = ZERO
    if l4 > 0:
        exemption, threshold = (LINE5_2026, LINE6_2026) if tax_year == 2026 else (LINE5, LINE6)
        l5, l6 = exemption[status_2024], threshold[status_2024]
        l7 = max(ZERO, l4 - l6)
        l8 = _c(l7 * Decimal("0.25"))
        l9 = max(ZERO, l5 - l8)
        l10 = l4 - l9
        r.update(line5=l5, line6=l6, line7=l7, line8=l8, line9=l9, line10=l10)
        if l10 > 0:
            if part3 is not None:
                p3 = part_iii(line27=l10, status=status_2024, part3=part3, tax_year=tax_year)
                r["part3"] = p3
                l11 = p3["55"]
            else:
                l11 = _amt_rate(l10, mfs, tax_year)
            l13 = l11 - _m("line 12", line12)
            l15 = max(ZERO, l13 - _m("line 14", line14))
            r.update(line11=l11, line13=l13)
    r["line15"] = l15
    l18 = _m("line 16", line16) - l15
    l21 = l18 + _m("line 19", line19) + _m("line 20", line20)
    r.update(line17=l15, line18=l18, line21=l21)
    if l21 <= 0:
        raise refuse(FORM, "21", "Form 8801 line 21 is zero or less: stop; see the instructions (no credit figured here).",
                     "Check lines 18, 19 and 20; the form figures no credit when line 21 is zero or less.")
    l24 = max(ZERO, _m("line 22", line22) - _m("line 23", line23))
    l25 = min(l21, l24)
    r.update(line24=l24, line25=l25, line26=l21 - l25)
    return r
