"""Form 1120-S (2025) page 1 item I and Schedule K-1 Parts I and II items D, F2, F3, G, H and I.

Sources (2025, read from the IRS PDFs in references/federal/irs/2025/):
- Form 1120-S page 1 item I: "Enter the number of shareholders who were shareholders during any
  part of the tax year".
- Instructions for Form 1120-S (2025), Schedule K-1 Part I item D: "Report the total number of shares
  issued and outstanding at the beginning and end of the S corporation's tax year ... Round the number
  of shares to the nearest whole number (but not below zero)".
- Same, Part II item G: each shareholder's percentage "weighted for the number of days in the tax year
  that stock was owned" (the A, B and C illustration gives 45%, 45% and 10%).
- Same, item H: "the number of shares for purposes of allocating items ... at the beginning and end of
  the S corporation's tax year".
- Same, item I: "the amount of debt owed by the S corporation directly to the shareholder as of the
  beginning and end ... Generally, the amount reported on Schedule L, line 19, Loans from shareholders,
  should reconcile to the sum of all amounts reported on Schedules K-1."
- Same, items F2 and F3: the person responsible for reporting when the shareholder of record is a
  disregarded entity, a trust, an estate, or a nominee; for an ESBT or an estate, F2 repeats items E
  and F1.

Shares come from the reviewed allocation workpaper (`taxora/scorp_allocation.py`), whose ownership
periods hold whole shares, so no rounding is needed for items D and H.
"""

from decimal import Decimal, ROUND_HALF_UP

from taxora.individual_payroll import WorkpaperError, guided
from taxora.money import money

ZERO = Decimal("0")

# Item F3 kinds. The first group needs item F2 (the beneficial owner); an ESBT and an estate repeat
# items E and F1 in F2; an individual shareholder needs nothing more.
NEEDS_OWNER = {"disregarded_entity", "grantor_trust", "section_678_trust", "qsst", "voting_trust",
               "nominee", "testamentary_trust"}
REPEATS_RECORD = {"esbt", "estate"}
KINDS = NEEDS_OWNER | REPEATS_RECORD | {"individual"}


def _percent(fraction):
    """Item G as a percent rounded to 4 decimal places (exact fraction kept alongside)."""
    value = Decimal(fraction.numerator * 100) / Decimal(fraction.denominator)
    return value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def _loan(pid, when, value):
    if value is None:
        return ZERO
    try:
        amount = money(value)
    except (TypeError, ValueError) as exc:
        raise guided("Schedule K-1 (Form 1120-S)", "item I",
            f"Shareholder {pid} loan at {when} of year: {exc}",
            f"Enter the {when}-of-year loan for shareholder {pid} as a dollar amount, or leave it out.") from None
    if amount < ZERO:
        raise guided("Schedule K-1 (Form 1120-S)", "item I",
            f"Shareholder {pid} loan at {when} of year can't be negative.",
            f"Enter zero or a positive {when}-of-year loan for shareholder {pid}.")
    return amount


def build(*, owners, weights, periods, holders, schedule_l, total_assets=None):
    """Return (header item I, per-shareholder K-1 Parts I-II items, open items).

    owners: sorted shareholder ids; weights: {id: Fraction} from the allocation; periods: the
    allocation's ownership periods in date order; holders: the return's shareholders rows, which
    may give kind, beneficial_owner {name, tin} and loans {beginning, ending}; schedule_l: the
    computed Schedule L.
    """
    first, last = periods[0], periods[-1]
    item_d = {"beginning": first["outstanding_shares"], "ending": last["outstanding_shares"]}
    open_items = []
    parts = {}
    loans = {"beginning": ZERO, "ending": ZERO}
    for pid in owners:
        row = holders[pid]
        kind = row.get("kind", "individual")
        if kind not in KINDS:
            raise guided("Schedule K-1 (Form 1120-S)", "item F3",
                f"Shareholder {pid} kind must be one of: {', '.join(sorted(KINDS))}.",
                f"Set shareholder {pid}'s kind to one of the listed values.")
        owner = row.get("beneficial_owner")
        if kind in NEEDS_OWNER:
            if type(owner) is not dict or set(owner) != {"name", "tin"} or \
                    any(type(owner[k]) is not str or not owner[k].strip() for k in owner):
                raise guided("Schedule K-1 (Form 1120-S)", "item F2",
                    f"Shareholder {pid} is a {kind.replace('_', ' ')}, so item F2 needs "
                    "beneficial_owner with the name and TIN of the person who reports the K-1.",
                    f"Give shareholder {pid} beneficial_owner with a non-blank name and tin, and no other keys.")
            f2 = {"name": owner["name"], "tin": owner["tin"]}
        elif owner is not None:
            raise guided("Schedule K-1 (Form 1120-S)", "item F2",
                f"Shareholder {pid} is a{'n' if kind[0] in 'ei' else ''} "
                f"{kind.replace('_', ' ')}; item F2 takes no separate beneficial owner.",
                f"Remove beneficial_owner for shareholder {pid}, or correct the shareholder's kind.")
        else:
            f2 = {"name": row["name"], "tin": row["tin"]} if kind in REPEATS_RECORD else None
        raw = row.get("loans", {})
        if type(raw) is not dict or set(raw) - {"beginning", "ending"}:
            raise guided("Schedule K-1 (Form 1120-S)", "item I",
                f"Shareholder {pid} loans may give only beginning and ending.",
                f"Give shareholder {pid} loans with only beginning and ending keys.")
        item_i = {when: _loan(pid, when, raw.get(when)) for when in ("beginning", "ending")}
        for when in loans:
            loans[when] += item_i[when]
        parts[pid] = {
            "D": dict(item_d),
            "F2": f2,
            "F3": kind,
            "G": _percent(weights[pid]),
            "G_exact": {"numerator": weights[pid].numerator, "denominator": weights[pid].denominator},
            "H": {"beginning": first["holdings"].get(pid, 0), "ending": last["holdings"].get(pid, 0)},
            "I": item_i,
        }
    if schedule_l is None:
        # Schedule L left out (Schedule B question 11 Yes): item F is the total assets given.
        return {"I": len(owners), "F": total_assets}, parts, open_items
    for when in ("beginning", "ending"):
        line19 = schedule_l[when]["19"]
        if loans[when] != line19:
            open_items.append(f"Schedule L line 19 at {when} of year ({line19:,.2f}) doesn't equal the shareholder "
                              f"loans on the K-1s, item I ({loans[when]:,.2f}); the instructions say these generally "
                              "reconcile, so check for co-borrowed, guaranteed or intercompany debt.")
    return {"I": len(owners), "F": schedule_l["ending"]["15"]}, parts, open_items
