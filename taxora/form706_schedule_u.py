"""Form 706 (Rev. 8-2025) Schedule U Qualified Conservation Easement Exclusion, lines 4-20, into
Part V item 12.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f706su--2025.pdf; i706--2025.pdf
(Schedule U: "The exclusion is the lesser of the applicable percentage of the value of land (after
certain reductions) ... or $500,000").
  6 = 4 + 5; 8 = 6 - 7; 9 = 8 x 30%; if line 10 >= line 9, line 14 = 0.40 (skip 11-13); otherwise
  11 = 10 / 8 to 3 decimals (stop, no exclusion, if 11 <= 0.100); 12 = 0.300 - 11 rounded UP to the next
  hundredth (0.030 = 0.03, 0.031 = 0.04); 13 = 12 x 2.0; 14 = 0.40 - 13; 17 = 7 + 15 + 16;
  18 = 4 - 17; 19 = 18 x 14; 20 = smaller of 19 or the $500,000 limit.
Entered by the caller (estate tax values, per the instructions): 4, 5, 7, 10, 15 (section 2055(f)
deduction), 16 (indebtedness). Lines 1-3 (descriptions, the 3-year family ownership test) are
attestations: line 2's answer must be Yes.

Refused (ValueError): line 2 not Yes; line 8 not above zero; line 18 below zero (reductions above the
land value); missing or negative entries; unreviewed. A line 11 of 0.100 or less returns an exclusion of 0
with the reason, per the form's own stop note.
Date-of-contribution worksheet (``contribution_date_values``): lines 4, 5, 7 and 10 at the date of the
contribution give worksheet lines 6-14, whose line 14 goes on Schedule U line 14 (i706 Schedule U Caution).
Not built: the qualified-organization and perpetuity tests, and the recapture under section 2031(c)(5).
"""
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

from taxora.money import CENT, money

ZERO = Decimal("0.00")
LIMIT = Decimal("500000.00")
THIRTY = Decimal("0.30")
FORTY = Decimal("0.40")
THOUSANDTH = Decimal("0.001")
HUNDREDTH = Decimal("0.01")


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Form 706 Schedule U line {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise ValueError(f"Form 706 Schedule U line {label} can't be negative.")
    return amount


def _lines_6_to_14(l4, l5, l7, l10):
    """Lines 6-14; returns (lines, line 14 or None when line 11 is 0.100 or less)."""
    l6 = l4 + l5
    l8 = l6 - l7
    if l8 <= 0:
        raise ValueError("Form 706 Schedule U line 8 must be above zero.")
    l9 = (l8 * THIRTY).quantize(CENT, rounding=ROUND_HALF_UP)
    out = {"6": l6, "8": l8, "9": l9}
    if l10 >= l9:
        return out, FORTY
    l11 = (l10 / l8).quantize(THOUSANDTH, rounding=ROUND_HALF_UP)
    out["11"] = l11
    if l11 <= Decimal("0.100"):
        return out, None
    l12 = (Decimal("0.300") - l11).quantize(HUNDREDTH, rounding=ROUND_CEILING)
    l13 = l12 * 2
    out.update({"12": l12, "13": l13})
    return out, FORTY - l13


def schedule_u(*, line2_family_owned_3_years, line4, line5, line7, line10, line15, line16, reviewed,
               contribution_date_values=None):
    """contribution_date_values: {"line4", "line5", "line7", "line10"} as of the date the easement was
    contributed, when they differ from the estate tax values (i706 Schedule U Caution): lines 6-14 are
    then figured on that worksheet, its line 14 goes on Schedule U line 14, and lines 4, 7 and 15-20 use
    the estate tax values ("worksheet attached")."""
    if reviewed is not True:
        raise ValueError("Form 706 Schedule U requires an explicitly reviewed input set.")
    if line2_family_owned_3_years is not True:
        raise ValueError("Form 706 Schedule U line 2 must be Yes (family ownership for the 3-year "
                         "period); otherwise the land doesn't qualify.")
    l4, l5, l7, l10, l15, l16 = (_amt(k, v) for k, v in (
        ("4", line4), ("5", line5), ("7", line7), ("10", line10), ("15", line15),
        ("16", line16)))
    worksheet = None
    if contribution_date_values is not None:
        c = contribution_date_values
        if type(c) is not dict or set(c) != {"line4", "line5", "line7", "line10"}:
            raise ValueError("Schedule U contribution_date_values needs line4, line5, line7 and line10.")
        cw = {k: _amt(f"{k[4:]} (date of contribution)", c[k]) for k in c}
        lines, l14 = _lines_6_to_14(cw["line4"], cw["line5"], cw["line7"], cw["line10"])
        worksheet = {"4": cw["line4"], "5": cw["line5"], "7": cw["line7"], "10": cw["line10"], **lines,
                     "14": l14}
        out = {"worksheet": worksheet, "worksheet_attached": True}
    else:
        lines, l14 = _lines_6_to_14(l4, l5, l7, l10)
        out = dict(lines)
    if l14 is None:
        out.update({"20": ZERO, "reason": "line 11 is 0.100 or less: no exclusion"})
        return out
    l17 = l7 + l15 + l16
    l18 = l4 - l17
    if l18 < 0:
        raise ValueError("Form 706 Schedule U line 18 is below zero; the reductions exceed the land.")
    l19 = (l18 * l14).quantize(CENT, rounding=ROUND_HALF_UP)
    out.update({"14": l14, "17": l17, "18": l18, "19": l19, "20": min(l19, LIMIT),
                "part5_item_12": min(l19, LIMIT)})
    return out
