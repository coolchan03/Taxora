"""Texas franchise tax (report year 2025): no-tax-due check, EZ eligibility, margin and tax.

Pinned official source: Texas Comptroller 2025 Franchise Tax Information and Instructions,
Form 05-914, copy at references/state-local/US-TX/2025/05-914.pdf (text extracted with pdftotext):
  - No tax due threshold: $2,470,000 annualized total revenue (Form 05-914, "No Tax Due Threshold").
  - EZ Computation: annualized total revenue of $20 million or less (Form 05-169); rate 0.331%;
    no margin deduction allowed.
  - Rates for reports due on or after Jan. 1, 2016: 0.75% most entities; 0.375% qualifying retailers
    and wholesalers; 0.331% EZ.
  - Margin deductions: Total Revenue x 70%; revenue less COGS; revenue less compensation; revenue
    less $1 million. Compensation is capped at $450,000 per person per 12-month period.
  - Apportionment factor (Items 24-26): Texas gross receipts / gross receipts everywhere, rounded to
    4 decimal places; 1.0000 when Texas receipts exceed everywhere receipts (both > 0); 0 when Texas
    receipts are zero.
  - Item 27 apportioned margin = margin x factor; Item 31 tax due = taxable margin x rate.

Item 17 (Other compensation, 05-914 instructions): compute_tx_item17 adds active duty personnel
compensation and aerospace costs and subtracts undocumented worker compensation; the result is signed
and feeds Item 18 compensation. Each category is caller-attested. Items 13 (Other COGS, the same three
categories) is not built.

Not built here (refused or left to the caller, never estimated):
  - COGS detail rules (Items 11-14 instructions, including Item 13 Other), net distributive income
    (negative amounts count with no cap), and any
    Item 28 allowable deductions other than those above (Item 28 must be zero: not supplied).
  - Credits (Form 05-158-B Part A/B), combined group, tiered partnership, and Texas nexus
    determinations. Apportionment inputs are supplied by the caller from the entity's own records.
  - Rounding: tax is rounded to cents (ROUND_HALF_UP). The Comptroller's rounding rule for the
    printed whole-dollar lines was not verified from the instructions text.
  - Retail/wholesale qualification (rate_class="retail_wholesale") is the caller's determination;
    the eligibility criteria are not checked here.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP

from taxora.state_registry import jurisdiction_status
from taxora.release_scope import require_state_package

NO_TAX_DUE_THRESHOLD_2025 = Decimal("2470000")
EZ_REVENUE_LIMIT_2025 = Decimal("20000000")
COMP_CAP_PER_PERSON_2025 = Decimal("450000")
DEDUCTION_1M = Decimal("1000000")
MARGIN_PERCENT_70 = Decimal("0.70")
RATE_STANDARD = Decimal("0.0075")
RATE_RETAIL_WHOLESALE = Decimal("0.00375")
RATE_EZ = Decimal("0.00331")
REPORT_YEAR = 2025
CENT = Decimal("0.01")
FACTOR_PLACES = Decimal("0.0001")
RATE_CLASSES = ("standard", "retail_wholesale")
FORM_05_914_SOURCE = (
    "references/state-local/US-TX/2025/05-914.pdf",
    "d0066e19c5b180f22687737796209e80b51bd06c73c375f6f59c2c828a7a7f09",
)
FORM_05_160_SOURCE = ("references/state-local/US-TX/2025/05-160-f-25.pdf", "78ac715ae53504344fe6f76760df442f6b0bf5b0bdc172acf987a5a393d3b99b")


class TxFranchiseError(DiagnosticError):
    default_form = 'Texas franchise tax report'
    default_fix = 'Supply the Texas franchise tax margin, credit or eligibility input named in the message, then recalculate.'
    pass


def compute_tx_credit_claims(*, tax_due_before_credits: Decimal,
                             available: dict[str, Decimal],
                             claimed: dict[str, Decimal]) -> dict:
    """Validate Form 05-160 Part A-C credit claims against available balances and cap.

    Category-specific eligibility and carryforward creation remain in their source workpapers.
    The caller supplies those reviewed balances; this function never allocates an unspecified
    credit priority. The sum claimed cannot exceed the form's 50% limit.
    """
    require_state_package("TX")
    tax = _money(tax_due_before_credits)
    if not isinstance(available, dict) or not isinstance(claimed, dict):
        raise TxFranchiseError("Available and claimed credits must be category dictionaries.")
    if set(claimed) - set(available):
        raise TxFranchiseError("A claimed credit has no corresponding available balance.")
    if any(not isinstance(k, str) or not k for k in (*available.keys(), *claimed.keys())):
        raise TxFranchiseError("Credit categories must have nonempty string names.")
    balances = {k: _money(v) for k, v in available.items()}
    requests = {k: _money(v) for k, v in claimed.items()}
    limit = (tax * Decimal("0.50")).quantize(CENT, rounding=ROUND_HALF_UP)
    for category, amount in requests.items():
        if amount > balances[category]:
            raise TxFranchiseError(f"Claim for {category} exceeds its available credit.")
        if amount > limit:
            raise TxFranchiseError(f"Claim for {category} exceeds the Form 05-160 credit limit.")
    total = sum(requests.values(), Decimal("0"))
    if total > limit:
        raise TxFranchiseError("Total claimed credits exceed 50% of tax due before credits.")
    return {"credit_limit": limit, "claimed_by_category": requests,
            "total_credits_claimed": total.quantize(CENT, rounding=ROUND_HALF_UP),
            "tax_after_credits": max(Decimal("0"), tax - total).quantize(CENT, rounding=ROUND_HALF_UP),
            "source_form": "05-160", "report_year": REPORT_YEAR}


def compute_tx_item28(*, apportioned_margin: Decimal,
                      solar_amortized_cost: Decimal = Decimal("0"),
                      solar_criteria_met: bool = False,
                      clean_coal_amortized_cost: Decimal = Decimal("0"),
                      clean_coal_criteria_met: bool = False,
                      relocation_costs: Decimal = Decimal("0"),
                      relocation_criteria_met: bool = False,
                      first_annual_report: bool = False) -> dict:
    """Compute Texas Form 05-158-A Item 28 deductions and Item 29 taxable margin.

    Amortized cost and relocation cost are prepared amounts. The caller must attest that
    statutory eligibility criteria are met; the function verifies the report-year timing
    requirement for relocation and applies the 10% rates and zero-margin floor.
    """
    require_state_package("TX")
    margin = _money(apportioned_margin)
    solar_cost = _money(solar_amortized_cost)
    coal_cost = _money(clean_coal_amortized_cost)
    relocation = _money(relocation_costs)
    for name, value in (("solar_criteria_met", solar_criteria_met),
                        ("clean_coal_criteria_met", clean_coal_criteria_met),
                        ("relocation_criteria_met", relocation_criteria_met),
                        ("first_annual_report", first_annual_report)):
        if type(value) is not bool:
            raise TxFranchiseError(f"{name} must be explicitly true or false.")
    if solar_cost and not solar_criteria_met:
        raise TxFranchiseError("Solar device deduction requires verified Section 171.107 criteria.")
    if coal_cost and not clean_coal_criteria_met:
        raise TxFranchiseError("Clean coal deduction requires verified Section 171.108 criteria.")
    if relocation and not relocation_criteria_met:
        raise TxFranchiseError("Relocation deduction requires verified Section 171.109 criteria.")
    if relocation and not first_annual_report:
        raise TxFranchiseError("Relocation deduction is allowed only on the first annual report.")
    solar = (solar_cost * Decimal("0.10")).quantize(CENT, rounding=ROUND_HALF_UP)
    clean_coal = (coal_cost * Decimal("0.10")).quantize(CENT, rounding=ROUND_HALF_UP)
    requested = solar + clean_coal + relocation
    allowed = min(margin, requested)
    return {"solar_deduction": solar, "clean_coal_deduction": clean_coal,
            "relocation_deduction": relocation, "deductions_requested": requested,
            "item28_deduction": allowed,
            "disallowed_no_carryover": requested - allowed,
            "taxable_margin_item29": margin - allowed,
            "source_form": "05-914", "report_year": REPORT_YEAR}


def _apply_tx_credits(tax_due: Decimal, available, claimed) -> dict:
    if available is None and claimed is None:
        return {"total_credits_claimed": Decimal("0.00"), "tax_after_credits": tax_due}
    if available is None or claimed is None:
        raise TxFranchiseError("Provide both available and claimed credit amounts.")
    return compute_tx_credit_claims(tax_due_before_credits=tax_due,
                                    available=available, claimed=claimed)


def _money(value) -> Decimal:
    if not isinstance(value, Decimal):
        raise TxFranchiseError("Amounts must be Decimal; floats are refused.")
    if not value.is_finite():
        raise TxFranchiseError("Amounts must be finite.")
    if value < 0:
        raise TxFranchiseError("Negative revenue is refused.")
    return value


def total_revenue(lines) -> Decimal:
    require_state_package("TX")
    total = Decimal("0")
    for line in lines:
        total += _money(line)
    return total


def no_tax_due_check(annualized_total_revenue: Decimal) -> bool:
    require_state_package("TX")
    return _money(annualized_total_revenue) <= NO_TAX_DUE_THRESHOLD_2025


def tx_franchise_status(annualized_total_revenue: Decimal, *, entity_case=None,
                        zero_texas_receipts=None) -> dict:
    """2025 report index. Never infer entity classification from revenue.
    entity_case is a reviewed, mutually exclusive classification. Leave unknown
    or overlapping exceptions unset for review. Ordinary cases exclude exemptions.
    """
    require_state_package("TX")
    no_tax_due = no_tax_due_check(annualized_total_revenue)
    if entity_case not in (None, "ordinary", "passive", "reit", "qualified_veteran_first_five"):
        raise TxFranchiseError("Unsupported report classification.")
    if zero_texas_receipts is not None and type(zero_texas_receipts) is not bool:
        raise TxFranchiseError("Zero Texas receipts must be reviewed as true or false.")
    report = information = "review"
    if entity_case in ("passive", "reit"):
        report = "long_or_eligible_ez"
        information = "none" if entity_case == "passive" else "pir_or_oir"
    elif entity_case == "ordinary":
        information = "pir_or_oir"
        if zero_texas_receipts is True or not no_tax_due:
            report = "long_or_eligible_ez"
        elif zero_texas_receipts is False:
            report = "none"
    elif entity_case == "qualified_veteran_first_five" and zero_texas_receipts is False:
        report = information = "none"
    if report == "long_or_eligible_ez" and annualized_total_revenue > EZ_REVENUE_LIMIT_2025:
        report = "long"
    return {
        "jurisdiction": "TX",
        "report_year": REPORT_YEAR,
        "state_status": jurisdiction_status("TX")["status"],
        "no_tax_due": no_tax_due,
        "taxable_entity": not no_tax_due,  # legacy revenue flag only
        "franchise_report": report, "information_report": information,
        "can_file": False, "can_efile": False,
        "report_source": "https://comptroller.texas.gov/taxes/franchise/forms/2025-franchise.php",
        "ez_eligible": annualized_total_revenue <= EZ_REVENUE_LIMIT_2025,
    }


def apportionment_factor(tx_gross_receipts: Decimal, everywhere_gross_receipts: Decimal) -> Decimal:
    """Form 05-158-A Items 24-26."""
    require_state_package("TX")
    tx = _money(tx_gross_receipts)
    everywhere = _money(everywhere_gross_receipts)
    if tx == 0:
        return Decimal("0.0000")
    if everywhere == 0:
        raise TxFranchiseError("Gross receipts everywhere must be greater than zero when Texas receipts are.")
    if tx >= everywhere:
        return Decimal("1.0000")
    return (tx / everywhere).quantize(FACTOR_PLACES, rounding=ROUND_HALF_UP)


COMP_OTHER_KEYS = ("active_duty", "aerospace", "undocumented_worker")


def compute_tx_item17(*, active_duty: Decimal = Decimal("0"), aerospace: Decimal = Decimal("0"),
                      undocumented_worker: Decimal = Decimal("0")) -> Decimal:
    """Form 05-158-A Item 17 (Other), the compensation-side adjustment (05-914 instructions, Item 17).

    The only allowable amounts are compensation of active duty personnel (added), aerospace costs
    (added), and undocumented worker compensation (subtracted). The three offset one another and the
    result can be negative. Each category is entered as a non-negative amount by the caller; the
    undocumented worker amount is subtracted here. The caller attests eligibility for each category.
    """
    require_state_package("TX")
    return _money(active_duty) + _money(aerospace) - _money(undocumented_worker)


def _compensation_other_total(compensation_other) -> Decimal:
    if compensation_other is None:
        return Decimal("0")
    if type(compensation_other) is not dict:
        raise TxFranchiseError("Item 17 other compensation must be an object.")
    unknown = set(compensation_other) - set(COMP_OTHER_KEYS)
    if unknown:
        raise TxFranchiseError(f"Unsupported Item 17 category: {sorted(unknown)[0]!r}.")
    return compute_tx_item17(**compensation_other)


def _compensation_total(compensation_by_person, benefits, other: Decimal = Decimal("0")) -> Decimal:
    total = Decimal("0")
    for amount in (compensation_by_person or {}).values():
        total += min(_money(amount), COMP_CAP_PER_PERSON_2025)
    return total + _money(benefits) + other


def compute_tx_franchise_tax(*, total_revenue: Decimal, tx_gross_receipts: Decimal,
                             everywhere_gross_receipts: Decimal, cogs: Decimal | None = None,
                             compensation_by_person: dict | None = None,
                             benefits: Decimal = Decimal("0"), rate_class: str = "standard",
                             ez: bool = False, item28_inputs: dict | None = None,
                             credit_available: dict | None = None,
                             credit_claimed: dict | None = None,
                             compensation_other: dict | None = None) -> dict:
    """Texas franchise tax for report year 2025, single entity (no combined group).

    Returns tax, the margin (None for EZ), apportionment factor and rate. Missing or non-Decimal
    inputs raise TxFranchiseError; nothing is estimated.
    """
    require_state_package("TX")
    revenue = _money(total_revenue)
    if rate_class not in RATE_CLASSES:
        raise TxFranchiseError(f"Unknown rate class {rate_class!r}.")
    factor = apportionment_factor(tx_gross_receipts, everywhere_gross_receipts)

    if no_tax_due_check(revenue):
        credits = _apply_tx_credits(Decimal("0.00"), credit_available, credit_claimed)
        return {"tax": Decimal("0.00"), "reason": "no_tax_due", "margin": None,
                "total_credits_claimed_item32": credits["total_credits_claimed"],
                "tax_after_credits_item33": credits["tax_after_credits"],
                "discount_item34": Decimal("0.00"),
                "total_tax_due_item35": credits["tax_after_credits"],
                "apportionment_factor": factor, "rate": None}

    if ez:
        if revenue > EZ_REVENUE_LIMIT_2025:
            raise TxFranchiseError("EZ computation is available only at $20 million or less of revenue.")
        if cogs is not None or compensation_by_person or _money(benefits) != 0 or compensation_other is not None:
            raise TxFranchiseError("EZ computation allows no margin deductions.")
        if rate_class != "standard":
            raise TxFranchiseError("EZ computation uses the 0.331% rate only.")
        if item28_inputs is not None:
            raise TxFranchiseError("EZ computation does not allow Item 28 margin deductions.")
        if credit_available is not None or credit_claimed is not None:
            raise TxFranchiseError("EZ computation does not allow franchise tax credits.")
        base = (revenue * factor).quantize(CENT, rounding=ROUND_HALF_UP)
        tax = (base * RATE_EZ).quantize(CENT, rounding=ROUND_HALF_UP)
        return {"tax": tax, "reason": "ez", "margin": None,
                "total_credits_claimed_item32": Decimal("0.00"),
                "tax_after_credits_item33": tax,
                "discount_item34": Decimal("0.00"), "total_tax_due_item35": tax,
                "apportionment_factor": factor, "rate": RATE_EZ}

    other_comp = _compensation_other_total(compensation_other)
    options = [revenue * MARGIN_PERCENT_70, revenue - DEDUCTION_1M]
    if cogs is not None:
        options.append(revenue - _money(cogs))
    if compensation_by_person or _money(benefits) != 0 or other_comp != 0:
        options.append(revenue - _compensation_total(compensation_by_person, benefits, other_comp))
    margin = min(options)
    if margin < 0:
        margin = Decimal("0")
    apportioned = (margin * factor).quantize(CENT, rounding=ROUND_HALF_UP)
    if item28_inputs is None:
        item28 = {"item28_deduction": Decimal("0.00"),
                  "taxable_margin_item29": apportioned}
    else:
        if type(item28_inputs) is not dict:
            raise TxFranchiseError("Item 28 inputs must be an object.")
        try:
            item28 = compute_tx_item28(apportioned_margin=apportioned, **item28_inputs)
        except TypeError as exc:
            raise TxFranchiseError(f"Invalid Item 28 inputs: {exc}") from None
    rate = RATE_RETAIL_WHOLESALE if rate_class == "retail_wholesale" else RATE_STANDARD
    taxable_margin = item28["taxable_margin_item29"]
    tax = (taxable_margin * rate).quantize(CENT, rounding=ROUND_HALF_UP)
    credits = _apply_tx_credits(tax, credit_available, credit_claimed)
    return {"tax": tax, "reason": "margin", "margin": margin.quantize(CENT, rounding=ROUND_HALF_UP),
            "apportioned_margin_item27": apportioned,
            "item28_deduction": item28["item28_deduction"],
            "taxable_margin_item29": taxable_margin,
            "total_credits_claimed_item32": credits["total_credits_claimed"],
            "tax_after_credits_item33": credits["tax_after_credits"],
            "discount_item34": Decimal("0.00"),
            "total_tax_due_item35": credits["tax_after_credits"],
            "apportionment_factor": factor, "rate": rate}
