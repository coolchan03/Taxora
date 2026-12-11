"""2025 Form 3800 Part III and IV credit arithmetic and bounded vintage roll.

Sources: 2025 Form 3800 (`references/federal/irs/2025/f3800--2025.pdf`, SHA-256
cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555) and Instructions
(`references/federal/irs/2025/i3800--2025.pdf`, SHA-256
97e4570dab8ffdfad85f43c1582f4167d05fce5a86033f60570d0a39a49a146e).

The roll models one credit class at a time, uses oldest vintages first, and expires
unused credit after the twentieth carryforward year. Credit limits are reviewed inputs.
Carrybacks, specified-credit ordering across classes, passive activity limits, source-form
credit computations, payroll-tax elections, death/cessation deductions, and election details
remain outside this workpaper.
"""
from decimal import Decimal

from taxora.money import money

FORM = "Form 3800"
ZERO = Decimal("0.00")
_CARRYBACK_YEARS = {"general": 1, "marginal_oil_gas": 5, "section_6417_b": 3}


def column_g(d_allowed_after_passive, e_not_subject, f_transfer) -> Decimal:
    """Part III column (g) equals columns (d) allowed, (e), and (f) combined."""
    d = money(str(d_allowed_after_passive))
    e = money(str(e_not_subject))
    f = money(str(f_transfer))
    if d < ZERO or e < ZERO or d + e + f < ZERO:
        raise ValueError("Form 3800 Part III credit columns are inconsistent.")
    return d + e + f


def column_j(h_epe, g, i_applied) -> Decimal:
    """Part III column (j): smaller of (h) or (g) less (i), floored at zero."""
    h = money(str(h_epe))
    gv = money(str(g))
    i = money(str(i_applied))
    if h < ZERO or gv < ZERO or i < ZERO:
        raise ValueError("Form 3800 EPE and credit amounts cannot be negative.")
    return max(min(h, gv - i), ZERO)


def part_iv_row(*, before_passive, after_passive, nonpassive, applied, recaptured) -> dict:
    """Compute Part IV carryforward to next year (column i) from columns e-h."""
    d, e, f, g, h = (money(str(x)) for x in
                     (before_passive, after_passive, nonpassive, applied, recaptured))
    if min(d, e, f, g, h) < ZERO:
        raise ValueError("Form 3800 Part IV amounts cannot be negative.")
    if e > d:
        raise ValueError("Part IV amount after passive limitations cannot exceed the amount before limitations.")
    available = e + f
    if g + h > available:
        raise ValueError("Part IV applied and recaptured amounts cannot exceed columns (e) plus (f).")
    return {"available": available, "applied": g, "recaptured": h,
            "carryforward": available - g - h}


def carryforward_roll(years, *, credit_type="general", opening_vintages=()) -> list:
    """Roll one credit class through consecutive tax years, oldest vintage first.

    Each year is ``{tax_year, current, limit}``; each opening vintage is
    ``{origin_year, amount}``. ``limit`` is the reviewed available GBC limitation
    for this credit pool after the other Form 3800 categories have been applied.
    """
    if type(credit_type) is not str or credit_type not in _CARRYBACK_YEARS:
        raise ValueError("credit_type must be general, marginal_oil_gas or section_6417_b.")
    if type(years) is not list or not years:
        raise ValueError("At least one tax year is required.")
    if type(opening_vintages) not in (list, tuple):
        raise ValueError("opening_vintages must be a list or tuple.")

    vintages = []
    for item in opening_vintages:
        if type(item) is not dict or set(item) != {"origin_year", "amount"}:
            raise ValueError("Each opening vintage requires origin_year and amount.")
        year = item["origin_year"]
        amount = money(str(item["amount"]))
        if type(year) is not int or year < 1900 or amount <= ZERO:
            raise ValueError("Opening vintage year and amount are invalid.")
        if amount.as_tuple().exponent < -2:
            raise ValueError("Opening vintage amount cannot have fractions of a cent.")
        vintages.append({"origin_year": year, "amount": amount})
    first_tax_year = years[0].get("tax_year") if type(years[0]) is dict else None
    if type(first_tax_year) is int and any(item["origin_year"] >= first_tax_year for item in vintages):
        raise ValueError("Opening carryforward vintages must originate before the first tax year.")
    vintages.sort(key=lambda item: item["origin_year"])

    if len({item["origin_year"] for item in vintages}) != len(vintages):
        raise ValueError("Opening vintages must have at most one balance per origin year.")

    output = []
    previous_year = None
    for row in years:
        if type(row) is not dict or set(row) != {"tax_year", "current", "limit"}:
            raise ValueError("Each year requires tax_year, current and limit.")
        tax_year = row["tax_year"]
        current = money(str(row["current"]))
        limit = money(str(row["limit"]))
        if type(tax_year) is not int or tax_year < 1900:
            raise ValueError("tax_year must be a valid integer year.")
        if previous_year is not None and tax_year != previous_year + 1:
            raise ValueError("Tax years must be consecutive to preserve credit-vintage history.")
        if current < ZERO or limit < ZERO:
            raise ValueError("Current credit and limitation cannot be negative.")
        if (money(str(row["current"])).as_tuple().exponent < -2
                or money(str(row["limit"])).as_tuple().exponent < -2):
            raise ValueError("Current credit and limitation cannot have fractions of a cent.")
        if any(item["origin_year"] > tax_year for item in vintages):
            raise ValueError("A carryforward cannot originate after the tax year being calculated.")

        retained = []
        expired = ZERO
        for item in vintages:
            if tax_year > item["origin_year"] + 20:
                expired += item["amount"]
            else:
                retained.append(item)
        vintages = retained

        current_vintage = {"origin_year": tax_year, "amount": current}
        available = sum((x["amount"] for x in vintages), ZERO) + current
        allowed = min(available, limit)
        remaining_to_use = allowed
        used_by_origin = {}
        for item in vintages:
            used = min(item["amount"], remaining_to_use)
            if used:
                year_key = item["origin_year"]
                used_by_origin[year_key] = used_by_origin.get(year_key, ZERO) + used
            item["amount"] -= used
            remaining_to_use -= used
        vintages = [item for item in vintages if item["amount"] > ZERO]

        used_current = min(current, remaining_to_use)
        if used_current:
            used_by_origin[tax_year] = used_by_origin.get(tax_year, ZERO) + used_current
        current_vintage["amount"] -= used_current
        if current_vintage["amount"] > ZERO:
            vintages.append(current_vintage)
        carry_out = [{"origin_year": x["origin_year"], "amount": x["amount"]}
                     for x in sorted(vintages, key=lambda item: item["origin_year"])]
        carryforward_used = allowed - used_current
        output.append({"tax_year": tax_year, "credit_type": credit_type,
                       "carryback_period_years": _CARRYBACK_YEARS[credit_type],
                       "carryforward_period_years": 20, "carry_in": available - current,
                       "current": current, "available": available, "allowed": allowed,
                       "carryforward_used": carryforward_used, "current_used": used_current,
                       "used_by_origin": used_by_origin, "expired": expired,
                       "carryforward_out": carry_out})
        previous_year = tax_year
    return output
