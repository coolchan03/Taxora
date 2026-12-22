"""Ohio 2025 IT 1040 (full-year resident, nonbusiness income only).

Sources (pinned in data/oh-2025-sources-sha256.json): the 2025 Ohio IT 1040 / SD 100 instruction booklet and the
2025 Ohio IT 1040 bundle (form and schedules). Whole dollars (bundle: "Use whole dollars only").
  3 = 1 + 2a - 2b. MAGI = line 3 plus any business income deduction (refused here, so MAGI = line 3).
  4 exemption per person (booklet line 4 table): MAGI 40,000 or less $2,400; to 80,000 $2,150; to 749,999 $1,900;
  750,000 or more $0. A person who can be claimed on another return gets no exemption.
  5 = 3 - 4, not below zero; 7 = 5 (no business income).
  8a (2025 Nonbusiness income brackets, ORC 5747.02): 26,050 or less 0; to 100,000 $342 + 2.75% of the excess over 26,050;
  over 100,000 $2,394.32 + 3.125% of the excess over 100,000. The base amounts are used as printed; $2,394.32 does not
  equal $342 + 2.75% x 73,950 ($2,375.63), see KNOWN_ISSUES.md OH-1040.
  Schedule of Credits (all nonrefundable): line 2 retirement income credit (Table 2: MAGI less exemptions under 100,000),
  line 4 senior citizen $50 per return (same limit, 65 or older), line 9 exemption credit $20 per exemption when MAGI less
  exemptions is under 30,000, line 11 = line 1 less lines 2-10, line 12 joint filing credit (20/15/10/5% of line 11 at
  25,000/50,000/75,000, $650 maximum, MAGI under 750,000, each spouse 500 or more of qualifying income).
  Form: 9 = credits, 10 = 8c - 9 (not below zero), 13 = 10 + 11 + 12, 17 = 14 + 15 + 16, 20 = 13 - 17, 23 = 17 - 13.
Refused: part-year and nonresident, business income or business income deduction, unreviewed input, unknown status,
exemption counts above the people entered, credit inputs below zero.
Entered, not computed: Schedule of Adjustments totals (lines 2a, 2b), lump sum, child care, displaced worker, campaign,
and every other nonrefundable credit (one "other_credits" amount, lines 3, 5-8, 13-39), interest penalty, use tax, refundable credits.
Not built: those schedules and worksheets, school district income tax (SD 100), Schedule of Business Income, IT NRS.
"""
from decimal import Decimal

from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole

STATUSES = ("single", "hoh", "widowed", "mfj", "mfs")
RETIREMENT_TABLE = ((500, 0), (1500, 25), (3000, 50), (5000, 80), (8000, 130))


def exemption_per_person(magi):
    require_state_package("OH")
    m = signed(magi)
    if m <= 40000:
        return Decimal(2400)
    if m <= 80000:
        return Decimal(2150)
    return Decimal(1900) if m < 750000 else ZERO


def nonbusiness_tax(taxable):
    require_state_package("OH")
    t = amount("Ohio IT 1040", "line 7", taxable)
    if t <= 26050:
        return ZERO
    if t <= 100000:
        return whole(Decimal(342) + (t - 26050) * Decimal("0.0275"))
    return whole(Decimal("2394.32") + (t - 100000) * Decimal("0.03125"))


def compute_it1040(*, filing_status, federal_agi, additions="0", deductions="0", exemptions=None,
                   claimed_as_dependent=False, retirement_income="0", age_65_or_older=False,
                   both_spouses_have_qualifying_income=False, other_credits="0", interest_penalty="0", use_tax=None,
                   withholding="0", estimated_payments="0", refundable_credits="0", business_income="0",
                   part_year_or_nonresident=False, reviewed=False):
    require_state_package("OH")
    check_common("Ohio IT 1040", reviewed=reviewed, part_year_or_nonresident=part_year_or_nonresident,
                 filing_status=filing_status, statuses=STATUSES)
    if amount("Ohio IT 1040", "business income", business_income):
        raise ValueError("Ohio IT 1040 business income (Schedule of Business Income) is not supported.")
    if use_tax is None:
        raise ValueError("Ohio IT 1040 line 12 use tax must be entered (enter 0 when none is owed).")
    people = 2 if filing_status == "mfj" else 1
    if exemptions is None:
        raise ValueError("Ohio IT 1040 number of exemptions must be entered.")
    n = count("Ohio IT 1040", "exemptions", exemptions)
    if claimed_as_dependent and n > people - 1:
        raise ValueError("Ohio IT 1040 a person claimed as a dependent gets no exemption.")
    l = {"1": signed(federal_agi), "2a": amount("Ohio IT 1040", "line 2a", additions),
         "2b": amount("Ohio IT 1040", "line 2b", deductions)}
    l["3"] = l["1"] + l["2a"] - l["2b"]
    magi = l["3"]
    l["4"] = exemption_per_person(str(magi)) * n
    l["5"] = max(ZERO, l["3"] - l["4"])
    l["6"], l["7"] = ZERO, l["5"]
    l["8a"] = nonbusiness_tax(str(l["7"]))
    l["8b"], l["8c"] = ZERO, l["8a"]
    reduced = magi - l["4"]
    ret = amount("Ohio IT 1040", "retirement income", retirement_income)
    l["C2"] = ZERO
    if ret and reduced < 100000:
        l["C2"] = next((Decimal(c) for top, c in RETIREMENT_TABLE if ret <= top), Decimal(200))
    l["C4"] = Decimal(50) if age_65_or_older and reduced < 100000 else ZERO
    l["C9"] = Decimal(20) * n if reduced < 30000 else ZERO
    l["C11"] = max(ZERO, l["8c"] - l["C2"] - l["C4"] - l["C9"])
    l["C12"] = ZERO
    if filing_status == "mfj" and both_spouses_have_qualifying_income and magi < 750000:
        pct = "0.20" if reduced <= 25000 else "0.15" if reduced <= 50000 else "0.10" if reduced <= 75000 else "0.05"
        l["C12"] = min(Decimal(650), whole(l["C11"] * Decimal(pct)))
    other = amount("Ohio IT 1040", "other credits", other_credits)
    l["9"] = min(l["8c"], l["C2"] + l["C4"] + l["C9"] + l["C12"] + other)
    l["10"] = l["8c"] - l["9"]
    l["11"] = amount("Ohio IT 1040", "line 11", interest_penalty)
    l["12"] = amount("Ohio IT 1040", "line 12", use_tax)
    l["13"] = l["10"] + l["11"] + l["12"]
    l["14"] = amount("Ohio IT 1040", "line 14", withholding)
    l["15"] = amount("Ohio IT 1040", "line 15", estimated_payments)
    l["16"] = amount("Ohio IT 1040", "line 16", refundable_credits)
    l["17"] = l["14"] + l["15"] + l["16"]
    l["20"] = max(ZERO, l["13"] - l["17"])
    l["23"] = max(ZERO, l["17"] - l["13"])
    return l
