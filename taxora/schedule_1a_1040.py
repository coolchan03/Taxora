"""Schedule 1-A (Form 1040) 2025, Additional Deductions: lines 1-38.

Source: pinned official 2025 Form Schedule 1-A (Form 1040), Additional Deductions
(`f1040s1a--2025.pdf`, SHA-256 64f97b38ff4218e2f188fd55a8aab7043556687487c82bbefe0b6dd1a956ecd4).
The printed line arithmetic and cautions are the only rules used here.

Parts:
  I   lines 1-3   MAGI amount (Form 1040 line 11b plus reviewed add-backs).
  II  lines 4a-13 No Tax on Tips. Line 4c is the larger of 4a and 4b for one
                  employer; a reviewed 4c amount may be supplied for more than one
                  employer or occupation. The line 6 cap is $25,000, and the
                  phase-out starts above $150,000 ($300,000 married filing jointly)
                  in $100 steps for each whole $1,000 of excess (floor).
  III lines 14a-21 No Tax on Overtime. Cap $12,500 ($25,000 MFJ), same threshold
                  and floor rule.
  IV  lines 22a-30 No Tax on Car Loan Interest. Columns (ii) and (iii) are reviewed
                  per vehicle; line 24 caps at $10,000; the threshold is $100,000
                  ($200,000 MFJ); every started $1,000 of excess removes $200
                  (round up).
  V   lines 31-37 Enhanced Deduction for Seniors. $6,000 reduced by 6% of MAGI over
                  $75,000 ($150,000 MFJ), not below zero. Lines 36a/36b are the
                  reviewed age and valid-SSN eligibility flags; line 36b is only for
                  a joint return.
  VI  line 38     Total additional deductions (lines 13, 21, 30 and 37).

Amounts are exact cents. Money lines are returned as two-decimal strings. Lines 11,
19 and 28 are whole-number counts and are returned as integer strings. Missing
optional lines count as zero. A Part II, III or V claim on a married-filing-separately
return is refused, as the form's cautions state.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING, ROUND_FLOOR

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Schedule 1-A (Form 1040)"
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
THOUSAND = Decimal("1000")
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
SOURCES = {
    "file": "f1040s1a--2025.pdf",
    "url": "https://www.irs.gov/pub/irs-prior/f1040s1a--2025.pdf",
    "sha256": "64f97b38ff4218e2f188fd55a8aab7043556687487c82bbefe0b6dd1a956ecd4",
    "note": "2025 Schedule 1-A (Form 1040), Additional Deductions, lines 1-38.",
}


def _refuse(line, message, fix):
    raise refuse(FORM, line, message, fix)


def _amount(value, line, label, *, required=False):
    if value is None or value == "":
        if required:
            _refuse(line, f"{label} is required.", f"Enter {label.lower()}.")
        return ZERO
    if isinstance(value, Decimal):
        value = str(value)
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        _refuse(line, f"{label} must be an amount.", f"Enter {label.lower()} as a number such as 1200.50.")
    try:
        amount = money(value)
    except ValueError:
        _refuse(line, f"{label} must be an amount with at most two decimals.",
                f"Enter {label.lower()} as a number such as 1200.50.")
    if amount < 0:
        _refuse(line, f"{label} cannot be negative.", f"Enter {label.lower()} as zero or a positive amount.")
    return amount


def _fmt(value):
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):.2f}"


def _whole(value):
    return str(int(value))


def _floor_thousands(excess):
    return (excess / THOUSAND).to_integral_value(rounding=ROUND_FLOOR)


def _ceil_thousands(excess):
    return (excess / THOUSAND).to_integral_value(rounding=ROUND_CEILING)


def schedule_1a(*, filing_status="single", line1=None, line2a="0", line2b="0", line2c="0",
                line2d="0", line4a="0", line4b="0", line4c=None, line5="0",
                line14a="0", line14b="0", line22a_ii="0", line22a_iii="0",
                line22b_ii="0", line22b_iii="0", line36a_eligible=False,
                line36b_eligible=False, reviewed=False, tax_year=2025):
    """Return 2025 Schedule 1-A lines 1-38 as exact strings.

    line1 is Form 1040 line 11b. line4c is optional: blank means the larger of
    line4a and line4b. line22a_ii/iii and line22b_ii/iii are the reviewed
    per-vehicle amounts for columns (ii) and (iii). line36a_eligible and
    line36b_eligible are reviewed true/false facts: valid SSN and born before
    January 2, 1961. line36b_eligible is refused unless filing_status is mfj.
    """
    if type(tax_year) is not int or tax_year != 2025:
        _refuse("Tax year", "Schedule 1-A is built for 2025 from the pinned 2025 form.",
                "Use tax_year 2025.")
    if reviewed is not True:
        _refuse("Review", "Review the entries and eligibility facts, then mark the workpaper reviewed.",
                "Set reviewed to true after checking the inputs.")
    if filing_status not in STATUSES:
        _refuse("Filing status", "Choose single, mfj, mfs, hoh or qss.",
                "Enter the filing status shown on Form 1040.")
    if type(line36a_eligible) is not bool or type(line36b_eligible) is not bool:
        _refuse("Line 36a", "The line 36a and 36b eligibility flags must be true or false.",
                "Answer true or false for each spouse's age and valid SSN facts.")
    if line36b_eligible and filing_status != "mfj":
        _refuse("Line 36b", "Line 36b is only for a married filing jointly return.",
                "Use line 36b only when the filing status is married filing jointly.")

    l1 = _amount(line1, "Line 1", "Form 1040 line 11b", required=True)
    l2a = _amount(line2a, "Line 2a", "Excluded Puerto Rico income")
    l2b = _amount(line2b, "Line 2b", "Form 2555 line 45")
    l2c = _amount(line2c, "Line 2c", "Form 2555 line 50")
    l2d = _amount(line2d, "Line 2d", "Form 4563 line 15")
    l4a = _amount(line4a, "Line 4a", "Qualified employee tips on Form W-2 box 7")
    l4b = _amount(line4b, "Line 4b", "Qualified tips on Form 4137 line 1 row A column (c)")
    l4c_given = None if line4c in (None, "") else _amount(line4c, "Line 4c", "Qualified employee tips")
    l5 = _amount(line5, "Line 5", "Qualified tips in the course of a trade or business")
    l14a = _amount(line14a, "Line 14a", "Qualified overtime on Form W-2 box 1")
    l14b = _amount(line14b, "Line 14b", "Qualified overtime on Form 1099-NEC or 1099-MISC")
    v22a_ii = _amount(line22a_ii, "Line 22a column (ii)", "Vehicle 1 interest deducted elsewhere")
    v22a_iii = _amount(line22a_iii, "Line 22a column (iii)", "Vehicle 1 interest on Schedule 1-A")
    v22b_ii = _amount(line22b_ii, "Line 22b column (ii)", "Vehicle 2 interest deducted elsewhere")
    v22b_iii = _amount(line22b_iii, "Line 22b column (iii)", "Vehicle 2 interest on Schedule 1-A")

    mfj = filing_status == "mfj"
    l4c = max(l4a, l4b) if l4c_given is None else l4c_given
    l6 = l4c + l5
    l7 = min(l6, Decimal("25000"))
    l14c = l14a + l14b
    l15 = min(l14c, Decimal("25000") if mfj else Decimal("12500"))
    l23 = v22a_iii + v22b_iii
    l24 = min(l23, Decimal("10000"))

    tips_claimed = any(x != ZERO for x in (l4a, l4b, l4c, l5))
    overtime_claimed = any(x != ZERO for x in (l14a, l14b))
    senior_claimed = line36a_eligible or line36b_eligible
    if filing_status == "mfs" and tips_claimed:
        _refuse("Part II", "Part II (No Tax on Tips) cannot be claimed on a married filing separately return.",
                "Claim Part II only on a joint return, or remove the qualified tips amounts.")
    if filing_status == "mfs" and overtime_claimed:
        _refuse("Part III", "Part III (No Tax on Overtime) cannot be claimed on a married filing separately return.",
                "Claim Part III only on a joint return, or remove the qualified overtime amounts.")
    if filing_status == "mfs" and senior_claimed:
        _refuse("Part V", "Part V (Enhanced Deduction for Seniors) cannot be claimed on a married filing separately return.",
                "Claim Part V only on a joint return, or clear the line 36a/36b eligibility flags.")

    # Part I
    l2e = l2a + l2b + l2c + l2d
    l3 = l1 + l2e

    # Part II: No Tax on Tips
    l8 = l3
    l9 = Decimal("300000") if mfj else Decimal("150000")
    l10 = max(ZERO, l8 - l9)
    if l10 == ZERO:
        l11 = l12 = ZERO
        l13 = l7
    else:
        l11 = _floor_thousands(l10)
        l12 = l11 * Decimal("100")
        l13 = max(ZERO, l7 - l12)

    # Part III: No Tax on Overtime
    l16 = l3
    l17 = Decimal("300000") if mfj else Decimal("150000")
    l18 = max(ZERO, l16 - l17)
    if l18 == ZERO:
        l19 = l20 = ZERO
        l21 = l15
    else:
        l19 = _floor_thousands(l18)
        l20 = l19 * Decimal("100")
        l21 = max(ZERO, l15 - l20)

    # Part IV: No Tax on Car Loan Interest
    l25 = l3
    l26 = Decimal("200000") if mfj else Decimal("100000")
    l27 = max(ZERO, l25 - l26)
    if l27 == ZERO:
        l28 = l29 = ZERO
        l30 = l24
    else:
        l28 = _ceil_thousands(l27)
        l29 = l28 * Decimal("200")
        l30 = max(ZERO, l24 - l29)

    # Part V: Enhanced Deduction for Seniors
    l31 = l3
    l32 = Decimal("150000") if mfj else Decimal("75000")
    l33 = max(ZERO, l31 - l32)
    l34 = (l33 * Decimal("0.06")).quantize(CENT, rounding=ROUND_HALF_UP) if l33 != ZERO else ZERO
    l35 = max(ZERO, Decimal("6000") - l34)
    l36a = l35 if line36a_eligible else ZERO
    l36b = l35 if (line36b_eligible and mfj) else ZERO
    l37 = l36a + l36b

    # Part VI
    l38 = l13 + l21 + l30 + l37

    money_lines = {
        "1": l1, "2a": l2a, "2b": l2b, "2c": l2c, "2d": l2d, "2e": l2e, "3": l3,
        "4a": l4a, "4b": l4b, "4c": l4c, "5": l5, "6": l6, "7": l7, "8": l8, "9": l9,
        "10": l10, "12": l12, "13": l13, "14a": l14a, "14b": l14b, "14c": l14c,
        "15": l15, "16": l16, "17": l17, "18": l18, "20": l20, "21": l21,
        "22a.ii": v22a_ii, "22a.iii": v22a_iii, "22b.ii": v22b_ii, "22b.iii": v22b_iii,
        "23": l23, "24": l24, "25": l25, "26": l26, "27": l27, "29": l29, "30": l30,
        "31": l31, "32": l32, "33": l33, "34": l34, "35": l35, "36a": l36a, "36b": l36b,
        "37": l37, "38": l38,
    }
    out = {key: _fmt(value) for key, value in money_lines.items()}
    out.update({"11": _whole(l11), "19": _whole(l19), "28": _whole(l28)})
    out.update({
        "tax_year": 2025,
        "filing_status": filing_status,
        "whole_number_lines": ["11", "19", "28"],
        "claimed_parts": {"II_tips": tips_claimed, "III_overtime": overtime_claimed,
                          "IV_car_loan": any(x != ZERO for x in (v22a_ii, v22a_iii, v22b_ii, v22b_iii)),
                          "V_seniors": senior_claimed},
        "sources": dict(SOURCES),
    })
    return out
