"""Form 706 (Rev. 8-2025) Part II lines 13-23a: credits, net estate tax, transfer taxes, balance.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f706--2025.pdf Part II page 2;
i706--2025.pdf (Schedule P line 9 = Part II line 12 less line 15).
  17 = 13 + 14 + 15 + 16; 18 = 12 - 17; 20 = 18 + 19; 22 = 20 - 21 when 20 > 21;
  23a = 21 - 20 when 21 > 20.
Line 12 comes from taxora.form706_tax.estate_tax. Lines 13 (Schedule P, Form 706-CE), 14
(Schedule Q), 15 (section 2012 pre-1977 gift tax credit), 16 (1995 Canadian Protocol marital
credit), 19 (Schedule R Part II line 11 GST tax) and 21 (prior payments) are entered: the
schedules that produce 13, 14 and 19 aren't built, so those amounts are caller inputs and the
return must carry the schedules.

Refused (ValueError): missing or negative entries; total credits above line 12 (the form has no
instruction to carry the excess; this also enforces the Schedule P line 9 cap, line 13 at most
line 12 less line 15); an unreviewed input set.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _amt(label, value):
    if value is None:
        raise refuse('Form 706', 'see message', f"Missing Form 706 Part II line {label}; enter 0 if none.", f"Missing Form 706 Part II line {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise refuse('Form 706', 'see message', f"Form 706 Part II line {label} can't be negative.", f"Form 706 Part II line {label} can't be negative.")
    return amount


def part2_credits(*, line12, line13, line14, line15, line16, line19, line21, reviewed):
    if reviewed is not True:
        raise refuse('Form 706', 'n/a', "Form 706 Part II credits require an explicitly reviewed input set.", "Form 706 Part II credits require an explicitly reviewed input set.")
    # estate_tax() returns line 12 from the Table A rate math with extra decimal places; round it
    # half-up to whole cents here (taxora.money's explicit cent rule). Strings go through money().
    if isinstance(line12, Decimal):
        line12 = str(line12.quantize(CENT, rounding=ROUND_HALF_UP))
    l12 = _amt("12", line12)
    l13, l14, l15, l16 = (_amt(k, v) for k, v in
                          (("13", line13), ("14", line14), ("15", line15), ("16", line16)))
    l17 = l13 + l14 + l15 + l16
    if l17 > l12:
        raise refuse('Form 706', '17', "Form 706 Part II line 17 (total credits) can't be more than line 12.", "Form 706 Part II line 17 (total credits) can't be more than line 12.")
    l18 = l12 - l17
    l19 = _amt("19", line19)
    l20 = l18 + l19
    l21 = _amt("21", line21)
    return {"17": l17, "18": l18, "20": l20,
            "22": l20 - l21 if l20 > l21 else ZERO,
            "23a": l21 - l20 if l21 > l20 else ZERO}
