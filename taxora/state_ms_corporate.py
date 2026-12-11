"""Mississippi corporate income and franchise tax, tax year 2025 (Form 83-105 set, Form 83-100 instructions).

Pinned source: Mississippi Department of Revenue 2025 CIT Instructions 83-100
(official PDF SHA-256: 319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b). Printed figures used:
  - Income tax: 0% on the first $5,000 of taxable income; 4% on the next $5,000; 5% on taxable
    income over $10,000.
  - Franchise tax: $0.75 per $1,000 (or fractional part) of capital in excess of $100,000, minimum tax $25.

Caller supplies Mississippi taxable income and reviewed Form 83-110 lines 13/14/17. The assessed-
property floor, short-year proration, capital exemption, and line-18 thousand-dollar rounding are
calculated here. Capital definition, apportionment factors, schedules and credit rules still require
the caller's reviewed records. The 2025 instructions specify a $25 minimum franchise tax.
Money is exact Decimal; source form amounts are rounded to whole dollars and tax to cents.
"""
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING, localcontext
from .diagnostics import DiagnosticError, make
from .money import arithmetic_context

CENT = Decimal("0.01")
DOLLAR = Decimal("1")
INCOME_BAND_1 = Decimal("5000")
INCOME_BAND_2 = Decimal("10000")
RATE_BAND_2 = Decimal("0.04")
RATE_BAND_3 = Decimal("0.05")
CAPITAL_EXEMPT = Decimal("100000")
FRANCHISE_PER_1000 = Decimal("0.75")
FRANCHISE_MINIMUM = Decimal("25")
SOURCE_EVIDENCE = {
    "title": "2025 Mississippi Corporate Income and Franchise Tax Instructions (Form 83-100)",
    "url": "https://www.dor.ms.gov/sites/default/files/tax-forms/business/2025%20CIT%20INSTRUCTIONS%2083-100%20-%20Final%20%2001.14.2026.pdf",
    "local_reference_path": "references/state-local/US-MS/2025/2025%20CIT%20INSTRUCTIONS%2083-100%20-%20Final%20%2001.14.2026.pdf",
    "sha256": "319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b",
}
FORM_SOURCE_EVIDENCE = {
    form: {
        "title": f"2025 Mississippi Form {form}",
        "url": f"https://www.dor.ms.gov/sites/default/files/tax-forms/business/{filename}",
        "local_reference_path": f"references/state-local/US-MS/2025/{filename}",
        "sha256": digest,
    }
    for form, filename, digest in (
        ("83-105", "83105258.pdf", "67930e5e06c9f4d82fbbf0be76b29d237cc0dcef9557120b9105f83067ba94bc"),
        ("83-110", "83110258.pdf", "89e53e2a57d5c459d1069c413d2550dd8e7c70732aa158413516e4219b528664"),
        ("83-122", "83122258.pdf", "aed8d98264c0acea35b6753e28af541350690f16b388cbc398da50346319e374"),
        ("83-125", "83125258.pdf", "e6fb754041dddd056cda1f35fe0704d4df6ce55fefff91b73390a693bc465626"),
    )
}


class MSCorporateError(DiagnosticError):
    """Backward-compatible structured Mississippi corporate-tax refusal."""

    def __init__(self, message, *, line="input", fix="Correct the reviewed Mississippi corporate-tax input and recalculate."):
        super().__init__(make("blocker", "Mississippi Form 83-105", line, message, fix))


def _non_negative_decimal(value, label, line):
    if not isinstance(value, Decimal):
        raise MSCorporateError(f"{label} must be Decimal; floats are refused.",line=line,
            fix=f"Enter {label} as an exact Decimal value, not a float.")
    if not value.is_finite():
        raise MSCorporateError(f"{label} must be a finite amount.", line=line,
            fix=f"Enter a finite exact amount for {label}.")
    if value < 0:
        raise MSCorporateError(f"{label} cannot be negative.",line=line,
            fix=f"Enter zero or a positive reviewed amount for {label}.")
    return value


def corporate_income_tax_2025(taxable_income: Decimal) -> Decimal:
    with localcontext(arithmetic_context()):
        income = _non_negative_decimal(taxable_income, "Mississippi taxable income", "83-105 taxable income")
        tax = Decimal("0")
        if income > INCOME_BAND_1:
            tax += (min(income, INCOME_BAND_2) - INCOME_BAND_1) * RATE_BAND_2
        if income > INCOME_BAND_2:
            tax += (income - INCOME_BAND_2) * RATE_BAND_3
        return tax.quantize(CENT, rounding=ROUND_HALF_UP)


