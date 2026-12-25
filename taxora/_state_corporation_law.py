"""Shared steps for corporation tax workpapers built from a state's published statute when the form cannot be opened. No public entry point."""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import Sheet, ZERO, nonneg, signed, whole
from .diagnostics import refuse

CAPTIONS = {"federal_taxable_income": "Federal taxable income before net operating loss", "additions": "State additions",
            "subtractions": "State subtractions", "sales_in_state": "Sales in the state", "sales_everywhere": "Sales everywhere",
            "loss_deduction": "State net operating loss deduction"}


def label(state, form, law):
    return (f"UNVERIFIED LAYOUT: computed from the published statute ({law}); the official 2025 {form} could not be opened, so its line numbers, "
            f"schedules and worksheets are not followed. Not for filing in {state}.")


def factor(p, inside, everywhere, name="sales"):
    """Six decimals; 1 when nothing is entered (all business in the state)."""
    a, b = nonneg(p, f"{name} in the state", inside), nonneg(p, f"{name} everywhere", everywhere)
    if a > b:
        raise refuse(' State Corporation Law', 'n/a', f"{p}: {name} in the state cannot be more than {name} everywhere.", f"{p}: {name} in the state cannot be more than {name} everywhere.")
    return (a / b).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP) if b else Decimal(1)


def start(p, reviewed, federal_taxable_income, additions, subtractions):
    if not reviewed:
        raise refuse(' State Corporation Law', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    s = Sheet(p)
    s["federal_taxable_income"] = signed(federal_taxable_income)
    s["additions"], s["subtractions"] = nonneg(p, "additions", additions), nonneg(p, "subtractions", subtractions)
    s["net_income"] = s["federal_taxable_income"] + s["additions"] - s["subtractions"]
    return s


def less_loss(p, s, key, income, loss):
    """Loss deduction used, not more than positive income."""
    s["loss_deduction"] = min(nonneg(p, "loss deduction", loss), max(income, ZERO))
    s[key] = max(income - s["loss_deduction"], ZERO)


def brackets(table, income):
    """table: (over, base tax, rate) rows from low to high."""
    over, base, rate = [row for row in table if income >= row[0]][-1]
    return whole(Decimal(base) + (income - over) * Decimal(rate))


def finish(p, s, tax, minimum, credits, payments):
    s["tax"] = max(tax, Decimal(minimum))
    s["credits"] = nonneg(p, "credits", credits)
    if s["credits"] > s["tax"] - minimum:
        raise refuse(' State Corporation Law', 'n/a', f"{p}: credits cannot reduce the tax below " + (f"the ${minimum:,} minimum." if minimum else "zero."), f"{p}: credits cannot reduce the tax below " + (f"the ${minimum:,} minimum." if minimum else "zero."))
    s["tax_after_credits"], s["payments"] = s["tax"] - s["credits"], nonneg(p, "payments", payments)
    s["amount_due"] = max(s["tax_after_credits"] - s["payments"], ZERO)
    s["overpayment"] = max(s["payments"] - s["tax_after_credits"], ZERO)
    return dict(s)
