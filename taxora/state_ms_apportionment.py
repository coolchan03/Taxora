"""Mississippi 2025 Form 83-125 standard business apportionment factors.

The factor base data are explicit Mississippi/everywhere amounts from reviewed books
and tax workpapers. Factor percentages are rounded to four decimal places as printed.
Special transportation/communications formulas remain caller-supplied and reviewed.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money, rate
from taxora.release_scope import require_state_package

ZERO = Decimal("0")
DOLLAR = Decimal("1")
PERCENT = Decimal("0.0001")
FORM_SHA256 = "e6fb754041dddd056cda1f35fe0704d4df6ce55fefff91b73390a693bc465626"
INSTRUCTIONS_SHA256 = "319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b"


class MississippiApportionmentError(DiagnosticError):
    default_form = 'Mississippi Form 83-125'
    default_fix = 'Supply the Mississippi Form 83-125 input named in the message, then recalculate.'
    pass


def _amount(value, label):
    if value is None:
        raise MississippiApportionmentError(f"Missing Form 83-125 input: {label}.")
    try:
        amount = money(str(value))
    except ValueError as exc:
        raise MississippiApportionmentError(f"Invalid Form 83-125 {label}: {exc}") from None
    if amount < ZERO:
        raise MississippiApportionmentError(f"Form 83-125 {label} cannot be negative.")
    return amount.quantize(DOLLAR, rounding=ROUND_HALF_UP)


def _factor(numerator, denominator, label):
    if denominator <= ZERO:
        raise MississippiApportionmentError(f"Form 83-125 everywhere {label} must be greater than zero.")
    if numerator > denominator:
        raise MississippiApportionmentError(f"Form 83-125 Mississippi {label} cannot exceed everywhere amount.")
    return ((numerator / denominator) * Decimal(100)).quantize(PERCENT, rounding=ROUND_HALF_UP)


def compute_83_125(*, property_begin_ms, property_end_ms, annual_rent_ms,
                   property_begin_everywhere, property_end_everywhere, annual_rent_everywhere,
                   payroll_ms, payroll_everywhere, sales_ms, sales_everywhere,
                   method, special_formula_ratio=None, special_formula_reviewed=False,
                   pharma_supplier_eligible=False):
    """Compute Form 83-125 Part I factors and supported Part II line 19 methods.

    `method` values: ``retail_wholesale`` (sales factor), ``retail_manufacturer``
    (property/payroll/sales weighted average), ``financial_pipeline_wholesale_manufacturer``
    (three-factor average), ``major_pharmaceutical_supplier`` (2:2:1 special factor),
    or ``other_special_formula`` (explicit caller-reviewed ratio).
    """
    require_state_package("MS")
    inputs = {
        "1a_ms": _amount(property_begin_ms, "1A beginning property"),
        "1b_ms": _amount(property_end_ms, "1A ending property"),
        "1e_ms_rent": _amount(annual_rent_ms, "1A annual rental property"),
        "1a_everywhere": _amount(property_begin_everywhere, "1B beginning property"),
        "1b_everywhere": _amount(property_end_everywhere, "1B ending property"),
        "1e_everywhere_rent": _amount(annual_rent_everywhere, "1B annual rental property"),
        "2a": _amount(payroll_ms, "line 2A Mississippi payroll"),
        "2b": _amount(payroll_everywhere, "line 2B everywhere payroll"),
        "3a": _amount(sales_ms, "line 3A Mississippi sales"),
        "3b": _amount(sales_everywhere, "line 3B everywhere sales"),
    }
    if not isinstance(method, str):
        raise MississippiApportionmentError("Form 83-125 Part II method must be explicitly selected.")
    lines = {}
    for col in ("ms", "everywhere"):
        begin = inputs[f"1a_{col}"]
        end = inputs[f"1b_{col}"]
        annual_rent = inputs[f"1e_{col}_rent"]
        lines[f"1a_{col}"] = begin
        lines[f"1b_{col}"] = end
        lines[f"1c_{col}"] = begin + end
        lines[f"1d_{col}"] = (lines[f"1c_{col}"] / Decimal(2)).quantize(DOLLAR, rounding=ROUND_HALF_UP)
        lines[f"1e_{col}"] = annual_rent * Decimal(8)
        lines[f"1f_{col}"] = lines[f"1d_{col}"] + lines[f"1e_{col}"]
    factor1 = _factor(lines["1f_ms"], lines["1f_everywhere"], "property factor")
    factor2 = _factor(inputs["2a"], inputs["2b"], "payroll factor")
    factor3 = _factor(inputs["3a"], inputs["3b"], "sales factor")
    lines["1g"] = factor1
    lines["2"] = factor2
    lines["3"] = factor3

    if method == "retail_wholesale":
        result_percent = factor3
    elif method == "retail_manufacturer":
        lines["5a"] = factor1
        lines["5b"] = factor2
        lines["5c"] = factor1 + factor2
        lines["5d"] = (lines["5c"] / Decimal(2)).quantize(PERCENT, rounding=ROUND_HALF_UP)
        lines["5e"] = factor3
        lines["5f"] = lines["5d"] + lines["5e"]
        result_percent = (lines["5f"] / Decimal(2)).quantize(PERCENT, rounding=ROUND_HALF_UP)
        lines["5g"] = result_percent
    elif method == "financial_pipeline_wholesale_manufacturer":
        lines["6a"], lines["6b"], lines["6c"] = factor1, factor2, factor3
        lines["6d"] = factor1 + factor2 + factor3
        result_percent = (lines["6d"] / Decimal(3)).quantize(PERCENT, rounding=ROUND_HALF_UP)
        lines["6e"] = result_percent
    elif method == "major_pharmaceutical_supplier":
        if type(pharma_supplier_eligible) is not bool or not pharma_supplier_eligible:
            raise MississippiApportionmentError("The special pharmaceutical formula requires reviewed eligibility confirmation.")
        result_percent = ((factor1 * 2 + factor2 * 2 + factor3) / Decimal(5)).quantize(PERCENT, rounding=ROUND_HALF_UP)
        lines["7"] = result_percent
    elif method == "other_special_formula":
        if type(special_formula_reviewed) is not bool or not special_formula_reviewed:
            raise MississippiApportionmentError("A special Form 83-125 formula requires reviewed supporting computation.")
        if special_formula_ratio is None:
            raise MississippiApportionmentError("A reviewed special-formula ratio is required.")
        try:
            ratio = rate(special_formula_ratio)
        except ValueError as exc:
            raise MississippiApportionmentError(f"Invalid special-formula ratio: {exc}") from None
        result_percent = (ratio * Decimal(100)).quantize(PERCENT, rounding=ROUND_HALF_UP)
        lines["7"] = result_percent
    else:
        raise MississippiApportionmentError(f"Unsupported Form 83-125 Part II method {method!r}.")

    if result_percent < ZERO or result_percent > Decimal(100):
        raise MississippiApportionmentError("Form 83-125 line 19 ratio must be between zero and 100 percent.")
    return {
        "form": "Mississippi Form 83-125",
        "tax_year": 2025,
        "method": method,
        "lines": lines,
        "line19_ratio_fraction": (result_percent / Decimal(100)).quantize(Decimal("0.000001")),
        "line19_ratio_percent": result_percent,
        "source_hashes": {"form_83_125_2025": FORM_SHA256,
                          "instructions_83_100_2025": INSTRUCTIONS_SHA256},
    }
