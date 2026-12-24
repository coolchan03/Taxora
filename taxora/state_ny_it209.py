"""New York 2025 Form IT-209, noncustodial parent New York State earned income credit, Parts 1-4 and Schedule B.

Sources (pinned in data/ny-2025-sources-sha256.json): it209_2025_fill_in.pdf (the form) and it209i.pdf (IT-209-I 2025,
with the 2025 EIC table).
  Part 1: a full-year resident, 18 or older, a parent of a child under 18 who lived elsewhere, with a child support
  order paid through a New York State Support Collection Unit and paid in full, federal AGI under $50,434, a valid
  SSN, not filing Form 2555, investment income not over $11,950 (and the separated-spouse rule for married filing
  separately).
  Part 4: 18 = the table amount for line 16 (column a, one child); 22 = 18 when lines 16 and 17 are the same or line 17
  is under $23,350, otherwise the smaller of 18 and the table amount for line 17; 24 = 20% of 22. 25 = the table amount
  for line 16 (column c for a joint return, otherwise column b, no child); 29 = 25 when 16 and 17 are the same or 17
  is under $10,650 ($17,750 joint), otherwise the smaller of 25 and the line 17 amount; 31 = 2.5 x 29; 32 = the greater
  of 24 and 31.
  Schedule B (with a federal EIC): 37 = 30% of 35; 38 = 38a - (38b + 38c), not below zero; 41 = the smaller of 38
  and 40; 42 = 37 - 41; only the greater of 42 (Form IT-201 line 65) and 43 = 32 (line 66) is claimed.
  The IT-209-I EIC table: 1,004 of its rows were read and every one equals the federal 2025 EIC table (column a: one
  child, not joint; column b: no child, not joint; column c: no child, joint), so `eic_2025.table_credit` is used.
Readings: whole dollars; line 42 not below zero.
Refused: unreviewed input; an unknown status.
Entered, not computed: total earned income (line 16, from Worksheets A and B), lines 35, 38a-38c and 40.
  Not built: Schedule C (New York City EIC, Worksheet C). Form IT-201 fills lines 65/66 from it when given as it209.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.eic_2025 import table_credit
from taxora.release_scope import require_state_package

_P = "New York IT-209"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
AGI_LIMIT = Decimal(50434)
INVESTMENT_LIMIT = Decimal(11950)
ELIGIBILITY = ("full_year_resident", "age_18", "noncustodial_child_under_18", "support_order_through_scu",
               "support_paid_in_full", "valid_ssn")


def compute_it209(*, filing_status, earned_income, federal_agi, investment_income="0", eligibility=None,
                  form_2555=False, mfs_separated=True, federal_eic=None, line38=None, household_credit="0",
                  reviewed=False):
    """eligibility: each Part 1 answer that must be yes (see ELIGIBILITY). federal_eic: Form 1040 line 27a (Schedule B).
    line38: {"38a", "38b", "38c"}."""
    require_state_package("NY")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if filing_status not in STATUSES:
        raise ValueError(f"{_P}: filing status must be one of {STATUSES}.")
    l = {"16": signed(str(earned_income)), "17": signed(str(federal_agi))}
    yes = dict(eligibility or {})
    extra = set(yes) - set(ELIGIBILITY)
    if extra:
        raise ValueError(f"{_P}: unknown eligibility answers {sorted(extra)}.")
    reasons = [k for k in ELIGIBILITY if yes.get(k) is not True]
    if l["17"] >= AGI_LIMIT:
        reasons.append("federal AGI is $50,434 or more")
    if nonneg(_P, "investment income", str(investment_income)) > INVESTMENT_LIMIT:
        reasons.append("investment income is more than $11,950")
    if form_2555:
        reasons.append("filing federal Form 2555")
    if filing_status == "mfs" and not mfs_separated:
        reasons.append("married filing separately without the separated-spouse rule")
    l["eligible"], l["not_eligible_because"] = not reasons, reasons
    mfj = filing_status == "mfj"
    if reasons or l["16"] <= 0:
        l["24"] = l["31"] = l["32"] = ZERO
    else:
        e, agi = l["16"], l["17"]
        l["18"] = Decimal(table_credit(e, 1, False))
        l["22"] = l["18"] if e == agi or agi < 23350 else min(l["18"], Decimal(table_credit(max(agi, ZERO), 1, False)))
        l["24"] = whole(l["22"] * Decimal("0.20"))
        l["25"] = Decimal(table_credit(e, 0, mfj))
        cut = 17750 if mfj else 10650
        l["29"] = l["25"] if e == agi or agi < cut else min(l["25"], Decimal(table_credit(max(agi, ZERO), 0, mfj)))
        l["31"] = whole(l["29"] * Decimal("2.5"))
        l["32"] = max(l["24"], l["31"])
    l["43"] = l["32"]
    if federal_eic is None:
        l["claim"], l["IT-201 line 66"] = "noncustodial", l["32"]
        return l
    l["35"] = nonneg(_P, "line 35 (federal EIC)", str(federal_eic))
    l["37"] = whole(l["35"] * Decimal("0.30"))
    b = dict(line38 or {})
    if set(b) - {"38a", "38b", "38c"}:
        raise ValueError(f"{_P}: line 38 takes 38a, 38b and 38c.")
    for k in ("38a", "38b", "38c"):
        l[k] = nonneg(_P, f"line {k}", str(b.get(k, "0")))
    l["38d"] = l["38b"] + l["38c"]
    l["38e"] = l["38"] = l["39"] = max(l["38a"] - l["38d"], ZERO)
    l["40"] = nonneg(_P, "line 40 (household credit)", str(household_credit))
    l["41"] = min(l["39"], l["40"])
    l["42"] = max(l["37"] - l["41"], ZERO)
    if l["42"] > l["43"]:
        l["claim"], l["IT-201 line 65"] = "nys_eic", l["42"]
    else:
        l["claim"], l["IT-201 line 66"] = "noncustodial", l["43"]
    return l
