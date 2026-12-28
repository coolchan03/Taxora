"""Form 706 Schedule T (Section 2032A Property Valuation), 2025: Part II column totals, the 2032A ceiling and the
50% / 25% adjusted-value tests.

Sources (pinned in data/irs-2025-pdf-sha256.json): f706st--2025.pdf (Schedule T, Aug. 2025) and i706--2025.pdf
(Instructions for Form 706, Rev. 9-2025), "Election of Special-Use Valuation" (the $1,420,000 ceiling for decedents
dying in 2025 and the percentage tests 7a and 7b).
Built:
  Part II line 2 gross estate as adjusted under 2032A(b)(3)(A) (entered);
  lines 7, 11, 15 column totals, 9, 13, 17 totals including the additional-page totals on lines 8, 12, 16;
  ceiling: line 9 column (d) full value less column (f) qualified-use value, against the 2025 ceiling of 1,420,000;
  test 7a: (real property on lines 9 and 13 column (e) + personal property on line 17) / line 2 >= 50%;
  test 7b: real property on lines 9 and 13 column (e) / line 2 >= 25% (tested by cross-multiplication).
Refused (ValueError): negatives; a qualified-use value above full value on a line 6 row; an adjusted value above the
full value; a line 2 amount of zero or less; unreviewed inputs; protective elections (no amounts are computed).
Not built: the ownership and material participation tests, GST tax savings, Part IV, Form 706-A recapture.
Entered amounts that are not computed here: line 2 (the adjusted gross estate figure).
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
CEILING_2025 = Decimal("1420000.00")


def _row(kind, row, labels):
    out = []
    for lab in labels:
        v = row[lab]
        if not isinstance(v, str) and not isinstance(v, int):
            raise refuse('Form 706', 'n/a', f"Schedule T {kind} {lab} must be a string or integer amount.", f"Schedule T {kind} {lab} must be a string or integer amount.")
        m = money(v if isinstance(v, str) else str(v))
        if m < 0:
            raise refuse('Form 706', 'n/a', f"Schedule T {kind} {lab} cannot be negative.", f"Schedule T {kind} {lab} cannot be negative.")
        out.append(m)
    return out


def schedule_t(*, line2_adjusted_gross_estate, line6_rows, line8_additional, line10_rows, line12_additional,
               line14_rows, line16_additional, reviewed):
    """line6_rows / line10_rows: [{"d": full value, "e": adjusted value, "f": qualified-use value}];
    line14_rows: [{"d": adjusted value}]; additional totals: {"d","e","f"} (lines 6/10) or {"d"} (line 14).
    Returns the Part II totals and the ceiling and percentage results."""
    if reviewed is not True:
        raise refuse('Form 706', 'n/a', "Schedule T requires an explicitly reviewed input set.", "Schedule T requires an explicitly reviewed input set.")
    ge = money(line2_adjusted_gross_estate if isinstance(line2_adjusted_gross_estate, str)
               else str(line2_adjusted_gross_estate))
    if ge <= 0:
        raise refuse('Form 706', '2', "Schedule T line 2 adjusted gross estate must be above zero.", "Schedule T line 2 adjusted gross estate must be above zero.")

    def totals(rows, extra, labels, kind):
        tot = [ZERO] * len(labels)
        for r in rows:
            vals = _row(kind, r, labels)
            if len(labels) == 3 and (vals[1] > vals[0] or vals[2] > vals[0]):
                raise refuse('Form 706', 'n/a', f"Schedule T {kind}: adjusted and qualified-use values cannot exceed full value.", f"Schedule T {kind}: adjusted and qualified-use values cannot exceed full value.")
            tot = [a + b for a, b in zip(tot, vals)]
        ex = _row(kind + " additional", extra, labels)
        return tot, ex

    l6, l8 = totals(line6_rows, line8_additional, ("d", "e", "f"), "line 6")
    l10, l12 = totals(line10_rows, line12_additional, ("d", "e", "f"), "line 10")
    l14, l16 = totals(line14_rows, line16_additional, ("d",), "line 14")
    l9 = [a + b for a, b in zip(l6, l8)]
    l13 = [a + b for a, b in zip(l10, l12)]
    l17 = l14[0] + l16[0]
    reduction = l9[0] - l9[2]
    real_adj = l9[1] + l13[1]
    all_adj = real_adj + l17
    return {
        "line7": tuple(l6), "line9": tuple(l9), "line11": tuple(l10), "line13": tuple(l13),
        "line15": l14[0], "line17": l17,
        "reduction": reduction, "ceiling": CEILING_2025,
        "within_ceiling": reduction <= CEILING_2025,
        "excess_over_ceiling": max(ZERO, reduction - CEILING_2025),
        "test_7a_adjusted_value": all_adj, "test_7a_met": all_adj * 100 >= ge * 50,
        "test_7b_adjusted_value": real_adj, "test_7b_met": real_adj * 100 >= ge * 25,
    }