def _franchise_tax_2025(
    capital: Decimal,
    assessed_property_value: Decimal | None = None,
    *,
    months: int = 12,
    initial_return: bool = False,
    capital_exemption: Decimal = Decimal("0"),
) -> dict:
    """Compute 2025 Form 83-110 lines 15-18 and Form 83-105 line 2.

    ``capital`` is reviewed Form 83-110 line 13; assessed property is line 14.
    ``None`` is refused to prevent silently omitting the statutory property floor.
    """
    value = _non_negative_decimal(capital, "Mississippi apportioned capital", "83-110 line 13")
    if assessed_property_value is None:
        raise MSCorporateError("Reviewed assessed value of Mississippi property is required.",
            line="83-110 assessed property",
            fix="Enter the reviewed Form 83-110 line 14 amount, including all required Mississippi property.")
    assessed = _non_negative_decimal(assessed_property_value,
        "Mississippi assessed property value", "83-110 line 14")
    exemption = _non_negative_decimal(capital_exemption,
        "Mississippi capital exemption", "83-110 line 17")
    if isinstance(months, bool) or not isinstance(months, int) or not 1 <= months <= 12:
        raise MSCorporateError("Return period must be a whole number of months from 1 through 12.",
            line="83-110 line 16", fix="Enter the reviewed return period in whole months.")
    if not isinstance(initial_return, bool):
        raise MSCorporateError("Initial-return indicator must be true or false.",
            line="83-110 line 16", fix="Set initial_return to a JSON boolean.")

    # The instructions require dollar rounding; Form 83-110 rounds the resulting
    # taxable capital up to the next $1,000 before it flows to Form 83-105.
    line15 = max(value, assessed).quantize(DOLLAR, rounding=ROUND_HALF_UP)
    line16 = line15 if initial_return or months == 12 else (line15 * Decimal(months) / Decimal(12)).quantize(
        DOLLAR, rounding=ROUND_HALF_UP
    )
    taxable_capital = max(Decimal("0"), line16 - exemption)
    rounded_capital = (taxable_capital / Decimal("1000")).to_integral_value(
        rounding=ROUND_CEILING
    ) * Decimal("1000")
    excess = rounded_capital - CAPITAL_EXEMPT
    thousands = (max(excess, Decimal("0")) / Decimal("1000")).to_integral_value(rounding=ROUND_CEILING)
    tax = max(thousands * FRANCHISE_PER_1000, FRANCHISE_MINIMUM)
    return {
        "13": value, "14": assessed, "15": line15, "16": line16,
        "17": exemption, "18": rounded_capital,
        "tax": tax.quantize(CENT, rounding=ROUND_HALF_UP),
    }


def franchise_tax_details_2025(capital, assessed_property_value=None, *, months=12,
                               initial_return=False, capital_exemption=Decimal("0")) -> dict:
    """Calculate Form 83-110 lines 13-18 and the resulting 83-105 line 2."""
    with localcontext(arithmetic_context()):
        return _franchise_tax_2025(
            capital, assessed_property_value, months=months,
            initial_return=initial_return, capital_exemption=capital_exemption)


def franchise_tax_2025(capital, assessed_property_value=None, *, months=12,
                       initial_return=False, capital_exemption=Decimal("0")) -> Decimal:
    """Calculate Form 83-105 line 2 from the reviewed 83-110 amounts."""
    return franchise_tax_details_2025(
        capital, assessed_property_value, months=months,
        initial_return=initial_return, capital_exemption=capital_exemption)["tax"]


