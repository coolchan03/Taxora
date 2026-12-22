"""Schedule K-2 (Form 1065) Part VI, Information on Partners' Section 951(a)(1) and
Section 951A Inclusions, and each partner's Schedule K-3 Part VI share.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
- Schedule K-2 (Form 1065) 2025, Part VI (f1065sk2--2025.pdf page 11): line a separate
  category code; line b U.S.-source box (complete a separate Part VI for each separate
  category); up to 11 CFC rows A-K with (a) name, (b) EIN or reference ID number, (c)
  ending of CFC tax year, (d) partners' aggregate share of CFC items, (e) aggregate share
  of subpart F income, (f) aggregate section 951(a)(1)(B) inclusion, (g) tested income,
  (h) tested loss, (i) aggregate share of tested income, (j) aggregate share of tested loss,
  (k) aggregate share of QBAI, (l) aggregate share of the tested loss QBAI amount, (m)
  aggregate share of tested interest income, (n) aggregate share of tested interest
  expense; line 1 partnership total (sum for all CFCs).
- Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2025), i1065s23--2025.pdf
  page 26: complete a separate Part VI for each applicable separate category of income;
  column (c) uses YYYYMMDD; a CFC's tax year end is entered; line 1 is the sum for all CFCs.
- Schedule K-3 (Form 1065) Part VI reports the partner's share of the K-2 Part VI amounts.

Loss columns (h) and (j) are entered as positive magnitudes because the printed form shows
them in parentheses. Amounts are dollars and cents (Decimal). The partner's shares of each
amount column are split to the cent by largest remainders so the Schedules K-3 add up to
Schedule K-2 line 1.

Refused (WorkpaperError): an unreviewed input set, a blank or missing separate category, a
missing U.S.-source yes/no, more than 11 CFCs, a CFC missing a name/ID/tax year end/columns,
a placeholder ID, a bad YYYYMMDD tax year end, a duplicate name and ID, a missing or
negative amount, unknown columns, shares that do not add to 1, or K-3 totals that do not tie.
"""
from datetime import date, datetime
from decimal import Decimal
import re

from .individual_payroll import WorkpaperError, guided
from .k2_part2 import ZERO, _amount, _fractions, split

COLUMNS = ("d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n")
MAX_CFCS = 11
_DATE = re.compile(r"\d{8}")
_PLACEHOLDERS = {"FOREIGNUS", "APPLIED FOR"}
_ROW_KEYS = {"name", "id", "tax_year_end", "columns"}


def _text(value, what):
    if type(value) is not str or not value.strip():
        raise guided("Schedule K-2 (Form 1065) Part VI", what,
            f"{what} is required.",
            "Enter " + what + ".")
    return value.strip()


def _identifier(value, what):
    value = _text(value, what)
    if value.upper() in _PLACEHOLDERS:
        raise guided("Schedule K-2 (Form 1065) Part VI", what,
            f"{what} cannot be \"{value}\"; enter the EIN or reference ID number.",
            "Enter the EIN or reference ID number for " + what + ".")
    return value


def _date(value, what):
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if type(value) is not str or not _DATE.fullmatch(value):
        raise guided("Schedule K-2 (Form 1065) Part VI", what,
            f"{what} must use the format YYYYMMDD (or a date).",
            "Enter " + what + " as YYYYMMDD.")
    try:
        return datetime.strptime(value, "%Y%m%d").date()
    except ValueError:
        raise guided("Schedule K-2 (Form 1065) Part VI", what,
            f"{what} is not a real calendar date.",
            "Enter " + what + " as a real calendar date.") from None


