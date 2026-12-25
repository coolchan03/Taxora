"""Explicit return identity, independent of tax calculation coverage."""
from __future__ import annotations

from taxora.diagnostics import refuse

from datetime import date
import re
from uuid import UUID

from .storage import _year, _revision

SCHEMA = "taxora-return-identity/1"
_DEFAULTS = {
    "schema": SCHEMA, "catalog_version": None, "jurisdiction": None,
    "primary_form": None, "period_start": None, "period_end": None,
    "period_kind": "unknown", "filing_kind": "unknown",
    "related_return_id": None, "related_revision": None, "confirmed": False,
}
_IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_./:-]{0,127}\Z")
_PERIODS = frozenset({"unknown", "calendar", "fiscal", "short", "other"})
_FILINGS = frozenset({"unknown", "original", "amended", "superseding"})


def canonical_uuid(value, field="return_id") -> str:
    if type(value) is not str:
        raise refuse('Return identity', 'Return identity', f"{field} must be a canonical UUID string.", 'Correct the value named in the message, then try again.')
    try:
        valid = str(UUID(value)) == value
    except (ValueError, AttributeError):
        valid = False
    if not valid:
        raise refuse('Return identity', 'Return identity', f"{field} must be a canonical UUID string.", 'Correct the value named in the message, then try again.')
    return value


def _issues(value: dict) -> list[str]:
    result = []
    for key in ("catalog_version", "jurisdiction", "primary_form",
                "period_start", "period_end"):
        if value[key] is None:
            result.append(f"{key}_unknown")
    for key in ("period_kind", "filing_kind"):
        if value[key] == "unknown":
            result.append(f"{key}_unknown")
    if value["filing_kind"] in {"amended", "superseding"}:
        if value["related_return_id"] is None:
            result.append("related_return_unknown")
        if value["related_revision"] is None:
            result.append("related_revision_unknown")
    if not value["confirmed"]:
        result.append("identity_unconfirmed")
    return result


def normalize_identity(value: dict) -> dict:
    """Validate structure, retaining unknown scope without inferring tax rules."""
    if type(value) is not dict:
        raise refuse('Return identity', 'Return identity', "Return identity must be a JSON object.", 'Use only JSON object keys, lists, text, integers, booleans, null and decimal strings.')
    allowed = set(_DEFAULTS) | {"tax_year"}
    if set(value) - allowed or "tax_year" not in value:
        raise refuse('Return identity', 'Return identity', "Return identity has unknown fields or no tax year.", 'Use a supported tax year.')
    result = {**_DEFAULTS, **value}
    if result["schema"] != SCHEMA:
        raise refuse('Return identity', 'Return identity', "Unsupported return identity schema.", 'Correct the return identity or relationship field named in the message.')
    result["tax_year"] = _year(result["tax_year"])
    if type(result["confirmed"]) is not bool:
        raise refuse('Return identity', 'Return identity', "confirmed must be a literal Boolean.", 'Correct the return identity or relationship field named in the message.')
    for key in ("catalog_version", "jurisdiction", "primary_form"):
        item = result[key]
        if item is not None and (type(item) is not str or not _IDENT.fullmatch(item)):
            raise refuse('Return identity', 'Return identity', f"{key} must be an explicit identifier without whitespace.", 'Correct the value named in the message, then try again.')
    dates = {}
    for key in ("period_start", "period_end"):
        item = result[key]
        if item is None:
            dates[key] = None
            continue
        if type(item) is not str:
            raise refuse('Return identity', 'Return identity', f"{key} must be an ISO date or null.", 'Correct the value named in the message, then try again.')
        try:
            parsed = date.fromisoformat(item)
        except ValueError as error:
            raise refuse('Return identity', 'Return identity', f"{key} must be an ISO date.", 'Correct the value named in the message, then try again.') from error
        if parsed.isoformat() != item:
            raise refuse('Return identity', 'Return identity', f"{key} must use YYYY-MM-DD.", 'Correct the value named in the message, then try again.')
        dates[key] = parsed
    start, end = dates["period_start"], dates["period_end"]
    if start is not None and end is not None and start > end:
        raise refuse('Return identity', 'Return identity', "Return period start must not follow its end.", 'Correct the return identity or relationship field named in the message.')
    if type(result["period_kind"]) is not str or result["period_kind"] not in _PERIODS:
        raise refuse('Return identity', 'Return identity', "Unknown period kind.", 'Correct the return identity or relationship field named in the message.')
    if type(result["filing_kind"]) is not str or result["filing_kind"] not in _FILINGS:
        raise refuse('Return identity', 'Return identity', "Unknown filing kind.", 'Correct the return identity or relationship field named in the message.')
    if result["period_kind"] == "calendar":
        if ((start is not None and (start.month, start.day) != (1, 1))
                or (end is not None and (end.month, end.day) != (12, 31))
                or (start is not None and end is not None and start.year != end.year)):
            raise refuse('Return identity', 'Return identity', "A declared calendar period must use calendar-year boundaries.", 'Use a supported tax year.')
    target, revision = result["related_return_id"], result["related_revision"]
    if target is not None:
        canonical_uuid(target, "related_return_id")
    if revision is not None:
        _revision(revision)
        if revision == 0 or target is None:
            raise refuse('Return identity', 'Return identity', "Related revision requires a return and a positive revision.", 'Use a positive revision number from the revision list.')
    if result["filing_kind"] == "original" and (target is not None or revision is not None):
        raise refuse('Return identity', 'Return identity', "An original return cannot have an amendment target.", 'Correct the value named in the message, then try again.')
    if result["confirmed"] and _issues(result):
        raise refuse('Return identity', 'Return identity', "Confirmed identity requires explicit scope and relationship anchors.", 'Correct the return identity or relationship field named in the message.')
    return result


def identity_issues(value: dict) -> list[str]:
    """Describe identity review needs; an empty result is not filing approval."""
    return _issues(normalize_identity(value))


def relationship_mismatches(identity: dict, target_identity: dict) -> list[str]:
    """Compare only declared scope; missing target facts are not invented."""
    current = normalize_identity(identity)
    target = normalize_identity(target_identity)
    fields = ("tax_year", "catalog_version", "jurisdiction", "primary_form",
              "period_start", "period_end", "period_kind")
    return [
        field for field in fields
        if current[field] not in (None, "unknown")
        and target[field] not in (None, "unknown")
        and current[field] != target[field]
    ]
