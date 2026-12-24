"""Schedule R (Form 1040) 2025: credit for the elderly or the disabled, Parts I-III.

Sources (official IRS 2025 text, fetched from irs.gov/pub/irs-prior):
  f1040sr--2025.pdf (sha256 9b1acf56189a88a347d38936e0792552f7466040494b73bf779af17734620b79):
    Part I boxes 1-9 by filing status and age; Part II (statement of permanent and total
    disability, needed for boxes 2, 4, 5, 6 and 9); Part III lines 10-22: line 10 $5,000
    (boxes 1, 2, 4, 7), $7,500 (3, 5, 6), $3,750 (8, 9); line 11 taxable disability income
    (box 6 adds $5,000 to the under-65 spouse's; box 5 adds both spouses'); line 12 the smaller
    of 10 and 11 when 11 is completed; line 13c = 13a + 13b; line 14 = Form 1040 line 11a;
    line 15 $7,500 (boxes 1, 2), $10,000 (3-7), $5,000 (8, 9); lines 16-22.
  i1040sr--2025.pdf (sha256 7194fa66613b2ea28fa9ed67992cc06178892b7eb461013574ea1fb239f3ff3e):
    Credit Limit Worksheet (line 21) = Form 1040 line 18 less Schedule 3 lines 1, 2 and 6l;
    Example 1 (Jesse, credit $8 from line 19 of $50) and Example 2 (Riley and Parker, no
    credit) are the hand checks. The examples round line 20 to whole dollars ($7.50 shown as
    $8); this module keeps cents, so line 20 there is 7.50.

The box choice, the Part II physician's statement and the taxable disability income are facts
the preparer enters (the instructions' tests for "retired on permanent and total disability"
and "mandatory retirement age" need records). A box that needs Part II without the statement
is refused. Nonresident aliens can't take the credit unless married to a U.S. citizen or
resident and treated as a resident (i1040sr "Who Can Take the Credit"); that fact is entered
and a False answer is refused. Exact Decimal money.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
STATUS_BOXES = {"single": (1, 2), "hoh": (1, 2), "qss": (1, 2), "mfj": (3, 4, 5, 6, 7),
                "mfs": (8, 9)}
LINE10 = {1: "5000", 2: "5000", 4: "5000", 7: "5000", 3: "7500", 5: "7500", 6: "7500",
          8: "3750", 9: "3750"}
LINE15 = {1: "7500", 2: "7500", 3: "10000", 4: "10000", 5: "10000", 6: "10000", 7: "10000",
          8: "5000", 9: "5000"}
DISABILITY_BOXES = (2, 4, 5, 6, 9)


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Schedule R (Form 1040) entry: {label}.")
    v = money(str(value))
    if v < 0:
        raise ValueError(f"Schedule R (Form 1040) {label} can't be negative.")
    return v


def schedule_r(*, filing_status, box, agi, nontaxable_social_security, other_nontaxable_pensions,
               form1040_line18, schedule3_lines_1_2_6l, disability_statement=False,
               taxable_disability_income=None, spouse_taxable_disability_income=None,
               resident_for_the_credit=True):
    """Schedule R lines 10-22 and the Credit Limit Worksheet.

    box: the Part I box (1-9) for the filing status. agi: Form 1040 line 11a (line 14).
    nontaxable_social_security: line 13a. other_nontaxable_pensions: line 13b.
    form1040_line18 and schedule3_lines_1_2_6l: the Credit Limit Worksheet lines 1 and 2.
    disability_statement: True when Part II is checked or a physician's statement is kept.
    taxable_disability_income: yours (boxes 2, 9), the disabled spouse's (box 4) or the under-65
    spouse's (box 6); with spouse_taxable_disability_income for box 5.
    """
    if resident_for_the_credit is not True:
        raise ValueError("A nonresident alien can take this credit only if married to a U.S. "
                         "citizen or resident and treated as a resident; refused.")
    if filing_status not in STATUS_BOXES:
        raise ValueError(f"Unknown filing status {filing_status!r}.")
    if type(box) is not int or box not in STATUS_BOXES[filing_status]:
        raise ValueError(f"Box {box!r} isn't a Part I box for {filing_status}: use one of "
                         f"{STATUS_BOXES[filing_status]}.")
    out = {"box": box, "10": money(LINE10[box])}
    if box in DISABILITY_BOXES:
        if disability_statement is not True:
            raise ValueError(f"Box {box} needs the Part II statement of permanent and total "
                             "disability (or a physician's statement kept with the records).")
        mine = _amt("taxable disability income", taxable_disability_income)
        if box == 6:
            out["11"] = mine + money("5000")
        elif box == 5:
            out["11"] = mine + _amt("spouse's taxable disability income",
                                    spouse_taxable_disability_income)
        else:
            out["11"] = mine
        out["12"] = min(out["10"], out["11"])
    else:
        for given in (taxable_disability_income, spouse_taxable_disability_income):
            if given is not None and money(str(given)) != 0:
                raise ValueError(f"Line 11 isn't completed for box {box}; don't enter "
                                 "disability income.")
        out["12"] = out["10"]
    out["13a"] = _amt("line 13a", nontaxable_social_security)
    out["13b"] = _amt("line 13b", other_nontaxable_pensions)
    out["13c"] = out["13a"] + out["13b"]
    out["14"] = money(str(agi))
    out["15"] = money(LINE15[box])
    out["16"] = max(out["14"] - out["15"], ZERO)
    out["17"] = (out["16"] / 2).quantize(CENT, rounding=ROUND_HALF_UP)
    out["18"] = out["13c"] + out["17"]
    line19 = out["12"] - out["18"]
    if line19 <= 0:
        out.update({"19": ZERO, "20": ZERO, "21": None, "22": ZERO,
                    "no_credit_reason": "line 19 is zero or less"})
        return out
    out["19"] = line19
    out["20"] = (line19 * Decimal("0.15")).quantize(CENT, rounding=ROUND_HALF_UP)
    w1 = _amt("Credit Limit Worksheet line 1 (Form 1040 line 18)", form1040_line18)
    w2 = _amt("Credit Limit Worksheet line 2 (Schedule 3 lines 1, 2 and 6l)",
              schedule3_lines_1_2_6l)
    w3 = w1 - w2
    out["credit_limit_worksheet"] = {"1": w1, "2": w2, "3": w3}
    if w3 <= 0:
        out.update({"21": ZERO, "22": ZERO, "no_credit_reason": "no tax left for the credit"})
        return out
    out["21"] = w3
    out["22"] = min(out["20"], w3)
    out["schedule3_6d"] = out["22"]
    return out
