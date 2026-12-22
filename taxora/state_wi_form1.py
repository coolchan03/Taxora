"""Wisconsin 2025 Form 1 (full-year resident).

Sources (pinned in data/wi-2025-sources-sha256.json): 2025-Form1.pdf and 2025-Form1-Inst.pdf. Whole dollars ("NO CENTS").
Data: data/wi-2025-standard-deduction.json is the printed 2025 Standard Deduction Table (pages 35-37).
  3 = 1 + 2; 5 = 3 + 4; 7 = 5 - 6; 8 = table on line 7; 9 = 7 - 8 (not below zero); 10a = $700 per exemption,
  10b = $250 per 65-or-older filer; 11 = 9 - 10c (not below zero).
  12: under $100,000 the Tax Table (rows of $100, tax at the row midpoint; rows 0-20, 20-40, 40-100 and 100-200 as
  printed), at $100,000 or more the Tax Computation Worksheet. The rates 3.50/4.40/5.30/7.65% and breakpoints
  reproduce every printed table row (checked 2026-12-22 against the pinned booklet).
  13 itemized deduction credit = 5% x (federal medical + interest + charity + casualty - line 8), if positive.
  18 married couple credit = 3% x the smaller spouse's qualified earned income, up to $16,000 ($480), joint only.
  22 = 12 - (13..20), not below zero; 25 = 33% of the federal retirement plan penalty; 27 = 22 + 23 + 24 + 25 + 26.
  37 = 28 + 29 + 30 + 31 + 32 + 33 + 34 + 35; 40 = 37 - 27; 43 = 27 - 37.
Refused: part-year and nonresident (Form 1NPR), unreviewed input, unknown status, a person claimed as a dependent
(page 15 standard deduction), credit or exemption counts above the people entered, married couple credit unless joint.
Entered, not computed: Schedule I, AD and SB amounts, school property tax credit, WI-2441, blind worker, working families,
Schedule CR and OS credits, use tax, donations, other penalties, earned income, farmland, homestead, veterans credits.
Not built: those schedules and tables, Schedule U interest, Form 1NPR.
"""
import json
from decimal import Decimal
from pathlib import Path

from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole

STATUSES = ("single", "hoh", "mfj", "mfs")
# status: (top of 3.50%, top of 4.40%, top of 5.30%) and the worksheet subtraction amounts
BRACKETS = {"single": (14680, 50480, 323290), "mfj": (19580, 67300, 431060), "mfs": (9790, 33650, 215530)}
_TABLE = Path(__file__).resolve().parent.parent / "data" / "wi-2025-standard-deduction.json"


def standard_deduction(filing_status, wisconsin_income):
    require_state_package("WI")
    if filing_status not in STATUSES:
        raise ValueError("Wisconsin Form 1 filing status must be one of " + ", ".join(STATUSES) + ".")
    income = max(ZERO, signed(wisconsin_income))
    column = {"single": 2, "mfj": 3, "mfs": 4, "hoh": 5}[filing_status]
    for row in json.loads(_TABLE.read_text(encoding="utf-8"))["rows"]:
        if row[0] <= income < row[1]:
            return Decimal(row[column])
    return ZERO


def tax(filing_status, taxable_income):
    """Line 12."""
    require_state_package("WI")
    if filing_status not in STATUSES:
        raise ValueError("Wisconsin Form 1 filing status must be one of " + ", ".join(STATUSES) + ".")
    t = amount("Wisconsin Form 1", "line 11", taxable_income)
    a, b, c = BRACKETS["single" if filing_status == "hoh" else filing_status]
    if t < 100000:
        if t < 100:
            return Decimal(0 if t < 20 else 1 if t < 40 else 2)
        t = Decimal(150) if t < 200 else t // 100 * 100 + 50
    low, mid = Decimal(a), Decimal(b - a)
    parts = min(t, low) * Decimal("0.035")
    parts += min(max(ZERO, t - a), mid) * Decimal("0.044")
    parts += min(max(ZERO, t - b), Decimal(c - b)) * Decimal("0.053")
    parts += max(ZERO, t - c) * Decimal("0.0765")
    return whole(parts)


