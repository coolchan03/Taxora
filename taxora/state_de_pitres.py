"""Delaware 2025 Form PIT-RES (full-year resident, filing statuses 1, 2, 3 and 5).

Sources (pinned in data/de-2025-sources-sha256.json): PIT-RES_2025-01, PIT-RES_Instructions_2025-01 and TY25_taxtable.
Whole dollars (instructions "Rounding Off Dollars": 50 to 99 cents go up).
  4 = 1 + 2 + 3; 9 = 5 + 6 + 7 + 8a + 8b; 10 = 4 - 9; 12 = 10 - 11.
  20 standard deduction: $3,250 (statuses 1, 3, 5), $6,500 (status 2); itemized deductions (line 19) are entered instead.
  21 $2,500 per 65-or-older or blind box, not with itemized. 23 = 12 - 20 - 21 (not below zero).
  24 (tax table below $60,000: $50 rows from $2,000 at the midpoint; under $2,000 zero; from $60,000 the schedule
  $2,943.50 plus 6.6% of the excess). Rates 2.2/3.9/4.8/5.2/5.55/6.6% reproduce every printed $50 row
  (checked 2026-12-22).
  27a $110 per exemption, 27b $110 per 60-or-older box, both zero for a person claimed as a dependent; 31 = 50% of the
  federal child care credit; 33 = 26 - 32 (not below zero); 41 = 33 - (34 + 40), 42 the reverse.
Refused: part-year and nonresident (PIT-NON), filing status 4 (two columns), unreviewed input, unknown status, box counts
above the people entered, itemized with the additional deduction, a claimed dependent with exemptions.
Entered, not computed: subtractions, line 11 exclusion, itemized deductions (PIT-RSA), line 25 lump sum, credits 28-30,
the federal child care credit, earned income credit, refundable items, contributions, penalties.
Not built: PIT-RSA, PIT-STC, PIT-CRS, PIT-RSS, PIT-UND.
"""
from decimal import Decimal

from taxora.release_scope import require_state_package
from taxora.entry_state_tables import record, Box

# Each group is an alternative to a legacy combined amount, never added to it.
_DETAIL = {"addition_lines": ("2","3"), "subtraction_lines": ("5","6","7","8a","8b"),
           "itemized_lines": ("13","14","15","16","18"), "credit_lines": ("29","30"),
           "payment_lines": ("37","38","39")}
ENTRY_TABLES = {name: record(*(Box(k, "PIT-RES line " + k, "text", True) for k in keys))
                for name, keys in _DETAIL.items()}


def _detail(lines, name, entered, control, label):
    keys = _DETAIL[name]
    if entered is None:
        return amount("Delaware PIT-RES", label, "0" if control is None else control)
    if type(entered) is not dict or set(entered) != set(keys):
        raise refuse("PIT-RES", label, "Incomplete detail.", "Enter each requested line, including zeros.")
    for k in keys:
        lines[k] = amount("Delaware PIT-RES", k, entered[k])
    total = sum(lines[k] for k in keys)
    if name == "itemized_lines":
        lines["17"] = sum(lines[k] for k in ("13","14","15","16"))
        if lines["18"] > lines["17"]:
            raise refuse("PIT-RES", "18", "Subtraction exceeds subtotal.", "Review deductions manually.")
        total = lines["19"] = lines["17"] - lines["18"]
    if control is not None and amount("Delaware PIT-RES", label, control) != total:
        raise refuse("PIT-RES", label, "Detail differs from entered total.", "Reconcile the two amounts.")
    return total
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole
from .diagnostics import refuse

STATUSES = ("1", "2", "3", "5")
RATES = ((2000, 5000, "0.022"), (5000, 10000, "0.039"), (10000, 20000, "0.048"), (20000, 25000, "0.052"),
         (25000, 60000, "0.0555"))


def tax(taxable_income):
    """Line 24."""
    require_state_package("DE")
    t = amount("Delaware PIT-RES", "line 23", taxable_income)
    if t < 2000:
        return ZERO
    if t >= 60000:
        return whole(Decimal("2943.50") + (t - 60000) * Decimal("0.066"))
    mid = t // 50 * 50 + 25
    return whole(sum((max(ZERO, min(mid, Decimal(hi)) - lo) * Decimal(r) for lo, hi, r in RATES), ZERO))


