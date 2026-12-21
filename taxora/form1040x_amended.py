"""Form 1040-X (Rev. December 2025), Amended U.S. Individual Income Tax Return: lines 1-23 with columns A (original), B (net change)
and C (correct amount).

Sources (pinned): f1040x and i1040x (Rev. December 2025), data/irs-v1b-sources-sha256.json.
  per column: line 3 = 1 - 2; line 5 = 3 - (4a + 4b), and in column C zero when negative; line 8 = 6 - 7, not below zero; line 11 = 8 + 10;
  column B = column C - column A for lines 1-15 (an increase positive, a decrease negative).
  line 17 = column C of lines 12 through 15 plus line 16; line 19 = 17 - 18 (a negative result needs the instructions: refused);
  line 20 = 11C - 19 when positive; line 21 = 19 - 11C when positive (overpayment); line 22 refunded + line 23 applied = line 21.
Refused (ValueError): column C inputs missing for a changed line (every entered line needs both A and C); a negative line 19; line 22 plus
line 23 not equal to line 21; both an amount owed and an overpayment; negative amounts in lines 16, 18, 22, 23; an unreviewed input.
Entered, not computed: the corrected amounts themselves (line 1 through 15 column C come from the corrected return), lines 16, 18,
the Part II explanation and Part III dependents counts.
Not built: NOL and general business credit carryback checkboxes, Part I dependents, Part II explanation text, presidential fund box.
"""
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Form 1040-X"
ZERO = Decimal("0.00")
INPUT_LINES = ("1", "2", "4a", "4b", "6", "7", "10", "12", "13", "14", "15")


def _s(label, v):
    return money(v if isinstance(v, str) else str(v))


def _col(d):
    for k in INPUT_LINES:
        if k not in d:
            raise refuse(FORM, k, f"Form 1040-X needs line {k} in both column A and column C (use 0 for none).",
                         f"Enter line {k} in column A (original) and column C (corrected); use 0 if none.")
    v = {k: _s(k, d[k]) for k in INPUT_LINES}
    for k in ("12", "13", "14", "15", "4a", "4b", "7", "10", "6", "2"):
        if v[k] < 0:
            raise refuse(FORM, k, f"Form 1040-X line {k} can't be negative.",
                         f"Enter Form 1040-X line {k} as zero or a positive amount.")
    return v


def _derive(v, floor_line5):
    l3 = v["1"] - v["2"]
    l5 = l3 - (v["4a"] + v["4b"])
    if floor_line5 and l5 < 0:
        l5 = ZERO
    l8 = max(ZERO, v["6"] - v["7"])
    l11 = l8 + v["10"]
    return {"3": l3, "5": l5, "8": l8, "11": l11}


def amend(*, original, corrected, paid_line16="0", overpayment_line18="0", refunded_line22="0", applied_line23="0", reviewed):
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 1040-X requires an explicitly reviewed input set.",
                     "Review every line with the taxpayer, then mark the input set reviewed.")
    a, c = _col(original), _col(corrected)
    da, dc = _derive(a, False), _derive(c, True)
    l16, l18 = _s("line 16", paid_line16), _s("line 18", overpayment_line18)
    l22, l23 = _s("line 22", refunded_line22), _s("line 23", applied_line23)
    if min(l16, l18, l22, l23) < 0:
        raise refuse(FORM, "16-23", "Form 1040-X lines 16, 18, 22 and 23 can't be negative.",
                     "Enter lines 16, 18, 22 and 23 as zero or positive amounts.")
    l17 = c["12"] + c["13"] + c["14"] + c["15"] + l16
    l19 = l17 - l18
    if l19 < 0:
        raise refuse(FORM, "19", "Form 1040-X line 19 is less than zero; see the instructions.",
                     "Correct line 17 or line 18 so line 19 is zero or more; follow the instructions if line 19 is below zero.")
    l20 = max(ZERO, dc["11"] - l19)
    l21 = max(ZERO, l19 - dc["11"])
    if l21 > 0 and l22 + l23 != l21:
        raise refuse(FORM, "22", "Form 1040-X lines 22 and 23 must add up to line 21.",
                     "Correct line 22 (refund) and line 23 (applied to estimated tax) so they add up to line 21.")
    if l21 == 0 and (l22 or l23):
        raise refuse(FORM, "21", "Form 1040-X lines 22 and 23 need an overpayment on line 21.",
                     "Correct line 19 so line 21 shows an overpayment, or enter 0 on lines 22 and 23.")
    cols = {k: {"A": a[k], "C": c[k], "B": c[k] - a[k]} for k in INPUT_LINES}
    cols.update({k: {"A": da[k], "C": dc[k], "B": dc[k] - da[k]} for k in da})
    return {"columns": cols, "line16": l16, "line17": l17, "line18": l18, "line19": l19, "line20": l20, "line21": l21,
            "line22": l22, "line23": l23}
