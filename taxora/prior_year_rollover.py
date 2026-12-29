"""Validated prior-year rollover into a next-year opening package (synthetic data only).

This module is a data boundary, not a tax calculation.  It takes a prior-year
return package, checks that every identity and year matches the selected
client and prior tax year, and produces an opening package for the next year.
Nothing is posted or persisted and no amount is inferred.

The prior package shape is intentionally strict::

    {
      "schema": "taxora/prior-year-return/1",
      "client_id": "client-synthetic-0001",
      "tax_year": 2024,
      "source": {"return_id": "return-0001", "revision_id": "rev-0001",
                 "source_kind": "taxora-draft", "prepared_by": "synthetic"},
      "carryforwards": [
        {"kind": "capital_loss", "jurisdiction": "US", "origin_year": 2023,
         "key": "", "amount": "1500.00"}
      ],
      "dependents": [{"name": "Synthetic Child"}],
      "owners": [{"owner_id": "owner-1", "ownership_pct": "100"}],
      "prior_year_amounts": {"1040": {"11": "50000.00"}}
    }

Rules:
* Every monetary amount is an exact Decimal string with at most two decimal
  places.  Floats, booleans, malformed numbers, and more than two decimal
  places are refused.
* Carryforwards cannot originate after the prior tax year, and no prior-year
  amount or basis may claim a future year.
* A field for a next-year amount is not accepted: the opening package only
  carries prior-year facts and explicit carryforward origins.
* Unknown keys are refused so a misspelled or unsupported field cannot be
  silently dropped.
"""
from __future__ import annotations
from taxora.diagnostics import DiagnosticError

from decimal import Decimal
import hashlib
import json
import re
from types import SimpleNamespace

from taxora.money import amount, money
from taxora.model import validate_year

PRIOR_SCHEMA = "taxora/prior-year-return/1"
OPENING_SCHEMA = "taxora/prior-year-opening/1"
VERSION = "2025.US.prior-year-opening.1"

_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,199}\Z")
_KIND = re.compile(r"[a-z][a-z0-9_]{0,39}\Z")
_FORM = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,79}\Z")
_LINE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:()/-]{0,79}\Z")
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_PERCENT = re.compile(r"(?:0|[1-9][0-9]{0,2})(?:\.[0-9]{1,4})?\Z")

_TOP_KEYS = {"schema", "client_id", "tax_year", "source", "carryforwards",
             "dependents", "owners", "prior_year_amounts"}
_SOURCE_KEYS = {"return_id", "revision_id", "source_kind", "prepared_by"}
_CARRY_KEYS = {"kind", "jurisdiction", "origin_year", "key", "amount"}
_DEPENDENT_KEYS = {"name"}
_OWNER_KEYS = {"owner_id", "ownership_pct"}


class RolloverError(DiagnosticError):
    """Raised when prior-year data cannot be safely opened for the next year."""
    default_form = 'Prior-year rollover'
    default_fix = 'Supply plain-object prior-year rollover fields named in the message, then retry.'


def _identifier(value, label):
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise RolloverError(label + " must be a nonempty stable identifier.")
    return value


def _optional_text(value, label):
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise RolloverError(label + " must be a nonempty string of at most 200 characters.")
    return value.strip()


def _year(value, label):
    if type(value) is not int:
        raise RolloverError(label + " must be a whole tax year.")
    try:
        validate_year(value)
    except Exception:
        raise RolloverError(label + " is outside the supported tax-year range.") from None
    return value


def _cents(value, label, *, signed=True, nonnegative=False):
    if type(value) is not str:
        raise RolloverError(label + " must be an exact decimal string, never a number or float.")
    try:
        parsed = money(value)
    except ValueError as exc:
        raise RolloverError(label + ": " + str(exc)) from None
    if not signed and parsed < 0:
        raise RolloverError(label + " cannot be negative.")
    if nonnegative and parsed < 0:
        raise RolloverError(label + " cannot be negative.")
    return parsed


def _json_safe(value):
    """The normalized package only contains JSON-safe values (no Decimal)."""
    if type(value) in (str, int, bool):
        return value
    if value is None:
        return None
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    raise RolloverError("Rollover data must be plain JSON values after normalization.")


