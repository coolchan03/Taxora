"""Schedule K-3 (Form 1065) Parts XI, XII and XIII (partner side).

Sources (pinned): f1065sk3--2025.pdf (Parts XI-XIII) and i1065sk3--2025.pdf (Partner's Instructions for Schedule K-3
(Form 1065) (2025), pp. 20-21).
  Part XI line 3(e) total = (c) dividends + (d) dividend equivalents, per allocation period, to four decimal places.
  Part XII column (c) amount of tax liability = (a) gross amount x (b) withholding tax rate, for each summary line
    1 to 5 (5a-5d are income-type lines); the form prints no total of the lines, so none is computed.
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
from .diagnostics import refuse

ZERO = Decimal("0.00")
FOUR = Decimal("0.0001")


def _need_reviewed(reviewed):
    if reviewed is not True:
        raise refuse('K3 Parts 11 12 13', 'n/a', "K-3 parts XI-XIII require an explicitly reviewed input set.", "K-3 parts XI-XIII require an explicitly reviewed input set.")


def part11_line3(*, periods, reviewed):
    """periods: [{"dividends": str, "dividend_equivalents": str}] with up to four decimals each; returns totals."""
    _need_reviewed(reviewed)
    if not periods or len(periods) > 4:
        raise refuse('K3 Parts 11 12 13', '3', "K-3 Part XI line 3 takes 1 to 4 allocation periods.", "K-3 Part XI line 3 takes 1 to 4 allocation periods.")
    out = []
    for p in periods:
        vals = []
        for k in ("dividends", "dividend_equivalents"):
            v = p[k]
            if not isinstance(v, str):
                raise refuse('K3 Parts 11 12 13', 'n/a', "K-3 Part XI amounts must be exact decimal strings.", "K-3 Part XI amounts must be exact decimal strings.")
            d = Decimal(v)
            if d < 0 or -d.as_tuple().exponent > 4:
                raise refuse('K3 Parts 11 12 13', 'n/a', "K-3 Part XI amounts must be zero or more with at most four decimal places.", "K-3 Part XI amounts must be zero or more with at most four decimal places.")
            vals.append(d)
        out.append(vals[0] + vals[1])
    return tuple(out)


def part12(*, lines, reviewed):
    """lines: {"1": {"gross": amount, "rate": str}, ...}; returns {line: gross x rate rounded half-up to cents}."""
    _need_reviewed(reviewed)
    out = {}
    for key, v in lines.items():
        gross = money(v["gross"] if isinstance(v["gross"], str) else str(v["gross"]))
        rate = v["rate"]
        if not isinstance(rate, str):
            raise refuse('K3 Parts 11 12 13', 'n/a', "K-3 Part XII rate must be an exact decimal string.", "K-3 Part XII rate must be an exact decimal string.")
        rate_d = Decimal(rate)
        if gross < 0 or rate_d < 0 or rate_d > 1:
            raise refuse('K3 Parts 11 12 13', 'n/a', "K-3 Part XII gross amount must be zero or more and the rate between 0 and 1.", "K-3 Part XII gross amount must be zero or more and the rate between 0 and 1.")
        out[key] = (gross * rate_d).quantize(CENT, rounding=ROUND_HALF_UP)
    return out


def _lower(label, outside, deemed):
    if outside == 0 or deemed == 0:
        return ZERO
    if (outside > 0) != (deemed > 0):
        raise refuse('K3 Parts 11 12 13', 'n/a', f"K-3 Part XIII {label}: outside and deemed-sale amounts have opposite signs; the "
                         "pinned instructions don't say how to combine a gain with a loss.", f"K-3 Part XIII {label}: outside and deemed-sale amounts have opposite signs; the "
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
        raise refuse('K3 Parts 11 12 13', '4', "K-3 Part XIII lines 4 and 5 don't apply to a foreign corporation; enter 0.", "K-3 Part XIII lines 4 and 5 don't apply to a foreign corporation; enter 0.")
    if vals["line4"] < 0 or vals["line5"] < 0 or vals["line4"] > max(vals["line3"], ZERO) \
            or vals["line5"] > max(vals["line3"], ZERO):
        raise refuse('K3 Parts 11 12 13', '4', "K-3 Part XIII lines 4 and 5 are subsets of a line 3 gain and cannot exceed it "
                         "(they must be 0 when line 3 is a loss).", "K-3 Part XIII lines 4 and 5 are subsets of a line 3 gain and cannot exceed it "
                         "(they must be 0 when line 3 is a loss).")
    only7 = vals["line7"] != 0 and all(vals[k] == 0 for k in ("line2", "line3", "line4", "line5"))
    return {
        "ordinary_eci_included": _lower("ordinary", vals["outside_ordinary"], vals["line2"]),
        "capital_eci_included": _lower("capital", vals["outside_capital"], vals["line3"]),
        "only_line7": only7,
        "printed_lines": {"2": vals["line2"], "3": vals["line3"], "4": vals["line4"],
                          "5": vals["line5"], "7": vals["line7"]},
    }
