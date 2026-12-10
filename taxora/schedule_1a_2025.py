"""Schedule 1-A (Form 1040) 2025, rough draft: tips, overtime, passenger-vehicle loan interest and
enhanced senior deductions, lines 1-38.

Printed captions checked against f1040s1a--2025.pdf. Caller supplies the inputs marked below.
- Line 3 = line 1 (Form 1040 line 11b) plus line 2e (Puerto Rico excluded income, caller).
- Tips (lines 4-13): line 6 = 4c + 5; line 7 = min(6, 25,000); line 10 = max(0, 3 - threshold), threshold
  150,000 or 300,000 MFJ (line 9); line 11 = line 10 / 1,000 rounded DOWN to a whole number; line 12 = 11 x 100;
  line 13 = max(0, 7 - 12).
- Overtime (lines 14a-21): line 15 = min(14c, 12,500 or 25,000 MFJ); line 18 = max(0, 3 - 150,000 or 300,000);
  line 19 = 18 / 1,000 rounded DOWN; line 20 = 19 x 100; line 21 = max(0, 15 - 20).
- Passenger-vehicle loan interest (lines 22-30): line 24 = min(23, 10,000); line 27 = max(0, 3 - 100,000 or
  200,000 MFJ); line 28 = 27 / 1,000 rounded UP; line 29 = 28 x 200; line 30 = max(0, 24 - 29).
- Enhanced senior (lines 31-37): line 33 = 31 - 32 (75,000 or 150,000 MFJ); if zero or less, line 35 = 6,000;
  otherwise line 34 = 33 x 6% and line 35 = max(0, 6,000 - 34). Line 36a/36b is the line 35 amount for each
  eligible person (caller supplies eligibility); line 37 = 36a + 36b.
- Line 38 = 13 + 21 + 30 + 37 (Form 1040 line 13b).
Defaults (rough draft): the tips and overtime eligibility, the vehicle VIN rules, and the senior SSN and age
rules are caller answers; line 2e is caller-supplied and is not otherwise computed. Refused: filing status
outside single, HOH, MFS, MFJ; negative inputs. Rough draft; no OpenTaxSolver routine for Schedule 1-A.
"""
from decimal import Decimal, ROUND_DOWN, ROUND_UP

from taxora.money import money


class Schedule1AError(ValueError):
    pass


def _amt(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise Schedule1AError(f"Schedule 1-A {label}: {exc}") from None
    if v < 0:
        raise Schedule1AError(f"Schedule 1-A {label} cannot be negative.")
    return v


def _k(x, mode):
    return (x / Decimal("1000")).to_integral_value(rounding=mode)


def deductions(*, filing_status, line1_1040_11b, line2e="0.00", line4c_tips="0.00", line5_tips="0.00",
               line14c_overtime="0.00", line23_vehicle_interest="0.00", line31_senior_magi=None,
               line36a_senior_eligible=False, line36b_spouse_eligible=False):
    if filing_status not in ("single", "hoh", "mfs", "mfj"):
        raise Schedule1AError("Unsupported filing status for Schedule 1-A.")
    joint = filing_status == "mfj"
    l3 = _amt(line1_1040_11b, "line 1") + _amt(line2e, "line 2e")
    # tips
    l6 = _amt(line4c_tips, "line 4c") + _amt(line5_tips, "line 5")
    l7 = min(l6, Decimal("25000"))
    l10 = max(Decimal("0"), l3 - (Decimal("300000") if joint else Decimal("150000")))
    l11 = _k(l10, ROUND_DOWN)
    l13 = max(Decimal("0"), l7 - l11 * 100)
    # overtime
    l15 = min(_amt(line14c_overtime, "line 14c"), Decimal("25000") if joint else Decimal("12500"))
    l18 = max(Decimal("0"), l3 - (Decimal("300000") if joint else Decimal("150000")))
    l19 = _k(l18, ROUND_DOWN)
    l21 = max(Decimal("0"), l15 - l19 * 100)
    # passenger-vehicle loan interest
    l23 = _amt(line23_vehicle_interest, "line 23")
    l24 = min(l23, Decimal("10000"))
    l27 = max(Decimal("0"), l3 - (Decimal("200000") if joint else Decimal("100000")))
    l28 = _k(l27, ROUND_UP)
    l30 = max(Decimal("0"), l24 - l28 * 200)
    # enhanced senior
    if line31_senior_magi is None:
        l35 = Decimal("6000") if (line36a_senior_eligible or line36b_spouse_eligible) else Decimal("0")
    else:
        l31 = _amt(line31_senior_magi, "line 31")
        l33 = l31 - (Decimal("150000") if joint else Decimal("75000"))
        if l33 <= 0:
            l35 = Decimal("6000")
        else:
            l34 = (l33 * Decimal("0.06")).quantize(Decimal("0.01"))
            l35 = max(Decimal("0"), Decimal("6000") - l34)
    l36a = l35 if line36a_senior_eligible else Decimal("0")
    l36b = l35 if (joint and line36b_spouse_eligible) else Decimal("0")
    l37 = l36a + l36b
    l38 = l13 + l21 + l30 + l37
    f = lambda d: f"{d:.2f}"
    return {"3": f(l3), "6": f(l6), "7": f(l7), "10": f(l10), "11": f"{l11:.0f}", "13": f(l13),
            "15": f(l15), "18": f(l18), "19": f"{l19:.0f}", "21": f(l21), "24": f(l24), "27": f(l27),
            "28": f"{l28:.0f}", "30": f(l30), "35": f(l35), "36a": f(l36a), "36b": f(l36b), "37": f(l37),
            "38": f(l38), "form1040_line13b": f(l38), "schema": "taxora/schedule-1a-draft/2025",
            "rough_draft": True, "can_file": False}
