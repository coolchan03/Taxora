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

Not built here (refused or left to the caller, never estimated):
  - COGS and compensation detail rules (Items 11-16 instructions), employee benefits, and any
    Item 28 allowable deductions other than those above (Item 28 must be zero: not supplied).
  - Credits (Form 05-158-B Part A/B), combined group, tiered partnership, and Texas nexus
    determinations. Apportionment inputs are supplied by the caller from the entity's own records.
  - Rounding: tax is rounded to cents (ROUND_HALF_UP). The Comptroller's rounding rule for the
    printed whole-dollar lines was not verified from the instructions text.
  - Retail/wholesale qualification (rate_class="retail_wholesale") is the caller's determination;
    the eligibility criteria are not checked here.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.state_registry import jurisdiction_status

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


class TxFranchiseError(ValueError):
    pass


def _money(value) -> Decimal:
    if not isinstance(value, Decimal):
        raise TxFranchiseError("Amounts must be Decimal; floats are refused.")
    if value < 0:
        raise TxFranchiseError("Negative revenue is refused.")
    return value


def total_revenue(lines) -> Decimal:
    total = Decimal("0")
    for line in lines:
        total += _money(line)
    return total


def no_tax_due_check(annualized_total_revenue: Decimal) -> bool:
    return _money(annualized_total_revenue) <= NO_TAX_DUE_THRESHOLD_2025


def tx_franchise_status(annualized_total_revenue: Decimal) -> dict:
    no_tax_due = no_tax_due_check(annualized_total_revenue)
    return {
        "jurisdiction": "TX",
        "report_year": REPORT_YEAR,
        "state_status": jurisdiction_status("TX")["status"],
        "no_tax_due": no_tax_due,
        "taxable_entity": not no_tax_due,
        "ez_eligible": annualized_total_revenue <= EZ_REVENUE_LIMIT_2025,
    }


def apportionment_factor(tx_gross_receipts: Decimal, everywhere_gross_receipts: Decimal) -> Decimal:
    """Form 05-158-A Items 24-26."""
    tx = _money(tx_gross_receipts)
    everywhere = _money(everywhere_gross_receipts)
    if tx == 0:
        return Decimal("0.0000")
    if everywhere == 0:
        raise TxFranchiseError("Gross receipts everywhere must be greater than zero when Texas receipts are.")
    if tx >= everywhere:
        return Decimal("1.0000")
    return (tx / everywhere).quantize(FACTOR_PLACES, rounding=ROUND_HALF_UP)


def _compensation_total(compensation_by_person, benefits) -> Decimal:
    total = Decimal("0")
    for amount in (compensation_by_person or {}).values():
        total += min(_money(amount), COMP_CAP_PER_PERSON_2025)
    return total + _money(benefits)


def compute_tx_franchise_tax(*, total_revenue: Decimal, tx_gross_receipts: Decimal,
                             everywhere_gross_receipts: Decimal, cogs: Decimal | None = None,
                             compensation_by_person: dict | None = None,
                             benefits: Decimal = Decimal("0"), rate_class: str = "standard",
                             ez: bool = False) -> dict:
    """Texas franchise tax for report year 2025, single entity (no combined group).

    Returns tax, the margin (None for EZ), apportionment factor and rate. Missing or non-Decimal
    inputs raise TxFranchiseError; nothing is estimated.
    """
    revenue = _money(total_revenue)
    if rate_class not in RATE_CLASSES:
        raise TxFranchiseError(f"Unknown rate class {rate_class!r}.")
    factor = apportionment_factor(tx_gross_receipts, everywhere_gross_receipts)

    if no_tax_due_check(revenue):
        return {"tax": Decimal("0.00"), "reason": "no_tax_due", "margin": None,
                "apportionment_factor": factor, "rate": None}

    if ez:
        if revenue > EZ_REVENUE_LIMIT_2025:
            raise TxFranchiseError("EZ computation is available only at $20 million or less of revenue.")
        if cogs is not None or compensation_by_person or _money(benefits) != 0:
            raise TxFranchiseError("EZ computation allows no margin deductions.")
        if rate_class != "standard":
            raise TxFranchiseError("EZ computation uses the 0.331% rate only.")
        base = (revenue * factor).quantize(CENT, rounding=ROUND_HALF_UP)
        tax = (base * RATE_EZ).quantize(CENT, rounding=ROUND_HALF_UP)
        return {"tax": tax, "reason": "ez", "margin": None,
                "apportionment_factor": factor, "rate": RATE_EZ}

    options = [revenue * MARGIN_PERCENT_70, revenue - DEDUCTION_1M]
    if cogs is not None:
        options.append(revenue - _money(cogs))
    if compensation_by_person or _money(benefits) != 0:
        options.append(revenue - _compensation_total(compensation_by_person, benefits))
    margin = min(options)
    if margin < 0:
        margin = Decimal("0")
    apportioned = (margin * factor).quantize(CENT, rounding=ROUND_HALF_UP)
    rate = RATE_RETAIL_WHOLESALE if rate_class == "retail_wholesale" else RATE_STANDARD
    tax = (apportioned * rate).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"tax": tax, "reason": "margin", "margin": margin.quantize(CENT, rounding=ROUND_HALF_UP),
            "apportionment_factor": factor, "rate": rate}