def _corporate_return_2025(*, taxable_income, capital, assessed_property_value,
                          franchise_credit, income_credit, prior_overpayment,
                          estimated_payments, pte_credit, estimated_tax_penalty,
                          interest, late_payment_penalty, late_filing_penalty,
                          overpayment_to_next_year, months=12,
                          initial_return=False, capital_exemption=Decimal("0")):
    """Compute reviewed Form 83-105 lines 2-22 for the supported 2025 path."""
    franchise_credit = _non_negative_decimal(franchise_credit, "Mississippi franchise credit", "83-105 line 3")
    income_credit = _non_negative_decimal(income_credit, "Mississippi income tax credit", "83-105 line 7")
    prior_overpayment = _non_negative_decimal(prior_overpayment, "Prior-year overpayment", "83-105 line 10")
    estimated_payments = _non_negative_decimal(estimated_payments, "Estimated and extension payments", "83-105 line 11")
    pte_credit = _non_negative_decimal(pte_credit, "Electing pass-through entity tax credit", "83-105 line 12")
    estimated_tax_penalty = _non_negative_decimal(estimated_tax_penalty, "Estimated-tax penalty", "83-105 line 15")
    interest = _non_negative_decimal(interest, "Interest", "83-105 line 16")
    late_payment_penalty = _non_negative_decimal(late_payment_penalty, "Late-payment penalty", "83-105 line 17")
    late_filing_penalty = _non_negative_decimal(late_filing_penalty, "Late-filing penalty", "83-105 line 18")
    overpayment_to_next_year = _non_negative_decimal(
        overpayment_to_next_year, "Overpayment applied to next year", "83-105 line 21")

    capital_lines = franchise_tax_details_2025(
        capital, assessed_property_value, months=months,
        initial_return=initial_return, capital_exemption=capital_exemption)
    franchise_tax = capital_lines["tax"]
    income_tax = corporate_income_tax_2025(taxable_income)
    line4 = max(franchise_tax - franchise_credit, Decimal("0.00"))
    line8 = max(income_tax - income_credit, Decimal("0.00"))
    line9 = line4 + line8
    line13 = prior_overpayment + estimated_payments + pte_credit
    line14 = line9 - line13
    line19 = (line14 + estimated_tax_penalty + interest
              + late_payment_penalty + late_filing_penalty
              if line9 > line13 else Decimal("0.00"))
    line20 = max(line13 - line9 - estimated_tax_penalty, Decimal("0.00"))
    if overpayment_to_next_year > line20:
        raise MSCorporateError("The amount applied to next year's tax cannot exceed the overpayment.",
            line="83-105 line 21",
            fix="Limit the carryforward to line 20 and report the remaining overpayment as a refund.")
    line22 = line20 - overpayment_to_next_year
    lines = {
        "1": capital_lines["18"], "2": franchise_tax, "3": franchise_credit, "4": line4,
        "5": _non_negative_decimal(taxable_income, "Mississippi taxable income", "83-105 line 5"),
        "6": income_tax, "7": income_credit, "8": line8, "9": line9,
        "10": prior_overpayment, "11": estimated_payments, "12": pte_credit,
        "13": line13, "14": line14, "15": estimated_tax_penalty,
        "16": interest, "17": late_payment_penalty, "18": late_filing_penalty,
        "19": line19, "20": line20, "21": overpayment_to_next_year, "22": line22,
    }
    return {"tax_year": 2025, "lines": lines,
            "source_evidence": {**SOURCE_EVIDENCE, "forms": FORM_SOURCE_EVIDENCE},
            "return_complete": False}


def corporate_return_2025(*, taxable_income, capital, assessed_property_value,
                          franchise_credit, income_credit, prior_overpayment,
                          estimated_payments, pte_credit, estimated_tax_penalty,
                          interest, late_payment_penalty, late_filing_penalty,
                          overpayment_to_next_year, months=12,
                          initial_return=False, capital_exemption=Decimal("0")):
    """Calculate the supported 2025 Form 83-105 lines with fixed precision."""
    with localcontext(arithmetic_context()):
        return _corporate_return_2025(
            taxable_income=taxable_income, capital=capital,
            assessed_property_value=assessed_property_value,
            franchise_credit=franchise_credit, income_credit=income_credit,
            prior_overpayment=prior_overpayment, estimated_payments=estimated_payments,
            pte_credit=pte_credit, estimated_tax_penalty=estimated_tax_penalty,
            interest=interest, late_payment_penalty=late_payment_penalty,
            late_filing_penalty=late_filing_penalty,
            overpayment_to_next_year=overpayment_to_next_year, months=months,
            initial_return=initial_return, capital_exemption=capital_exemption)


_MS_83_122_FIELDS = frozenset({
    "federal_taxable_income", "state_income_taxes", "other_state_interest",
    "depletion_excess", "federal_capital_loss", "federal_special_depreciation",
    "other_additions", "us_obligation_interest", "credit_wage_reduction",
    "flow_through_income", "contracting_mineral_income",
    "state_depreciation_difference", "other_deductions", "all_income_mississippi",
    "nonbusiness_income_adjustment", "apportionment_ratio",
    "nonbusiness_income_mississippi", "flow_through_income_mississippi",
    "contracting_mineral_income_mississippi", "credit_adjustments",
    "capital_loss_deduction", "other_mississippi_adjustments", "nol_deduction",
    "income_exemption",
})


def _signed_whole_dollar(value, label, line):
    if not isinstance(value, Decimal) or not value.is_finite():
        raise MSCorporateError(f"{label} must be a finite exact Decimal value.",
            line=line, fix=f"Enter a finite Decimal amount for {label}.")
    with localcontext(arithmetic_context()):
        return value.quantize(DOLLAR, rounding=ROUND_HALF_UP)


def net_taxable_income_2025(review):
    """Compute reviewed Form 83-122 lines 1-30 for ordinary 2025 filers.

    The caller supplies source-supported adjustments and the reviewed
    apportionment ratio; this calculation performs the printed line arithmetic.
    Special direct-accounting, construction/mineral Form 83-124, and mixed
    combined-group schedules remain separate workpapers.
    """
    with localcontext(arithmetic_context()):
        return _net_taxable_income_2025(review)