def _digest(payload):
    encoded = json.dumps(_json_safe(payload), sort_keys=True, separators=(",", ":"),
                         ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _check_keys(value, expected, label):
    if type(value) is not dict:
        raise RolloverError(label + " must be a plain object.")
    missing = sorted(expected - set(value))
    unknown = sorted(set(value) - expected)
    if missing:
        raise RolloverError(label + " is missing required field(s): " + ", ".join(missing) + ".")
    if unknown:
        raise RolloverError(label + " has unknown field(s): " + ", ".join(unknown) + ".")
    return value


def roll_forward(prior, *, expected_client_id, expected_prior_year):
    """Return a validated next-year opening package from ``prior``.

    ``expected_client_id`` and ``expected_prior_year`` bind the package to the
    selected client and prior year.  The input is never mutated.
    """
    if type(prior) is not dict:
        raise RolloverError("Prior-year return data must be a plain object.")
    client_id = _identifier(expected_client_id, "Expected client ID")
    prior_year = _year(expected_prior_year, "Expected prior tax year")
    _check_keys(prior, _TOP_KEYS, "Prior-year return data")
    if prior["schema"] != PRIOR_SCHEMA:
        raise RolloverError("Unsupported prior-year return schema.")
    if _identifier(prior["client_id"], "Prior client ID") != client_id:
        raise RolloverError("Prior-year return belongs to another client.")
    source_year = _year(prior["tax_year"], "Prior-year return tax year")
    if source_year != prior_year:
        raise RolloverError("Prior-year return tax year does not match the expected prior year.")

    source = _check_keys(prior["source"], _SOURCE_KEYS, "Prior-year source")
    source_out = {
        "return_id": _identifier(source["return_id"], "Prior return ID"),
        "revision_id": _identifier(source["revision_id"], "Prior revision ID"),
        "source_kind": _optional_text(source["source_kind"], "Prior source kind"),
        "prepared_by": _optional_text(source["prepared_by"], "Prior preparer"),
    }

    carryforwards = []
    if type(prior["carryforwards"]) is not list:
        raise RolloverError("Carryforwards must be a list.")
    seen_carry = set()
    for index, item in enumerate(prior["carryforwards"], start=1):
        label = "Carryforward " + str(index)
        _check_keys(item, _CARRY_KEYS, label)
        kind = item["kind"]
        if not isinstance(kind, str) or not _KIND.fullmatch(kind):
            raise RolloverError(label + " kind must be a lowercase identifier.")
        jurisdiction = item["jurisdiction"]
        if not isinstance(jurisdiction, str) or not re.fullmatch(r"[A-Z]{2}", jurisdiction):
            raise RolloverError(label + " jurisdiction must be a two-letter code such as US or TX.")
        origin = _year(item["origin_year"], label + " origin year")
        if origin > prior_year:
            raise RolloverError(label + " cannot originate after the prior tax year.")
        key = item["key"]
        if not isinstance(key, str) or len(key) > 200:
            raise RolloverError(label + " key must be a string of at most 200 characters.")
        parsed = _cents(item["amount"], label + " amount", nonnegative=True)
        ident = (kind, jurisdiction, origin, key)
        if ident in seen_carry:
            raise RolloverError("Duplicate carryforward identity: " + "/".join(map(str, ident)) + ".")
        seen_carry.add(ident)
        carryforwards.append({"kind": kind, "jurisdiction": jurisdiction, "origin_year": origin,
                              "key": key, "amount": amount(parsed)})
    carryforwards.sort(key=lambda c: (c["kind"], c["jurisdiction"], c["origin_year"], c["key"]))

    dependents = []
    if type(prior["dependents"]) is not list:
        raise RolloverError("Dependents must be a list.")
    seen_names = set()
    for index, item in enumerate(prior["dependents"], start=1):
        label = "Dependent " + str(index)
        _check_keys(item, _DEPENDENT_KEYS, label)
        name = item["name"]
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
            raise RolloverError(label + " name must be a nonempty string of at most 120 characters.")
        folded = name.strip().casefold()
        if folded in seen_names:
            raise RolloverError("Duplicate dependent name: " + name.strip() + ".")
        seen_names.add(folded)
        dependents.append({"name": name.strip()})

    owners = []
    if type(prior["owners"]) is not list:
        raise RolloverError("Owners must be a list.")
    seen_owners = set()
    total_pct = Decimal(0)
    all_percentages = True
    for index, item in enumerate(prior["owners"], start=1):
        label = "Owner " + str(index)
        _check_keys(item, _OWNER_KEYS, label)
        owner_id = _identifier(item["owner_id"], label + " owner ID")
        if owner_id in seen_owners:
            raise RolloverError("Duplicate owner ID: " + owner_id + ".")
        seen_owners.add(owner_id)
        pct = item["ownership_pct"]
        if not isinstance(pct, str) or not _PERCENT.fullmatch(pct):
            raise RolloverError(label + " ownership percentage must be an exact decimal string.")
        value = Decimal(pct)
        if value > 100:
            raise RolloverError(label + " ownership percentage cannot exceed 100.")
        total_pct += value
        owner = {"owner_id": owner_id, "ownership_pct": format(value, "f")}
        owners.append(owner)
    if owners and total_pct > 100:
        raise RolloverError("Owner percentages add up to more than 100%.")

    amounts_out = {}
    raw_amounts = prior["prior_year_amounts"]
    if type(raw_amounts) is not dict:
        raise RolloverError("Prior-year amounts must map forms to lines and amounts.")
    for form, lines in raw_amounts.items():
        if not isinstance(form, str) or not _FORM.fullmatch(form):
            raise RolloverError("Prior-year amount form name is malformed.")
        if type(lines) is not dict or not lines:
            raise RolloverError("Prior-year amount form " + form + " must map at least one line.")
        out_lines = {}
        for line, value in lines.items():
            if not isinstance(line, str) or not _LINE.fullmatch(line):
                raise RolloverError("Prior-year amount line in form " + form + " is malformed.")
            parsed = _cents(value, "Prior-year amount " + form + " line " + line)
            out_lines[line] = amount(parsed)
        amounts_out[form] = out_lines

    normalized = {
        "schema": PRIOR_SCHEMA,
        "client_id": client_id,
        "tax_year": prior_year,
        "source": source_out,
        "carryforwards": carryforwards,
        "dependents": dependents,
        "owners": owners,
        "prior_year_amounts": amounts_out,
    }
    digest = _digest(normalized)
    return {
        "schema": OPENING_SCHEMA,
        "version": VERSION,
        "client_id": client_id,
        "prior_tax_year": prior_year,
        "tax_year": prior_year + 1,
        "source": {**source_out, "input_digest": digest},
        "carryforwards": carryforwards,
        "dependents": dependents,
        "owners": owners,
        "prior_year_amounts": amounts_out,
        "review_required": True,
        "posted": False,
    }


def organizer_prior_year(package):
    """Return simple records that ``engagements.build_organizer`` accepts.

    The package is checked again so a caller cannot bypass validation by
    hand-building an opening dict.
    """
    if type(package) is not dict or package.get("schema") != OPENING_SCHEMA:
        raise RolloverError("An opening package produced by roll_forward is required.")
    if package.get("posted") is not False or package.get("review_required") is not True:
        raise RolloverError("Opening package must remain unposted and marked for review.")
    for key in ("client_id", "prior_tax_year", "tax_year", "source", "carryforwards",
                "dependents", "owners", "prior_year_amounts"):
        if key not in package:
            raise RolloverError("Opening package is missing " + key + ".")
    _year(package["prior_tax_year"], "Opening prior year")
    _year(package["tax_year"], "Opening tax year")
    if package["tax_year"] != package["prior_tax_year"] + 1:
        raise RolloverError("Opening package tax year must follow the prior year by one.")
    return SimpleNamespace(
        carryforwards=[SimpleNamespace(**item) for item in package["carryforwards"]],
        dependents=[SimpleNamespace(**item) for item in package["dependents"]],
        owners=[SimpleNamespace(**item) for item in package["owners"]],
    )
