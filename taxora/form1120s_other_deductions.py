"""Reviewed itemized deduction statement for 2025 Form 1120-S line 20."""
from decimal import Decimal

from taxora.money import money
from taxora.source_registry import require_verified
from taxora.diagnostics import refuse

ZERO = Decimal("0.00")
FIELDS = {"description", "deduction_type", "source_reference", "amount",
          "allowable_trade_or_business", "reported_elsewhere"}


def compute_line20(*, items, tax_year=2025):
    """Compute line 20 from listed allowable deductions not deducted elsewhere."""
    if tax_year == 2024:
        from taxora.form1120_year_sources import business_source, validate_business_year
        validate_business_year(tax_year)
        f_src = business_source("f1120s", 2024)
        i_src = business_source("i1120s", 2024)
        hashes = {"form_1120s_2024": f_src["sha256"], "instructions_1120s_2024": i_src["sha256"]}
    elif tax_year == 2025:
        require_verified("f1120s", 2025)
        require_verified("i1120s", 2025)
        hashes = {"form_1120s_2025": "c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d",
                  "instructions_1120s_2025": "eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2"}
    else:
        raise refuse("Form 1120-S", "20", "Form 1120-S statements support tax years 2024 and 2025.", "Correct the Form 1120-S line 20 statement item entries as described, then try again.")
    if type(items) is not list:
        raise refuse("Form 1120-S", "20", "Form 1120-S line 20 statement items must be a list.", "Correct the Form 1120-S line 20 statement item entries as described, then try again.")
    total = ZERO
    statement = []
    sources = set()
    for index, row in enumerate(items):
        if type(row) is not dict:
            raise refuse("Form 1120-S", "20", f"Form 1120-S line 20 item {index + 1} must be an object.", "Correct the Form 1120-S line 20 statement item entries as described, then try again.")
        unknown = set(row) - FIELDS
        if unknown:
            raise refuse("Form 1120-S", "20", f"Unknown Form 1120-S line 20 field(s): {', '.join(sorted(unknown))}.", "Correct the Form 1120-S line 20 statement item entries as described, then try again.")
        missing = FIELDS - set(row)
        if missing:
            raise refuse("Form 1120-S", "20", f"Missing Form 1120-S line 20 field: {sorted(missing)[0]}.", "Correct the Form 1120-S line 20 statement item entries as described, then try again.")
        for key in ("description", "deduction_type", "source_reference"):
            if type(row[key]) is not str or not row[key].strip():
                raise refuse("Form 1120-S", "20", f"Form 1120-S line 20 item {index + 1} requires {key.replace('_', ' ')}.", "Correct the Form 1120-S line 20 statement item entries as described, then try again.")
        if type(row["allowable_trade_or_business"]) is not bool or type(row["reported_elsewhere"]) is not bool:
            raise refuse("Form 1120-S", "20", "Form 1120-S line 20 review indicators must be explicit booleans.", "Correct the Form 1120-S line 20 statement item entries as described, then try again.")
        if not row["allowable_trade_or_business"]:
            raise refuse("Form 1120-S", "20", "Form 1120-S line 20 accepts only allowable trade or business deductions.", "Correct the Form 1120-S line 20 statement item entries as described, then try again.")
        if row["reported_elsewhere"]:
            raise refuse("Form 1120-S", "20", "Form 1120-S line 20 cannot include an item reported elsewhere on page 1 or separately on Schedules K/K-1.", "Correct the Form 1120-S line 20 statement item entries as described, then try again.")
        reference = row["source_reference"].strip()
        if reference in sources:
            raise refuse("Form 1120-S", "20", f"Duplicate Form 1120-S line 20 source reference: {reference}.", "Correct the Form 1120-S line 20 statement item entries as described, then try again.")
        sources.add(reference)
        try:
            amount = money(row["amount"])
        except ValueError as exc:
            raise refuse("Form 1120-S", "20", f"Invalid Form 1120-S line 20 item {index + 1} amount: {exc}", "Correct the Form 1120-S line 20 statement item entries as described, then try again.") from None
        total += amount
        statement.append({"description": row["description"].strip(),
                          "deduction_type": row["deduction_type"].strip(),
                          "source_reference": reference, "amount": amount})
    return {"form": "Form 1120-S", "tax_year": tax_year, "line20": total,
            "statement": statement,
            "source_hashes": hashes}
