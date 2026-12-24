"""District of Columbia 2025 Schedule ELC, Keep Child Care Affordable Tax Credit (D-40 Schedule U Part 1b line 2).

Source (pinned in data/dc-2025-sources-sha256.json): the 2025 D-40 booklet (2025_D40_Book_082026_v1.pdf), Schedule
ELC (revised 05/2025) and its instructions, read 2026-12-24 from the rendered pages because the text layer of those
pages is in a private font encoding:
  Not eligible: the child isn't claimed as your dependent, someone else claims the child, the child received DC
    subsidized child care (line 1a), someone else got this credit for the child (D.C. Code 47-1806.15), the provider
    isn't licensed by DC (unless federal or on federal property), or DC taxable income is over $180,100 (single,
    head of household, joint, separate on the same return) or $90,000 (married filing separately).
  Line 1b: the child must be under age 4 on September 30, 2025. Line 10: amounts paid in 2025 to the licensed
    facility (none for care after August 31, 2025 for a child old enough for Pre-K; the caller enters the amount
    net of that, of reimbursements, child support, food, lodging, clothing and entertainment). Line 11: $1,200.
    Line 12: the lesser of lines 10 and 11, for each child, to Schedule U Part 1b line 2.
Whole dollars, 50 cents up. Refused: an unreviewed input, the surviving spouse and dependent statuses (the
instructions name no income limit for them).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package

_P = "DC Schedule ELC"
ZERO = Decimal("0")
LIMITS = {"single": 180100, "hoh": 180100, "mfj": 180100, "mfs-same": 180100, "mfs": 90000}
_ANSWERS = ("claimed_as_your_dependent", "subsidized_care", "under_4_on_sept_30", "licensed_facility",
            "other_claimant")


def _whole(x):
    return Decimal(x).quantize(Decimal("1"), ROUND_HALF_UP)


def compute_elc(*, filing_status, dc_taxable_income, children, reviewed=False):
    require_state_package("DC")
    if reviewed is not True:
        raise ValueError(f"{_P} requires a reviewed input set.")
    if filing_status not in LIMITS:
        raise ValueError(f"{_P}: the instructions give no income limit for filing status {filing_status}.")
    if not isinstance(children, (list, tuple)) or not children:
        raise ValueError(f"{_P} takes a list of children.")
    income = Decimal(str(dc_taxable_income))
    out = {"income_limit": Decimal(LIMITS[filing_status]), "children": []}
    over = income > LIMITS[filing_status]
    total = ZERO
    for n, ch in enumerate(children, 1):
        ch = dict(ch)
        unknown = set(ch) - set(_ANSWERS) - {"amount_paid"}
        if unknown:
            raise ValueError(f"{_P} child {n}: unknown entries " + ", ".join(sorted(unknown)) + ".")
        try:
            paid = _whole(Decimal(str(ch.get("amount_paid") or "0").replace(",", "")))
        except Exception:
            raise ValueError(f"{_P} child {n} line 10: enter an amount.") from None
        if paid < 0:
            raise ValueError(f"{_P} child {n} line 10: enter an amount of zero or more.")
        eligible = (ch.get("claimed_as_your_dependent") is True and ch.get("under_4_on_sept_30") is True
                    and ch.get("licensed_facility") is True and ch.get("subsidized_care") is not True
                    and ch.get("other_claimant") is not True and not over)
        line12 = min(paid, Decimal(1200)) if eligible else ZERO
        out["children"].append({"10": paid, "11": Decimal(1200), "12": line12, "eligible": eligible})
        total += line12
    out["over_income_limit"] = over
    out["total"] = total
    return out