def build(*, separate_category, us_source, cfcs, reviewed):
    """Schedule K-2 Part VI from reviewed entered CFC rows."""
    if reviewed is not True:
        raise guided("Schedule K-2 (Form 1065) Part VI", "Review",
            "K-2 Part VI requires an explicitly reviewed input set.",
            "Review the inputs and mark the set reviewed.")
    category = _text(separate_category, "K-2 Part VI line a separate category code")
    if type(us_source) is not bool:
        raise guided("Schedule K-2 (Form 1065) Part VI", "Line b",
            "K-2 Part VI line b needs an explicit yes/no for U.S.-source income.",
            "Answer yes or no for U.S.-source income.")
    if type(cfcs) is not list:
        raise guided("Schedule K-2 (Form 1065) Part VI", "CFC rows",
            "K-2 Part VI CFC rows must be a list.",
            "Supply the CFC rows as a list.")
    if len(cfcs) > MAX_CFCS:
        raise guided("Schedule K-2 (Form 1065) Part VI", "Rows A-K",
            "K-2 Part VI has rows A through K (at most 11 CFCs); attach a statement.",
            "Enter at most 11 CFCs and attach a statement for more.")
    seen = set()
    totals = {c: ZERO for c in COLUMNS}
    rows = []
    for n, row in enumerate(cfcs, start=1):
        label = f"K-2 Part VI CFC row {n}"
        if type(row) is not dict or set(row) != _ROW_KEYS:
            raise guided("Schedule K-2 (Form 1065) Part VI", label,
                f"{label} needs exactly name, id, tax_year_end and columns.",
                "Supply exactly name, id, tax_year_end and columns for " + label + ".")
        name = _text(row["name"], f"{label} column (a) name")
        ident = _identifier(row["id"], f"{label} column (b) EIN or reference ID")
        key = (name, ident)
        if key in seen:
            raise guided("Schedule K-2 (Form 1065) Part VI", label,
                f"{label}: CFC {name} ({ident}) is listed twice.",
                "List this CFC only once.")
        seen.add(key)
        end = _date(row["tax_year_end"], f"{label} column (c) ending of CFC tax year")
        cells = row["columns"]
        if type(cells) is not dict or set(cells) != set(COLUMNS):
            raise guided("Schedule K-2 (Form 1065) Part VI", label,
                f"{label} needs columns (d) through (n) for {name}.",
                "Supply columns (d) through (n) for " + label + ".")
        vals = {}
        for c in COLUMNS:
            v = _amount(cells[c], f"{label} CFC {name} column ({c})")
            if v < ZERO:
                raise guided("Schedule K-2 (Form 1065) Part VI", label,
                    f"{label} CFC {name} column ({c}) cannot be negative; "
                                     "losses are entered as magnitudes.",
                    "Enter losses as positive magnitudes on " + label + ".")
            vals[c] = v
        for c in COLUMNS:
            totals[c] += vals[c]
        rows.append({"row": chr(ord("A") + n - 1), "name": name, "id": ident,
                     "tax_year_end": end, **vals})
    return {"separate_category": category, "us_source": us_source, "cfcs": rows,
            "line1_total": totals,
            "review": ["K-2/K-3 Part VI amounts are the entered reviewed aggregate shares; the section 951, "
                       "section 951A and section 960 computations from the CFC are not built."],
            "source": "2025 Schedule K-2 (Form 1065) Part VI; i1065s23 (2025) page 26"}


def schedules_k3(*, separate_category, us_source, cfcs, shares, reviewed):
    """Each partner's Schedule K-3 Part VI from the Schedule K-2 Part VI rows."""
    base = _fractions(shares)
    k2 = build(separate_category=separate_category, us_source=us_source, cfcs=cfcs, reviewed=reviewed)
    k3 = {p: {"separate_category": k2["separate_category"], "us_source": k2["us_source"],
              "cfcs": [], "line1_total": {c: ZERO for c in COLUMNS}} for p in base}
    total = {p: {c: ZERO for c in COLUMNS} for p in base}
    for src in k2["cfcs"]:
        parts = {c: split(src[c], base) for c in COLUMNS}
        for p in base:
            row = {"row": src["row"], "name": src["name"], "id": src["id"],
                   "tax_year_end": src["tax_year_end"]}
            row.update({c: parts[c][p] for c in COLUMNS})
            k3[p]["cfcs"].append(row)
            for c in COLUMNS:
                total[p][c] += parts[c][p]
                k3[p]["line1_total"][c] += parts[c][p]
    for c in COLUMNS:
        if sum(total[p][c] for p in base) != k2["line1_total"][c]:
            raise guided("Schedule K-2 (Form 1065) Part VI", f"Line 1 column ({c})",
                f"The Schedules K-3 Part VI don't add up to Schedule K-2 line 1 column ({c}).",
                "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}
