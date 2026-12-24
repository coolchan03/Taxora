"""Explicit coverage lookup. Omitted combinations always mean unsupported."""
from .model import validate_year
from .unsupported_forms import UNVERIFIED_2025, HEADER_WARNING, REVISIONS_2025
from .individual_payroll import VERSION as EMPLOYMENT_TAX_VERSION
from .individual_deductions import VERSION as DEDUCTION_VERSION
from .individual_settlement import VERSION as SETTLEMENT_VERSION
from .individual_schedule_a import VERSION as SCHEDULE_A_VERSION
from .optional_sales_tax import VERSION as SALES_TAX_VERSION
from .individual_retirement import VERSION as RETIREMENT_VERSION
from .individual_income import VERSION as INCOME_VERSION
from .individual_regular_tax import VERSION as REGULAR_TAX_VERSION, QBI_VERSION
from .individual_credits import VERSION as CHILD_CREDIT_VERSION
from .corporate_workpapers import VERSION as CORPORATE_RECON_VERSION
from .corporate_chain import VERSION as CORPORATE_CHAIN_VERSION
from .scorp_allocation import VERSION as SCORP_ALLOCATION_VERSION
from .shareholder_basis import VERSION as SHAREHOLDER_BASIS_VERSION
from .loss_limitations import VERSION as LOSS_LIMITATIONS_VERSION
from .excess_business_loss import VERSION as EXCESS_BUSINESS_LOSS_VERSION
from .individual_nol import VERSION as INDIVIDUAL_NOL_VERSION
from .linked_k1 import VERSION as LINKED_K1_VERSION
from .linked_basis import VERSION as LINKED_BASIS_VERSION
from .linked_k1_loss import VERSION as LINKED_ACTIVITY_VERSION
from .linked_k1_nol import VERSION as LINKED_NOL_VERSION
from .linked_k1_income import VERSION as LINKED_INCOME_VERSION
from .linked_k1_tax import VERSION as LINKED_TAX_VERSION
from .partnership_workpapers import ALLOCATION_VERSION as PARTNERSHIP_ALLOCATION_VERSION, BASIS_VERSION as PARTNERSHIP_BASIS_VERSION
from ._corporate_nodes.corporate_settlement import VERSION as CORPORATE_SETTLEMENT_VERSION

FEDERAL_FORMS = ("1040", "1040-NR", "1065", "1120-S", "1120", "1120-H",
                 "1041", "990", "990-EZ", "990-PF", "990-T", "706", "709")
