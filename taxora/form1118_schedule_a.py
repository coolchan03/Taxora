"""2025 Form 1118 Schedule A income and deduction arithmetic.

This computes ordinary country/source rows. Special aggregation and allocation
rules (for example section 863(b), Schedule H and Schedule J) stay separate and
must not be represented as ordinary rows.
"""
import re

from .money import money
from .source_registry import require_verified
from .diagnostics import refuse

INCOME_COLUMNS = (
    "section_951_inclusions", "section_78_gross_up", "dividends", "interest",
    "rents_royalties_licenses", "sales", "services", "currency_gain", "other_income",
)
DEDUCTION_COLUMNS = (
    "dividends_received", "section_250_fdii", "section_250_gilti",
    "rental_depreciation_depletion_amortization", "rental_other_expenses",
    "sales_expenses", "services_expenses", "currency_loss", "other_allocable_deductions",
)
ROW_FIELDS = {"category", "foreign_taxpayer_id", "country_code", "currency_gain_code",
              "currency_loss_code", "income", "deductions", "apportioned_deductions",
              "net_operating_loss_deduction", "source_id", "reviewed"}
CATEGORIES = {"PAS", "GEN", "FB"}
FX_CODES = {"986c", "987", "988"}
INCOME_FORM_COLUMNS = dict(zip(INCOME_COLUMNS, ("3(a)", "3(b)", "4", "5", "6", "7", "8", "9", "11")))
DEDUCTION_FORM_COLUMNS = dict(zip(DEDUCTION_COLUMNS, ("13(a)", "13(b)", "13(c)", "13(d)", "13(e)",
                                                       "13(f)", "13(g)", "13(h)", "13(j)")))


def _amount(value, label, *, signed=False):
    try:
        result = money(str(value))
    except (TypeError, ValueError):
        raise refuse('Form 1118', 'n/a', f"Form 1118 Schedule A {label} must be a dollar amount.", f"Form 1118 Schedule A {label} must be a dollar amount.") from None
    if not signed and result < 0:
        raise refuse('Form 1118', 'n/a', f"Form 1118 Schedule A {label} cannot be negative.", f"Form 1118 Schedule A {label} cannot be negative.")
    return result


def compute(rows):
    """Compute ordinary Schedule A rows and category totals from reviewed amounts."""
    require_verified("f1118", 2025)
    require_verified("i1118", 2025)
    if type(rows) is not list or not rows:
        raise refuse('Form 1118', 'n/a', "Form 1118 Schedule A needs at least one reviewed country/source row.", "Form 1118 Schedule A needs at least one reviewed country/source row.")
    result, seen, categories = [], set(), set()
    for row in rows:
        if type(row) is not dict or set(row) != ROW_FIELDS or row["reviewed"] is not True:
            raise refuse('Form 1118', 'n/a', "Each Form 1118 Schedule A row needs all income, deduction and source fields reviewed.", "Each Form 1118 Schedule A row needs all income, deduction and source fields reviewed.")
        category = row["category"]
        if type(category) is not str or category not in CATEGORIES:
            raise refuse('Form 1118', 'n/a', "Schedule A category must be PAS, GEN, and FB.", "Schedule A category must be PAS, GEN, and FB.")
        categories.add(category)
        taxpayer = row["foreign_taxpayer_id"]
        if (type(taxpayer) is not str or not taxpayer or taxpayer != taxpayer.strip()
                or len(taxpayer) > 50 or not taxpayer.isprintable()
                or (taxpayer != "Unrelated code"
                    and not re.fullmatch(r"(?:[0-9]{2}-[0-9]{7}|[A-Za-z0-9]+)", taxpayer))):
            raise refuse('Form 1118', 'n/a', "Schedule A column 1(a) needs an EIN/reference ID or 'Unrelated code'.", "Schedule A column 1(a) needs an EIN/reference ID or 'Unrelated code'.")
        country = row["country_code"]
        if type(country) is not str or not re.fullmatch(r"[A-Z]{2}", country):
            raise refuse('Form 1118', 'n/a', "Schedule A column 2 needs a reviewed two-letter country or territory code.", "Schedule A column 2 needs a reviewed two-letter country or territory code.")
        identity = (category, taxpayer, country)
        if identity in seen:
            raise refuse('Form 1118', 'n/a', "Combine duplicate Schedule A rows for the same category, taxpayer and country.", "Combine duplicate Schedule A rows for the same category, taxpayer and country.")
        seen.add(identity)
        if (type(row["source_id"]) is not str or not row["source_id"].strip()
                or len(row["source_id"]) > 160 or not row["source_id"].isascii()
                or not row["source_id"].isprintable()):
            raise refuse('Form 1118', 'n/a', "Schedule A needs a stable source reference for the foreign income workpaper.", "Schedule A needs a stable source reference for the foreign income workpaper.")
        if type(row["income"]) is not dict or set(row["income"]) != set(INCOME_COLUMNS):
            raise refuse('Form 1118', 'n/a', "Schedule A must provide every gross income column 3 through 11.", "Schedule A must provide every gross income column 3 through 11.")
        if type(row["deductions"]) is not dict or set(row["deductions"]) != set(DEDUCTION_COLUMNS):
            raise refuse('Form 1118', 'n/a', "Schedule A must provide every allocable deduction column 13(a)-(j).", "Schedule A must provide every allocable deduction column 13(a)-(j).")
        income = {key: _amount(value, f"income {key}", signed=True)
                  for key, value in row["income"].items()}
        deductions = {key: _amount(value, f"deduction {key}") for key, value in row["deductions"].items()}
        for field, amount_key, code_key in (("currency_gain", "currency_gain", "currency_gain_code"),
                                            ("currency_loss", "currency_loss", "currency_loss_code")):
            code, amount = row[code_key], income[amount_key] if field == "currency_gain" else deductions[amount_key]
            if ((amount and (type(code) is not str or code not in FX_CODES))
                    or (not amount and code not in (None, ""))):
                raise refuse('Form 1118', 'n/a', f"Schedule A {field} needs its reviewed 986c, 987, or 988 code.", f"Schedule A {field} needs its reviewed 986c, 987, or 988 code.")
        apportioned = _amount(row["apportioned_deductions"], "column 14")
        nol = _amount(row["net_operating_loss_deduction"], "column 15")
        total_income = sum(income.values(), money(0))
        total_allocable = sum(deductions.values(), money(0))
        total_deductions = total_allocable + apportioned + nol
        result.append({"category": category, "foreign_taxpayer_id": taxpayer,
                       "country_code": country, "income": income, "deductions": deductions,
                       "currency_gain_code": row["currency_gain_code"],
                       "currency_loss_code": row["currency_loss_code"],
                       "line12": total_income, "line13k": total_allocable,
                       "line14": apportioned, "line15": nol, "line16": total_deductions,
                       "line17": total_income - total_deductions, "source_id": row["source_id"]})
    totals = {}
    for category in sorted(categories):
        category_rows = [item for item in result if item["category"] == category]
        totals[category] = {key: sum((item[key] for item in category_rows), money(0))
                            for key in ("line12", "line13k", "line14", "line15", "line16", "line17")}
    return {"rows": result, "categories": totals,
            "sources": ["f1118--2025.pdf p. 1", "i1118--2025.pdf pp. 9-12"]}
