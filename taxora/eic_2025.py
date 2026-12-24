"""2025 earned income credit (Form 1040 line 27a), EIC Worksheets A and B.

Sources (2025 Instructions for Form 1040, i1040gi--2025.pdf, sha256 482e9c48...):
- Steps 1-5 and Worksheets A and B for line 27a, pages 42-48: investment income limit $11,950;
  AGI and earned income limits $19,104 / $50,434 / $57,310 / $61,555 for 0 / 1 / 2 / 3+ qualifying
  children ($26,214 / $57,554 / $64,430 / $68,675 if married filing jointly); line 5 / line 10
  thresholds $10,620 ($17,730 MFJ) with no children and $23,350 ($30,470 MFJ) with children.
- The 2025 EIC Table, pages 49-59, embedded exactly in taxora/eic_table_2025.py. Married filing
  separately uses the single column when the separated-spouse rule is met (the star column note).
- Publication 596 (2025), p596--2025.pdf sha256 29e8c669...: Rule 6, $11,950 investment income.

Eligibility facts (valid SSNs, residency, age 25-64 without a child, not a qualifying child of
another person, no Form 2555, no disallowance needing Form 8862, the separated-spouse MFS rule)
are reviewed attestations passed in; this module refuses when one is missing or false and never
infers them. Calculation only; screens and printing belong to the UI work.
"""
from __future__ import annotations

from bisect import bisect_right
from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make
from taxora.eic_table_2025 import FOOTNOTES, TABLE
from taxora.money import amount, money

FORM = "Form 1040"
LINE = "27a"
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
INVESTMENT_LIMIT = Decimal("11950")
LIMIT = {False: (Decimal("19104"), Decimal("50434"), Decimal("57310"), Decimal("61555")),
         True: (Decimal("26214"), Decimal("57554"), Decimal("64430"), Decimal("68675"))}
AGI_THRESHOLD = {False: (Decimal("10620"), Decimal("23350")), True: (Decimal("17730"), Decimal("30470"))}
ATTESTATIONS = ("filer_valid_ssns", "us_resident_all_year", "not_qualifying_child_of_another",
                "no_form_2555", "no_disallowance_requiring_8862")
LOWER = tuple(row[0] for row in TABLE)
NOTES = {(lo, col): (Decimal(cut), credit) for lo, col, cut, credit in FOOTNOTES}
ZERO = Decimal("0")


class EICError(DiagnosticError):
    pass


def _refuse(line, message, fix):
    return EICError(make("blocker", FORM, line, message, fix))


def table_credit(value, children, mfj):
    """Whole-dollar credit from the 2025 EIC Table for an amount looked up from a worksheet."""
    value = Decimal(value)
    if value < 1 or value >= TABLE[-1][1]:
        return 0
    row = TABLE[bisect_right(LOWER, int(value)) - 1]
    if not row[0] <= value < row[1]:
        raise _refuse(LINE, "EIC Table lookup failed.", "Report this as a defect; the table is incomplete.")
    col = (4 if mfj else 0) + min(children, 3)
    note = NOTES.get((row[0], col))
    if note is not None and value >= note[0]:
        return 0
    return row[2 + col]


def _money(name, value, signed=False):
    try:
        v = money(value)
    except (ValueError, TypeError):
        raise _refuse(name, f"{name} must be an exact amount.", "Enter the amount as a decimal string, like 1234.56.")
    if v < 0 and not signed:
        raise _refuse(name, f"{name} can't be negative.", "Enter zero or a positive amount.")
    return v


def earned_income_worksheet_b(*, step5_earned_income, schedule_se_line3="0", schedule_se_4b_and_5a="0",
                              schedule_se_line13="0", farm_profit_no_se="0", business_profit_no_se="0",
                              statutory_employee_income="0"):
    """Worksheet B Parts 1-4: total earned income (line 4b) for self-employed filers."""
    l = {"1a": _money("Worksheet B 1a", schedule_se_line3, True),
         "1b": _money("Worksheet B 1b", schedule_se_4b_and_5a, True),
         "1d": _money("Worksheet B 1d", schedule_se_line13),
         "2a": _money("Worksheet B 2a", farm_profit_no_se, True),
         "2b": _money("Worksheet B 2b", business_profit_no_se, True),
         "3": _money("Worksheet B 3", statutory_employee_income),
         "4a": _money("Worksheet B 4a", step5_earned_income)}
    l["1c"] = l["1a"] + l["1b"]
    l["1e"] = l["1c"] - l["1d"]
    l["2c"] = l["2a"] + l["2b"]
    l["4b"] = l["1e"] + l["2c"] + l["3"] + l["4a"]
    return l


