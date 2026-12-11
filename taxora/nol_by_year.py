"""NOL carryforward by year, two buckets (checklist 10.3 draft). Review-only.

Source: references/federal/irs/2025/i1120--2025.pdf, Line 29a NOL deduction: the deduction for tax year 2025
cannot exceed the aggregate NOLs from tax years beginning before January 1, 2018 carried to the year, plus the
lesser of (1) NOLs from tax years beginning after December 31, 2017 carried to the year, or (2) 80% of taxable
income determined without the NOL, 199A and 250 deductions, over the pre-2018 carryover.
Expiry is not modeled (the printed text here does not state the carryover period); vintages are used oldest first
within each bucket. Generated losses (taxable income zero or less) are added to the current year's post-2017 bucket.
Exact cents; all inputs are decimal strings.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money

CENT = Decimal("0.01")


class NolByYearError(ValueError):
    pass


def roll(vintages, years) -> dict:
    """vintages: list of {"year": int, "amount": str} for NOLs already carried into the first year.
    years: ordered list of {"year": int, "taxable_income": str} before the NOL deduction.
    Returns each year's deduction and the balances carried forward.
    """
    pre = []   # (year, remaining) pre-2018 NOLs
    post = []  # (year, remaining) post-2017 NOLs
    for v in vintages:
        y = v.get("year")
        amt = money(v.get("amount", "0.00"))
        if not isinstance(y, int) or amt < 0:
            raise NolByYearError("Each vintage needs an integer year and a nonnegative amount.")
        (pre if y < 2018 else post).append([y, amt])
    pre.sort(key=lambda e: e[0])
    post.sort(key=lambda e: e[0])
    out = []
    for yr in years:
        y = yr["year"]
        ti = money(yr["taxable_income"])
        pre_avail = sum((r for _, r in pre), Decimal("0"))
        post_avail = sum((r for _, r in post), Decimal("0"))
        if ti <= 0:
            gen = -ti
            if gen > 0:
                post.append([y, gen])
                post_avail += gen
            out.append({"year": y, "deduction": "0.00", "carryover_out": str(pre_avail + post_avail)})
            continue
        excess = ti - pre_avail
        if excess < 0:
            excess = Decimal("0")
        limit80 = (excess * Decimal("0.80")).quantize(CENT, rounding=ROUND_HALF_UP)
        post_used_cap = min(post_avail, limit80)
        deduction = min(ti, pre_avail + post_used_cap)
        # Consume pre-2018 first (oldest first), then post-2017 up to the capped amount.
        need_pre = min(pre_avail, deduction)
        need_post = deduction - need_pre
        for bucket, need in ((pre, need_pre), (post, need_post)):
            for entry in bucket:
                if need <= 0:
                    break
                take = min(entry[1], need)
                entry[1] -= take
                need -= take
        out.append({"year": y, "deduction": str(deduction.quantize(CENT)),
                    "carryover_out": str(sum((r for _, r in pre), Decimal("0")) + sum((r for _, r in post), Decimal("0")))})
    return {"years": out, "pre2018_remaining": str(sum((r for _, r in pre), Decimal("0"))),
            "post2017_remaining": str(sum((r for _, r in post), Decimal("0")))}