def compute_pitres(*, filing_status, federal_agi, additions=None, subtractions=None, exclusion_60="0",
                   itemized_deductions=None, age_65_or_blind_boxes=0, exemptions=0, age_60_boxes=0,
                   claimed_as_dependent=False, lump_sum_tax="0", other_state_credit="0", other_credits=None,
                   federal_child_care_credit="0", eitc="0", eitc_refundable=True, withholding="0",
                   estimated_payments="0", other_refundable=None, contributions="0", penalty="0",
                   addition_lines=None, subtraction_lines=None, itemized_lines=None, credit_lines=None,
                   payment_lines=None, carry_to_estimated="0", part_year_or_nonresident=False, reviewed=False):
    require_state_package("DE")
    check_common("Delaware PIT-RES", reviewed=reviewed, part_year_or_nonresident=part_year_or_nonresident,
                 filing_status=filing_status, statuses=STATUSES)
    people = 2 if filing_status == "2" else 1
    old = count("Delaware PIT-RES", "65 or older or blind boxes", age_65_or_blind_boxes, people * 2)
    sixty = count("Delaware PIT-RES", "60 or older boxes", age_60_boxes, people)
    n = count("Delaware PIT-RES", "exemptions", exemptions)
    if claimed_as_dependent and (n or sixty):
        raise refuse('State DE Pitres', 'n/a', "Delaware PIT-RES a person claimed as a dependent gets no personal credit.", "Delaware PIT-RES a person claimed as a dependent gets no personal credit.")
    a = lambda label, v: amount("Delaware PIT-RES", label, v)
    l = {"1": signed(federal_agi)}
    added = _detail(l, "addition_lines", addition_lines, additions, "2-3")
    if addition_lines is None:
        l["2"] = added  # preserve legacy input mapping
    l["4"] = l["1"] + added
    l["9"] = _detail(l, "subtraction_lines", subtraction_lines, subtractions, "9")
    l["10"] = l["4"] - l["9"]
    l["11"] = a("line 11", exclusion_60)
    l["12"] = l["10"] - l["11"]
    if itemized_lines is not None:
        itemized_deductions = str(_detail(l, "itemized_lines", itemized_lines, itemized_deductions, "19"))
    if itemized_deductions is None:
        l["20"] = Decimal(6500 if filing_status == "2" else 3250)
        l["21"] = Decimal(2500 * old)
    else:
        if old:
            raise refuse('State DE Pitres', '21', "Delaware PIT-RES line 21 is not allowed with itemized deductions.", "Delaware PIT-RES line 21 is not allowed with itemized deductions.")
        l["20"], l["21"] = a("line 20", itemized_deductions), ZERO
    l["22"] = l["20"] + l["21"]
    l["23"] = max(ZERO, l["12"] - l["22"])
    l["24"] = tax(str(l["23"]))
    l["25"] = a("line 25", lump_sum_tax)
    l["26"] = l["24"] + l["25"]
    l["27a"], l["27b"] = Decimal(110 * n), Decimal(110 * sixty)
    l["28"] = a("line 28", other_state_credit)
    credits = _detail(l, "credit_lines", credit_lines, other_credits, "29-30")
    if credit_lines is None:
        l["30"] = credits
    l["31"] = whole(a("federal child care credit", federal_child_care_credit) * Decimal("0.5"))
    l["32"] = l["27a"] + l["27b"] + l["28"] + credits + l["31"]
    l["33"] = max(ZERO, l["26"] - l["32"])
    l["34"] = a("line 34", eitc)
    if not eitc_refundable:
        l["34"] = min(l["34"], l["33"])
    l["35"], l["36"] = a("line 35", withholding), a("line 36", estimated_payments)
    l["40"] = l["35"] + l["36"] + _detail(l, "payment_lines", payment_lines, other_refundable, "37-39")
    paid = l["34"] + l["40"]
    l["41"], l["42"] = max(ZERO, l["33"] - paid), max(ZERO, paid - l["33"])
    l["43"], l["44"], l["45"] = a("line 43", contributions), a("line 44", carry_to_estimated), a("line 45", penalty)
    if l["44"] > l["42"]:
        raise refuse("PIT-RES", "44", "Carryforward exceeds line 42.", "Reduce the election.")
    owed = l["41"] + l["43"] + l["45"] + l["44"] - l["42"]
    l["46"], l["47"] = max(ZERO, owed), max(ZERO, -owed)
    return l
