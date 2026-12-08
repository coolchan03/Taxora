"""Validate a proposed Aera export without changing books or a tax return.

The shared wire format is a versioned draft. This review boundary is deliberately
separate from the deterministic tax engine and from approval/posting.
"""
from copy import deepcopy
from decimal import Decimal, localcontext
import re
from .model import fingerprint, validate_year
from .money import money, amount, arithmetic_context
from .diagnostics import DiagnosticError, make

SCHEMA_VERSION = "aera-taxora/1.0"
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,199}\Z")

class ImportConflict(ValueError):
    """A previously seen export identity now contains different content."""

    def __init__(self, message):
        self.diagnostic = make(
            "blocker", "Aera Import", "export identity", message,
            "Investigate the changed export before accepting or posting any amounts.",
        )
        super().__init__(self.diagnostic.text())


def _refused(line, message, fix):
    raise DiagnosticError(make("blocker", "Aera Import", line, message, fix))

def _json(value, depth=0, budget=None):
    if budget is None:
        budget = [200_000]
    budget[0] -= 1
    if budget[0] < 0 or depth > 40:
        _refused("payload", "Import exceeds the supported JSON size or nesting limit.", "Reduce the export size or nesting before importing it.")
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
    _refused("payload", "Imports must contain JSON values; monetary amounts must be decimal strings, never floats.", "Export JSON values and decimal strings from Aera; do not send floats.")

def _identifier(value, label):
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        _refused(label, label + " must be a nonempty stable identifier (maximum 200 characters).", "Provide a stable identifier containing letters, numbers, or approved punctuation.")
    return value

def _diagnostic(code, message):
    return {"code": code, "severity": "review", "message": message}


def _year(value, line):
    try:
        validate_year(value)
    except (TypeError, ValueError):
        _refused(line, f"{line} must be a supported tax year.", "Use a tax year from the supported Taxora range.")

def prepare_import(payload, *, expected_company_id, expected_tax_year, previous_imports=None):
    """Return an immutable-by-copy, source-preserving proposal; never post it.

    previous_imports maps successfully reviewed import keys to content digests.
    The caller must persist accepted identities transactionally with its future
    posting implementation. Preparing a proposal does not record acceptance.
    """
    _json(payload)
    if not isinstance(payload, dict):
        _refused("payload", "An import must be a JSON object.", "Export a JSON object from Aera.")
    _year(expected_tax_year, "expected_tax_year")
    _identifier(expected_company_id, "Expected company")
    required = ("schema_version", "export_id", "company_id", "tax_year", "currency",
                "accounting_basis", "source_revision", "trial_balance")
    if any(key not in payload for key in required):
        _refused("identity", "Import is missing a required identity, accounting, or trial-balance field.", "Regenerate the export with all required identity and accounting fields.")
    if payload["schema_version"] != SCHEMA_VERSION:
        _refused("schema_version", "Unsupported Aera integration schema version.", "Export using the supported Aera-Taxora integration schema.")
    if payload["company_id"] != expected_company_id:
        _refused("company_id", "Export company does not match the selected Taxora entity.", "Select the matching Taxora entity or regenerate the export.")
    _year(payload["tax_year"], "tax_year")
    if payload["tax_year"] != expected_tax_year:
        _refused("tax_year", "Export year does not match the selected tax year.", "Select the matching tax year or regenerate the export.")
    if payload["currency"] != "USD":
        _refused("currency", "This foundation supports USD imports only.", "Convert or export the source data in USD before importing.")
    if payload["accounting_basis"] not in ("cash", "accrual"):
        _refused("accounting_basis", "Accounting basis must explicitly be cash or accrual.", "Set the export accounting basis to cash or accrual.")
    _identifier(payload["export_id"], "Export ID")
    _identifier(payload["source_revision"], "Source revision")
    rows = payload["trial_balance"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100_000:
        _refused("trial_balance", "A trial balance must contain between 1 and 100,000 account rows.", "Export a nonempty trial balance within the supported row limit.")
    workpapers = {}
    for name in ("assets", "vehicles", "payroll", "ownership"):
        items = payload.get(name, [])
        if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
            _refused(name, name + " must be a list of JSON objects.", "Export this supporting workpaper as a list of JSON objects.")
        workpapers[name] = deepcopy(items)
    prior = {} if previous_imports is None else previous_imports
    if not isinstance(prior, dict) or any(
        not isinstance(key, str) or not _DIGEST.fullmatch(key)
        or not isinstance(value, str) or not _DIGEST.fullmatch(value)
        for key, value in prior.items()
    ):
        _refused("previous_imports", "Previous imports must map SHA-256 import keys to SHA-256 content digests.", "Provide a mapping of accepted import keys to their content digests.")

    normalized_rows, accounts, splits, proposed = [], set(), set(), {}
    diagnostics = [_diagnostic("IMPORT_REVIEW_REQUIRED",
        "Review identity, tax year, tax mappings, period, and supporting workpapers before accepting any amounts.")]
    debits, credits = Decimal(0), Decimal(0)
    with localcontext(arithmetic_context()):
        for row in rows:
            if not isinstance(row, dict):
                _refused("trial_balance", "Each trial-balance row must be an object.", "Export each account as a JSON object.")
            account_id = _identifier(row.get("account_id"), "Account ID")
            if account_id in accounts:
                _refused("Account ID", "Duplicate account ID in trial balance: " + account_id, "Provide one row per stable account ID.")
            accounts.add(account_id)
            debit, credit = money(row.get("debit")), money(row.get("credit"))
            if debit < 0 or credit < 0 or (debit > 0 and credit > 0):
                _refused("trial_balance", "Each account requires nonnegative debit/credit balances with at most one positive side.", "Correct the debit and credit amounts for this account.")
            source_splits = row.get("source_split_ids")
            if not isinstance(source_splits, list) or not source_splits:
                _refused("Source split ID", "Every account requires at least one original source split ID.", "Attach each account row to its original source split IDs.")
            for split in source_splits:
                _identifier(split, "Source split ID")
                if split in splits:
                    _refused("Source split ID", "Duplicate source split would count source activity more than once: " + split, "Assign each source split to only one trial-balance row.")
                splits.add(split)
            normalized = deepcopy(row)
            normalized.update(debit=amount(debit), credit=amount(credit),
                              source_split_ids=sorted(source_splits))
            mapping = row.get("tax_mapping")
            if mapping is not None:
                if not isinstance(mapping, dict):
                    _refused("tax_mapping", "A tax mapping must be an object or null.", "Provide a reviewed mapping object or leave the mapping null.")
                form = _identifier(mapping.get("form"), "Mapped form")
                field = _identifier(mapping.get("field"), "Mapped field")
                jurisdiction = _identifier(mapping.get("jurisdiction", "US"), "Mapped jurisdiction")
                side = mapping.get("normal_balance")
                if side not in ("debit", "credit"):
                    _refused("normal_balance", "Mapped normal balance must explicitly be debit or credit.", "Set the mapping normal balance to debit or credit.")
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
            _refused("trial_balance", "Trial balance is not balanced: debits " + amount(debits) + ", credits " + amount(credits) + ".", "Reconcile the source trial balance before importing it.")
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
