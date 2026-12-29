"""Mississippi 2025 Form 83-110 taxable capital computation, lines 1-18.

Capital classifications, holding-company exclusion, exempt capital, property books,
and receipts are explicit reviewed data. This module applies the printed schedule's
arithmetic, multistate property/receipts ratio, Mississippi assessed-property floor,
short-year proration, and round-up-to-$1,000 rule.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package

ZERO = Decimal("0")
DOLLAR = Decimal("1")
THOUSAND = Decimal("1000")
FORM_SHA256 = "89e53e2a57d5c459d1069c413d2550dd8e7c70732aa158413516e4219b528664"
INSTRUCTIONS_SHA256 = "319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b"


class MississippiFranchiseCapitalError(DiagnosticError):
    default_form = 'Mississippi Form 83-110'
    default_fix = 'Supply the Mississippi Form 83-110 input named in the message, then recalculate.'
    pass


def _money(value, label, *, nonnegative=False):
    if value is None:
        raise MississippiFranchiseCapitalError(f"Missing Form 83-110 input: {label}.")
    try:
        result = money(str(value))
    except ValueError as exc:
        raise MississippiFranchiseCapitalError(f"Invalid Form 83-110 {label}: {exc}") from None
    if nonnegative and result < ZERO:
        raise MississippiFranchiseCapitalError(f"Form 83-110 {label} cannot be negative.")
    return result.quantize(DOLLAR, rounding=ROUND_HALF_UP)


def compute_83_110(*, capital_stock, paid_in_capital, surplus_retained_earnings,
                   shareholder_affiliate_loans, other_capital_elements,
                   treasury_stock, holding_company_exclusion,
                   is_100_percent_mississippi, assessed_property_by_county,
                   capital_exemption, is_initial_return, tax_period_months,
                   mississippi_property=None, everywhere_property=None,
                   mississippi_gross_receipts=None, everywhere_gross_receipts=None):
    """Compute 2025 Form 83-110 lines 1-18, returning final taxable capital on line 18.

    For multistate filers, property/gross-receipt amounts are entered in the form's
    Mississippi and everywhere columns. For 100%-Mississippi filers, those columns
    are not used and the apportionment ratio is omitted.
    """
    require_state_package("MS")
    if type(is_100_percent_mississippi) is not bool or type(is_initial_return) is not bool:
        raise MississippiFranchiseCapitalError("Mississippi and initial-return indicators must be explicitly true or false.")
    capital = {
        "1": _money(capital_stock, "line 1 capital stock", nonnegative=True),
        "2": _money(paid_in_capital, "line 2 paid-in capital", nonnegative=True),
        "3": _money(surplus_retained_earnings, "line 3 surplus and retained earnings"),
        "4": _money(shareholder_affiliate_loans, "line 4 shareholder/affiliate loans", nonnegative=True),
        "5": _money(other_capital_elements, "line 5 other capital elements", nonnegative=True),
        "6": _money(treasury_stock, "line 6 treasury stock", nonnegative=True),
        "7": _money(holding_company_exclusion, "line 7 holding-company exclusion", nonnegative=True),
    }
    lines = dict(capital)
    lines["8"] = sum((lines[str(n)] for n in range(1, 6)), ZERO) - lines["6"] - lines["7"]
    if is_100_percent_mississippi:
        if any(v is not None for v in (mississippi_property, everywhere_property,
                                        mississippi_gross_receipts, everywhere_gross_receipts)):
            raise MississippiFranchiseCapitalError("Do not provide multistate factors for a 100%-Mississippi corporation.")
        lines["13"] = lines["8"]
    else:
        raw = (mississippi_property, everywhere_property, mississippi_gross_receipts, everywhere_gross_receipts)
        if any(v is None for v in raw):
            raise MississippiFranchiseCapitalError("Multistate Form 83-110 requires lines 9A, 9B, 10A and 10B.")
        lines["9A"] = _money(mississippi_property, "line 9A Mississippi property", nonnegative=True)
        lines["9B"] = _money(everywhere_property, "line 9B everywhere property", nonnegative=True)
        lines["10A"] = _money(mississippi_gross_receipts, "line 10A Mississippi gross receipts", nonnegative=True)
        lines["10B"] = _money(everywhere_gross_receipts, "line 10B everywhere gross receipts", nonnegative=True)
        lines["11A"] = lines["9A"] + lines["10A"]
        lines["11B"] = lines["9B"] + lines["10B"]
        if lines["11B"] <= ZERO:
            raise MississippiFranchiseCapitalError("Form 83-110 line 11B everywhere property plus receipts must be greater than zero.")
        if lines["11A"] > lines["11B"]:
            raise MississippiFranchiseCapitalError("Form 83-110 Mississippi property and receipts cannot exceed everywhere totals.")
        ratio = lines["11A"] / lines["11B"]
        lines["12"] = ratio
        lines["13"] = (lines["8"] * ratio).quantize(DOLLAR, rounding=ROUND_HALF_UP)

    if not isinstance(assessed_property_by_county, (list, tuple)):
        raise MississippiFranchiseCapitalError("Form 83-110 line 14 requires assessed property rows by Mississippi county.")
    seen_counties = set()
    assessed_total = ZERO
    for row in assessed_property_by_county:
        if not isinstance(row, dict) or set(row) != {"county_code", "real_property", "personal_property"}:
            raise MississippiFranchiseCapitalError("Form 83-110 assessed-property rows require county_code, real_property and personal_property.")
        code = row["county_code"]
        if not isinstance(code, str) or len(code) != 2 or not code.isdigit() or not (1 <= int(code) <= 82):
            raise MississippiFranchiseCapitalError("Form 83-110 county code must be a Mississippi county code from 01 through 82.")
        if code in seen_counties:
            raise MississippiFranchiseCapitalError("Form 83-110 assessed-property county rows must be unique.")
        seen_counties.add(code)
        assessed_total += _money(row["real_property"], f"county {code} assessed real property", nonnegative=True)
        assessed_total += _money(row["personal_property"], f"county {code} assessed personal property", nonnegative=True)
    lines["14"] = assessed_total
    lines["15"] = max(lines["13"], lines["14"])
    if type(tax_period_months) is not int or not 1 <= tax_period_months <= 12:
        raise MississippiFranchiseCapitalError("Form 83-110 tax-period months must be an integer from 1 through 12.")
    lines["16"] = lines["15"] if is_initial_return or tax_period_months == 12 else (
        lines["15"] * Decimal(tax_period_months) / Decimal(12)
    ).quantize(DOLLAR, rounding=ROUND_HALF_UP)
    lines["17"] = _money(capital_exemption, "line 17 capital exemption", nonnegative=True)
    after_exemption = max(lines["16"] - lines["17"], ZERO)
    lines["18"] = (after_exemption / THOUSAND).to_integral_value(rounding=ROUND_CEILING) * THOUSAND
    return {
        "form": "Mississippi Form 83-110",
        "tax_year": 2025,
        "lines": lines,
        "taxable_capital": lines["18"],
        "source_hashes": {"form_83_110_2025": FORM_SHA256,
                          "instructions_83_100_2025": INSTRUCTIONS_SHA256},
    }
