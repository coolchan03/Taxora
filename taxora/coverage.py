"""Explicit coverage lookup. Omitted combinations always mean unsupported."""
from .model import validate_year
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
from .state_ms_individual import VERSION as MS_INDIVIDUAL_VERSION

FEDERAL_FORMS = ("1040", "1040-NR", "1065", "1120-S", "1120", "1120-H",
                 "1041", "990", "990-EZ", "990-PF", "990-T", "706", "709")
STATES = ("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA "
          "MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()
SUPPORTING_FORMS = ("Schedule-L", "Schedule-M-1", "Schedule-M-2", "Schedule-M-3",
                   "Schedule-K-1", "Schedule-K-2", "Schedule-K-3", "4562",
                   "4797", "7203", "6198", "8582", "8990", "Schedule-SE", "8959", "Schedule-A", "Schedule-1-A", "8606", "8995", "8812", "461", "172",
                   "1120-Schedule-L", "1120-Schedule-M-1", "1120-Schedule-M-2", "1120-Form-8990", "1120-Schedule-J", "1120-S-Schedule-K-1", "1065-Schedule-K-1")
WORKSHEETS = ("depreciation", "basis", "carryforwards", "book-to-tax",
              "passive-loss", "at-risk", "multistate-apportionment", "vehicle-expense",
              "employment-tax", "excess-social-security", "individual-deductions",
              "1040-settlement", "optional-sales-tax", "retirement-income", "simplified-pension",
              "social-security-benefits", "individual-income", "regular-income-tax",
              "qualified-dividends-capital-gain-tax", "individual-tax-chain", "child-dependent-credits", "1120-book-reconciliation", "1120-ordinary-income", "1120-NOL", "1120-cash-charity", "1120-tax-settlement", "1120-ordinary-return-chain", "1120-S-shareholder-allocation", "7203-shareholder-basis", "1065-ordinary-income", "1065-fixed-allocation", "1065-outside-basis", "ordinary-loss-limitations", "excess-business-loss", "individual-nol-continuity", "linked-k1-source-review", "linked-k1-basis-review", "linked-k1-activity-review","linked-k1-nol-chain-review","linked-k1-income-review","linked-k1-tax-review")

def coverage(tax_year, jurisdiction, form, *, item_type="form"):
    validate_year(tax_year)
    packages = {(2024, "US", "1120-H", "form"): "2024.US.1120-H.0.1.0",
        (2025, "US", "1120-H", "form"): "2025.US.1120-H.0.1.0",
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
        (2025, "US-MS", "80-105", "form"): MS_INDIVIDUAL_VERSION,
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
            "package": package}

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
        if year == 2025:
            entries.append(coverage(year, "US-MS", "80-105"))
    return {"schema": "taxora.coverage.v1", "minimum_tax_year": 2010,
            "through_tax_year": through_year,
            "default_status": "unsupported",
            "scope_note": "State/local family rows are unimplemented coverage targets, not a claim that a tax applies or an inventory of every jurisdictional form.",
            "entries": entries}


_STATUS = {"partial", "unsupported"}
_INSTALLED_PACKAGE_IDS = {v for v in set(
    [EMPLOYMENT_TAX_VERSION, SCHEDULE_A_VERSION, DEDUCTION_VERSION, SETTLEMENT_VERSION, SALES_TAX_VERSION,
     RETIREMENT_VERSION, INCOME_VERSION, REGULAR_TAX_VERSION, QBI_VERSION, CHILD_CREDIT_VERSION,
     CORPORATE_RECON_VERSION, CORPORATE_CHAIN_VERSION, SCORP_ALLOCATION_VERSION, SHAREHOLDER_BASIS_VERSION,
     LOSS_LIMITATIONS_VERSION, EXCESS_BUSINESS_LOSS_VERSION, INDIVIDUAL_NOL_VERSION, LINKED_K1_VERSION,
     LINKED_BASIS_VERSION, LINKED_ACTIVITY_VERSION, LINKED_NOL_VERSION, LINKED_INCOME_VERSION,
     LINKED_TAX_VERSION, PARTNERSHIP_ALLOCATION_VERSION, PARTNERSHIP_BASIS_VERSION,
     CORPORATE_SETTLEMENT_VERSION, MS_INDIVIDUAL_VERSION, "2024.US.1120-H.0.1.0", "2025.US.1120-H.0.1.0"])}


def expected_grid(through_year):
    """Every (year, jurisdiction, form, item_type) the registry must declare, 2010 through through_year."""
    keys = set()
    for year in range(2010, through_year + 1):
        keys.update((year, "US", f, "form") for f in FEDERAL_FORMS)
        keys.update((year, "US", s, "schedule") for s in SUPPORTING_FORMS)
        keys.update((year, "US", w, "worksheet") for w in WORKSHEETS)
        for state in STATES:
            for kind in ("income", "business", "franchise", "pass-through-entity", "local"):
                keys.add((year, "US-" + state, kind, "jurisdiction-family"))
    keys.add((2025, "US-MS", "80-105", "form"))
    return keys


def validate_registry(reg):
    """Return a list of invariant violations; an empty list means the registry is valid.

    Checks: schema and horizon; the entry list equals the declared year/form grid exactly
    (no omissions, no extras, no duplicates); each row's status is partial or unsupported;
    partial rows name an installed package id and unsupported rows name none; no row claims
    government print, electronic filing or a complete return.
    """
    errors = []
    if reg.get("schema") != "taxora.coverage.v1":
        errors.append("schema is not taxora.coverage.v1")
    if reg.get("minimum_tax_year") != 2010:
        errors.append("minimum_tax_year must be 2010")
    through = reg.get("through_tax_year")
    if not isinstance(through, int) or not 2010 <= through <= 2100:
        errors.append("through_tax_year outside the bounded horizon")
        return errors
    if reg.get("default_status") != "unsupported":
        errors.append("default_status must be unsupported")
    seen = {}
    for row in reg.get("entries", []):
        key = (row.get("tax_year"), row.get("jurisdiction"), row.get("form"), row.get("item_type"))
        seen[key] = seen.get(key, 0) + 1
        status = row.get("calculation")
        if status not in _STATUS:
            errors.append(f"{key}: unknown status {status!r}")
            continue
        package = row.get("package")
        if status == "partial" and package not in _INSTALLED_PACKAGE_IDS:
            errors.append(f"{key}: partial row names no installed package ({package!r})")
        if status == "unsupported" and package is not None:
            errors.append(f"{key}: unsupported row must not name a package")
        if row.get("government_print") != "unsupported":
            errors.append(f"{key}: government_print must be unsupported")
        if row.get("electronic_filing") != "unavailable":
            errors.append(f"{key}: electronic_filing must be unavailable")
        if row.get("return_complete") is not False:
            errors.append(f"{key}: return_complete must be False")
    for key, count in seen.items():
        if count > 1:
            errors.append(f"{key}: declared {count} times")
    expected = expected_grid(through)
    for key in sorted(expected - set(seen), key=str):
        errors.append(f"{key}: missing from registry")
    for key in sorted(set(seen) - expected, key=str):
        errors.append(f"{key}: not in the declared grid")
    return errors
