"""Schedule K-3 (Form 1065) Parts XI, XII and XIII (partner side).

Sources (pinned): f1065sk3--2025.pdf (Parts XI-XIII) and i1065sk3--2025.pdf (Partner's Instructions for Schedule K-3
(Form 1065) (2025), pp. 20-21).
  Part XI line 3(e) total = (c) dividends + (d) dividend equivalents, per allocation period, to four decimal places.
  Part XII column (c) amount of tax liability = (a) gross amount x (b) withholding tax rate, for each summary line
    1 to 5 (5a-5g are income-type lines under line 5); line 6, "Total of line 5 amounts", adds column (c) of
    5a-5g (`part12_line6`, added 2026-12-24 from the printed 2025 Schedules K-2 and K-3 Part XII; the earlier
    note that the form prints no total missed line 6). Lines 1-4 are not added to anything.
  Part XIII (section 864(c)(8)): "The foreign transferor only includes in income the lower of the outside amount and
    the deemed sale effectively connected amount. This determination is made separately with respect to capital gain
    or loss and ordinary gain or loss", comparing outside ordinary to line 2 and outside capital to line 3. Lines 4
    and 5 are subsets of line 3 and don't apply to a foreign corporation. When only line 7 has an amount, use it for
    Form 8949 instead.
Refused (ValueError): Part XI amounts with more than four decimals or below zero; a Part XII rate outside 0 to 1 or
with a negative amount; Part XIII outside and deemed-sale amounts of opposite sign (the pinned text doesn't say how
to mix a gain with a loss); line 4 or 5 above line 3, or any amount on lines 4 or 5 for a foreign corporation; an
unreviewed input set.
Entered, not computed: the partner's outside gain or loss (Regulations section 1.751-1(a)(2) and the line 1 inputs).
Not built: Parts VII and VIII, the Form 1042-S and Form 8949 hooks, Part XIII line 6 material-change statement.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.money import CENT, money

ZERO = Decimal("0.00")
FOUR = Decimal("0.0001")


def _need_reviewed(reviewed):
    if reviewed is not True:
        raise ValueError("K-3 parts XI-XIII require an explicitly reviewed input set.")


def part11_line3(*, periods, reviewed):
    """periods: [{"dividends": str, "dividend_equivalents": str}] with up to four decimals each; returns totals."""
    _need_reviewed(reviewed)
    if not periods or len(periods) > 4:
        raise ValueError("K-3 Part XI line 3 takes 1 to 4 allocation periods.")
    out = []
    for p in periods:
        vals = []
        for k in ("dividends", "dividend_equivalents"):
            v = p[k]
            if not isinstance(v, str):
                raise ValueError("K-3 Part XI amounts must be exact decimal strings.")
            d = Decimal(v)
            if d < 0 or -d.as_tuple().exponent > 4:
                raise ValueError("K-3 Part XI amounts must be zero or more with at most four decimal places.")
            vals.append(d)
        out.append(vals[0] + vals[1])
    return tuple(out)


def part11_schedules(*, covered, units_outstanding, units_held, periods, reviewed):
    """Schedule K-2 Part XI (units issued and outstanding, line 2) and each partner's Schedule K-3 Part XI
    (units held by the partner, line 2). Line 3 is stated for the number of units on line 2 (printed 2025
    Schedules K-2 and K-3 Part XI), so the per-period amounts are the same on both; line 1 applies only to
    a publicly traded partnership that is, or holds, a covered partnership."""
    _need_reviewed(reviewed)
    if covered is not True:
        raise ValueError("Part XI is completed only by a covered publicly traded partnership (line 1 checked).")
    if type(units_outstanding) is not int or units_outstanding <= 0:
        raise ValueError("Part XI line 2: units issued and outstanding must be a whole number above zero.")
    if type(units_held) is not dict or not units_held or any(type(u) is not int or u < 0 for u in units_held.values()):
        raise ValueError("Part XI: each partner's units held must be a whole number of zero or more.")
    if sum(units_held.values()) > units_outstanding:
        raise ValueError("Part XI: the partners hold more units than are outstanding.")
    totals = part11_line3(periods=periods, reviewed=reviewed)
    line3 = [dict(p, total=t) for p, t in zip(periods, totals)]
    return {"k2": {"1": True, "2": units_outstanding, "3": line3},
            "k3": {pid: {"1": True, "2": u, "3": line3} for pid, u in units_held.items()}}


def part12(*, lines, reviewed):
    """lines: {"1": {"gross": amount, "rate": str}, ...}; returns {line: gross x rate rounded half-up to cents}."""
    _need_reviewed(reviewed)
    out = {}
    for key, v in lines.items():
        gross = money(v["gross"] if isinstance(v["gross"], str) else str(v["gross"]))
        rate = v["rate"]
        if not isinstance(rate, str):
            raise ValueError("K-3 Part XII rate must be an exact decimal string.")
        rate_d = Decimal(rate)
        if gross < 0 or rate_d < 0 or rate_d > 1:
            raise ValueError("K-3 Part XII gross amount must be zero or more and the rate between 0 and 1.")
        out[key] = (gross * rate_d).quantize(CENT, rounding=ROUND_HALF_UP)
    return out


def part12_line6(results):
    """results: part12's output. Line 6 = the column (c) amounts of lines 5a through 5g."""
    keys = [k for k in results if k.startswith("5")]
    if any(k not in ("5a", "5b", "5c", "5d", "5e", "5f", "5g") for k in keys):
        raise ValueError("K-3 Part XII line 5 rows are 5a through 5g.")
    return sum((results[k] for k in keys), ZERO)


def _lower(label, outside, deemed):
    if outside == 0 or deemed == 0:
        return ZERO
    if (outside > 0) != (deemed > 0):
        raise ValueError(f"K-3 Part XIII {label}: outside and deemed-sale amounts have opposite signs; the "
                         "pinned instructions don't say how to combine a gain with a loss.")
    return min(outside, deemed) if outside > 0 else max(outside, deemed)


def part13(*, outside_ordinary, outside_capital, line2, line3, line4, line5, line7, foreign_corporation, reviewed):
    """Amounts are signed (loss negative). Returns the ordinary and capital amounts included as ECI, and a flag when
    only line 7 has an amount."""
    _need_reviewed(reviewed)
    vals = {}
    for k, v in dict(outside_ordinary=outside_ordinary, outside_capital=outside_capital, line2=line2, line3=line3,
                     line4=line4, line5=line5, line7=line7).items():
        vals[k] = money(v if isinstance(v, str) else str(v))
    if foreign_corporation and (vals["line4"] != 0 or vals["line5"] != 0):
        raise ValueError("K-3 Part XIII lines 4 and 5 don't apply to a foreign corporation; enter 0.")
    if vals["line4"] < 0 or vals["line5"] < 0 or vals["line4"] > max(vals["line3"], ZERO) \
            or vals["line5"] > max(vals["line3"], ZERO):
        raise ValueError("K-3 Part XIII lines 4 and 5 are subsets of a line 3 gain and cannot exceed it "
                         "(they must be 0 when line 3 is a loss).")
    only7 = vals["line7"] != 0 and all(vals[k] == 0 for k in ("line2", "line3", "line4", "line5"))
    return {
        "ordinary_eci_included": _lower("ordinary", vals["outside_ordinary"], vals["line2"]),
        "capital_eci_included": _lower("capital", vals["outside_capital"], vals["line3"]),
        "only_line7": only7,
    }
