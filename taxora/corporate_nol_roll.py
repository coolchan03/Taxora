"""Corporate NOL carryover roll-forward for Form 1120 line 29a (review-only).

Limit rule quoted from the printed 2025 Instructions for Form 1120, line 29a
(references/federal/irs/2025/i1120--2025.pdf, sha256 49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358):
the NOL deduction for 2025 cannot exceed 80% of taxable income computed without the NOL, 199A and 250 deductions.
Generated NOL is the loss arising this year (line 30 zero or less). Pre-2018
NOLs generally have a 20-year carryforward period; post-2017 NOLs carry forward
indefinitely, except special categories such as certain insurance-company
losses. This aggregate helper cannot determine vintage eligibility, prior use,
or special status; callers must resolve those facts before using a balance.
Exact cents.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money
from taxora.diagnostics import refuse


def roll_forward(*, prior_balance, base, generated) -> dict:
    """Aggregate roll-forward; callers must pre-screen vintage eligibility."""
    prior = money(prior_balance)
    gen = money(generated)
    if prior < 0 or gen < 0:
        raise refuse("Form 1120", '29a', "Prior NOL balance and generated NOL cannot be negative.", 'Enter the prior NOL balance and generated NOL as zero or more.')
    base_v = money(base)
    limit = (max(base_v, Decimal("0.00")) * Decimal("0.80")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    used = min(prior, limit)
    carry = prior - used + gen
    return {"limit": limit, "used": used, "carryover_out": carry}


def eligible_vintages_2025(vintages: list[dict]) -> dict:
    """Screen ordinary NOL vintages for 2025 by origin year.

    This does not verify prior utilization, carryback elections, ownership
    changes, or insurance/farming exceptions; those require source review.
    A pre-2018 vintage expires after its twentieth carryforward year. A
    post-2017 vintage remains eligible indefinitely under the general rule.
    """
    if not isinstance(vintages, list):
        raise refuse("Form 1120", '29a', "NOL vintages must be a list.", 'Enter the NOL vintages as a list, or an empty list.')
    eligible, expired = [], []
    seen = set()
    for row in vintages:
        if not isinstance(row, dict) or set(row) != {"origin_year", "amount"}:
            raise refuse("Form 1120", '29a', "Each vintage requires only origin_year and amount.", 'Give each vintage only origin_year and amount.')
        year = row["origin_year"]
        if type(year) is not int or not 1900 <= year <= 2024 or year in seen:
            raise refuse("Form 1120", '29a', "NOL vintage year is duplicate or outside 1900-2024.", 'Use one vintage per origin year from 1900 through 2024.')
        seen.add(year)
        amount = money(row["amount"])
        if amount <= 0:
            raise refuse("Form 1120", '29a', "NOL vintage amount must be positive.", 'Enter each vintage amount as a positive number.')
        target = expired if year <= 2017 and 2025 > year + 20 else eligible
        target.append({"origin_year": year, "amount": amount})
    return {"eligible": sorted(eligible, key=lambda x: x["origin_year"]),
            "expired": sorted(expired, key=lambda x: x["origin_year"])}


def nol_deduction_2025(*, taxable_income_without_nol_199a_250, pre2018_carryover, post2017_carryover) -> dict:
    """2025 NOL deduction with the pre-2018 / post-2017 split (queue item 74).

    Source: references/federal/irs/2025/i1120--2025.pdf, sha256
    49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358,
    line 29a: the deduction cannot exceed the
    aggregate pre-2018 NOL carryover plus the lesser of (a) the post-2017 NOL carryover or (b) 80% of
    taxable income determined without any NOL deduction, section 199A deduction, or section 250
    deduction, over any pre-2018 NOL carryover to the year.
    Inputs are explicit; the 199A and section 250 amounts are caller-supplied by the 2025 forms.
    """
    base = money(taxable_income_without_nol_199a_250)
    pre = money(pre2018_carryover)
    post = money(post2017_carryover)
    if pre < 0 or post < 0:
        raise refuse("Form 1120", '29a', "NOL carryovers cannot be negative.", 'Enter the NOL carryovers as zero or more.')
    pre_used = min(pre, max(base, Decimal("0.00")))
    excess = max(base - pre_used, Decimal("0.00"))
    eighty = (excess * Decimal("0.80")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    post_used = min(post, eighty)
    total = pre_used + post_used
    return {"limit_80pct": eighty, "pre2018_used": pre_used, "post2017_used": post_used,
            "deduction": total, "pre2018_carryover_out": pre - pre_used,
            "post2017_carryover_out": post - post_used}


def corporate_nol_base_2025(*, line28_taxable_income_before_nol_and_special, schedule_c_line22_250=None,
                            line199a=None) -> Decimal:
    """Base for the 2025 Form 1120 NOL limit: taxable income without any NOL, 199A or section 250 deduction.

    Source: references/federal/irs/2025/f1120--2025.pdf page 1 line 28 = taxable income before NOL and
    special deductions (special deductions are line 29b, Schedule C line 24; the section 250 deduction is
    Schedule C line 22, attached to Form 8993). Line 28 is therefore already free of the section 250
    deduction, so the base is line 28 itself. i1120--2025.pdf line 29a names the 199A deduction in the base
    rule; the form has no 199A line for a corporation, so a nonzero 199A input is refused here (design
    choice, not sourced from the references).
    """
    base = money(line28_taxable_income_before_nol_and_special)
    # schedule_c_line22_250 is accepted for the caller's record only: line 28 precedes line 29b,
    # so the section 250 deduction is never subtracted from the base a second time.
    if line199a is not None and money(line199a) != Decimal("0.00"):
        raise refuse("Form 1120", 'n/a', "A corporation has no 199A deduction on Form 1120; enter 0 or leave blank.", 'Enter 0 or leave the 199A input blank.')
    return base


def opening_2025(review):
    """Ordinary calendar-year corporation only, amounts remaining after prior use."""
    if (type(review) is not dict or set(review) != {"ordinary_calendar_year", "reviewed", "vintages"}
            or review["ordinary_calendar_year"] is not True or review["reviewed"] is not True):
        raise refuse("Form 1120", "29a", "Ordinary calendar-year NOL review is required.",
                     "Verify prior use and exclude short years, restricted losses, groups and special carrybacks.")
    rows = eligible_vintages_2025(review["vintages"])
    buckets = {"pre2018_nol_carryover": Decimal("0.00"), "post2017_nol_carryover": Decimal("0.00")}
    for row in rows["eligible"]:
        key = "pre2018_nol_carryover" if row["origin_year"] < 2018 else "post2017_nol_carryover"
        buckets[key] += row["amount"]
    return rows, buckets


def close_2025(rows, detail):
    """Allocate the existing page-one calculation to origin years, oldest first."""
    zero = Decimal("0.00")
    remaining = [detail["pre2018_used"], detail["post2017_used"]]
    ledger, next_year = [], []
    for row in rows["expired"] + rows["eligible"]:
        year, amount = row["origin_year"], row["amount"]
        index = int(year >= 2018)
        used = zero if year < 2005 else min(amount, remaining[index])
        remaining[index] -= used
        expired = amount - used if year <= 2005 else zero
        closing = amount - used - expired
        ledger.append({"origin_year":year, "opening":amount, "used":used, "expired":expired,
                       "closing":closing, "expired_before_2025":year < 2005})
        if closing:
            next_year.append({"origin_year":year, "amount":format(closing, ".2f")})
    if any(remaining):
        raise refuse("Form 1120", "29a", "Unallocated loss deduction.", "Reconcile opening vintages.")
    generated = detail["generated_2025"]
    if generated:
        next_year.append({"origin_year":2025, "amount":format(generated, ".2f")})
    pre = sum((r["closing"] for r in ledger if r["origin_year"] < 2018), zero)
    post = sum((r["closing"] for r in ledger if r["origin_year"] >= 2018), generated)
    return {"ledger":ledger, "opening_2026":next_year, "generated_candidate":generated,
            "expired":sum((r["expired"] for r in ledger), zero),
            "pre2018_carryover_out":pre, "post2017_carryover_out":post,
            "review_required":True, "can_file":False}
