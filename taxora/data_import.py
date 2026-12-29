"""Source-preserving CSV/JSON imports for common preparer documents.

Supported documents are Form W-2, Form 1099-INT, Form 1099-DIV, and an
accounting trial balance.  Parsers only validate and map source rows into a
review proposal; they do not post values, persist, or calculate tax.

Every proposal matches the review boundary in ``taxora.import_validation``:
``proposed_inputs`` carry ``form``, ``field``, ``value``/``amount`` and
``source_split_ids``; ``evidence`` maps each split to a document ID, taxpayer
ID, tax year, and a page or box locator.  A reviewer must still approve the
returned ``content_digest`` before anything can be posted.

Amounts must be exact Decimal strings with at most two decimal places.
Negative amounts, floats, malformed dates/years, empty cells, duplicate
columns, unknown columns, and unbalanced trial balances are refused.
"""
from __future__ import annotations
from taxora.diagnostics import DiagnosticError

import csv
from decimal import Decimal
import hashlib
import io
import json
import re

from taxora.money import amount, money
from taxora.model import validate_year

__all__ = [
    "DataImportError", "W2_BOX_MAP", "INT_BOX_MAP", "DIV_BOX_MAP",
    "import_w2_csv", "import_1099_int_csv", "import_1099_div_csv",
    "import_w2_json", "import_1099_int_json", "import_1099_div_json",
    "import_trial_balance_csv",
    "read_taxora_client", "extract_prior_year_from_taxora", "read_documents_from_taxora",
]

_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,199}\Z")
_BOX = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,9}\Z")
_MAX_ROWS = 10_000

# Source box -> (proposal form, proposal field).  These target the source
# working paper so every document box is preserved without guessing a tax
# treatment.  Downstream tax mapping stays a reviewed step.
W2_BOX_MAP = {str(box): ("W-2", "box" + str(box)) for box in range(1, 21)}
W2_BOX_MAP.update({"12A": ("W-2", "box12A"), "12B": ("W-2", "box12B"),
                   "12C": ("W-2", "box12C"), "12D": ("W-2", "box12D")})
