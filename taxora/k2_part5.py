"""Schedule K-2 (Form 1065) Part V, Distributions From Foreign Corporations to Partnership,
and each partner's Schedule K-3 Part V share.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
- Schedule K-2 (Form 1065) 2025, Part V (f1065sk2--2025.pdf page 10): rows A-O, columns
  (a) name of distributing foreign corporation, (b) EIN or reference ID number, (c) date of
  distribution, (d) functional currency, (e) amount of distribution in functional currency,
  (f) amount of E&P distribution in functional currency, (g) spot rate, (h) amount of
  distribution in U.S. dollars, (i) amount of E&P distribution in U.S. dollars, (j) qualified
  foreign corporation, (k) reserved.
- Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2025), i1065s23--2025.pdf
  pages 24-26: use rows A-O for distributions by a foreign corporation with respect to its
  stock; column (c) uses YYYYMMDD; column (b) is an EIN or reference ID (not "FOREIGNUS" or
  "APPLIED FOR"); column (d) is the ISO 4217 three-letter code; (h) = (e) x (g) and
  (i) = (f) x (g); (j) is checked when the corporation is a qualified foreign corporation;
  Schedule K-3 Part V reports the partner's share of the amounts on Schedule K-2 Part V.
- Partner Instructions for Schedule K-3 (Form 1065) (2025), i1065sk3--2025.pdf page 12:
  the U.S. dollar E&P distribution from a qualified foreign corporation goes to qualified
  dividends; from a nonqualified corporation, or a corporation that is a PFIC as to the
  partner for the current or preceding tax year, it goes to ordinary dividends.

Amounts are dollars and cents (Decimal) rounded half-up per row. The partner's shares of
columns (e), (f), (h) and (i) are split to the cent by largest remainders, so the Schedules
K-3 add up to Schedule K-2 column by column.

Refused (WorkpaperError): an unreviewed input set, 0 or more than 15 rows, a missing or
unknown field, a blank name, a placeholder/blank ID, a bad YYYYMMDD date, a non-ISO currency
code, negative or non-cent amounts, E&P distribution (f) above distribution (e), a spot rate
at or below zero or with more than 8 decimals, a missing yes/no for column (j), shares that
do not add to 1, or a missing PFIC-as-to-partner answer.
"""
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
import re

from .individual_payroll import WorkpaperError, guided
from .k2_part2 import ZERO, _amount, _fractions, split

CENT = Decimal("0.01")
MAX_ROWS = 15
_DATE = re.compile(r"\d{8}")
_CURRENCY = re.compile(r"[A-Z]{3}")
_KEYS = {"name", "id", "date", "currency", "e", "f", "g", "j_qualified"}
_PLACEHOLDERS = {"FOREIGNUS", "APPLIED FOR"}


def _text(value, what):
    if type(value) is not str or not value.strip():
        raise guided("Schedule K-2 (Form 1065) Part V", what,
            f"{what} is required.",
            "Enter " + what + ".")
    return value.strip()


def _identifier(value, what):
    value = _text(value, what)
    if value.upper() in _PLACEHOLDERS:
        raise guided("Schedule K-2 (Form 1065) Part V", what,
            f"{what} cannot be \"{value}\"; enter the EIN or reference ID number.",
            "Enter the EIN or reference ID number for " + what + ".")
    return value


def _date(value, what):
    if type(value) is not str or not _DATE.fullmatch(value):
        raise guided("Schedule K-2 (Form 1065) Part V", what,
            f"{what} must use the format YYYYMMDD.",
            "Enter " + what + " as YYYYMMDD.")
    try:
        return datetime.strptime(value, "%Y%m%d").date()
    except ValueError:
        raise guided("Schedule K-2 (Form 1065) Part V", what,
            f"{what} is not a real calendar date.",
            "Enter " + what + " as a real calendar date.") from None


def _rate(value, what):
    if type(value) is not str:
        raise guided("Schedule K-2 (Form 1065) Part V", what,
            f"{what} must be an exact decimal string.",
            "Enter " + what + " as an exact decimal string.")
    try:
        rate = Decimal(value)
    except Exception:
        raise guided("Schedule K-2 (Form 1065) Part V", what,
            f"{what} must be an exact decimal string.",
            "Enter " + what + " as an exact decimal string.") from None
    if not rate.is_finite() or rate <= 0 or -rate.as_tuple().exponent > 8:
        raise guided("Schedule K-2 (Form 1065) Part V", what,
            f"{what} must be above zero with at most 8 decimal places.",
            "Enter " + what + " above zero with at most 8 decimal places.")
    return rate