# Item numbers printed in the 2025 Texas franchise tax instructions (05-914, pages with "Item N.").
# Built items map to the computation; items 28, 32 and 33-35 are not built.
TX_ITEM_CAPTIONS = {
    10: "Total revenue", 19: "70% of revenue", 20: "Revenue less COGS",
    21: "Revenue less compensation", 22: "Revenue less $1 million", 23: "Margin",
    24: "Gross receipts in Texas", 25: "Gross receipts everywhere", 26: "Apportionment factor",
    27: "Apportioned margin", 28: "Allowable deductions", 29: "Taxable margin", 30: "Tax rate",
    31: "Tax due", 32: "Tax credits", 33: "Tax due before discount", 34: "Discount", 35: "Total tax due",
}
TX_BUILT_ITEMS = (10, 19, 20, 21, 22, 23, 24, 25, 26, 27, 29, 30, 31)


def settle_items(*, item27, rate, item28_deductions="0.00", item32_credits="0.00", item34_discount="0.00") -> dict:
    """Texas Form 05-158-A/05-914 items 27 through 35 (state item 1 draft).

    Source: references/state-local/US-TX/2025/05-914.pdf item instructions:
    Item 28 (allowable deductions) may be subtracted from apportioned margin but "may not reduce apportioned margin
    below zero, and no carryover of unused deductions is allowed" (applied per listed deduction; here the caller's
    total is capped at item 27). Item 29 = item 27 minus item 28. Item 31 (tax due) = item 29 x rate, rounded to
    cents. Item 32 = allowable credits from Form 05-160 (explicit input). Item 33 = item 31 minus item 32, zero if
    negative. Item 34 (discount) does not apply to reports due after Dec. 31, 2009, so a nonzero value is refused.
    Item 35 = item 33. Item 28 deduction types themselves are not enumerated here: a caller total is accepted.
    """
    from decimal import Decimal, ROUND_HALF_UP
    d = lambda v: Decimal(str(v))
    i27 = _money(d(item27))
    if i27 < 0:
        raise TxFranchiseError("Item 27 (apportioned margin) cannot be negative.")
    ded = _money(d(item28_deductions))
    if ded < 0:
        raise TxFranchiseError("Item 28 deductions cannot be negative.")
    i28 = min(ded, i27)
    i29 = i27 - i28
    r = Decimal(str(rate))
    i31 = (i29 * r).quantize(CENT, rounding=ROUND_HALF_UP)
    i32 = _money(d(item32_credits))
    if i32 < 0:
        raise TxFranchiseError("Item 32 credits cannot be negative.")
    i33 = max(Decimal("0.00"), i31 - i32)
    if _money(d(item34_discount)) != 0:
        raise TxFranchiseError("Discounts do not apply to reports due after Dec. 31, 2009 (item 34 must be zero).")
    i35 = i33
    return {"item28": str(i28), "item29": str(i29), "item31": str(i31), "item32": str(i32),
            "item33": str(i33), "item34": "0.00", "item35": str(i35),
            "below_1000_no_tax_owed": i35 < Decimal("1000") and i35 == 0}
