"""Form 4255 (Rev. December 2025), Certain Credit Recapture: Part II recapture calculation and Part III
emissions tier recapture.

Sources (niche manifest, data/irs-niche-2025-pdf-sha256.json): f4255 Rev. 12-2025 and its instructions
(Rev. 12-2025), irs.gov/pub/irs-pdf/f4255.pdf and i4255.pdf, read 2026-12-24.
Part II, for each property (columns A-D, and more on further pages):
  Section B: line 4 = line 2 - line 3 (a net decrease in nonqualified nonrecourse financing is negative, so
  line 4 is then larger); line 5 = line 1 x line 4, no more than a dollar limit on the credit when there is
  one; line 6 is the credit taken on Form 3800 in prior years, less any earlier financing recapture.
  Section C (section 49): line 7 = line 6 - line 5, not below zero; line 8 is Worksheet 1; line 9 = 7 - 8.
  Section D: line 12 counts full years between line 10 and line 11 ("Don't enter partial years"), and is 0
  for a failure of the gasification or advanced coal sequestration requirements and for an applicable
  transaction within 10 years under the advanced manufacturing investment credit; line 13 is Worksheet 2;
  line 14 = line 6 - line 13; line 15 is 100, 80, 60, 40, 20 for 0, 1, 2, 3, 4 full years and 0 after,
  or 100 for an expansion under section 50(a)(3)(A); line 16 = line 14 x line 15.
  Lines 18 and 19 add lines 9 and 16 across properties; line 20 = 18 + 19, to Part I column (h).
The remaining carryforward of the recaptured credit "is also reduced by the recapture percentage"
(Examples 1 and 2). Part III: line 4 = line 2 x line 3, line 7 = line 6 x line 2, line 8 = 4 - 7, line 9 =
line 8 x 20%, to Part I line 1j column (h).
Not built: Worksheets 1 and 2 (their results are entered on lines 8 and 13), Worksheet 3, the Part I summary
columns other than (h), excessive payments and penalties, and the basis increase (see KNOWN_ISSUES).
Calculations only; not a printable form.
"""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Form 4255"
SOURCES = {
    "f4255--rev12-2025.pdf": "90c2e3f99a980b088fafdacbdbf68cc2902883517b1667680fac9ee473422549",
    "i4255--rev12-2025.pdf": "16ae22860c6d604652d7b038b024bd162affa8b66ebccf80b77e390179bfde19",
    "f4255--rev12-2024.pdf": "d0652e0e0ba14762ea09d42fab7b988bb8630ce9d478244cba3cd88d6d4e283d",
    "i4255--rev12-2024.pdf": "b7ab913c399ce8abd7702abcd090796b7e9abae3f4854bc138fffb34e52182c6",
}
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
PERCENT = {0: 100, 1: 80, 2: 60, 3: 40, 4: 20}
PROPERTY_KEYS = {"property_id", "description", "original_rate", "credit_base", "financing_change", "credit_limit",
                 "credit_taken", "worksheet1_unused_credits", "disposition", "carryforward"}
DISPOSITION_KEYS = {"placed_in_service", "ceased", "worksheet2_unused_credits", "zero_years_rule",
                    "section_50a3a_expansion"}


def _fail(line, message, fix):
    raise refuse(FORM, line, message, fix)


def _amt(line, value, *, signed=False):
    if isinstance(value, bool) or value is None:
        _fail(line, f"Line {line} needs an amount.", f"Enter line {line} as an amount (0.00 for none).")
    try:
        v = money(str(value) if isinstance(value, Decimal) else value)
    except Exception:
        _fail(line, f"Line {line} must be an amount in dollars and cents.", f"Enter line {line} as an amount.")
    if v < 0 and not signed:
        _fail(line, f"Line {line} can't be negative.", f"Enter line {line} as a positive amount.")
    return v


