"""Net investment income tax for individuals: Form 8960 lines 12-17 (2018-2026).

Thresholds are not indexed by statute and are the same in every built year:
$250,000 married filing jointly or qualifying surviving spouse, $125,000 married filing
separately, $200,000 single or head of household, from the Form 8960 Instructions
line 14 table in each year's own pinned booklet. The 3.8% rate is printed on Form 8960
line 17. Half-up rounding to cents.

Pinned sources for 2018-2023 (data/irs-2018-2023-niit-pdf-sha256.json):
- ``f8960--YYYY.pdf`` and ``i8960--YYYY.pdf`` for 2018 through 2023 from
  https://www.irs.gov/pub/irs-prior/ (line 14 threshold table: 2018 p. 20, 2019 p. 19,
  2020 p. 19, 2021 p. 19, 2022 p. 19, 2023 p. 20; Line 17 reporting below). The
  individual form lines 1-17 are the same in every pinned year; 2018 ``i8960--2018.pdf``
  has an IRS caution cover page before the 2018 instructions.
- 2024 ``i8960--2024.pdf`` sha256 b2befeae...; 2025 ``i8960--2025.pdf`` sha256 b10fbb23...;
  2026 ``f8960--2026.pdf`` sha256 1f830ecf... (see taxora/year_rules.py).

Line 17 reporting (from each year's pinned instructions and return schedule):
- 2018: Schedule 4 (Form 1040), line 62 (i8960--2018 p. 20; f1040s4--2018 line 62b).
- 2019 and 2020: Schedule 2 (Form 1040), line 8 (i8960 2019 and 2020 p. 19;
  f1040s2--2019 and --2020 lines 8b).
- 2021-2023: Schedule 2 (Form 1040), line 12 (i8960 2021 p. 19, 2023 p. 20;
  f1040s2--2021 through --2023 line 12).
- 2024-2025: Schedule 2 line 12 (2024 f8960--2024.pdf sha256
  fca6fa8dc422ac066741f2b5ec3f8a7dea093766e405c0e261dd597c419edfb3; 2025 f8960--2025.pdf
  sha256 9b323b7166b5845a776f781b8c82eef94ccd998354e88fc33a1051c3b3789731).
- 2026: Schedule 2 line 6 (final 2026 form face).

Downstream Form 1040 flow checked on the pinned return faces: 2018 Schedule 4 line 62
goes to Form 1040 line 14 (other taxes) and line 15 (total tax); 2019-2020 Schedule 2
line 8 goes to Schedule 2 line 10 and Form 1040 line 15 (2019) or line 23 (2020);
2021-2023 Schedule 2 line 12 goes to Schedule 2 line 21 and Form 1040 line 23.

`form8960` figures the whole individual form, lines 1-17, with the Line 13 MAGI
Worksheet. The worksheet formula is the same in every pinned year (2018 i8960 p. 20;
2023 i8960 p. 20): AGI plus Form 2555 line 42 less line 44 deductions plus CFC/PFIC
adjustments. Entries that need their own worksheets in the instructions (4b, 5b, 5c, 6,
7, 9b allocation, 10) are reviewed caller inputs. Pass ``year=2018`` through
``year=2026``; the default remains 2025 and other years are refused. Review-only.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP
from taxora import year_rules
from taxora.money import money


class NiitError(DiagnosticError):
    default_form = 'Form 8960'
    default_fix = 'Use a supported filing status or tax year named in the message, then recalculate.'
    pass


THRESHOLD = {"mfj": Decimal("250000"), "qss": Decimal("250000"), "mfs": Decimal("125000"),
             "single": Decimal("200000"), "hoh": Decimal("200000")}
PRIOR_YEARS = (2018, 2019, 2020, 2021, 2022, 2023)
# Form 8960 line 17 destination for each built year, from that year's pinned sources.
LINE_CANDIDATE = {
    2018: "schedule4.62",
    2019: "schedule2.8",
    2020: "schedule2.8",
    2021: "schedule2.12",
    2022: "schedule2.12",
    2023: "schedule2.12",
    2024: "schedule2.12",
    2025: "schedule2.12",
    2026: "schedule2.6",
}


def _thresholds(year):
    if type(year) is int and year in PRIOR_YEARS:
        return THRESHOLD
    if type(year) is int and year in year_rules.SUPPORTED_YEARS:
        return year_rules.rules_for(year)["niit_threshold"]
    raise NiitError(f"Form 8960 is built for tax years 2018 through 2026; {year!r} is not built.")


def schedule_line(year):
    """Return the return line key that carries Form 8960 line 17 for a built tax year."""
    _thresholds(year)
    return LINE_CANDIDATE[year]


def net_investment_income_tax(nii: str, magi: str, status: str, *, year: int = 2025) -> str:
    threshold = _thresholds(year)
    if status not in threshold:
        raise NiitError("Filing status not supported for Form 8960 in this package.")
    line12 = money(nii)
    if line12 < 0:
        raise NiitError("Net investment income cannot be negative; enter zero.")
    line13 = money(magi)
    line15 = max(Decimal("0"), line13 - threshold[status])
    line16 = min(line12, line15)
    tax = (line16 * Decimal("0.038")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{tax:.2f}"


SIGNED = ("4b", "5a", "5b", "5c", "6", "7", "10", "magi_cfc_pfic")
PLAIN = ("1", "2", "3", "4a", "9a", "9b", "9c", "agi", "form2555_42", "form2555_44")


def _cent(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def form8960(status: str, *, year: int = 2025, **entries) -> dict:
    """Form 8960 lines 1-17 for an individual (2018 through 2026).

    Entries: lines 1, 2, 3, 4a, 9a, 9b, 9c (zero or more); 4b, 5a, 5b, 5c, 6, 7, 10 (signed,
    as the instructions' worksheets give them; line 4a may be a loss, so it is signed too);
    agi (Form 1040 line 11); form2555_42 and form2555_44 (Line 13 MAGI Worksheet lines 2a
    and 2b, entered as positive amounts); magi_cfc_pfic (worksheet line 3, signed).
    """
    threshold = _thresholds(year)
    if status not in threshold:
        raise NiitError("Filing status not supported for Form 8960 in this package.")
    unknown = set(entries) - set(SIGNED) - set(PLAIN)
    if unknown:
        raise NiitError("Unknown Form 8960 entry: " + ", ".join(sorted(unknown)) + ".")
    v = {}
    for k in SIGNED + PLAIN:
        x = money(entries.get(k, "0"))
        if x < 0 and k not in SIGNED and k != "4a":
            raise NiitError(f"Form 8960 entry {k} cannot be negative.")
        v[k] = x
    if v["form2555_44"] > v["form2555_42"]:
        raise NiitError("Form 2555 line 44 deductions cannot exceed the line 42 exclusion.")
    l = {k: v[k] for k in ("1", "2", "3", "4a", "4b", "5a", "5b", "5c", "6", "7",
                           "9a", "9b", "9c", "10")}
    l["4c"] = l["4a"] + l["4b"]
    l["5d"] = l["5a"] + l["5b"] + l["5c"]
    l["8"] = l["1"] + l["2"] + l["3"] + l["4c"] + l["5d"] + l["6"] + l["7"]
    l["9d"] = l["9a"] + l["9b"] + l["9c"]
    l["11"] = l["9d"] + l["10"]
    l["12"] = max(Decimal("0"), l["8"] - l["11"])
    # Line 13 MAGI Worksheet: AGI + (2555 line 42 - line 44 deductions) + CFC/PFIC adjustments.
    l["13"] = v["agi"] + (v["form2555_42"] - v["form2555_44"]) + v["magi_cfc_pfic"]
    l["14"] = threshold[status]
    l["15"] = max(Decimal("0"), l["13"] - l["14"])
    l["16"] = min(l["12"], l["15"])
    l["17"] = _cent(l["16"] * Decimal("0.038"))
    # Per-year Schedule 4 / Schedule 2 destination, from that year's pinned sources.
    return {"lines": {k: f"{x:.2f}" for k, x in l.items()},
            "line_candidates": {schedule_line(year): f"{l['17']:.2f}"}}
