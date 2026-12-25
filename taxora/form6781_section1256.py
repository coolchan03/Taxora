"""Form 6781 (2025), Gains and Losses From Section 1256 Contracts and Straddles: Part I (lines 2-9), Part II (lines 10-13b) and the
Part III memo total.

Sources (pinned): f6781--2025, data/irs-v1-sources-sha256.json.
  Part I: line 2 = sum of loss (b) and gain (c) columns; line 3 = gain - loss; line 5 = 3 + 4 (1099-B adjustments entered);
  line 6 = net loss carried back (box D), entered as a positive number, only when line 5 is a net loss; line 7 = 5 + 6;
  line 8 = 40% of line 7 (short-term); line 9 = 60% of line 7 (long-term).
  Part II Section A: (f) = (e) - (d) when (e) is more, else zero; (h) = (f) - (g) when (f) is more, else zero; lines 11a/11b are the
  short- and long-term portions of the column (h) total. Section B: (f) = (d) - (e) when (d) is more, else zero; 13a/13b are the
  short- and long-term portions of the column (f) total. Part III: (e) = (c) - (d) when (c) is more (memo only).
Judgment call: the 40/60 split is taken as line 8 = 40% of line 7 rounded to the cent and line 9 = line 7 - line 8, so the two parts
always add back to line 7 (the form is silent on a cent that rounds both ways).
Refused (ValueError): box D carryback without a net loss or above the net loss; box A, B or C (mixed straddle elections) when Part II rows
are given (the instructions' election rules aren't built); each straddle row needs a term ("short" or "long"); negative amounts; an
unreviewed input.
Not built: mixed straddle elections, the loss-deferral rules beyond column (g), the net section 1256 contracts loss carryback to Form 1040
amended returns.

tax_year=2026: f6781--2026.pdf (sha256 40cf032e...). Same Parts I-III arithmetic as printed on the 2026 form.
"""
from decimal import Decimal

from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 6781', 'n/a', f"Form 6781 {label} cannot be negative.", f"Form 6781 {label} cannot be negative.")
    return m


def _term(row):
    if row.get("term") not in ("short", "long"):
        raise refuse('Form 6781', 'n/a', "Form 6781 each straddle row needs a term of 'short' or 'long'.", "Form 6781 each straddle row needs a term of 'short' or 'long'.")
    return row["term"]


def form6781(*, contracts=(), form_1099b_adjustment="0", box_d=False, carryback="0", loss_rows=(), gain_rows=(),
             unrecognized_rows=(), mixed_straddle_box=False, reviewed, tax_year=2025):
    """contracts: dicts {"loss","gain"} (account lines, positive magnitudes). Adjustment may be negative."""
    if tax_year not in (2025, 2026):
        raise refuse('Form 6781', 'n/a', "Form 6781 is built for 2025 and 2026.", "Form 6781 is built for 2025 and 2026.")
    if reviewed is not True:
        raise refuse('Form 6781', 'n/a', "Form 6781 requires an explicitly reviewed input set.", "Form 6781 requires an explicitly reviewed input set.")
    if mixed_straddle_box and (loss_rows or gain_rows):
        raise refuse('Form 6781', 'n/a', "Form 6781 mixed straddle elections (boxes A-C) with Part II rows are not built.", "Form 6781 mixed straddle elections (boxes A-C) with Part II rows are not built.")
    loss = sum((_a("loss", c.get("loss", "0")) for c in contracts), ZERO)
    gain = sum((_a("gain", c.get("gain", "0")) for c in contracts), ZERO)
    l3 = gain - loss
    l4 = money(form_1099b_adjustment if isinstance(form_1099b_adjustment, str) else str(form_1099b_adjustment))
    l5 = l3 + l4
    l6 = _a("line 6", carryback)
    if l6 > 0 and not (box_d and l5 < 0 and l6 <= -l5):
        raise refuse('Form 6781', '6', "Form 6781 line 6 needs box D, a net loss on line 5, and an amount not above that loss.", "Form 6781 line 6 needs box D, a net loss on line 5, and an amount not above that loss.")
    l7 = l5 + l6
    l8 = (l7 * Decimal("0.40")).quantize(CENT, rounding="ROUND_HALF_UP")
    r = {"line2_loss": loss, "line2_gain": gain, "line3": l3, "line5": l5, "line6": l6, "line7": l7, "line8": l8,
         "line9": l7 - l8}
    st = lt = ZERO
    for row in loss_rows:
        d, e, g = _a("column (d)", row["gross"]), _a("column (e)", row["cost"]), _a("column (g)", row.get("unrecognized", "0"))
        f = max(ZERO, e - d)
        h = max(ZERO, f - g)
        if _term(row) == "short":
            st += h
        else:
            lt += h
    r.update(line11a=st, line11b=lt)
    st = lt = ZERO
    for row in gain_rows:
        d, e = _a("column (d)", row["gross"]), _a("column (e)", row["cost"])
        f = max(ZERO, d - e)
        if _term(row) == "short":
            st += f
        else:
            lt += f
    r.update(line13a=st, line13b=lt)
    r["part3_unrecognized"] = sum((max(ZERO, _a("fmv", u["fmv"]) - _a("cost", u["cost"])) for u in unrecognized_rows), ZERO)
    return r
