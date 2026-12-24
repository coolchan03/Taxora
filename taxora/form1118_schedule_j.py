"""Schedule J (Form 1118) (Rev. December 2020, the current revision): Part I adjustments to separate
limitation income or (losses), Part II year-end recharacterization balances, Part III overall foreign loss
(OFL) accounts and Part IV overall domestic loss (ODL) accounts.

Sources: f1118sj.pdf (Rev. 12-2020, sha256 a83c124a...c096) and i1118sj.pdf (Rev. Dec. 2020, sha256
e1bb5b02...6219), irs.gov/pub/irs-pdf. Columns (i)-(v) are the categories 951A, FB, PAS, GEN and OTHER
(column (v), "Other income", e.g. treaty-resourced income); column (vi) is U.S. source income.
  Line 1: each category's Schedule A column 18 income or (loss); column (vi) = Schedule B Part II line 8c
  less the categories' total.
  Line 2: each separate limitation loss is allocated to the categories with income, pro rata to that
  income ("Line 3 income in a given category / Combined line 3 income"; Example 1: 2,000 against 4,000 and
  1,000 gives 1,600 and 400). Losses above the combined income stay on line 3, and each loss category's
  allocation is its share of the combined income. Each allocation adds to the Part II balance from the
  loss category to the receiving one.
  Line 4: a category loss still on line 3 that reduced U.S. source income is an OFL (positive in the
  category, the total negative in column (vi)), up to the U.S. source income; the rest is an NOL.
  Line 5: a U.S. source loss is allocated to the categories with line 3 income, pro rata, up to their
  combined income (the excess is an NOL); each allocation is an ODL (Part IV line 2).
  Line 7: OFL recapture: each category's maximum is the smaller of its line 6 income or its Part III
  line 1 balance; the total is the smaller of the maxima's sum or 50% of the line 6 amounts in columns
  (i)-(v); spread by maximum (Example 2: 700 x 600 / 1,000 = 420 and 700 x 400 / 1,000 = 280).
  Line 9: recharacterization (section 904(f)(5)): income on line 8 in a category that earlier lost to other
  categories is moved to them, up to the Part II balances from it (offsetting balances netted first),
  pro rata to those balances (Example 3: 1,500 x 1,600 / 2,000 = 1,200 and x 400 / 2,000 = 300).
  Line 10: ODL recapture: the smaller of the Part IV line 1 balances or 50% of column (vi) line 6, spread
  by balance when it falls short. OFL and ODL recapture never take an account below zero after this year's
  other reductions (Part III line 3, Part IV line 3); line 2 spreads the smaller side, so the side that is
  fully absorbed ends exactly at zero.
  Line 11 = lines 8 + 9 + 10, each category's numerator on Schedule B Part II line 7.
Each line across sums to zero as the instructions note (lines 2, 4, 5, 7, 9, 10).
Not built (refused): the annual election to recapture more of an OFL, the section 904(g)(5) election to
recapture up to 100% of pre-2018 ODLs, and recapture on dispositions (section 904(f)(3)). Part III line 3
and Part IV line 3 (reductions other than recapture) are entered.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.money import CENT, money

ZERO = Decimal("0.00")
CATS = ("951A", "FB", "PAS", "GEN", "OTHER")
HALF = Decimal("0.50")


def _amt(label, value, *, signed=False):
    if value is None:
        raise ValueError(f"Missing Schedule J (Form 1118) {label}; enter 0 if none.")
    amount = money(value if isinstance(value, (str, int)) else str(value))
    if amount < ZERO and not signed:
        raise ValueError(f"Schedule J (Form 1118) {label} can't be negative.")
    return amount


def _spread(total, weights):
    """total split pro rata to weights (dict), rounded to cents, the remainder to the largest weight."""
    base = sum(weights.values(), ZERO)
    out = {k: ZERO for k in weights}
    if not total or not base:
        return out
    with localcontext() as ctx:
        ctx.prec = 40
        for k, w in weights.items():
            out[k] = (total * w / base).quantize(CENT, rounding=ROUND_HALF_UP)
    big = max(weights, key=lambda k: weights[k])
    out[big] += total - sum(out.values(), ZERO)
    return out


def _cats(label, raw, *, signed=False):
    if type(raw) is not dict or set(raw) - set(CATS):
        raise ValueError(f"Schedule J (Form 1118) {label} is by category: {', '.join(CATS)}.")
    return {c: _amt(f"{label} {c}", raw.get(c, "0"), signed=signed) for c in CATS}


def schedule_j(*, line1, line8c, ofl_balances=None, ofl_other_reductions=None, odl_balances=None,
               odl_other_reductions=None, recharacterization_balances=None, elections=None, reviewed):
    """line1: {category: Schedule A column 18 income or (loss)}; line8c: Schedule B Part II line 8c
    (worldwide taxable income); ofl_balances / odl_balances: Part III / Part IV line 1 by category;
    recharacterization_balances: prior-year Part II grid {from_category: {to_category: amount}}."""
    if reviewed is not True:
        raise ValueError("Schedule J (Form 1118) requires an explicitly reviewed input set.")
    if elections:
        raise ValueError("Schedule J (Form 1118): the elections to recapture more than 50% of an OFL or up to 100% "
                         "of a pre-2018 ODL aren't built.")
    l1 = _cats("line 1", line1, signed=True)
    us1 = _amt("Schedule B Part II line 8c", line8c, signed=True) - sum(l1.values(), ZERO)
    ofl = _cats("Part III line 1", ofl_balances or {})
    odl = _cats("Part IV line 1", odl_balances or {})
    ofl_red = _cats("Part III line 3", ofl_other_reductions or {})
    odl_red = _cats("Part IV line 3", odl_other_reductions or {})
    grid = {f: {t: ZERO for t in CATS if t != f} for f in CATS}
    raw = recharacterization_balances or {}
    if type(raw) is not dict or set(raw) - set(CATS):
        raise ValueError("Schedule J Part II balances are {from_category: {to_category: amount}}.")
    for f, row in raw.items():
        if type(row) is not dict or set(row) - (set(CATS) - {f}):
            raise ValueError(f"Schedule J Part II balances from {f} go to the other categories.")
        for t, v in row.items():
            grid[f][t] = _amt(f"Part II {f} to {t}", v)

    # Line 2.
    income = {c: v for c, v in l1.items() if v > 0}
    losses = {c: -v for c, v in l1.items() if v < 0}
    total_income, total_loss = sum(income.values(), ZERO), sum(losses.values(), ZERO)
    line2 = {lc: {c: ZERO for c in CATS} for lc in losses} if income else {}
    if income and losses:
        if total_loss <= total_income:
            # Every loss is absorbed: each spread over the income categories by their income.
            for lc, amt in losses.items():
                for ic, share in _spread(amt, income).items():
                    line2[lc][ic] -= share
                    line2[lc][lc] += share
                    grid[lc][ic] += share
        else:
            # Every income category is absorbed: each one's income takes from the losses pro rata.
            for ic, amt in income.items():
                for lc, share in _spread(amt, losses).items():
                    line2[lc][ic] -= share
                    line2[lc][lc] += share
                    grid[lc][ic] += share
    l3 = {c: l1[c] + sum((r[c] for r in line2.values()), ZERO) for c in CATS}

    # Line 4: OFL created where a category loss still on line 3 reduced U.S. source income.
    rest_loss = {c: -v for c, v in l3.items() if v < 0}
    ofl_total = min(sum(rest_loss.values(), ZERO), max(us1, ZERO))
    l4 = {c: ZERO for c in CATS}
    for c, v in _spread(ofl_total, rest_loss).items():
        l4[c] = v
    l4_vi = -ofl_total

    # Line 5: a U.S. source loss allocated to categories with line 3 income (an ODL).
    l3_income = {c: v for c, v in l3.items() if v > 0}
    us_loss = max(-us1, ZERO)
    odl_total = min(us_loss, sum(l3_income.values(), ZERO))
    l5 = {c: ZERO for c in CATS}
    for c, v in _spread(odl_total, l3_income).items():
        l5[c] = -v
    l5_vi = odl_total
    l6 = {c: l3[c] + l4[c] + l5[c] for c in CATS}
    us6 = us1 + l4_vi + l5_vi

    # Line 7: OFL recapture.
    # Cap each category's maximum at what its account holds after this year's additions and other
    # reductions (Part III lines 1 + 2 - 3), so the ending balance can't go below zero.
    ofl_avail = {c: ofl[c] + l4[c] - ofl_red[c] for c in CATS}
    for c, v in ofl_avail.items():
        if v < 0:
            raise ValueError(f"Schedule J Part III {c}: the reductions are more than the OFL balance.")
    maxima = {c: min(max(l6[c], ZERO), ofl[c], ofl_avail[c]) for c in CATS if ofl[c] > 0 and l6[c] > 0}
    maxima = {c: v for c, v in maxima.items() if v > 0}
    recapture = min(sum(maxima.values(), ZERO),
                    (sum((max(v, ZERO) for v in l6.values()), ZERO) * HALF).quantize(CENT, rounding=ROUND_HALF_UP))
    l7 = {c: ZERO for c in CATS}
    for c, v in _spread(recapture, maxima).items():
        l7[c] = -v
    l7_vi = recapture
    l8 = {c: l6[c] + l7[c] for c in CATS}
    us8 = us6 + l7_vi

    # Line 9: recharacterization from the Part II balances (offsetting balances netted first).
    for f in CATS:
        for t in CATS:
            if f < t and grid[f][t] and grid[t][f]:
                net = min(grid[f][t], grid[t][f])
                grid[f][t] -= net
                grid[t][f] -= net
    line9 = {}
    for f in CATS:
        owed = {t: v for t, v in grid[f].items() if v > 0}
        if l8[f] <= 0 or not owed:
            continue
        moved = min(l8[f], sum(owed.values(), ZERO))
        row = {c: ZERO for c in CATS}
        row[f] = -moved
        for t, v in _spread(moved, owed).items():
            row[t] = v
            grid[f][t] -= v
        line9[f] = row

    # Line 10: ODL recapture.
    # The 50% limit is on Part I line 6 column (vi) (i1118sj line 10), and each account gives no more than its
    # Part IV line 4 subtotal (line 1 + 2 - 3).
    odl_limit = (max(us6, ZERO) * HALF).quantize(CENT, rounding=ROUND_HALF_UP)
    odl_avail = {c: odl[c] - l5[c] - odl_red[c] for c in CATS}
    for c, v in odl_avail.items():
        if v < 0:
            raise ValueError(f"Schedule J Part IV {c}: the reductions are more than the ODL balance.")
    odl_weights = {c: min(odl[c], odl_avail[c]) for c in CATS if min(odl[c], odl_avail[c]) > 0}
    odl_recapture = min(sum(odl_weights.values(), ZERO), odl_limit)
    l10 = _spread(odl_recapture, odl_weights)
    l10 = {c: l10.get(c, ZERO) for c in CATS}
    l10_vi = -odl_recapture
    l11 = {c: l8[c] + sum((r[c] for r in line9.values()), ZERO) + l10[c] for c in CATS}

    part3 = {c: {"1": ofl[c], "2": l4[c], "3": -ofl_red[c], "4": l7[c],
                 "5": ofl[c] + l4[c] - ofl_red[c] + l7[c]} for c in CATS}
    for c, p in part3.items():
        if p["5"] < 0:
            raise ValueError(f"Schedule J Part III {c}: the reductions are more than the OFL balance.")
    part4 = {}
    for c in CATS:
        add = -l5[c]
        sub4 = odl[c] + add - odl_red[c]
        if sub4 < 0:
            raise ValueError(f"Schedule J Part IV {c}: the reductions are more than the ODL balance.")
        part4[c] = {"1": odl[c], "2": add, "3": -odl_red[c], "4": sub4, "5": l10[c], "6": sub4 - l10[c]}
    return {"1": {**l1, "vi": us1}, "2": line2, "3": l3, "4": {**l4, "vi": l4_vi}, "5": {**l5, "vi": l5_vi},
            "6": {**l6, "vi": us6}, "7": {**l7, "vi": l7_vi}, "8": {**l8, "vi": us8}, "9": line9,
            "10": {**l10, "vi": l10_vi}, "11": l11,
            "part2": {f: {t: v for t, v in row.items() if v} for f, row in grid.items() if any(row.values())},
            "part3": part3, "part4": part4,
            "nol_from_foreign_losses": sum(rest_loss.values(), ZERO) - ofl_total,
            "nol_from_us_loss": us_loss - odl_total}