INT_BOX_MAP = {str(box): ("1099-INT", "box" + str(box)) for box in range(1, 16)}
INT_BOX_MAP["8"] = ("1099-INT", "box8")
DIV_BOX_MAP = {str(box): ("1099-DIV", "box" + str(box)) for box in range(1, 14)}
DIV_BOX_MAP.update({code: ("1099-DIV", "box" + code) for code in
                    ("1a", "1b", "2a", "2b", "2c", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13")})


class DataImportError(DiagnosticError):
    """Raised when a source file or document cannot be safely parsed."""
    default_form = 'Client file import'
    default_fix = 'Correct the imported document or client file field named in the message, then retry.'


def _identifier(value, label):
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise DataImportError(label + " must be a nonempty stable identifier.")
    return value


def _year(value, label):
    if type(value) is not int:
        raise DataImportError(label + " must be a whole tax year.")
    try:
        validate_year(value)
    except Exception:
        raise DataImportError(label + " is outside the supported tax-year range.") from None
    return value


def _page(value, label):
    if value is None or value == "":
        return None
    if type(value) is int:
        number = value
    elif isinstance(value, str) and value.strip().isdigit():
        number = int(value.strip())
    else:
        raise DataImportError(label + " must be a positive whole page number.")
    if number < 1:
        raise DataImportError(label + " must be a positive whole page number.")
    return number


def _cash(value, label):
    if type(value) is not str:
        raise DataImportError(label + " must be an exact decimal string, never a number or float.")
    if not value.strip() or value != value.strip():
        raise DataImportError(label + " is blank or has surrounding whitespace.")
    try:
        parsed = money(value)
    except ValueError as exc:
        raise DataImportError(label + ": " + str(exc)) from None
    if parsed < 0:
        raise DataImportError(label + " cannot be negative; use the debit/credit sides for a trial balance.")
    return parsed


def _csv_rows(text, *, required, optional=(), label):
    if not isinstance(text, str):
        raise DataImportError(label + " CSV content must be text.")
    if not text.strip():
        raise DataImportError(label + " CSV content is empty.")
    if len(text) > 5_000_000:
        raise DataImportError(label + " CSV content is too large.")
    stream = io.StringIO(text, newline="")
    try:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        if fields is None:
            raise DataImportError(label + " CSV has no header row.")
        if any(field is None or not str(field).strip() for field in fields):
            raise DataImportError(label + " CSV header has a blank column name.")
        fields = [field.strip() for field in fields]
        if len(fields) != len(set(fields)):
            raise DataImportError(label + " CSV header has duplicate columns.")
        allowed = set(required) | set(optional)
        missing = sorted(set(required) - set(fields))
        unknown = sorted(set(fields) - allowed)
        if missing:
            raise DataImportError(label + " CSV is missing column(s): " + ", ".join(missing) + ".")
        if unknown:
            raise DataImportError(label + " CSV has unknown column(s): " + ", ".join(unknown) + ".")
        rows = []
        for line_number, raw in enumerate(reader, start=2):
            if None in raw:
                raise DataImportError(label + " CSV row " + str(line_number) + " has extra cells.")
            row = {}
            for key, value in raw.items():
                if key is None:
                    raise DataImportError(label + " CSV header has an unexpected column.")
                if value is not None and not isinstance(value, str):
                    raise DataImportError(label + " CSV row " + str(line_number) + " is malformed.")
                row[key.strip()] = "" if value is None else value.strip()
            if not any(row.values()):
                continue
            if len(rows) >= _MAX_ROWS:
                raise DataImportError(label + " CSV has more than " + str(_MAX_ROWS) + " rows.")
            row["_line"] = line_number
            rows.append(row)
        return rows
    except csv.Error as exc:
        raise DataImportError(label + " CSV could not be parsed: " + str(exc)) from None
    finally:
        stream.close()


def _digest(payload):
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _evidence_record(document_id, taxpayer_id, tax_year, *, box=None, page=None):
    record = {"document_id": document_id, "taxpayer_id": taxpayer_id, "tax_year": tax_year}
    if page is not None:
        record["page"] = page
    if box is not None:
        record["box"] = box
    return record


def _form_proposal(kind, rows, *, expected_taxpayer_id, expected_tax_year, box_map, label):
    taxpayer = _identifier(expected_taxpayer_id, "Expected taxpayer ID")
    year = _year(expected_tax_year, "Expected tax year")
    if type(rows) is not list or not rows:
        raise DataImportError(label + " needs at least one document row.")
    evidence = {}
    totals = {}
    documents = set()
    normalized_rows = []
    for index, raw in enumerate(rows, start=1):
        if type(raw) is not dict:
            raise DataImportError(label + " row " + str(index) + " must be an object.")
        line = raw.get("_line", index + 1)
        expected = {"document_id", "taxpayer_id", "tax_year", "box", "amount"}
        unknown = set(raw) - expected - {"page", "_line", "description"}
        if unknown:
            raise DataImportError(label + " row " + str(line) + " has unknown field(s): " + ", ".join(sorted(unknown)) + ".")
        for key in expected - {"page", "_line", "description"}:
            if key not in raw:
                raise DataImportError(label + " row " + str(line) + " is missing " + key + ".")
        document_id = _identifier(raw["document_id"], label + " row " + str(line) + " document ID")
        row_taxpayer = _identifier(raw["taxpayer_id"], label + " row " + str(line) + " taxpayer ID")
        if row_taxpayer != taxpayer:
            raise DataImportError(label + " row " + str(line) + " belongs to another taxpayer.")
        raw_year = raw["tax_year"]
        if isinstance(raw_year, str) and raw_year.isdigit():
            raw_year = int(raw_year)
        if type(raw_year) is not int:
            raise DataImportError(label + " row " + str(line) + " tax year must be a whole year.")
        row_year = _year(raw_year, label + " row " + str(line) + " tax year")
        if row_year != year:
            raise DataImportError(label + " row " + str(line) + " belongs to another tax year.")
        box = raw["box"]
        if not isinstance(box, str) or not _BOX.fullmatch(box):
            raise DataImportError(label + " row " + str(line) + " box is empty or malformed.")
        box_key = box.upper() if box.upper() in box_map else box.lower()
        if box_key not in box_map:
            raise DataImportError(label + " row " + str(line) + " has an unsupported box: " + box + ".")
        parsed = _cash(raw["amount"], label + " row " + str(line) + " amount")
        page = _page(raw.get("page"), label + " row " + str(line) + " page")
        description = raw.get("description")
        if description is not None and (not isinstance(description, str) or len(description) > 250):
            raise DataImportError(label + " row " + str(line) + " description is too long.")
        split_id = document_id + ":" + kind + ":r" + str(line)
        if split_id in evidence:
            raise DataImportError("Duplicate source split ID: " + split_id + ".")
        form, field = box_map[box_key]
        locator = "box " + box_key
        evidence[split_id] = _evidence_record(document_id, taxpayer, year, box=locator, page=page)
        documents.add(document_id)
        key = (form, field)
        item = totals.setdefault(key, {"form": form, "field": field, "value": Decimal(0),
                                       "source_split_ids": [], "boxes": []})
        item["value"] += parsed
        item["source_split_ids"].append(split_id)
        item["boxes"].append({"document_id": document_id, "box": box_key, "amount": amount(parsed),
                              "page": page, "description": description or ""})
        normalized_rows.append({"document_id": document_id, "taxpayer_id": taxpayer, "tax_year": year,
                                "box": box_key, "amount": amount(parsed), "page": page,
                                "description": description or "", "source_split_id": split_id})
    proposed = []
    for key in sorted(totals):
        item = totals[key]
        proposed.append({
            "form": item["form"], "field": item["field"],
            "value": amount(item["value"]), "amount": amount(item["value"]),
            "source_split_ids": item["source_split_ids"], "components": item["boxes"],
        })
    normalized_rows.sort(key=lambda r: r["source_split_id"])
    semantic = {"document_type": label, "taxpayer_id": taxpayer, "tax_year": year,
                "rows": normalized_rows}
    digest = _digest(semantic)
    import_key = _digest({"document_type": label, "taxpayer_id": taxpayer, "tax_year": year,
                          "documents": sorted(documents)})
    return {
        "schema": "taxora/document-import/1",
        "document_type": label,
        "status": "review_required",
        "posted": False,
        "company_id": taxpayer,
        "taxpayer_id": taxpayer,
        "tax_year": year,
        "documents": sorted(documents),
        "content_digest": digest,
        "import_key": import_key,
        "proposed_inputs": proposed,
        "evidence": evidence,
        "rows": normalized_rows,
        "diagnostics": [{"code": "IMPORT_REVIEW_REQUIRED",
                         "severity": "review",
                         "message": "Review document identity, boxes, amounts, and source evidence before accepting."}],
    }


def _parse_document_csv(text, *, kind, expected_taxpayer_id, expected_tax_year, box_map, label):
    rows = _csv_rows(text, required=("document_id", "taxpayer_id", "tax_year", "box", "amount"),
                     optional=("page", "description"), label=label)
    return _form_proposal(kind, rows, expected_taxpayer_id=expected_taxpayer_id,
                          expected_tax_year=expected_tax_year, box_map=box_map, label=label)


def import_w2_csv(text, *, expected_taxpayer_id, expected_tax_year):
    """Parse a W-2 CSV with columns document_id, taxpayer_id, tax_year, box, amount."""
    return _parse_document_csv(text, kind="w2", expected_taxpayer_id=expected_taxpayer_id,
                               expected_tax_year=expected_tax_year, box_map=W2_BOX_MAP, label="W-2")


def import_1099_int_csv(text, *, expected_taxpayer_id, expected_tax_year):
    """Parse a 1099-INT CSV with columns document_id, taxpayer_id, tax_year, box, amount."""
    return _parse_document_csv(text, kind="1099-int", expected_taxpayer_id=expected_taxpayer_id,
                               expected_tax_year=expected_tax_year, box_map=INT_BOX_MAP, label="1099-INT")


def import_1099_div_csv(text, *, expected_taxpayer_id, expected_tax_year):
    """Parse a 1099-DIV CSV with columns document_id, taxpayer_id, tax_year, box, amount."""
    return _parse_document_csv(text, kind="1099-div", expected_taxpayer_id=expected_taxpayer_id,
                               expected_tax_year=expected_tax_year, box_map=DIV_BOX_MAP, label="1099-DIV")


def _parse_document_json(payload, *, kind, expected_taxpayer_id, expected_tax_year, box_map, label):
    if isinstance(payload, str):
        try:
            data = json.loads(payload)
        except (ValueError, TypeError) as exc:
            raise DataImportError(label + " JSON could not be parsed: " + str(exc)) from None
    else:
        data = payload
    if type(data) is dict:
        data = [data]
    if type(data) is not list or not data:
        raise DataImportError(label + " JSON must be an object or a nonempty list of documents.")
    rows = []
    for doc_index, doc in enumerate(data, start=1):
        if type(doc) is not dict:
            raise DataImportError(label + " JSON document " + str(doc_index) + " must be an object.")
        allowed = {"document_id", "taxpayer_id", "tax_year", "rows"}
        missing = sorted(allowed - set(doc))
        unknown = sorted(set(doc) - allowed)
        if missing:
            raise DataImportError(label + " JSON document " + str(doc_index) + " is missing: " + ", ".join(missing) + ".")
        if unknown:
            raise DataImportError(label + " JSON document " + str(doc_index) + " has unknown field(s): " + ", ".join(unknown) + ".")
        doc_rows = doc["rows"]
        if type(doc_rows) is not list or not doc_rows:
            raise DataImportError(label + " JSON document " + str(doc_index) + " needs at least one row.")
        for row_index, row in enumerate(doc_rows, start=1):
            if type(row) is not dict:
                raise DataImportError(label + " JSON document " + str(doc_index) + " row " + str(row_index) + " must be an object.")
            if set(row) - {"box", "amount", "page", "description"}:
                raise DataImportError(label + " JSON document " + str(doc_index) + " row " + str(row_index) + " has unknown fields.")
            if "box" not in row or "amount" not in row:
                raise DataImportError(label + " JSON document " + str(doc_index) + " row " + str(row_index) + " needs box and amount.")
            if type(row["amount"]) is not str:
                raise DataImportError(label + " JSON amount must be an exact decimal string, never a number or float.")
            record = {"document_id": doc["document_id"], "taxpayer_id": doc["taxpayer_id"],
                      "tax_year": doc["tax_year"], "box": row["box"], "amount": row["amount"],
                      "_line": len(rows) + 2}
            for key in ("page", "description"):
                if key in row:
                    record[key] = row[key]
            rows.append(record)
            if len(rows) > _MAX_ROWS:
                raise DataImportError(label + " JSON has more than " + str(_MAX_ROWS) + " rows.")
    return _form_proposal(kind, rows, expected_taxpayer_id=expected_taxpayer_id,
                          expected_tax_year=expected_tax_year, box_map=box_map, label=label)


def import_w2_json(payload, *, expected_taxpayer_id, expected_tax_year):
    """Parse a W-2 JSON document or list of documents."""
    return _parse_document_json(payload, kind="w2", expected_taxpayer_id=expected_taxpayer_id,
                                expected_tax_year=expected_tax_year, box_map=W2_BOX_MAP, label="W-2")


def import_1099_int_json(payload, *, expected_taxpayer_id, expected_tax_year):
    """Parse a 1099-INT JSON document or list of documents."""
    return _parse_document_json(payload, kind="1099-int", expected_taxpayer_id=expected_taxpayer_id,
                                expected_tax_year=expected_tax_year, box_map=INT_BOX_MAP, label="1099-INT")


def import_1099_div_json(payload, *, expected_taxpayer_id, expected_tax_year):
    """Parse a 1099-DIV JSON document or list of documents."""
    return _parse_document_json(payload, kind="1099-div", expected_taxpayer_id=expected_taxpayer_id,
                                expected_tax_year=expected_tax_year, box_map=DIV_BOX_MAP, label="1099-DIV")


def import_trial_balance_csv(text, *, document_id, taxpayer_id, expected_taxpayer_id, expected_tax_year):
    """Parse a trial-balance CSV with columns account_id, account_name, debit, credit.

    Optional columns are ``tax_form``, ``tax_field``, ``normal_balance`` and
    ``page``.  Each account is mapped to ``tax_form``/``tax_field`` when both
    are present (with an explicit ``normal_balance`` of debit or credit), or to
    ``trial_balance`` / ``account_id`` otherwise.  Mapped inputs with the same
    form and field are summed.  Debits must equal credits.
    """
    doc = _identifier(document_id, "Document ID")
    taxpayer = _identifier(taxpayer_id, "Taxpayer ID")
    expected_taxpayer = _identifier(expected_taxpayer_id, "Expected taxpayer ID")
    if taxpayer != expected_taxpayer:
        raise DataImportError("Trial balance belongs to another taxpayer.")
    year = _year(expected_tax_year, "Expected tax year")
    rows = _csv_rows(text, required=("account_id", "account_name", "debit", "credit"),
                     optional=("tax_form", "tax_field", "normal_balance", "page"), label="Trial balance")
    if not rows:
        raise DataImportError("Trial balance CSV has no account rows.")
    accounts = set()
    debits = Decimal(0)
    credits = Decimal(0)
    evidence = {}
    totals = {}
    normalized = []
    for raw in rows:
        line = raw["_line"]
        account_id = _identifier(raw["account_id"], "Trial balance row " + str(line) + " account ID")
        if account_id in accounts:
            raise DataImportError("Duplicate account ID in trial balance: " + account_id + ".")
        accounts.add(account_id)
        name = raw["account_name"]
        if not name or len(name) > 200:
            raise DataImportError("Trial balance row " + str(line) + " account name is empty or too long.")
        debit = _cash(raw["debit"], "Trial balance row " + str(line) + " debit")
        credit = _cash(raw["credit"], "Trial balance row " + str(line) + " credit")
        if debit > 0 and credit > 0:
            raise DataImportError("Trial balance row " + str(line) + " has both debit and credit amounts.")
        page = _page(raw.get("page"), "Trial balance row " + str(line) + " page")
        tax_form = raw.get("tax_form", "")
        tax_field = raw.get("tax_field", "")
        normal_balance = raw.get("normal_balance", "")
        if bool(tax_form) != bool(tax_field):
            raise DataImportError("Trial balance row " + str(line) + " needs both tax_form and tax_field, or neither.")
        if tax_form:
            form = _identifier(tax_form, "Trial balance row " + str(line) + " tax_form")
            field = _identifier(tax_field, "Trial balance row " + str(line) + " tax_field")
            if normal_balance not in ("debit", "credit"):
                raise DataImportError("Trial balance row " + str(line) + " needs normal_balance debit or credit with a tax mapping.")
            mapped_net = debit - credit if normal_balance == "debit" else credit - debit
        else:
            if normal_balance:
                raise DataImportError("Trial balance row " + str(line) + " has normal_balance without a tax mapping.")
            form, field = "trial_balance", account_id
            mapped_net = debit - credit
        split_id = doc + ":tb:" + account_id
        evidence[split_id] = _evidence_record(doc, taxpayer, year,
                                               box="row " + str(line) + " account " + account_id,
                                               page=page)
        raw_net = debit - credit
        key = (form, field)
        item = totals.setdefault(key, {"form": form, "field": field, "value": Decimal(0),
                                       "account_ids": [], "source_split_ids": []})
        item["value"] += mapped_net
        item["account_ids"].append(account_id)
        item["source_split_ids"].append(split_id)
        normalized.append({"account_id": account_id, "account_name": name, "debit": amount(debit),
                           "credit": amount(credit), "net": amount(raw_net),
                           "normal_balance": normal_balance, "source_split_id": split_id,
                           "page": page})
        debits += debit
        credits += credit
    if debits != credits:
        raise DataImportError("Trial balance is not balanced: debits " + amount(debits) +
                              ", credits " + amount(credits) + ".")
    normalized.sort(key=lambda r: r["account_id"])
    proposed = []
    for key in sorted(totals):
        item = totals[key]
        proposed.append({"form": item["form"], "field": item["field"],
                         "value": amount(item["value"]), "amount": amount(item["value"]),
                         "account_ids": sorted(item["account_ids"]),
                         "source_split_ids": sorted(item["source_split_ids"])})
    semantic = {"document_type": "trial_balance", "taxpayer_id": taxpayer, "tax_year": year,
                "rows": normalized}
    digest = _digest(semantic)
    import_key = _digest({"document_type": "trial_balance", "taxpayer_id": taxpayer,
                          "tax_year": year, "document_id": doc})
    return {
        "schema": "taxora/document-import/1",
        "document_type": "trial_balance",
        "status": "review_required",
        "posted": False,
        "company_id": taxpayer,
        "taxpayer_id": taxpayer,
        "tax_year": year,
        "documents": [doc],
        "content_digest": digest,
        "import_key": import_key,
        "proposed_inputs": proposed,
        "evidence": evidence,
        "rows": normalized,
        "debits": amount(debits),
        "credits": amount(credits),
        "balanced": True,
        "diagnostics": [{"code": "IMPORT_REVIEW_REQUIRED", "severity": "review",
                         "message": "Review trial balance accounts, mappings, and source evidence before accepting."}],
    }


# ---------------------------------------------------------------------------
# Read-only .taxora client file access (schema version 2)
#
# The storage schema keeps the client identity, draft snapshots per tax year,
# draft history and the audit log.  It has NO table for W-2, 1099 or trial
# balance documents, so a .taxora file cannot supply document proposals.  What
# it can supply safely is the client identity, the draft snapshot summary, and
# a prior-year draft that already carries the ``taxora/prior-year-return/1``
# package consumed by ``taxora.prior_year_rollover.roll_forward``.
#
# All reads use ``ClientStore.open_readonly`` (SQLite mode=ro).  Nothing is
# migrated, created, updated or audited.
# ---------------------------------------------------------------------------

_STORE_CLIENT_FIELDS = ("client_id", "client_number", "client_code", "display_name",
                        "entity_type", "synthetic", "preparer", "reviewer",
                        "created_at", "updated_at")


def _readonly_store(path):
    from taxora.storage import ClientStore, StorageError
    try:
        return ClientStore.open_readonly(path)
    except FileNotFoundError:
        raise DataImportError("The .taxora client file does not exist.") from None
    except (StorageError, ValueError, OSError) as exc:
        raise DataImportError("The .taxora client file cannot be read safely: " + str(exc)) from None


def read_taxora_client(path):
    """Return a read-only review summary of a .taxora client file.

    The summary holds the client identity and one row per saved draft (year,
    revision, digest, saved_at).  Draft contents are not returned here.  The
    storage schema has no document table, so no W-2 or 1099 proposals are
    produced; the result carries an explicit review diagnostic that says so.
    """
    from taxora.storage import StorageError
    store = _readonly_store(path)
    try:
        client = store.client
        drafts = []
        for year in store.list_years():
            snapshot = store.get_draft(year)
            drafts.append({"tax_year": year, "revision": snapshot["revision"],
                           "digest": snapshot["digest"], "saved_at": snapshot["saved_at"]})
    except (StorageError, ValueError, OSError) as exc:
        raise DataImportError("The .taxora client file cannot be read safely: " + str(exc)) from None
    finally:
        store.close()
    return {
        "schema": "taxora/store-import-review/1",
        "status": "review_required",
        "posted": False,
        "read_only": True,
        "client": {key: client[key] for key in _STORE_CLIENT_FIELDS if key in client},
        "drafts": drafts,
        "document_types_supported": [],
        "diagnostics": [{"code": "STORE_DOCUMENT_EXTRACTION_UNSUPPORTED", "severity": "review",
                         "message": "A .taxora client file stores no W-2, 1099 or trial balance "
                                    "documents; import those from CSV or JSON source files."}],
    }


def extract_prior_year_from_taxora(path, *, expected_client_id, expected_prior_year):
    """Read a prior-year draft from a .taxora file and return the opening package.

    The saved draft for ``expected_prior_year`` must already be the strict
    ``taxora/prior-year-return/1`` package.  The file is opened read-only and
    is never changed.  Any missing draft, client mismatch, wrong schema,
    malformed data or corrupt file is refused with ``DataImportError``.
    """
    from taxora.prior_year_rollover import RolloverError, roll_forward
    from taxora.storage import StorageError
    if type(expected_prior_year) is not int:
        raise DataImportError("Expected prior tax year must be a whole tax year.")
    store = _readonly_store(path)
    try:
        client = store.client
        if client["client_id"] != expected_client_id:
            raise DataImportError("The .taxora client file belongs to another client.")
        try:
            snapshot = store.get_draft(expected_prior_year)
        except ValueError as exc:
            raise DataImportError("Expected prior tax year is not supported: " + str(exc)) from None
    except StorageError as exc:
        raise DataImportError("The .taxora client file cannot be read safely: " + str(exc)) from None
    finally:
        store.close()
    if snapshot is None:
        raise DataImportError("The .taxora client file has no saved draft for prior tax year "
                              + str(expected_prior_year) + ".")
    try:
        return roll_forward(snapshot["data"], expected_client_id=expected_client_id,
                            expected_prior_year=expected_prior_year)
    except RolloverError as exc:
        raise DataImportError("The prior-year draft cannot be rolled forward: " + str(exc)) from None


def read_documents_from_taxora(path):
    """Refuse: the .taxora storage schema has no document store.

    The file is still opened read-only first so a missing, corrupt or
    unsupported file is reported as such.  A valid store then raises a clear
    refusal because W-2/1099/trial-balance documents must come from CSV or JSON.
    """
    store = _readonly_store(path)
    try:
        store.client
        store.list_years()
    finally:
        store.close()
    raise DataImportError(
        "The .taxora client file has no document storage for W-2, 1099 or trial balance "
        "records; import those from CSV or JSON, or use extract_prior_year_from_taxora "
        "for a saved prior-year draft.")