def build(rows, *, reviewed):
    """Schedule K-2 Part V from reviewed entered rows A-O.

    rows: [{"name", "id", "date": "YYYYMMDD", "currency": "EUR", "e": "10000.00",
            "f": "8000.00", "g": "1.25", "j_qualified": True}]. Columns (h) and (i) are figured.
    """
    if reviewed is not True:
        raise guided("Schedule K-2 (Form 1065) Part V", "Review",
            "K-2 Part V requires an explicitly reviewed input set.",
            "Review the inputs and mark the set reviewed.")
    if type(rows) is not list or not rows or len(rows) > MAX_ROWS:
        raise guided("Schedule K-2 (Form 1065) Part V", "Rows A-O",
            "K-2 Part V takes 1 to 15 rows (the form's rows A-O); attach a statement for more.",
            "Supply 1 to 15 rows and attach a statement for more.")
    out = []
    total_h = total_i = ZERO
    for n, row in enumerate(rows, start=1):
        label = f"K-2 Part V row {n}"
        if type(row) is not dict or set(row) != _KEYS:
            missing = _KEYS - (set(row) if type(row) is dict else set())
            extra = (set(row) if type(row) is dict else set()) - _KEYS
            detail = []
            if missing:
                detail.append("missing " + ", ".join(sorted(missing)))
            if extra:
                detail.append("unknown " + ", ".join(sorted(str(k) for k in extra)))
            raise guided("Schedule K-2 (Form 1065) Part V", label,
                f"{label} needs exactly name, id, date, currency, e, f, g and "
                                 f"j_qualified ({'; '.join(detail)}).",
                "Supply exactly the listed fields for " + label + ".")
        name = _text(row["name"], f"{label} column (a) name")
        ident = _identifier(row["id"], f"{label} column (b) EIN or reference ID")
        when = _date(row["date"], f"{label} column (c) date of distribution")
        currency = row["currency"]
        if type(currency) is not str or not _CURRENCY.fullmatch(currency):
            raise guided("Schedule K-2 (Form 1065) Part V", "Column (d)",
                f"{label} column (d) needs a three-letter uppercase ISO 4217 currency code.",
                "Enter a three-letter uppercase ISO 4217 currency code.")
        e = _amount(row["e"], f"{label} column (e)")
        f = _amount(row["f"], f"{label} column (f)")
        if e < ZERO or f < ZERO:
            raise guided("Schedule K-2 (Form 1065) Part V", "Columns (e) and (f)",
                f"{label} columns (e) and (f) cannot be negative.",
                "Enter amounts of zero or more.")
        if f > e:
            raise guided("Schedule K-2 (Form 1065) Part V", "Column (f)",
                f"{label} column (f) E&P distribution cannot exceed column (e).",
                "Lower column (f) to no more than column (e).")
        g = _rate(row["g"], f"{label} column (g) spot rate")
        if type(row["j_qualified"]) is not bool:
            raise guided("Schedule K-2 (Form 1065) Part V", "Column (j)",
                f"{label} column (j) needs an explicit yes/no for a qualified foreign corporation.",
                "Answer yes or no for qualified foreign corporation.")
        h = (e * g).quantize(CENT, rounding=ROUND_HALF_UP)
        i = (f * g).quantize(CENT, rounding=ROUND_HALF_UP)
        total_h += h
        total_i += i
        out.append({"row": chr(ord("A") + n - 1), "name": name, "id": ident, "date": when,
                    "currency": currency, "e": e, "f": f, "g": g, "h": h, "i": i,
                    "j_qualified": row["j_qualified"]})
    return {"rows": out, "total_h": total_h, "total_i": total_i, "column_k": ZERO,
            "review": ["K-2/K-3 Part V is translated at the entered spot rate; the NII PTEP Worksheets 3 and 4 "
                       "and section 986(c) gain or loss are not built."],
            "source": "2025 Schedule K-2 (Form 1065) Part V; i1065s23 (2025) pages 24-26"}


def schedules_k3(rows, shares, *, reviewed, pfic_as_to_partner):
    """Each partner's Schedule K-3 Part V from the Schedule K-2 Part V rows.

    shares: {partner: {numerator, denominator}} and must add up to 1.
    pfic_as_to_partner: {partner: bool}; explicit yes/no for every partner because the
    PFIC fact is partner-specific and overrides column (j).
    """
    base = _fractions(shares)
    if type(pfic_as_to_partner) is not dict or set(pfic_as_to_partner) != set(base):
        raise guided("Schedule K-2 (Form 1065) Part V", "Schedule K-3 Part V",
            "K-3 Part V needs a PFIC-as-to-partner yes/no for every partner.",
            "Give a PFIC yes or no answer for every partner.")
    for p, value in pfic_as_to_partner.items():
        if type(value) is not bool:
            raise guided("Schedule K-2 (Form 1065) Part V", "Schedule K-3 Part V",
                f"Partner {p} needs an explicit yes/no for PFIC-as-to-partner.",
                "Answer the PFIC question for this partner.")
    k2 = build(rows, reviewed=reviewed)
    k3 = {p: {"rows": [], "total_h": ZERO, "total_i": ZERO,
              "qualified_dividends": ZERO, "ordinary_dividends": ZERO} for p in base}
    for src in k2["rows"]:
        e_parts = split(src["e"], base)
        f_parts = split(src["f"], base)
        h_parts = split(src["h"], base)
        i_parts = split(src["i"], base)
        for p in base:
            if f_parts[p] > e_parts[p] or i_parts[p] > h_parts[p]:
                raise guided("Schedule K-2 (Form 1065) Part V", "Schedule K-3 Part V",
                    "The partners' shares of column (f) or (i) exceed column (e) or (h) "
                                     "after cent rounding; review the allocation.",
                    "Review the partner shares and cent rounding.")
            treated_qualified = src["j_qualified"] and not pfic_as_to_partner[p]
            out = k3[p]
            out["rows"].append({"row": src["row"], "name": src["name"], "id": src["id"],
                                "date": src["date"], "currency": src["currency"],
                                "e": e_parts[p], "f": f_parts[p], "g": src["g"],
                                "h": h_parts[p], "i": i_parts[p],
                                "j_qualified": src["j_qualified"],
                                "pfic_as_to_partner": pfic_as_to_partner[p],
                                "treated_as_qualified": treated_qualified})
            out["total_h"] += h_parts[p]
            out["total_i"] += i_parts[p]
            if treated_qualified:
                out["qualified_dividends"] += i_parts[p]
            else:
                out["ordinary_dividends"] += i_parts[p]
    for p in base:
        if sum(k3[p]["total_h"] for p in base) != k2["total_h"] or \
                sum(k3[p]["total_i"] for p in base) != k2["total_i"]:
            raise guided("Schedule K-2 (Form 1065) Part V", "Schedule K-3 Part V",
                "The Schedules K-3 Part V don't add up to Schedule K-2 Part V.",
                "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}