def _rate(line, value):
    try:
        r = Decimal(str(value))
    except Exception:
        _fail(line, "The original rate of credit must be a decimal fraction, such as 0.30.", "Enter the rate as a fraction.")
    if not (Decimal("0") < r <= Decimal("1")) or isinstance(value, (bool, float)):
        _fail(line, "The original rate of credit must be above 0 and at most 1, given as text or a whole number.",
              "Enter the rate from the Form 3468 filed, for example \"0.30\".")
    return r


def _date(line, value):
    try:
        return date.fromisoformat(value)
    except Exception:
        _fail(line, f"Line {line} needs a date as YYYY-MM-DD.", f"Enter line {line} as a date.")


def full_years(start, end):
    """Full years from start to end: anniversaries reached on or before end (Feb 29 counts on Feb 28)."""
    years = end.year - start.year
    try:
        anniversary = start.replace(year=end.year)
    except ValueError:
        anniversary = date(end.year, 2, 28)
    if anniversary > end:
        years -= 1
    return max(years, 0)


def _property(p, tax_year):
    if type(p) is not dict or set(p) != PROPERTY_KEYS:
        _fail("Part II", "Each property needs " + ", ".join(sorted(PROPERTY_KEYS)) + ".",
              "Give every key; use null for credit_limit, disposition or carryforward when none applies.")
    if type(p["property_id"]) is not str or not p["property_id"].strip() \
            or type(p["description"]) is not str or not p["description"].strip():
        _fail("Section A", "Each property needs an id and its Section A description (type of property and credit).",
              "Describe the property and the specific credit.")
    pid = p["property_id"]
    line1 = _rate(f"1 ({pid})", p["original_rate"])
    line2 = _amt(f"2 ({pid})", p["credit_base"])
    line3 = _amt(f"3 ({pid})", p["financing_change"], signed=True)
    line4 = line2 - line3
    line5 = (line1 * line4).quantize(CENT, ROUND_HALF_UP)
    if p["credit_limit"] is not None:
        line5 = min(line5, _amt(f"5 ({pid})", p["credit_limit"]))
    line6 = _amt(f"6 ({pid})", p["credit_taken"])
    out = {"property_id": pid, "description": p["description"].strip(), "1": line1, "2": line2, "3": line3,
           "4": line4, "5": line5, "6": line6}
    line7 = max(line6 - line5, ZERO)
    line8 = _amt(f"8 ({pid})", p["worksheet1_unused_credits"])
    if line7 == ZERO and line8:
        _fail(f"8 ({pid})", "Line 8 applies only when line 7 shows a financing recapture.", "Enter 0.00 on line 8.")
    if line8 > line7:
        _fail(f"8 ({pid})", "Worksheet 1's unused credits can't exceed line 7.", "Check Worksheet 1.")
    out.update({"7": line7, "8": line8, "9": line7 - line8})
    d = p["disposition"]
    line16 = ZERO
    pct = 0
    if d is not None:
        if type(d) is not dict or set(d) != DISPOSITION_KEYS \
                or type(d["zero_years_rule"]) is not bool or type(d["section_50a3a_expansion"]) is not bool:
            _fail(f"Section D ({pid})", "A disposition needs " + ", ".join(sorted(DISPOSITION_KEYS)) + ".",
                  "Give the dates, the Worksheet 2 amount and the two true or false answers.")
        placed = _date(f"10 ({pid})", d["placed_in_service"])
        ceased = _date(f"11 ({pid})", d["ceased"])
        if ceased < placed or ceased.year != tax_year:
            _fail(f"11 ({pid})", f"The date the property ceased to qualify must fall in {tax_year} and after line 10.",
                  "Check the dates on lines 10 and 11.")
        line12 = 0 if d["zero_years_rule"] else full_years(placed, ceased)
        pct = 100 if d["section_50a3a_expansion"] else PERCENT.get(line12, 0)
        line13 = _amt(f"13 ({pid})", d["worksheet2_unused_credits"])
        if line13 > line6:
            _fail(f"13 ({pid})", "Worksheet 2's unused credits can't exceed line 6.", "Check Worksheet 2.")
        line14 = line6 - line13
        line16 = (line14 * pct / 100).quantize(CENT, ROUND_HALF_UP)
        out.update({"10": placed.isoformat(), "11": ceased.isoformat(), "12": line12, "13": line13, "14": line14,
                    "15": pct, "16": line16})
    if p["carryforward"] is not None:
        if d is None:
            _fail(f"Section D ({pid})", "A carryforward is reduced only for a Section D recapture.",
                  "Give carryforward as null without a disposition.")
        cf = _amt(f"carryforward ({pid})", p["carryforward"])
        reduction = (cf * pct / 100).quantize(CENT, ROUND_HALF_UP)
        out["carryforward"] = {"before": cf, "reduction": reduction, "remaining": cf - reduction}
    return out


