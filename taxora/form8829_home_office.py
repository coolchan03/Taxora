"""Form 8829 (2025), Expenses for Business Use of Your Home: Parts I-IV (lines 1-44), one home and one business.

Sources (pinned): f8829--2025.pdf and i8829--2025.pdf (Mar 4, 2026 instructions), data/irs-v1b-sources-sha256.json.
  Part I: 3 = 1 / 2 (percentage); daycare not exclusive: 6 = 4 / 5 and 7 = 6 x 3, otherwise 7 = 3.
  Part II: 12 = 9 + 10 + 11 in each column; 13 = 12b x 7; 14 = 12a + 13; 15 = 8 - 14, not below 0; 23 = 16..22 in each column;
    24 = 23b x 7; 26 = 23a + 24 + 25; 27 = smaller of 15 or 26; 28 = 15 - 27; 30 = line 42; 32 = 29 + 30 + 31; 33 = smaller of 28 or 32;
    34 = 14 + 27 + 33; 36 = 34 - 35 (to Schedule C line 30).
  Part III: 39 = 37 - 38; 40 = 39 x 7; 42 = 40 x 41; line 41 is 2.564% for a home first used after May 12, 1993 and before 2025,
    or the printed month table (Jan 2.461% ... Dec 0.107%) for a home first used in 2025.
  Part IV: 43 = 26 - 27, 44 = 32 - 33, each not below 0 (carried to the 2026 Form 8829 lines 25 and 31).
Refused (ValueError): line 1 above line 2 or a total area of zero; daycare hours above the hours available, or a partial-year daycare
without line 5 entered; a negative amount (line 8 may be negative); land above the home basis; line 35 above lines 14 + 33; a first-use
date that needs Pub. 946 or Pub. 534 percentages (before May 13, 1993, or a stopped-use year); more than one home or business; an unreviewed input.
Entered, not computed: line 8 (the Schedule C line 29 gain-and-loss adjustments), lines 10, 11, 16 and 17 (the mortgage interest and
Line 11 Worksheet outcomes, including the SALT-cap iteration), casualty lines 9, 29 and 35, carryovers 25 and 31, line 37 basis.
Not built: the daycare computation for areas used only partly for business (attached statement), the simplified method (Schedule C
worksheet), Form 4562 line 19j additions-and-improvements depreciation, and the Form 4684 casualty computation.
Rounding (owner decision, KNOWN_ISSUES.md V1-8829): every dollar amount is a whole dollar. Entered dollar amounts and every computed
dollar line (8, 12-15, 23-28, 29-36, 37-44, and the line 13, 24, 40 and 42 products) are rounded half up to the dollar. The Form 1040
instructions (Rounding off to whole dollars) allow this for the whole return: drop under 50 cents, raise 50 to 99 cents. The 8829
instructions print no rule of their own. Percentages are not dollars: line 3 is rounded to 0.01%, line 6 to three decimal places and
line 7 to 0.01%, because the form prints a percentage there.

tax_year=2026: f8829--2026.pdf (sha256 b2b1a269a18d...), i8829--2026.pdf (sha256 c6b824d9b6d9...): same lines. Line 41 is 2.564% for a first
use after May 12, 1993 and before 2026, else the 2026 month table (same percentages). The special depreciation allowance for
qualified production property (section 168(n)) is not built.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
DOLLAR = Decimal("1")
MONTH_PCT = {1: "2.461", 2: "2.247", 3: "2.033", 4: "1.819", 5: "1.605", 6: "1.391",
             7: "1.177", 8: "0.963", 9: "0.749", 10: "0.535", 11: "0.321", 12: "0.107"}
BEFORE_2025_PCT = Decimal("2.564")
YEAR_HOURS = Decimal("8760")


def _a(label, v, signed=False):
    """A dollar amount, rounded half up to the whole dollar (owner decision)."""
    m = money(v if isinstance(v, str) else str(v)).quantize(DOLLAR, rounding=ROUND_HALF_UP)
    if m < 0 and not signed:
        raise refuse('Form 8829', 'n/a', f"Form 8829 {label} cannot be negative.", f"Form 8829 {label} cannot be negative.")
    return m


def _area(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8829', 'n/a', f"Form 8829 {label} cannot be negative.", f"Form 8829 {label} cannot be negative.")
    return m


def _r(x):
    return x.quantize(DOLLAR, rounding=ROUND_HALF_UP)


def depreciation_percentage(first_used, tax_year=2025):
    """first_used: 'before_<tax_year>' (after May 12, 1993) or a month 1-12 of the tax year."""
    if first_used == f"before_{tax_year}":
        return BEFORE_2025_PCT
    if isinstance(first_used, int) and first_used in MONTH_PCT:
        return Decimal(MONTH_PCT[first_used])
    raise refuse('Form 8829', '41', "Form 8829 line 41 needs Pub. 946 or Pub. 534 percentages for this first-use date; not supported.", "Form 8829 line 41 needs Pub. 946 or Pub. 534 percentages for this first-use date; not supported.")


def home_office(*, area_business, area_total, line8, direct=None, indirect=None, carryover_operating="0",
                excess_casualty="0", carryover_casualty_depr="0", casualty_portion="0", home_basis="0", land_value="0",
                first_used=None, daycare_hours=None, daycare_hours_available=None, more_than_one="False",
                reviewed=False, tax_year=2025):
    if type(tax_year) is not int or tax_year not in (2025, 2026):
        raise refuse('Form 8829', 'n/a', "Form 8829 is built for 2025 and 2026.", "Form 8829 is built for 2025 and 2026.")
    first_used = f"before_{tax_year}" if first_used is None else first_used
    if not reviewed:
        raise refuse('Form 8829', 'n/a', "Form 8829 input must be reviewed.", "Form 8829 input must be reviewed.")
    if more_than_one in (True, "True"):
        raise refuse('Form 8829', 'n/a', "Form 8829 for more than one home or business needs the allocation statement; not supported.", "Form 8829 for more than one home or business needs the allocation statement; not supported.")
    l1, l2 = _area("line 1", area_business), _area("line 2", area_total)
    if l2 == 0:
        raise refuse('Form 8829', '2', "Form 8829 line 2 total area cannot be zero.", "Form 8829 line 2 total area cannot be zero.")
    if l1 > l2:
        raise refuse('Form 8829', '1', "Form 8829 line 1 cannot exceed line 2.", "Form 8829 line 1 cannot exceed line 2.")
    l3 = (l1 / l2 * 100).quantize(CENT, rounding=ROUND_HALF_UP)
    out = {"line1": l1, "line2": l2, "line3": l3}
    if daycare_hours is not None:
        l4 = Decimal(str(daycare_hours))
        l5 = YEAR_HOURS if daycare_hours_available is None else Decimal(str(daycare_hours_available))
        if l4 < 0 or l5 <= 0:
            raise refuse('Form 8829', 'n/a', "Form 8829 daycare hours must be positive.", "Form 8829 daycare hours must be positive.")
        if l4 > l5:
            raise refuse('Form 8829', '4', "Form 8829 line 4 cannot exceed line 5.", "Form 8829 line 4 cannot exceed line 5.")
        l6 = (l4 / l5).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        l7 = (l6 * l3).quantize(CENT, rounding=ROUND_HALF_UP)
        out.update(line4=l4, line5=l5, line6=l6)
    else:
        l7 = l3
    out["line7"] = l7
    pct = l7 / 100
    l8 = _a("line 8", line8, signed=True)
    d, i = dict(direct or {}), dict(indirect or {})
    for key in list(d) + list(i):
        if key not in ("9", "10", "11", "16", "17", "18", "19", "20", "21", "22"):
            raise refuse('Form 8829', 'see message', f"Form 8829 line {key} is not an expense line.", f"Form 8829 line {key} is not an expense line.")
    A = {k: _a(f"line {k} column (a)", d.get(k, "0")) for k in ("9", "10", "11", "16", "17", "18", "19", "20", "21", "22")}
    B = {k: _a(f"line {k} column (b)", i.get(k, "0")) for k in A}
    l12a, l12b = A["9"] + A["10"] + A["11"], B["9"] + B["10"] + B["11"]
    l13 = _r(l12b * pct)
    l14 = l12a + l13
    l15 = max(l8 - l14, ZERO)
    l23a = sum((A[k] for k in ("16", "17", "18", "19", "20", "21", "22")), ZERO)
    l23b = sum((B[k] for k in ("16", "17", "18", "19", "20", "21", "22")), ZERO)
    l24 = _r(l23b * pct)
    l25 = _a("line 25", carryover_operating)
    l26 = l23a + l24 + l25
    l27 = min(l15, l26)
    l28 = l15 - l27
    l29 = _a("line 29", excess_casualty)
    l31 = _a("line 31", carryover_casualty_depr)
    l37, l38 = _a("line 37", home_basis), _a("line 38", land_value)
    if l38 > l37:
        raise refuse('Form 8829', '38', "Form 8829 line 38 cannot exceed line 37.", "Form 8829 line 38 cannot exceed line 37.")
    l39 = l37 - l38
    l40 = _r(l39 * pct)
    l41 = depreciation_percentage(first_used, tax_year)
    l42 = _r(l40 * l41 / 100)
    l30 = l42
    l32 = l29 + l30 + l31
    l33 = min(l28, l32)
    l34 = l14 + l27 + l33
    l35 = _a("line 35", casualty_portion)
    if l35 > l14 + l33:
        raise refuse('Form 8829', '35', "Form 8829 line 35 cannot exceed lines 14 plus 33.", "Form 8829 line 35 cannot exceed lines 14 plus 33.")
    l36 = l34 - l35
    out.update(line8=l8, line12a=l12a, line12b=l12b, line13=l13, line14=l14, line15=l15, line23a=l23a, line23b=l23b,
               line24=l24, line25=l25, line26=l26, line27=l27, line28=l28, line29=l29, line30=l30, line31=l31, line32=l32,
               line33=l33, line34=l34, line35=l35, line36=l36, line37=l37, line38=l38, line39=l39, line40=l40, line41=l41,
               line42=l42, line43=max(l26 - l27, ZERO), line44=max(l32 - l33, ZERO), schedule_c_line30=l36)
    out["depreciation_on_form_4562_line_19j"] = first_used != f"before_{tax_year}"
    out["tax_year"] = tax_year
    return out