def earned_income_credit(*, filing_status, qualifying_children, earned_income, agi, investment_income,
                         attestations, worksheet="A", age_25_to_64=None, mfs_separated_rule_met=False):
    """Form 1040 line 27a for 2025.

    earned_income: Worksheet A line 1 (Step 5 earned income) or Worksheet B line 4b/6.
    qualifying_children: number of qualifying children with valid SSNs (Schedule EIC).
    age_25_to_64: required with no qualifying children; True if the filer (or either spouse on a
    joint return) was at least 25 and under 65 at the end of 2025 (Step 4).
    """
    if filing_status not in STATUSES:
        raise _refuse(LINE, "Unknown filing status.", f"Use one of {', '.join(STATUSES)}.")
    if type(qualifying_children) is not int or qualifying_children < 0:
        raise _refuse("Schedule EIC", "Qualifying child count must be a whole number.", "Enter 0 or more.")
    if worksheet not in ("A", "B"):
        raise _refuse(LINE, "Worksheet must be A or B.", "Use Worksheet B when Step 5 question 2 is Yes.")
    if type(attestations) is not dict or set(attestations) != set(ATTESTATIONS):
        raise _refuse(LINE, "Every EIC eligibility attestation is required.", f"Answer {', '.join(ATTESTATIONS)}.")
    for key in ATTESTATIONS:
        if attestations[key] is not True:
            raise _refuse(LINE, f"EIC eligibility not met: {key}.",
                          "Leave line 27a blank, or correct the reviewed eligibility answer.")
    if filing_status == "mfs" and not mfs_separated_rule_met:
        raise _refuse(LINE, "Married filing separately can't claim the EIC unless the separated-spouse rule is met.",
                      "Confirm the separated-spouse rule (Step 1, question 4), or leave line 27a blank.")
    if qualifying_children == 0 and age_25_to_64 is not True:
        raise _refuse(LINE, "With no qualifying child, the filer or spouse must be 25 to 64 at the end of 2025.",
                      "Confirm the age test in Step 4, or leave line 27a blank.")
    mfj = filing_status == "mfj"
    kids = min(qualifying_children, 3)
    earned = _money("earned income", earned_income, True)
    agi_v = _money("Form 1040 line 11b", agi, True)
    invest = _money("investment income", investment_income)
    limit = LIMIT[mfj][kids]
    first, look, line_agi, second, result = (("1", "2", "3", "5", "6") if worksheet == "A"
                                             else ("6", "7", "8", "10", "11"))
    lines = {first: earned, line_agi: agi_v}
    trace = {"worksheet": worksheet, "column": ("married filing jointly" if mfj else "single, HOH, QSS or MFS")
             + f", {kids}{'+' if kids == 3 else ''} children", "investment_income": amount(invest)}

    def done(credit, reason=None):
        out = {k: amount(v) for k, v in lines.items()}
        return {"form": FORM, "worksheet": f"EIC Worksheet {worksheet}", "lines": out,
                "credit": amount(Decimal(credit)), "1040_line_candidates": {"27a": amount(Decimal(credit))},
                "no_credit_reason": reason, "trace": trace}

    if invest > INVESTMENT_LIMIT:
        return done(0, "Investment income is more than $11,950 (Step 2).")
    if agi_v >= limit:
        return done(0, f"AGI is not less than ${limit:,} (Step 1).")
    if earned <= 0:
        return done(0, f"Earned income on line {first} is zero or less.")
    if earned >= limit:
        return done(0, f"Earned income is not less than ${limit:,}.")
    credit = Decimal(table_credit(earned, kids, mfj))
    lines[look] = credit
    if credit == 0:
        return done(0, f"Line {look} is zero.")
    if agi_v == earned:
        lines[result] = credit
        return done(credit)
    threshold = AGI_THRESHOLD[mfj][0 if kids == 0 else 1]
    if agi_v < threshold:
        lines[result] = credit
        return done(credit)
    lines[second] = Decimal(table_credit(agi_v, kids, mfj))
    lines[result] = min(lines[second], credit)
    return done(lines[result], None if lines[result] else f"Line {second} is zero.")
