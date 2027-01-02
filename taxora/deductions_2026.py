"""Calendar 2026, integer cents. IRC 170(p) and 199A(i).
The official 1040 and draft 8995/8995-A use different keys than the historic
data API. Keep the public data keys stable, translate only at the form boundary.
"""
from taxora.diagnostics import refuse
from taxora.individual_payroll import cents, usd


def nonitemizer(gifts, status, agi, itemized):
    """Reviewed ordinary domestic cash gifts, no AGI modifications or carryovers."""
    if itemized or not isinstance(gifts, list) or not gifts:
        raise refuse('Form 1040', '12f', "12f needs current cash gifts and a non-itemized return.", 'Correct the reviewed 2026 cash gift entries.')
    seen = set()
    total = 0
    for gift in gifts:
        if (type(gift) is not dict or set(gift) != {"id", "year", "amount", "category", "reviewed"}
                or gift["year"] != 2026 or type(gift["year"]) is not int
                or gift["category"] != "eligible_cash_170p" or gift["reviewed"] is not True):
            raise refuse('Form 1040', '12f', "12f requires reviewed 2026 cash gifts under 170(p). Exclude supporting "
                             "organizations, donor-advised funds, property and carryovers.", 'Correct the reviewed 2026 cash gift entries.')
        key = gift["id"]
        if type(key) is not str or not key.strip() or key.strip() in seen:
            raise refuse('Form 1040', '12f', "12f requires unique receipt references.", 'Correct the reviewed 2026 cash gift entries.')
        seen.add(key.strip())
        value = cents(gift["amount"])
        if not value:
            raise refuse('Form 1040', '12f', "12f requires positive eligible amounts.", 'Correct the reviewed 2026 cash gift entries.')
        total += value
    cap = 200000 if status == "mfj" else 100000
    if min(total, cap) * 5 > max(agi, 0) * 3:
        raise refuse('Form 1040', '12f', "Review the contribution-base limit before using line 12f.", 'Correct the reviewed 2026 cash gift entries.')
    return {"receipts": sorted(seen), "eligible_cash": usd(total), "cap": usd(cap),
            "12f": usd(min(total, cap)), "source": "26 USC 170(p)"}


ACTIVE_FLOOR = 100000                          # $1,000, 26 USC 199A(i)


def active_income(trades, amounts, carryforward=0, carryforward_active=None):
    """Aggregate signed active QBI after any SSTB adjustment, excluding REIT and PTP; None when it needs review.

    2026 Instructions for Form 8995, line 16 (Dec 22, 2026; read as a stored copy): last year's business loss counts as
    far as it came from an active business. ``carryforward`` is that loss as a positive amount and
    ``carryforward_active`` its active part. Left unsaid, it is reviewed only when it could decide the $1,000 test.
    """
    total = 0
    unknown = False
    for trade, income in zip(trades, amounts, strict=True):
        if "materially_participates" not in trade:
            unknown |= bool(income)
        elif type(trade["materially_participates"]) is not bool:
            raise refuse('Form 8995', 'Material participation', "Material participation must be a reviewed true or false.", 'Enter true or false for each trade.')
        elif trade["materially_participates"]:
            total += income
    if carryforward_active is not None:
        if carryforward_active > carryforward:
            raise refuse('Form 8995', '16', "The active part of the loss carried over is more than the whole loss.",
                         'Correct the loss carried over from last year, or its active part.')
        total -= carryforward_active
    elif carryforward and total >= ACTIVE_FLOOR:
        total -= carryforward                  # the lowest it can be
        unknown |= total < ACTIVE_FLOOR
    return None if unknown else total


def minimum(normal, active):
    """Return a candidate with explicit review status when participation is absent."""
    floor = None if active is None else (40000 if active >= ACTIVE_FLOOR else 0)
    return {"source": "26 USC 199A(i)", "normal": usd(normal),
            "active_qbi": None if active is None else usd(active),
            "minimum": None if floor is None else usd(floor),
            "deduction": usd(max(normal, floor or 0)),
            "needs_review": floor is None and normal < 40000,
            "draft_layout": True}


def itemized_limit(status, agi, before_limit, schedule1a, qbi):
    """IRC 68(a), 199A(e)(1). Always compute QBI before section 68."""
    from taxora.year_rules import rules_for
    from taxora.individual_payroll import rate
    brackets = rules_for(2026)["brackets"]
    threshold = brackets["mfj" if status == "qss" else status][-1] * 100
    excess = max(0, agi - schedule1a - qbi - threshold)
    base = min(before_limit, excess)
    reduction = rate(base, 2, 37)
    # Draft i1040sca uses a rounded 5.4%. Preserve both for review.
    draft = rate(base, 54, 1000)
    return {"source": "26 USC 68(a)", "before_limit": usd(before_limit),
            "threshold": usd(threshold), "excess": usd(excess), "base": usd(base),
            "reduction": usd(reduction), "draft_reduction": usd(draft),
            "needs_review": draft != reduction, "18": usd(before_limit - reduction)}
