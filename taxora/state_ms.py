"""Bounded Mississippi 2025 resident individual income-tax preparation.

Sources, locally inspected 2025 MDoR documents:
* Form 80-105-25, Rev. 09/25, `80105258.pdf`, SHA-256
  `57fa91016bf72d1ad734b83528985d8ea0a85501e4a0dbf1f44db83c6827d4fa`.
* Form 80-100-25 resident/nonresident instructions, Rev. 12/25,
  `80100251.pdf`, SHA-256
  `f0d2eb70d26f0934db9a7d7dbceb21ee519d038061210f703c084cfcc85f85824`.

This module calculates resident income, adjustments, exemptions, standard
deduction, tax, other-state credit (reviewed, already limited), withholding,
estimated payments, and refund/balance. Nonresident/part-year returns,
itemized deductions, other credits, use tax, catastrophe tax, and interest or
penalties fail closed. It does not authorize filing.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext

FORM_SHA256 = "57fa91016bf72d1ad734b83528985d8ea0a85501e4a0dbf1f44db83c6827d4fa"
INSTRUCTIONS_SHA256 = "f0d2eb70d26f0934dba9d7dbceb21ee519d038061210f703c084cfcc85f85824"
SOURCES = {
    "form": "references/state-local/US-MS/2025/80105258.pdf",
    "form_sha256": FORM_SHA256,
    "instructions": "references/state-local/US-MS/2025/80100251.pdf",
    "instructions_sha256": INSTRUCTIONS_SHA256,
}
FORM = "80-105"
YEAR = 2025
CENT = Decimal("0.01")
ZERO = Decimal("0")
ADDITIONAL_EXEMPTION = Decimal("1500")
STATUS = {
    "married_joint": {"exemption": Decimal("12000"), "standard_deduction": Decimal("4600")},
    "married_combined": {"exemption": Decimal("12000"), "standard_deduction": Decimal("4600")},
    "married_separate": {"exemption": Decimal("6000"), "standard_deduction": Decimal("2300")},
    "head_of_family": {"exemption": Decimal("8000"), "standard_deduction": Decimal("3400")},
    "single": {"exemption": Decimal("6000"), "standard_deduction": Decimal("2300")},
    "spouse_died": {"exemption": Decimal("12000"), "standard_deduction": Decimal("4600")},
}


class MSRefused(ValueError):
    """Unsupported or invalid Mississippi return facts."""


def _money(value, label, *, signed=False):
    if not isinstance(value, Decimal):
        raise MSRefused(f"{label} must be an exact Decimal amount.")
    if not value.is_finite() or (not signed and value < ZERO):
        raise MSRefused(f"{label} has an invalid sign or value.")
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _whole(value):
    return value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def individual_status(tax_year: int) -> dict:
    supported = tax_year == YEAR
    return {
        "jurisdiction": "MS", "kind": "individual", "form": FORM,
        "tax_year": tax_year, "status": "partial" if supported else "unverified",
        "computable": supported,
        "diagnostics": [] if supported else [f"No pinned Mississippi {tax_year} resident return package."],
        "sources": dict(SOURCES), "return_complete": False,
    }


def corporate_status(tax_year: int) -> dict:
    return {
        "jurisdiction": "MS", "kind": "corporate", "form": "83-105",
        "tax_year": tax_year, "status": "partial" if tax_year == YEAR else "unverified",
        "computable": False,
        "diagnostics": ["Mississippi corporate income/franchise return composition is incomplete."],
        "return_complete": False,
    }


def individual_income_tax(tax_year: int, taxable_income, pins=None) -> dict:
    """Tax Schedule of Tax Computation: 0% through $10,000, then 4.4%.

    Accepts either a single signed taxable amount or joint/combined taxpayer
    and spouse amounts. Joint columns with a loss offset each other per the
    instructions; other filing statuses support only a nonnegative taxpayer
    column. Returns whole-dollar tax as printed.
    """
    if tax_year != YEAR:
        raise MSRefused("Only the pinned 2025 Mississippi individual rate schedule is supported.")
    package = pins
    if package is not None:
        if package.get("tax_year") != YEAR or package.get("form_sha256") != FORM_SHA256 or package.get("instructions_sha256") != INSTRUCTIONS_SHA256:
            raise MSRefused("Mississippi source package does not match pinned 2025 documents.")
    if isinstance(taxable_income, dict):
        if set(taxable_income) - {"filing_status", "taxpayer", "spouse"} or "filing_status" not in taxable_income or "taxpayer" not in taxable_income:
            raise MSRefused("Taxable-income object requires filing_status and taxpayer, with optional spouse.")
        filing_status = taxable_income["filing_status"]
        if filing_status not in STATUS:
            raise MSRefused("Unsupported Mississippi filing status.")
        taxpayer = _money(taxable_income["taxpayer"], "Taxpayer taxable income", signed=True)
        spouse = _money(taxable_income.get("spouse", ZERO), "Spouse taxable income", signed=True)
        if filing_status not in {"married_joint", "married_combined", "spouse_died"} and spouse != ZERO:
            raise MSRefused("A spouse taxable-income column is supported only for joint/combined filing.")
        taxable = taxpayer + spouse if filing_status in {"married_joint", "married_combined", "spouse_died"} else taxpayer
        taxable = max(taxable, ZERO)
    else:
        taxable = max(_money(taxable_income, "Mississippi taxable income", signed=True), ZERO)
        filing_status = None
    with localcontext() as ctx:
        ctx.prec = 28
        amount_above_threshold = max(taxable - Decimal("10000"), ZERO)
        tax = _whole(amount_above_threshold * Decimal("0.044"))
    return {"form": FORM, "tax_year": YEAR, "taxable_income": taxable,
            "tax": int(tax), "filing_status": filing_status, "sources": dict(SOURCES),
            "can_file": False}


def prepare_resident_2025(*, filing_status, adjusted_gross_income, dependents,
                          taxpayer_age65_or_blind=0, spouse_age65_or_blind=0,
                          other_adjustments=ZERO, other_state_credit=ZERO,
                          withholding=ZERO, estimated_payments=ZERO,
                          extension_payment=ZERO, pins=None):
    """Compute supported 80-105 resident lines; require unsupported items absent/zero.

    `adjusted_gross_income` is line 13. Inputs already covered by the line 49/65
    source return schedules must be supplied as an independently reviewed AGI;
    this bounded composition computes form lines 10-17 and 20, 24-25, 28-29,
    31-32, 34-35 and 37. Line 14 uses the official standard deduction only.
    """
    if individual_status(YEAR)["computable"] is not True:
        raise MSRefused("Unsupported Mississippi tax year.")
    if filing_status not in STATUS:
        raise MSRefused("Unsupported Mississippi filing status.")
    if filing_status in {"married_combined", "married_separate"}:
        raise MSRefused("Combined or separate spouse exemptions and deduction allocations need reviewed person-level inputs.")
    agi = _money(adjusted_gross_income, "Form 80-105 line 13", signed=True)
    if type(dependents) is not int or not 0 <= dependents <= 100:
        raise MSRefused("Dependent count must be an explicit whole number from 0 through 100.")
    if filing_status == "head_of_family" and dependents < 1:
        raise MSRefused("Head of family requires a qualifying dependent in the household.")
    for value, label in ((taxpayer_age65_or_blind, "Taxpayer age/blindness count"),
                         (spouse_age65_or_blind, "Spouse age/blindness count")):
        if type(value) is not int or value not in (0, 1, 2):
            raise MSRefused(f"{label} must count explicitly reviewed age/blindness boxes (0-2).")
    if filing_status in {"single", "head_of_family"} and spouse_age65_or_blind:
        raise MSRefused("Spouse age/blindness exemption is not valid for this filing status.")
    adjustments = _money(other_adjustments, "Other adjustments")
    other_credit = _money(other_state_credit, "Other-state credit")
    withheld = _money(withholding, "Mississippi withholding")
    estimates = _money(estimated_payments, "Estimated payments")
    extension = _money(extension_payment, "Extension payment")
    exemption = STATUS[filing_status]["exemption"]
    standard = STATUS[filing_status]["standard_deduction"]
    additional = Decimal(dependents + taxpayer_age65_or_blind + spouse_age65_or_blind) * ADDITIONAL_EXEMPTION
    line12 = exemption + additional
    taxable = max(agi - standard - line12, ZERO)
    tax_result = individual_income_tax(YEAR, {"filing_status": filing_status, "taxpayer": taxable})
    line17 = Decimal(tax_result["tax"])
    # Form 80-160 and the other-state return are not integrated, so this
    # composition refuses a claimed credit instead of trusting an unlabeled cap.
    if other_credit != ZERO:
        raise MSRefused("Other-state credit requires its completed Form 80-160 limitation calculation and supporting return.")
    line20 = line17 - other_credit
    payments = withheld + estimates + extension
    total_due = line20
    overpayment = max(payments - total_due, ZERO)
    balance = max(total_due - payments, ZERO)
    lines = {
        "10": additional, "11": exemption, "12": line12, "13": agi,
        "14": standard, "15": line12, "16": taxable, "17": line17,
        "18": other_credit, "19": ZERO, "20": line20,
        "21": ZERO, "22": ZERO, "23": total_due,
        "24": withheld, "25": estimates + extension, "26": ZERO,
        "27": ZERO, "28": payments, "29": overpayment,
        "30": ZERO, "31": overpayment, "32": ZERO,
        "33": ZERO, "34": overpayment, "35": balance, "36": ZERO,
        "37": balance,
    }
    return {
        "form": FORM, "tax_year": YEAR, "filing_status": filing_status,
        "lines": {k: f"{v:.2f}" for k, v in lines.items()},
        "line49_adjusted_gross_income_input": f"{agi:.2f}",
        "line65_adjustments_input": f"{adjustments:.2f}",
        "adjusted_gross_income_source_adjustments_are_external": True,
        "sources": dict(SOURCES), "diagnostics": [
            "Income lines 38-49 and adjustments 50-65 remain independently prepared source inputs.",
            "Itemized deduction, nonresident, credits beyond reviewed other-state credit, consumer use tax, catastrophe tax, penalties, and filing are unsupported.",
        ], "can_finalize": False, "can_file": False, "can_efile": False,
    }


def corporate_income_franchise_tax(tax_year: int, base, pins=None) -> dict:
    raise MSRefused("Mississippi corporate return computation is not integrated; use the separate 83-105 prototype only for review.")