def compute_form1(*, filing_status, federal_agi, exemptions, schedule_i="0", additions="0", subtractions="0",
                  age_65_filers=0, itemized_medical="0", itemized_interest="0", itemized_charity="0",
                  itemized_casualty="0", spouse_earned_income=None, other_nonrefundable_credits="0", use_tax=None,
                  donations="0", retirement_penalty="0", other_penalties="0", withholding="0", estimated_payments="0",
                  other_refundable="0", claimed_as_dependent=False, part_year_or_nonresident=False, reviewed=False):
    require_state_package("WI")
    check_common("Wisconsin Form 1", reviewed=reviewed, part_year_or_nonresident=part_year_or_nonresident,
                 filing_status=filing_status, statuses=STATUSES)
    if claimed_as_dependent:
        raise ValueError("Wisconsin Form 1 for a person claimed as a dependent (page 15) is not supported.")
    if use_tax is None:
        raise ValueError("Wisconsin Form 1 line 23 use tax must be entered (enter 0 when none is owed).")
    people = 2 if filing_status == "mfj" else 1
    n = count("Wisconsin Form 1", "exemptions", exemptions)
    old = count("Wisconsin Form 1", "65 or older filers", age_65_filers, people)
    if old > n:
        raise ValueError("Wisconsin Form 1 line 10b needs a line 10a exemption for each 65 or older filer.")
    a = lambda label, v: amount("Wisconsin Form 1", label, v)
    l = {"1": signed(federal_agi), "2": signed(schedule_i)}
    l["3"] = l["1"] + l["2"]
    l["4"], l["6"] = a("line 4", additions), a("line 6", subtractions)
    l["5"] = l["3"] + l["4"]
    l["7"] = l["5"] - l["6"]
    l["8"] = standard_deduction(filing_status, str(l["7"]))
    l["9"] = max(ZERO, l["7"] - l["8"])
    l["10a"], l["10b"] = Decimal(700 * n), Decimal(250 * old)
    l["10c"] = l["10a"] + l["10b"]
    l["11"] = max(ZERO, l["9"] - l["10c"])
    l["12"] = tax(filing_status, str(l["11"]))
    itemized = sum((a("Schedule 1", v) for v in (itemized_medical, itemized_interest, itemized_charity,
                                                  itemized_casualty)), ZERO)
    l["13"] = whole(max(ZERO, itemized - l["8"]) * Decimal("0.05"))
    l["18"] = ZERO
    if spouse_earned_income is not None:
        if filing_status != "mfj" or len(spouse_earned_income) != 2:
            raise ValueError("Wisconsin Schedule 2 needs a joint return and both spouses' qualified earned income.")
        smaller = min(a("Schedule 2", v) for v in spouse_earned_income)
        l["18"] = whole(min(smaller, Decimal(16000)) * Decimal("0.03"))
    l["21"] = l["13"] + l["18"] + a("lines 14-20", other_nonrefundable_credits)
    l["22"] = max(ZERO, l["12"] - l["21"])
    l["23"], l["24"] = a("line 23", use_tax), a("line 24", donations)
    l["25"] = whole(a("line 25", retirement_penalty) * Decimal("0.33"))
    l["26"] = a("line 26", other_penalties)
    l["27"] = sum((l[str(i)] for i in range(22, 27)), ZERO)
    l["28"], l["29"] = a("line 28", withholding), a("line 29", estimated_payments)
    l["37"] = l["28"] + l["29"] + a("lines 30-35", other_refundable)
    l["40"] = max(ZERO, l["37"] - l["27"])
    l["43"] = max(ZERO, l["27"] - l["37"])
    return l