def part_ii(properties, *, tax_year=2025):
    """Part II Sections B-D for each property and lines 18-20.

    Tax year 2024 files Form 4255 (Rev. December 2024; f4255--rev12-2024.pdf and i4255--rev12-2024.pdf in the
    niche manifest, compared 2026-12-24): Sections B-D have the same lines, the same full-year count and the
    same 100/80/60/40/20 recapture table, but there are no total lines 18-20 (each property's lines 9 and 16
    go to Part I) and the emissions tier recapture is Worksheet 3, not a Part III. The 2024 result keeps the
    same totals under "18", "19" and "20" for the return and marks them as not printed."""
    if tax_year not in (2024, 2025) or type(tax_year) is not int:
        _fail("Part II", "Form 4255 is built for 2024 (Rev. December 2024) and 2025 (Rev. December 2025).",
              "Use tax year 2024 or 2025.")
    if type(properties) is not list or not properties:
        _fail("Part II", "Part II needs a list of properties.", "Give one entry per property.")
    rows = [_property(p, tax_year) for p in properties]
    if len({r["property_id"] for r in rows}) != len(rows):
        _fail("Section A", "Each property needs its own id.", "Give each property a different id.")
    line18 = sum((r["9"] for r in rows), ZERO)
    line19 = sum((r.get("16", ZERO) for r in rows), ZERO)
    out = {"properties": rows, "18": line18, "19": line19, "20": line18 + line19, "form": FORM}
    if tax_year == 2024:
        out.update(form="Form 4255 (Rev. December 2024)", totals_printed=False)
    return out


def part_iii(*, line1_emissions, line2_basis, line3_energy_percentage, line5_emissions, line6_energy_percentage):
    """Part III emissions tier recapture (specified clean hydrogen production facility)."""
    basis = _amt("2", line2_basis)
    rates = {}
    for line, value in (("3", line3_energy_percentage), ("6", line6_energy_percentage)):
        try:
            r = Decimal(str(value))
        except Exception:
            r = None
        if r is None or isinstance(value, (bool, float)) or not (Decimal("0") <= r <= Decimal("1")):
            _fail(line, f"Line {line} must be an energy percentage between 0 and 1, given as text.",
                  "Enter the energy percentage, for example \"0.30\".")
        rates[line] = r
    for line, value in (("1", line1_emissions), ("5", line5_emissions)):
        if type(value) is not str or not value.strip():
            _fail(line, f"Line {line} needs the emissions rate or value as shown on Form 3468.", "Enter it as text.")
    line4 = (basis * rates["3"]).quantize(CENT, ROUND_HALF_UP)
    line7 = (rates["6"] * basis).quantize(CENT, ROUND_HALF_UP)
    line8 = line4 - line7
    if line8 < 0:
        _fail("8", "Line 8 is negative: the current-year energy percentage is higher than the one used for the "
              "credit, and Part III recaptures only a decrease.", "Check lines 3 and 6; there is no emissions tier "
              "recapture to figure.")
    line9 = (line8 * Decimal("0.20")).quantize(CENT, ROUND_HALF_UP)
    return {"1": line1_emissions, "2": basis, "3": rates["3"], "4": line4, "5": line5_emissions, "6": rates["6"],
            "7": line7, "8": line8, "9": line9, "form": FORM}