def _net_taxable_income_2025(review):
    if not isinstance(review, dict) or set(review) != _MS_83_122_FIELDS:
        raise MSCorporateError("Form 83-122 review must include exactly the reviewed lines 1-30 inputs.",
            line="83-122 inputs",
            fix="Provide each reviewed federal, state-adjustment, apportionment, loss, and exemption amount; enter zero explicitly when none applies.")
    all_ms = review["all_income_mississippi"]
    if type(all_ms) is not bool:
        raise MSCorporateError("Wholly Mississippi business status must be a reviewed yes/no value.",
            line="83-122 line 19", fix="Confirm whether all income is attributable to Mississippi.")
    ratio = review["apportionment_ratio"]
    if all_ms:
        if ratio is not None:
            raise MSCorporateError("A wholly Mississippi return must not provide an apportionment ratio.",
                line="83-122 line 19", fix="Leave the apportionment ratio blank for a 100% Mississippi return.")
    elif (not isinstance(ratio, Decimal) or not ratio.is_finite()
          or ratio < 0 or ratio > 1):
        raise MSCorporateError("Apportionment ratio must be an exact fraction from zero through one.",
            line="83-122 line 19", fix="Enter the reviewed Form 83-125 percentage as a decimal fraction from 0 through 1.")
    values = {}
    for key in _MS_83_122_FIELDS - {"all_income_mississippi", "apportionment_ratio"}:
        values[key] = _signed_whole_dollar(review[key], key, f"83-122 {key}")
    if values["nol_deduction"] < 0 or values["income_exemption"] < 0:
        invalid = "nol_deduction" if values["nol_deduction"] < 0 else "income_exemption"
        line = "83-122 line 28" if invalid == "nol_deduction" else "83-122 line 29"
        raise MSCorporateError("NOL deduction and income exemption cannot be negative.",
            line=line, fix="Enter zero or the reviewed allowable deduction amount.")

    additions = sum((values[key] for key in (
        "state_income_taxes", "other_state_interest", "depletion_excess",
        "federal_capital_loss", "federal_special_depreciation", "other_additions")), DOLLAR * 0)
    deductions = sum((values[key] for key in (
        "us_obligation_interest", "credit_wage_reduction", "flow_through_income",
        "contracting_mineral_income", "state_depreciation_difference",
        "other_deductions")), DOLLAR * 0)
    line1 = values["federal_taxable_income"]
    line8 = additions
    line15 = deductions
    line16 = line1 + line8 - line15
    line17 = values["nonbusiness_income_adjustment"]
    line18 = line16 - line17
    line19 = None if all_ms else ratio
    apportioned = line16 if all_ms else (line18 * ratio).quantize(DOLLAR, rounding=ROUND_HALF_UP)
    line20 = apportioned
    line21 = values["nonbusiness_income_mississippi"]
    line22 = values["flow_through_income_mississippi"]
    line23 = values["contracting_mineral_income_mississippi"]
    line24 = values["credit_adjustments"]
    line25 = values["capital_loss_deduction"]
    line26 = values["other_mississippi_adjustments"]
    line27 = sum((line20, line21, line22, line23, line24, line25, line26), DOLLAR * 0)
    line28 = values["nol_deduction"]
    if line28 > max(line27, DOLLAR * 0):
        raise MSCorporateError("Mississippi NOL deduction cannot exceed positive line 27 income.",
            line="83-122 line 28", fix="Limit the NOL deduction to Form 83-155 amounts available against line 27.")
    line29 = values["income_exemption"]
    line30 = line27 - line28 - line29
    lines = {
        "1": line1, "2": values["state_income_taxes"],
        "3": values["other_state_interest"], "4": values["depletion_excess"],
        "5": values["federal_capital_loss"],
        "6": values["federal_special_depreciation"], "7": values["other_additions"],
        "8": line8, "9": values["us_obligation_interest"],
        "10": values["credit_wage_reduction"], "11": values["flow_through_income"],
        "12": values["contracting_mineral_income"],
        "13": values["state_depreciation_difference"],
        "14": values["other_deductions"], "15": line15, "16": line16,
        "17": line17, "18": line18, "19": line19, "20": line20,
        "21": line21, "22": line22, "23": line23, "24": line24,
        "25": line25, "26": line26, "27": line27, "28": line28,
        "29": line29, "30": line30,
    }
    return {"tax_year": 2025, "lines": lines, "apportionment_ratio_basis": "fraction",
            "source_evidence": {**SOURCE_EVIDENCE, "forms": FORM_SOURCE_EVIDENCE},
            "return_complete": False}
