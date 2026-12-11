"""Schedule E (Form 1040), 2025, Part I: rental real estate income and losses.

Lines from the printed 2025 Schedule E (https://www.irs.gov/pub/irs-prior/f1040se--2025.pdf,
sha256 c5e2c8fa0ec5ee9153a0167734df634afe0ea8bb8483040766e5f4b1b12780f3): per-property
lines 3 and 5 through 19, line 20 total, line 21 net, line 22 deductible loss after
limitation (input, required for losses, at most the loss), line 23a, 24, 25 and 26.
Royalties (line 4), Parts II to IV and Form 8582 limits are not computed here. Review-only.
"""
from decimal import Decimal
from taxora.money import money

EXPENSE_LINES = tuple(str(n) for n in range(5, 19))  # lines 5 through 18 printed per property


class ScheduleEError(ValueError):
    pass


def _amt(v, label):
    try:
        x = money(v)
    except ValueError as exc:
        raise ScheduleEError(f"{label}: {exc}") from None
    if x < 0:
        raise ScheduleEError(f"{label} cannot be negative.")
    return x


def schedule_e_part1(properties) -> dict:
    out = []
    rents_total = Decimal("0")
    royalties_total = Decimal("0")
    positive = Decimal("0")
    losses = Decimal("0")
    for p in properties:
        rents = _amt(p.get("rents", "0"), f"{p['name']} line 3")
        royalties = _amt(p.get("royalties", "0"), f"{p['name']} line 4")
        rents_total += rents
        royalties_total += royalties
        rents = rents + royalties
        exp = dict(p.get("expenses") or {})
        for k in exp:
            if k not in EXPENSE_LINES and k != "19":
                raise ScheduleEError(f"{p['name']}: unknown Schedule E line {k!r}.")
        total = sum((_amt(exp.get(k, "0"), f"{p['name']} line {k}") for k in EXPENSE_LINES + ("19",)),
                    Decimal("0"))
        line21 = rents - total
        line22 = None
        if line21 < 0:
            if p.get("line22") is None:
                raise ScheduleEError(f"{p['name']}: a loss needs an explicit line 22 amount.")
            line22 = _amt(p["line22"], f"{p['name']} line 22")
            if line22 > -line21:
                raise ScheduleEError(f"{p['name']}: line 22 cannot exceed the loss on line 21.")
            losses += line22
        else:
            if p.get("line22") not in (None, "0", "0.00"):
                raise ScheduleEError(f"{p['name']}: line 22 applies only to a loss on line 21.")
            positive += line21
        out.append({"name": p["name"], "line20": f"{total:.2f}", "line21": f"{line21:.2f}",
                    "line22": None if line22 is None else f"{line22:.2f}"})
    # Printed line 25 is the total of losses (shown negative); line 26 = lines 24 and 25 combined.
    line25 = -losses
    line26 = positive + line25
    return {"properties": out, "line23a": f"{rents_total:.2f}", "line23b": f"{royalties_total:.2f}",
            "line24": f"{positive:.2f}", "line25": f"{line25:.2f}", "line26": f"{line26:.2f}"}


def schedule_e_total(*, part1, partnerships, estates_trusts, farm_4835_line32="0.00", remic_line39="0.00") -> dict:
    """Parts II and III (partnerships, S corporations, estates and trusts), Part IV line 39 (REMIC
    residual holder, columns d and e, supplied by the caller), Part IV farm line 40, line 41.
    Source: f1040se--2025.pdf line 41 = lines 26, 32, 37, 39 and 40."""
    h_total = Decimal("0")
    g_i_j_total = Decimal("0")
    for e in partnerships:
        g = money(e.get("passive_loss_allowed", "0"))
        h = money(e.get("passive_income", "0"))
        i = money(e.get("nonpassive_loss", "0"))
        j = money(e.get("sec179", "0"))
        k = money(e.get("nonpassive_income", "0"))
        for name, v in (("passive_income", h), ("nonpassive_income", k)):
            if v < 0:
                raise ScheduleEError(f"{e['name']}: {name} cannot be negative.")
        for name, v in (("passive_loss_allowed", g), ("nonpassive_loss", i), ("sec179", j)):
            if v > 0:
                raise ScheduleEError(f"{e['name']}: {name} is a loss column; enter it as a negative amount.")
        h_total += h + k
        g_i_j_total += g + i + j
    line32 = h_total + g_i_j_total

    d_f_total = Decimal("0")
    c_e_total = Decimal("0")
    for t in estates_trusts:
        c = money(t.get("passive_loss_allowed", "0"))
        d = money(t.get("passive_income", "0"))
        e_ = money(t.get("nonpassive_loss", "0"))
        f_ = money(t.get("other_income", "0"))
        if d < 0 or f_ < 0:
            raise ScheduleEError(f"{t['name']}: income columns cannot be negative.")
        if c > 0 or e_ > 0:
            raise ScheduleEError(f"{t['name']}: deduction or loss columns must be negative.")
        d_f_total += d + f_
        c_e_total += c + e_
    line37 = d_f_total + c_e_total

    line40 = money(farm_4835_line32)
    line26 = money(part1["line26"])
    line39 = money(remic_line39)
    line41 = line26 + line32 + line37 + line39 + line40
    f = lambda d: f"{d:.2f}"
    return {"line30": f(h_total), "line31": f(g_i_j_total), "line32": f(line32),
            "line35": f(d_f_total), "line36": f(c_e_total), "line37": f(line37),
            "line39": f(line39), "line40": f(line40), "line41": f(line41)}
