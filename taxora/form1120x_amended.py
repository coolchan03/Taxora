"""Form 1120-X (Rev. December 2025), Amended U.S. Corporation Income Tax Return: Part I lines 1-12 with columns (a) original,
(b) net change and (c) correct amount.

Sources (pinned): f1120x and i1120x (Rev. December 2025), data/irs-v1b-sources-sha256.json.
  line 3 = 1 - 2 (per column); line 5d = 5a + 5b - 5c; line 7 = column (c) of lines 5d through 6 (5d + 5e + 5f + 5g + 6);
  line 9 = 7 - 8; line 10 tax due = line 4 column (c) - line 9 when positive; line 11 overpayment = line 9 - line 4 column (c)
  when positive; line 12 credited to estimated tax plus refunded must equal line 11.
  column (b) = column (c) - column (a) for the entered lines.
Refused (ValueError): a changed line missing either column; negative amounts on payment lines; a negative line 9; line 12 not equal to
line 11; both tax due and an overpayment; an unreviewed input.
Entered, not computed: the corrected amounts, line 6 (payments with or after the original return), line 8 (original overpayment).
Not built: elections (questions A and B), Part II explanation text, carryback claim box, Form 4466 interplay.
"""
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
LINES = ("1", "2", "4", "5a", "5b", "5c", "5e", "5f", "5g")


def _s(v):
    return money(v if isinstance(v, str) else str(v))


def _col(d):
    for k in LINES:
        if k not in d:
            raise ValueError(f"Form 1120-X needs line {k} in both column (a) and column (c) (use 0 for none).")
    v = {k: _s(d[k]) for k in LINES}
    for k in LINES[3:]:
        if v[k] < 0:
            raise ValueError(f"Form 1120-X line {k} can't be negative.")
    return v


def amend(*, original, corrected, paid_with_original_line6="0", prior_overpayment_line8="0", credited_to_estimated="0",
          refunded="0", reviewed):
    if reviewed is not True:
        raise ValueError("Form 1120-X requires an explicitly reviewed input set.")
    a, c = _col(original), _col(corrected)
    l6, l8 = _s(paid_with_original_line6), _s(prior_overpayment_line8)
    if l6 < 0 or l8 < 0:
        raise ValueError("Form 1120-X lines 6 and 8 can't be negative.")
    l5d = c["5a"] + c["5b"] - c["5c"]
    l7 = l5d + c["5e"] + c["5f"] + c["5g"] + l6
    l9 = l7 - l8
    if l9 < 0:
        raise ValueError("Form 1120-X line 9 is less than zero; see the instructions.")
    tax = c["4"]
    l10, l11 = max(ZERO, tax - l9), max(ZERO, l9 - tax)
    l12 = _s(credited_to_estimated) + _s(refunded)
    if l11 > 0 and l12 != l11:
        raise ValueError("Form 1120-X line 12 (credited plus refunded) must equal line 11.")
    if l11 == 0 and l12 != 0:
        raise ValueError("Form 1120-X line 12 needs an overpayment on line 11.")
    cols = {k: {"a": a[k], "c": c[k], "b": c[k] - a[k]} for k in LINES}
    cols["3"] = {"a": a["1"] - a["2"], "c": c["1"] - c["2"]}
    cols["3"]["b"] = cols["3"]["c"] - cols["3"]["a"]
    return {"columns": cols, "line5d": l5d, "line7": l7, "line9": l9, "line10": l10, "line11": l11, "line12": l12}
