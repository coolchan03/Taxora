"""Explicit coverage lookup. Omitted combinations always mean unsupported."""
from .model import validate_year

FEDERAL_FORMS = ("1040", "1040-NR", "1065", "1120-S", "1120", "1120-H",
                 "1041", "990", "990-EZ", "990-PF", "990-T", "706", "709")
STATES = ("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA "
          "MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()
SUPPORTING_FORMS = ("Schedule-L", "Schedule-M-1", "Schedule-M-2", "Schedule-M-3",
                   "Schedule-K-1", "Schedule-K-2", "Schedule-K-3", "4562",
                   "4797", "7203", "6198", "8582", "8990")
WORKSHEETS = ("depreciation", "basis", "carryforwards", "book-to-tax",
              "passive-loss", "at-risk", "multistate-apportionment", "vehicle-expense")

def coverage(tax_year, jurisdiction, form, *, item_type="form"):
    validate_year(tax_year)
    partial = (tax_year, jurisdiction, form, item_type) == (2024, "US", "1120-H", "form")
    return {"tax_year": tax_year, "jurisdiction": jurisdiction, "item_type": item_type,
            "form": form, "calculation": "partial" if partial else "unsupported",
            "government_print": "unsupported", "electronic_filing": "unavailable",
            "return_complete": False,
            "package": "2024.US.1120-H.0.1.0" if partial else None}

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
