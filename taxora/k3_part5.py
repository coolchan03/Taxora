"""Schedule K-3 (Form 1065) Part V, Distributions From Foreign Corporations to Partnership: the U.S. dollar
columns and the qualified / ordinary dividend split a partner takes from them.

Sources (pinned): f1065sk3--2025.pdf (Part V columns (a)-(k)) and i1065sk3--2025.pdf (Partner's Instructions for
Schedule K-3 (Form 1065) (2025), "Part V. Distributions From Foreign Corporations to Partnership", p. 12).
  (h) amount of distribution in U.S. dollars = (e) functional currency amount x (g) spot rate;
  (i) amount of E&P distribution in U.S. dollars = (f) E&P functional currency amount x (g);
  columns (e) and (f) are in the foreign corporation's functional currency.
  Per the instructions the U.S. dollar amount of E&P distributions from a qualified foreign corporation (column (j))
  goes into qualified dividends (Form 1040 line 3a), and from a nonqualified foreign corporation into ordinary
  dividends (line 3b / Form 1120); a column (j) corporation that is a PFIC as to the partner for the corporation's
  tax year of the distribution or the preceding year isn't qualified whatever column (j) says.
Entered, not computed: the spot rate (g) for the distribution date, the PFIC-as-to-partner fact, and the section
986(c) gain or loss on PTEP (needs the partner's U.S. dollar basis, which isn't on this schedule).
Rounding: each U.S. dollar column is rounded to cents half-up per row, then totalled.
Refused (ValueError): a spot rate at or below zero or with more than 8 decimal places; a negative amount; E&P
distribution (f) above the distribution (e); more than 15 rows (the form's rows A-O); column (j) missing; an
unreviewed input set.
Not built: PTEP annual-account tracking, NII PTEP statement, Form 1118 / 1116 hooks.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
MAX_ROWS = 15


def _rate(value):
    if not isinstance(value, str):
        raise refuse('K3 Part5', 'n/a', "K-3 Part V spot rate must be an exact decimal string.", "K-3 Part V spot rate must be an exact decimal string.")
    r = Decimal(value)
    if r <= 0 or -r.as_tuple().exponent > 8:
        raise refuse('K3 Part5', 'n/a', "K-3 Part V spot rate must be above zero with at most 8 decimal places.", "K-3 Part V spot rate must be above zero with at most 8 decimal places.")
    return r


def part5(*, rows, reviewed):
    """rows: [{"e": str, "f": str, "g": str, "j_qualified": bool, "pfic_as_to_partner": bool}]."""
    if reviewed is not True:
        raise refuse('K3 Part5', 'n/a', "K-3 Part V requires an explicitly reviewed input set.", "K-3 Part V requires an explicitly reviewed input set.")
    if not rows or len(rows) > MAX_ROWS:
        raise refuse('K3 Part5', 'n/a', "K-3 Part V takes 1 to 15 rows (the form's rows A-O).", "K-3 Part V takes 1 to 15 rows (the form's rows A-O).")
    out, tot_h, tot_i, qual, ordinary = [], ZERO, ZERO, ZERO, ZERO
    for r in rows:
        e, f = money(r["e"]), money(r["f"])
        if e < 0 or f < 0:
            raise refuse('K3 Part5', 'n/a', "K-3 Part V amounts cannot be negative.", "K-3 Part V amounts cannot be negative.")
        if f > e:
            raise refuse('K3 Part5', 'n/a', "K-3 Part V column (f) E&P distribution cannot exceed column (e).", "K-3 Part V column (f) E&P distribution cannot exceed column (e).")
        g = _rate(r["g"])
        for k in ("j_qualified", "pfic_as_to_partner"):
            if not isinstance(r.get(k), bool):
                raise refuse('K3 Part5', 'n/a', f"K-3 Part V needs an explicit yes/no for {k}.", f"K-3 Part V needs an explicit yes/no for {k}.")
        h = (e * g).quantize(CENT, rounding=ROUND_HALF_UP)
        i = (f * g).quantize(CENT, rounding=ROUND_HALF_UP)
        is_qualified = r["j_qualified"] and not r["pfic_as_to_partner"]
        out.append({"h": h, "i": i, "treated_as_qualified": is_qualified})
        tot_h += h
        tot_i += i
        if is_qualified:
            qual += i
        else:
            ordinary += i
    return {"rows": out, "total_h": tot_h, "total_i": tot_i, "qualified_dividends": qual,
            "ordinary_dividends": ordinary}
