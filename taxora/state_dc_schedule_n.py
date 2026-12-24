"""District of Columbia 2025 Schedule N, DC Non-Custodial Parent EITC Claim (D-40 Schedule U Part 1b line 1).

Source (pinned in data/dc-2025-sources-sha256.json): the 2025 D-40 booklet (2025_D40_Book_082026_v1.pdf), Schedule N
pages 1-2 (revised 05/2025) and the booklet's Schedule N note (page 13), read 2026-12-24 from the rendered pages:
  Eligibility checklist, every answer yes: 1 federal AGI for 2025 less than $50,434 / $57,310 / $61,555 with one,
    two, three or more qualifying children ($57,554 / $64,430 / $68,675 married filing jointly); 2 a DC resident
    during the year; 3 between 18 and 30 on December 31, 2025; 4 parent of a minor child who doesn't live with you;
    5 under a court order to make child support payments; 6 the order in effect at least 183 days in 2025; 7 paid
    through a government support collection unit; 8 paid all court-ordered support due for 2025.
  Line 14: the federal EIC Table amount for D-40 line 4 (federal AGI) and the number of children (three counts as
    the maximum), times 1.00, to Schedule U Part 1b line 1. A part-year resident prorates it by the D-40 days
    ratio, as the booklet says for credits (the same ratio D-40 line 27c uses).
Refused: an unreviewed input, no qualifying child.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package

_P = "DC Schedule N"
LIMITS = {False: (50434, 57310, 61555), True: (57554, 64430, 68675)}
QUESTIONS = ("dc_resident", "age_18_to_30", "parent_of_minor_living_elsewhere", "court_ordered_support",
             "order_in_effect_183_days", "paid_through_government_unit", "paid_all_support_due")


def compute_schedule_n(*, federal_agi, children, mfj=False, share="1", reviewed=False, **answers):
    require_state_package("DC")
    if reviewed is not True:
        raise ValueError(f"{_P} requires a reviewed input set.")
    unknown = set(answers) - set(QUESTIONS)
    if unknown:
        raise ValueError(f"{_P}: unknown entries " + ", ".join(sorted(unknown)) + ".")
    try:
        kids = int(children)
    except (TypeError, ValueError):
        raise ValueError(f"{_P} line 1: enter the number of qualifying children.") from None
    if kids < 1:
        raise ValueError(f"{_P}: the credit needs at least one qualifying child.")
    agi = Decimal(str(federal_agi).replace(",", ""))
    out = {"1": agi < LIMITS[bool(mfj)][min(kids, 3) - 1]}
    for n, q in enumerate(QUESTIONS, 2):
        out[str(n)] = answers.get(q) is True
    out["eligible"] = all(out[str(n)] for n in range(1, 9))
    if not out["eligible"]:
        out["14"] = Decimal(0)
        return out
    from taxora.eic_2025 import table_credit
    out["table"] = Decimal(table_credit(agi, min(kids, 3), bool(mfj)))
    out["14"] = (out["table"] * Decimal("1.00") * Decimal(str(share))).quantize(Decimal("1"), ROUND_HALF_UP)
    return out
