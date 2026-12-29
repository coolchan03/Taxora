"""Validate a proposed Aera export without changing books or a tax return.

The shared wire format is a versioned draft. This review boundary is deliberately
separate from the deterministic tax engine and from approval/posting.
"""
from taxora.diagnostics import DiagnosticError
from copy import deepcopy
from decimal import Decimal, localcontext
import re
from .model import fingerprint, validate_year
from .money import money, amount, arithmetic_context
from .diagnostics import refuse

SCHEMA_VERSION = "aera-taxora/1.0"
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,199}\Z")

class ImportConflict(DiagnosticError):
    """A previously seen export identity now contains different content."""
    default_form = 'Aera export import'
    default_fix = 'Investigate the changed export content named in the message before importing.'

def _json(value, depth=0, budget=None):
    if budget is None:
        budget = [200_000]
    budget[0] -= 1
    if budget[0] < 0 or depth > 40:
        raise refuse('Integration', 'n/a', "Import exceeds the supported JSON size or nesting limit.", "Import exceeds the supported JSON size or nesting limit.")
    if value is None or type(value) in (str, bool, int):
        return
    if isinstance(value, dict) and all(isinstance(key, str) for key in value):
        for item in value.values():
            _json(item, depth + 1, budget)
        return
    if isinstance(value, list):
        for item in value:
            _json(item, depth + 1, budget)
        return
    raise refuse('Integration', 'n/a', "Imports must contain JSON values; monetary amounts must be decimal strings, never floats.", "Imports must contain JSON values; monetary amounts must be decimal strings, never floats.")

def _identifier(value, label):
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise refuse('Integration', 'n/a', label + " must be a nonempty stable identifier (maximum 200 characters).", label + " must be a nonempty stable identifier (maximum 200 characters).")
    return value

def _diagnostic(code, message):
    return {"code": code, "severity": "review", "message": message}

