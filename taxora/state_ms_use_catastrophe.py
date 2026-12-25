"""Mississippi 2025 Form 80-105 lines 21 and 22: consumer use tax and catastrophe savings tax.

Sources (pinned in data/ms-2025-sources-sha256.json; hashes checked by tests/test_state_ms_use_catastrophe.py):
* Form 80-105-25, Rev. 09/25, `80105258.pdf`: line 21 "Consumer use tax (see instructions)" and line 22
  "Catastrophe savings tax (see instructions)", both added into line 23 (total Mississippi income tax due).
* Form 80-100-25 instructions, Rev. 12/25, `80100251.pdf`, pages 7-8 (Line 21 and Line 22):
  - Line 21: out-of-state purchases used, stored or consumed in Mississippi with no sales tax paid to any state are
    taxed at 7% of the purchase price.
  - Line 22: a non-qualified distribution from a catastrophe savings account is income (Schedule N, Form 80-108) and
    the additional tax is 2.5% (Miss. Code Ann. 27-7-5), unless (1) the taxpayer no longer owns a Mississippi legal
    residence that qualifies for the homestead exemption, or (2) the distribution is made on or after the date the
    taxpayer attains age 70.

Reading chosen for line 22: the two instruction exceptions are read as alternatives ("unless (1) ... or (2)"), so the
additional tax is zero when either one holds. Both flags are entered by the preparer; nothing is inferred from
the return.

Rounding: each line is rounded to the cent, ROUND_HALF_UP, because the form prints cents (".00").

Refused (ValueError, naming the line): negative or non-exact amounts (floats are refused), amounts with more than two
cent digits, flags that are not explicit booleans, and any input without `reviewed=True`.
Not built: the consumer use tax on purchases the preparer has not reviewed for sales tax paid elsewhere, and the
catastrophe account withdrawal rules beyond the two exceptions above (a withdrawal for a qualified expense is not
taxed and is not computed here; enter only the non-qualified amount). Line 21 and 22 totals are carried into
Form 80-105 line 23 by `taxora.state_ms.prepare_resident_2025` only when the results of these functions are supplied.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

YEAR = 2025
USE_TAX_RATE = Decimal("0.07")
CATASTROPHE_RATE = Decimal("0.025")
CENT = Decimal("0.01")
ZERO = Decimal("0.00")
RESULT_MARK = "state_ms_use_catastrophe"


def _amount(value, label):
    if isinstance(value, bool) or isinstance(value, float):
        raise refuse('State MS Use Catastrophe', 'n/a', f"Mississippi {label} must be an exact decimal amount, not a float or boolean.", f"Mississippi {label} must be an exact decimal amount, not a float or boolean.")
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise refuse('State MS Use Catastrophe', 'n/a', f"Mississippi {label} must be finite.", f"Mississippi {label} must be finite.")
        value = str(value)
    try:
        result = money(value)
    except (ValueError, TypeError) as exc:
        raise refuse('State MS Use Catastrophe', 'n/a', f"Mississippi {label} must be a finite amount with at most two cents digits.", f"Mississippi {label} must be a finite amount with at most two cents digits.") from exc
    if result < ZERO:
        raise refuse('State MS Use Catastrophe', 'n/a', f"Mississippi {label} cannot be negative.", f"Mississippi {label} cannot be negative.")
    return result


def _flag(value, label):
    if type(value) is not bool:
        raise refuse('State MS Use Catastrophe', 'n/a', f"Mississippi {label} must be an explicit True or False.", f"Mississippi {label} must be an explicit True or False.")
    return value


def _reviewed(reviewed, line):
    if reviewed is not True:
        raise refuse('State MS Use Catastrophe', 'see message', f"Mississippi Form 80-105 line {line} inputs must be reviewed (reviewed=True).", f"Mississippi Form 80-105 line {line} inputs must be reviewed (reviewed=True).")


def consumer_use_tax_2025(*, untaxed_out_of_state_purchases, reviewed=False):
    """Form 80-105 line 21: 7% of out-of-state purchases used in Mississippi with no sales tax paid to any state.

    `untaxed_out_of_state_purchases` is the reviewed purchase price total for those purchases (Form 80-100 line 21).
    Returns a dict whose "tax" is the line 21 amount as a two-decimal string.
    """
    require_state_package("MS")
    _reviewed(reviewed, 21)
    purchases = _amount(untaxed_out_of_state_purchases, "line 21 untaxed purchases")
    with localcontext() as ctx:
        ctx.prec = 28
        tax = (purchases * USE_TAX_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"form": "80-105", "line": "21", "tax_year": YEAR, "tax": f"{tax:.2f}",
            "purchases": f"{purchases:.2f}", "rate": "0.07", RESULT_MARK: True}


def catastrophe_savings_tax_2025(*, nonqualified_distribution, homestead_residence_owned,
                                 distribution_on_or_after_age_70, reviewed=False):
    """Form 80-105 line 22: 2.5% of a non-qualified catastrophe savings distribution, unless exempt.

    `homestead_residence_owned` is True when the taxpayer still owns a qualifying Mississippi homestead;
    `distribution_on_or_after_age_70` is True when the distribution was made on or after the age-70 date.
    Either exemption (no qualifying homestead, or age 70 or older at distribution) makes the tax zero.
    """
    require_state_package("MS")
    _reviewed(reviewed, 22)
    distribution = _amount(nonqualified_distribution, "line 22 non-qualified distribution")
    owns_homestead = _flag(homestead_residence_owned, "homestead flag")
    age_70 = _flag(distribution_on_or_after_age_70, "age-70 flag")
    exempt = (not owns_homestead) or age_70
    with localcontext() as ctx:
        ctx.prec = 28
        tax = ZERO if exempt else (distribution * CATASTROPHE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"form": "80-105", "line": "22", "tax_year": YEAR, "tax": f"{tax:.2f}",
            "distribution": f"{distribution:.2f}", "exempt": exempt, "rate": "0.025", RESULT_MARK: True}


def validate_line_result(result, line):
    """Accept only a result dict produced by this module for the named line (used by the Form 80-105 composition)."""
    require_state_package("MS")
    if (type(result) is not dict or result.get(RESULT_MARK) is not True or result.get("line") != line
            or result.get("tax_year") != YEAR or type(result.get("tax")) is not str):
        raise refuse('State MS Use Catastrophe', 'see message', f"Mississippi Form 80-105 line {line} must come from the reviewed line {line} calculation.", f"Mississippi Form 80-105 line {line} must come from the reviewed line {line} calculation.")
    return money(result["tax"])