STATES = ("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA "
          "MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()
SUPPORTING_FORMS = ("Schedule-L", "Schedule-M-1", "Schedule-M-2", "Schedule-M-3",
                   "Schedule-K-1", "Schedule-K-2", "Schedule-K-3", "4562",
                   "4797", "7203", "6198", "8582", "8990", "Schedule-SE", "8959", "Schedule-A", "Schedule-1-A", "8606", "8995", "8812", "461", "172", "Schedule-1", "Schedule-2", "Schedule-3", "Schedule-B", "Schedule-C",
                   "1120-Schedule-L", "1120-Schedule-M-1", "1120-Schedule-M-2", "1120-Form-8990", "1120-Schedule-J", "1120-S-Schedule-K-1", "1065-Schedule-K-1", "8867", "5472", "8858", "8938")
WORKSHEETS = ("depreciation", "basis", "carryforwards", "book-to-tax",
              "passive-loss", "at-risk", "multistate-apportionment", "vehicle-expense",
              "employment-tax", "excess-social-security", "individual-deductions",
              "1040-settlement", "optional-sales-tax", "retirement-income", "simplified-pension",
              "social-security-benefits", "individual-income", "regular-income-tax",
              "qualified-dividends-capital-gain-tax", "individual-tax-chain", "child-dependent-credits", "1120-book-reconciliation", "1120-ordinary-income", "1120-NOL", "1120-cash-charity", "1120-tax-settlement", "1120-ordinary-return-chain", "1120-S-shareholder-allocation", "7203-shareholder-basis", "1065-ordinary-income", "1065-fixed-allocation", "1065-outside-basis", "ordinary-loss-limitations", "excess-business-loss", "individual-nol-continuity", "linked-k1-source-review", "linked-k1-basis-review", "linked-k1-activity-review","linked-k1-nol-chain-review","linked-k1-income-review","linked-k1-tax-review")

def coverage(tax_year, jurisdiction, form, *, item_type="form"):
    validate_year(tax_year)
    packages = {(2024, "US", "1120-H", "form"): "2024.US.1120-H.0.1.0",
        # 2024 individual items genuinely built and tested (year_rules.py 2024 sources):
        (2024, "US", "individual-deductions", "worksheet"): "2024.US.1040.deductions.1",
        (2024, "US", "regular-income-tax", "worksheet"): "2024.US.1040.regular-tax.1",
        (2024, "US", "qualified-dividends-capital-gain-tax", "worksheet"): "2024.US.1040.regular-tax.1",
        (2024, "US", "individual-tax-chain", "worksheet"): "2024.US.1040.regular-tax.1",
        (2024, "US", "8995", "schedule"): "2024.US.8995.reviewed.1",
        # Calculators with 2024 line layouts and hand-checked tests (no 2024 filing package):
        (2024, "US", "Schedule-1", "schedule"): "2024.US.1040.schedule-1.1",
        (2024, "US", "Schedule-2", "schedule"): "2024.US.1040.schedule-2.totals.1",
        (2024, "US", "Schedule-3", "schedule"): "2024.US.1040.schedule-3.totals.1",
        (2024, "US", "Schedule-B", "schedule"): "2024.US.1040.schedule-b.1",
        (2024, "US", "Schedule-C", "schedule"): "2024.US.1040.schedule-c.1",
        (2024, "US", "Schedule-SE", "schedule"): "2024.US.1040.schedule-se.1",
        # 2026 individual items genuinely built and tested (see YEAR_2026_STATUS.md):
        (2026, "US", "individual-deductions", "worksheet"): "2026.US.1040.deductions.1",
        (2026, "US", "regular-income-tax", "worksheet"): "2026.US.1040.regular-tax.1",
        (2026, "US", "qualified-dividends-capital-gain-tax", "worksheet"): "2026.US.1040.regular-tax.1",
        (2026, "US", "individual-tax-chain", "worksheet"): "2026.US.1040.regular-tax.1",
        (2026, "US", "8995", "schedule"): "2026.US.8995.reviewed.1",
        (2025, "US", "1120-H", "form"): "2025.US.1120-H.0.1.0",
        (2025, "US", "8867", "schedule"): "2025.US.8867.rev-2024-11",
        (2025, "US", "5472", "schedule"): "2025.US.5472.rev-2023-12",
        (2025, "US", "8858", "schedule"): "2025.US.8858.rev-2024-12",
        (2025, "US", "8938", "schedule"): "2025.US.8938.rev-2021-11",
        (2025, "US", "Schedule-SE", "schedule"): EMPLOYMENT_TAX_VERSION,
        (2025, "US", "8959", "schedule"): EMPLOYMENT_TAX_VERSION,
        (2025, "US", "employment-tax", "worksheet"): EMPLOYMENT_TAX_VERSION,
        (2025, "US", "excess-social-security", "worksheet"): EMPLOYMENT_TAX_VERSION,
        (2025, "US", "Schedule-A", "schedule"): SCHEDULE_A_VERSION,
        (2025, "US", "Schedule-1-A", "schedule"): DEDUCTION_VERSION,
        (2025, "US", "individual-deductions", "worksheet"): DEDUCTION_VERSION,
        (2025, "US", "1040-settlement", "worksheet"): SETTLEMENT_VERSION,
        (2025, "US", "optional-sales-tax", "worksheet"): SALES_TAX_VERSION,
        (2025, "US", "8606", "schedule"): RETIREMENT_VERSION,
        (2025, "US", "retirement-income", "worksheet"): RETIREMENT_VERSION,
        (2025, "US", "simplified-pension", "worksheet"): RETIREMENT_VERSION,
        (2025, "US", "social-security-benefits", "worksheet"): INCOME_VERSION,
        (2025, "US", "individual-income", "worksheet"): INCOME_VERSION,
        (2025, "US", "8995", "schedule"): QBI_VERSION,
        (2025, "US", "regular-income-tax", "worksheet"): REGULAR_TAX_VERSION,
        (2025, "US", "qualified-dividends-capital-gain-tax", "worksheet"): REGULAR_TAX_VERSION,
        (2025, "US", "individual-tax-chain", "worksheet"): REGULAR_TAX_VERSION,
        (2025, "US", "8812", "schedule"): CHILD_CREDIT_VERSION,
        (2025, "US", "child-dependent-credits", "worksheet"): CHILD_CREDIT_VERSION,
        (2025, "US", "1120-Schedule-L", "schedule"): CORPORATE_RECON_VERSION,
        (2025, "US", "1120-Schedule-M-1", "schedule"): CORPORATE_RECON_VERSION,
        (2025, "US", "1120-Schedule-M-2", "schedule"): CORPORATE_RECON_VERSION,
        (2025, "US", "1120-book-reconciliation", "worksheet"): CORPORATE_RECON_VERSION,
        (2025, "US", "1120-ordinary-income", "worksheet"): CORPORATE_CHAIN_VERSION,
        (2025, "US", "1120-Form-8990", "schedule"): CORPORATE_CHAIN_VERSION,
        (2025, "US", "1120-NOL", "worksheet"): CORPORATE_CHAIN_VERSION,
        (2025, "US", "1120-cash-charity", "worksheet"): CORPORATE_CHAIN_VERSION,
        (2025, "US", "1120-Schedule-J", "schedule"): CORPORATE_SETTLEMENT_VERSION,
        (2025, "US", "1120-tax-settlement", "worksheet"): CORPORATE_SETTLEMENT_VERSION,
        (2025, "US", "1120-ordinary-return-chain", "worksheet"): CORPORATE_CHAIN_VERSION,
        (2025, "US", "1120-S-Schedule-K-1", "schedule"): SCORP_ALLOCATION_VERSION,
        (2025, "US", "1120-S-shareholder-allocation", "worksheet"): SCORP_ALLOCATION_VERSION,
        (2025, "US", "7203", "schedule"): SHAREHOLDER_BASIS_VERSION,
        (2025, "US", "7203-shareholder-basis", "worksheet"): SHAREHOLDER_BASIS_VERSION,
        (2025, "US", "1065-ordinary-income", "worksheet"): PARTNERSHIP_ALLOCATION_VERSION,
        (2025, "US", "1065-Schedule-K-1", "schedule"): PARTNERSHIP_ALLOCATION_VERSION,
        (2025, "US", "1065-fixed-allocation", "worksheet"): PARTNERSHIP_ALLOCATION_VERSION,
        (2025, "US", "1065-outside-basis", "worksheet"): PARTNERSHIP_BASIS_VERSION,
        (2025, "US", "6198", "schedule"): LOSS_LIMITATIONS_VERSION,
        (2025, "US", "8582", "schedule"): LOSS_LIMITATIONS_VERSION,
        (2025, "US", "at-risk", "worksheet"): LOSS_LIMITATIONS_VERSION,
        (2025, "US", "passive-loss", "worksheet"): LOSS_LIMITATIONS_VERSION,
        (2025, "US", "ordinary-loss-limitations", "worksheet"): LOSS_LIMITATIONS_VERSION,
        (2025, "US", "461", "schedule"): EXCESS_BUSINESS_LOSS_VERSION,
        (2025, "US", "excess-business-loss", "worksheet"): EXCESS_BUSINESS_LOSS_VERSION,
        (2025, "US", "172", "schedule"): INDIVIDUAL_NOL_VERSION,
        (2025, "US", "individual-nol-continuity", "worksheet"): INDIVIDUAL_NOL_VERSION,
        (2025, "US", "linked-k1-source-review", "worksheet"): LINKED_K1_VERSION,
        (2025, "US", "linked-k1-basis-review", "worksheet"): LINKED_BASIS_VERSION,
        (2025, "US", "linked-k1-activity-review", "worksheet"): LINKED_ACTIVITY_VERSION,
        (2025, "US", "linked-k1-nol-chain-review", "worksheet"): LINKED_NOL_VERSION,
        (2025, "US", "linked-k1-income-review", "worksheet"): LINKED_INCOME_VERSION,
        (2025, "US", "linked-k1-tax-review", "worksheet"): LINKED_TAX_VERSION}
    package = packages.get((tax_year, jurisdiction, form, item_type))
    partial = package is not None
    return {"tax_year": tax_year, "jurisdiction": jurisdiction, "item_type": item_type,
            "form": form, "calculation": "partial" if partial else "unsupported",
            "government_print": "unsupported", "electronic_filing": "unavailable",
            "return_complete": False,
            "package": package,
            "note": _note(tax_year, form)}


def _note(tax_year, form):
    if tax_year == 2025 and form in UNVERIFIED_2025:
        return HEADER_WARNING + ": " + UNVERIFIED_2025[form]
    if tax_year == 2025 and form in REVISIONS_2025:
        r = REVISIONS_2025[form]
        return (f"Continuous-use revision for 2025: Form {form} {r['form'][1]} with its instructions "
                f"{r['instructions'][1]}")
    return None

def registry(through_year=2026):
    validate_year(through_year)
    if through_year > 2100:
        raise ValueError("Choose a bounded coverage registry horizon, at most 2100.")
    entries = []
    for year in range(2010, through_year + 1):
        entries.extend(coverage(year, "US", form) for form in FEDERAL_FORMS)
        entries.extend(coverage(year, "US", form, item_type="schedule") for form in SUPPORTING_FORMS)
        entries.extend(coverage(year, "US", name, item_type="worksheet") for name in WORKSHEETS)
        for state in STATES:
            for kind in ("income", "business", "franchise", "pass-through-entity", "local"):
                entries.append(coverage(year, "US-" + state, kind, item_type="jurisdiction-family"))
    return {"schema": "taxora.coverage.v1", "minimum_tax_year": 2010,
            "through_tax_year": through_year,
            "default_status": "unsupported",
            "scope_note": "State/local family rows are unimplemented coverage targets, not a claim that a tax applies or an inventory of every jurisdictional form.",
            "entries": entries}