def prepare_import(payload, *, expected_company_id, expected_tax_year, previous_imports=None):
    """Return an immutable-by-copy, source-preserving proposal; never post it.

    previous_imports maps successfully reviewed import keys to content digests.
    The caller must persist accepted identities transactionally with its future
    posting implementation. Preparing a proposal does not record acceptance.
    """
    _json(payload)
    if not isinstance(payload, dict):
        raise refuse('Integration', 'n/a', "An import must be a JSON object.", "An import must be a JSON object.")
    validate_year(expected_tax_year)
    _identifier(expected_company_id, "Expected company")
    required = ("schema_version", "export_id", "company_id", "tax_year", "currency",
                "accounting_basis", "source_revision", "trial_balance")
    if any(key not in payload for key in required):
        raise refuse('Integration', 'n/a', "Import is missing a required identity, accounting, or trial-balance field.", "Import is missing a required identity, accounting, or trial-balance field.")
    if payload["schema_version"] != SCHEMA_VERSION:
        raise refuse('Integration', 'n/a', "Unsupported Aera integration schema version.", "Unsupported Aera integration schema version.")
    if payload["company_id"] != expected_company_id:
        raise refuse('Integration', 'n/a', "Export company does not match the selected Taxora entity.", "Export company does not match the selected Taxora entity.")
    validate_year(payload["tax_year"])
    if payload["tax_year"] != expected_tax_year:
        raise refuse('Integration', 'n/a', "Export year does not match the selected tax year.", "Export year does not match the selected tax year.")
    if payload["currency"] != "USD":
        raise refuse('Integration', 'n/a', "This foundation supports USD imports only.", "This foundation supports USD imports only.")
    if payload["accounting_basis"] not in ("cash", "accrual"):
        raise refuse('Integration', 'n/a', "Accounting basis must explicitly be cash or accrual.", "Accounting basis must explicitly be cash or accrual.")
    _identifier(payload["export_id"], "Export ID")
    _identifier(payload["source_revision"], "Source revision")
    rows = payload["trial_balance"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100_000:
        raise refuse('Integration', 'n/a', "A trial balance must contain between 1 and 100,000 account rows.", "A trial balance must contain between 1 and 100,000 account rows.")
    workpapers = {}
    for name in ("assets", "vehicles", "payroll", "ownership"):
        items = payload.get(name, [])
        if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
            raise refuse('Integration', 'n/a', name + " must be a list of JSON objects.", name + " must be a list of JSON objects.")
        workpapers[name] = deepcopy(items)
    prior = {} if previous_imports is None else previous_imports
    if not isinstance(prior, dict) or any(
        not isinstance(key, str) or not _DIGEST.fullmatch(key)
        or not isinstance(value, str) or not _DIGEST.fullmatch(value)
        for key, value in prior.items()
    ):
        raise refuse('Integration', 'n/a', "Previous imports must map SHA-256 import keys to SHA-256 content digests.", "Previous imports must map SHA-256 import keys to SHA-256 content digests.")

    normalized_rows, accounts, splits, proposed = [], set(), set(), {}
    diagnostics = [_diagnostic("IMPORT_REVIEW_REQUIRED",
        "Review identity, tax year, tax mappings, period, and supporting workpapers before accepting any amounts.")]
    debits, credits = Decimal(0), Decimal(0)
    with localcontext(arithmetic_context()):
        for row in rows:
            if not isinstance(row, dict):
                raise refuse('Integration', 'n/a', "Each trial-balance row must be an object.", "Each trial-balance row must be an object.")
            account_id = _identifier(row.get("account_id"), "Account ID")
            if account_id in accounts:
                raise refuse('Integration', 'n/a', "Duplicate account ID in trial balance: " + account_id, "Duplicate account ID in trial balance: " + account_id)
            accounts.add(account_id)
            debit, credit = money(row.get("debit")), money(row.get("credit"))
            if debit < 0 or credit < 0 or (debit > 0 and credit > 0):
                raise refuse('Integration', 'n/a', "Each account requires nonnegative debit/credit balances with at most one positive side.", "Each account requires nonnegative debit/credit balances with at most one positive side.")
            source_splits = row.get("source_split_ids")
            if not isinstance(source_splits, list) or not source_splits:
                raise refuse('Integration', 'n/a', "Every account requires at least one original source split ID.", "Every account requires at least one original source split ID.")
            for split in source_splits:
                _identifier(split, "Source split ID")
                if split in splits:
                    raise refuse('Integration', 'n/a', "Duplicate source split would count source activity more than once: " + split, "Duplicate source split would count source activity more than once: " + split)
                splits.add(split)
            normalized = deepcopy(row)
            normalized.update(debit=amount(debit), credit=amount(credit),
                              source_split_ids=sorted(source_splits))
            mapping = row.get("tax_mapping")
            if mapping is not None:
                if not isinstance(mapping, dict):
                    raise refuse('Integration', 'n/a', "A tax mapping must be an object or null.", "A tax mapping must be an object or null.")
                form = _identifier(mapping.get("form"), "Mapped form")
                field = _identifier(mapping.get("field"), "Mapped field")
                jurisdiction = _identifier(mapping.get("jurisdiction", "US"), "Mapped jurisdiction")
                side = mapping.get("normal_balance")
                if side not in ("debit", "credit"):
                    raise refuse('Integration', 'n/a', "Mapped normal balance must explicitly be debit or credit.", "Mapped normal balance must explicitly be debit or credit.")
                net = debit - credit if side == "debit" else credit - debit
                # Book expense is evidence for an independent tax asset schedule.
                # It is never directly accepted as tax depreciation/amortization.
                if any(word in field.lower() for word in ("depreciation", "amortization")):
                    diagnostics.append(_diagnostic("BOOK_DEPRECIATION_REQUIRES_TAX_SCHEDULE",
                        "Account " + account_id + " remains a book workpaper; calculate tax depreciation from validated asset records."))
                else:
                    key = (jurisdiction, form, field)
                    item = proposed.setdefault(key, {"jurisdiction": jurisdiction, "form": form,
                        "field": field, "value": Decimal(0), "account_ids": [], "source_split_ids": []})
                    item["value"] += net
                    item["account_ids"].append(account_id)
                    item["source_split_ids"].extend(source_splits)
            normalized_rows.append(normalized)
            debits += debit
            credits += credit
        if debits != credits:
            raise refuse('Integration', 'n/a', "Trial balance is not balanced: debits " + amount(debits) + ", credits " + amount(credits) + ".", "Trial balance is not balanced: debits " + amount(debits) + ", credits " + amount(credits) + ".")
        proposed_inputs = []
        for key in sorted(proposed):
            item = proposed[key]
            proposed_inputs.append({
                "jurisdiction": item["jurisdiction"], "form": item["form"], "field": item["field"],
                "amount": amount(item["value"]), "account_ids": sorted(item["account_ids"]),
                "source_split_ids": sorted(item["source_split_ids"]),
                "source_revision": payload["source_revision"], "export_id": payload["export_id"],
                "company_id": payload["company_id"], "tax_year": payload["tax_year"],
                "review_required": True,
            })

    normalized_rows.sort(key=lambda row: row["account_id"])
    content = deepcopy(payload)
    # Identity and transport metadata are separate from the semantic content.
    for key in ("export_id", "source_revision", "exported_at", "created_at"):
        content.pop(key, None)
    content["trial_balance"] = normalized_rows
    for key, value in workpapers.items():
        content[key] = value
    digest = fingerprint(content)
    import_key = fingerprint({"schema_version": SCHEMA_VERSION,
        "company_id": payload["company_id"], "tax_year": payload["tax_year"],
        "export_id": payload["export_id"]})
    if import_key in prior and prior[import_key] != digest:
        raise ImportConflict("An existing export ID has changed content; investigate before importing.")
    duplicate = import_key in prior or digest in prior.values()
    if workpapers["assets"]:
        diagnostics.append(_diagnostic("ASSET_TAX_BASIS_REVIEW_REQUIRED",
            "Review cost, classification, placed-in-service dates, business use, prior tax depreciation, and jurisdiction differences."))
    if workpapers["vehicles"]:
        diagnostics.append(_diagnostic("VEHICLE_METHOD_REVIEW_REQUIRED",
            "Verify substantiation and expense-method eligibility; do not combine mileage and duplicate actual deductions."))
    return {
        "schema_version": SCHEMA_VERSION, "status": "duplicate" if duplicate else "review_required",
        "posted": False, "import_key": import_key, "content_digest": digest,
        "source_revision": payload["source_revision"], "export_id": payload["export_id"],
        "company_id": payload["company_id"], "tax_year": payload["tax_year"],
        "currency": "USD", "accounting_basis": payload["accounting_basis"],
        "debits": amount(debits), "credits": amount(credits),
        "proposed_inputs": [] if duplicate else proposed_inputs,
        "trial_balance": normalized_rows, "workpapers": workpapers,
        "source_envelope": deepcopy(payload), "period_validation": "review_required",
        "diagnostics": diagnostics,
    }
