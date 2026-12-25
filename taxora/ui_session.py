"""UI-independent edit state and acknowledgement guards."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import re
from typing import Any

from .storage import VersionConflict
from .diagnostics import refuse


class PendingEditsError(RuntimeError):
    """An operation would abandon pending or in-flight edits."""


class ConflictingFieldsError(RuntimeError):
    """Both the current session and another writer changed the same fields."""

    def __init__(self, fields):
        self.fields = tuple(fields)
        super().__init__("These inputs changed elsewhere: " + ", ".join(self.fields))


class InvalidSaveAcknowledgement(RuntimeError):
    """A worker response does not correspond to the submitted edit batch."""


@dataclass(frozen=True)
class ReturnContext:
    client_path: Path
    tax_year: int
    form: str


@dataclass(frozen=True)
class SaveTicket:
    request_id: int
    epoch: int
    context: ReturnContext
    generation: int
    expected_revision: int
    data: dict[str, Any]


_WORKSHEET_1120H = ("line8", "line16", "line17", "line18", "line19", "line20",
                    "tax_after_credits", "line22", "line23g", "line24", "line25")


def worksheet_rows(result):
    """Present form lines in reading order without changing calculation evidence."""
    lines = result.get("lines", {})
    keys = list(lines)
    if result.get("form") == "1120-H":
        keys = [key for key in _WORKSHEET_1120H if key in lines]
        keys.extend(key for key in lines if key not in _WORKSHEET_1120H)
    rows = []
    for key in keys:
        label = result.get("trace", {}).get(key, {}).get("label", key)
        if key.startswith("line") and isinstance(label, str):
            pattern = r"^(?:Line\s*)?" + re.escape(key[4:]) + r"\b[\s:.\-\u2013\u2014]*"
            shortened = re.sub(pattern, "", label, count=1, flags=re.IGNORECASE)
            label = shortened or label
        rows.append((key, label, lines[key]))
    return rows


def client_changes(original, submitted):
    """Return only edited metadata fields; this is not same-field metadata CAS."""
    allowed = frozenset({"client_code", "display_name", "preparer", "reviewer"})
    if type(original) is not dict or type(submitted) is not dict:
        raise refuse('Ui Session', 'n/a', "Client metadata changes must be objects.", "Client metadata changes must be objects.")
    if not set(submitted) <= allowed or any(type(value) is not str for value in submitted.values()):
        raise refuse('Ui Session', 'n/a', "Only text code, name, preparer, and reviewer changes are accepted.", "Only text code, name, preparer, and reviewer changes are accepted.")
    return {key: value for key, value in submitted.items() if value != original.get(key, "")}


def _same_json(left, right):
    """Compare JSON values without Python's bool/int coercion."""
    if type(left) is not type(right):
        return False
    if type(left) is dict:
        return (all(type(key) is str for key in left)
                and all(type(key) is str for key in right)
                and left.keys() == right.keys()
                and all(_same_json(left[key], right[key]) for key in left))
    if type(left) is list:
        return len(left) == len(right) and all(_same_json(a, b) for a, b in zip(left, right))
    return type(left) in (str, int, bool, type(None)) and left == right


def _draft_copy(data):
    if type(data) is not dict:
        raise refuse('Ui Session', 'n/a', "A return draft must be an object.", "A return draft must be an object.")
    for key in ("inputs", "input_sources"):
        if key in data and type(data[key]) is not dict:
            raise refuse('Ui Session', 'n/a', f"The saved {key} container needs review; it was not replaced.", f"The saved {key} container needs review; it was not replaced.")
    if "_source_overrides" in data and type(data["_source_overrides"]) is not list:
        raise refuse('Ui Session', 'n/a', "The source override history needs review; it was not replaced.", "The source override history needs review; it was not replaced.")
    return deepcopy(data)


class ReturnSession:
    """Own mutable draft state on the UI thread; hand workers detached tickets."""

    def __init__(self):
        self.context = None
        self.revision = 0
        self._data = {}
        self._base_data = {}
        self._epoch = 0
        self._generation = 0
        self._persisted_generation = 0
        self._request_sequence = 0
        self._pending = None
        self._save_error = None

    @property
    def data(self):
        return deepcopy(self._data)

    @property
    def inputs(self):
        return deepcopy(self._data.get("inputs", {}))

    @property
    def input_sources(self):
        return deepcopy(self._data.get("input_sources", {}))

    @property
    def calculation_token(self):
        return self._epoch, self._generation

    @property
    def dirty(self):
        return self._generation != self._persisted_generation

    @property
    def pending(self):
        return self._pending

    @property
    def save_error(self):
        return self._save_error

    @property
    def can_navigate(self):
        return not self.dirty and self._pending is None

    def _guard_replacement(self, discard=False):
        if self._pending is not None:
            raise PendingEditsError("A save is still running; wait for its acknowledgement.")
        if self.dirty and not discard:
            raise PendingEditsError("Your edits are still pending. Save or explicitly reload first.")

    def clear(self):
        self._guard_replacement()
        self._epoch += 1
        self.context = None
        self.revision = 0
        self._data = {}
        self._base_data = {}
        self._generation = self._persisted_generation = 0
        self._save_error = None

    def load(self, client_path, tax_year, form, snapshot=None, *, discard=False):
        self._guard_replacement(discard)
        if type(tax_year) is not int or tax_year < 2010:
            raise refuse('Ui Session', 'n/a', "Choose an integer tax year from 2010 onward.", "Choose an integer tax year from 2010 onward.")
        if type(form) is not str or not form.strip():
            raise refuse('Ui Session', 'n/a', "A return type is required.", "A return type is required.")
        context = ReturnContext(Path(client_path), tax_year, form)
        if snapshot is None:
            revision, data = 0, {}
        else:
            if (type(snapshot) is not dict or type(snapshot.get("tax_year")) is not int
                    or snapshot.get("tax_year") != tax_year
                    or type(snapshot.get("revision")) is not int or snapshot["revision"] < 1):
                raise refuse('Ui Session', 'n/a', "The saved draft does not match this return context.", "The saved draft does not match this return context.")
            revision = snapshot["revision"]
            data = _draft_copy(snapshot["data"])
            if data.get("form", "1120-H") != form:
                raise refuse('Ui Session', 'n/a', "The saved return type does not match this return context.", "The saved return type does not match this return context.")
        self.context, self.revision, self._data = context, revision, data
        self._base_data = deepcopy(data)
        self._epoch += 1
        self._generation = self._persisted_generation = 0
        self._pending = None
        self._save_error = None

    def edit_input(self, field, value):
        if self.context is None:
            raise refuse('Ui Session', 'n/a', "Open a return year before entering inputs.", "Open a return year before entering inputs.")
        if type(field) is not str or not field:
            raise refuse('Ui Session', 'n/a', "An input field name is required.", "An input field name is required.")
        if type(value) not in (str, bool, int, type(None)):
            raise refuse('Ui Session', 'n/a', "Enter text, an exact amount string, or an explicit Yes/No choice.", "Enter text, an exact amount string, or an explicit Yes/No choice.")
        inputs = self._data.get("inputs", {})
        sources = self._data.get("input_sources", {})
        remove = value is None or (type(value) is str and value == "")
        prior_present = field in inputs
        prior_value = inputs.get(field)
        prior_source = sources.get(field)
        if remove and not prior_present and field not in sources:
            return False
        if (not remove and prior_present and type(value) is type(prior_value)
                and value == prior_value):
            return False
        inputs = self._data.setdefault("inputs", {})
        sources = self._data.setdefault("input_sources", {})
        manual = prior_source == "Manual entry" or (
            type(prior_source) is dict and prior_source.get("kind") == "manual"
        )
        if prior_source not in (None, "") and not manual:
            self._data.setdefault("_source_overrides", []).append({
                "field": field,
                "previous_value": deepcopy(prior_value),
                "previous_source": deepcopy(prior_source),
                "replacement_kind": "manual",
                "changed_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            })
        if remove:
            inputs.pop(field, None)
            sources.pop(field, None)
        else:
            inputs[field] = value
            sources[field] = "Manual entry"
        self._data.pop("_calculation", None)
        self._generation += 1
        return True

    def _check_hoa(self):
        if not self.context or self.context.tax_year != 2025 or self.context.form != "1120-H":
            raise refuse('Ui Session', 'n/a', "Open a 2025 Form 1120-H return.", "Open a 2025 Form 1120-H return.")
        if any(entry.get("requires_confirmation") is True for entry in
               self._data.get("_transfer_history", []) if isinstance(entry, dict)):
            raise refuse('Ui Session', 'n/a', "Review transferred identity before preparing a PDF.", "Review transferred identity before preparing a PDF.")

    def set_hoa_review(self, payload):
        from .hoa_pdf import review_pdf
        self._check_hoa()
        if type(payload) is not dict or set(payload) - {
                "inputs", "items", "expenditures", "qualifying_expenditures",
                "tax_exempt_interest", "identity", "statements", "overpayment", "schedule_d",
                "eligibility", "form_4797", "form_4562", "credit_rows", "recapture_rows", "form_3800",
                "carryovers_3800", "form_8810", "form_8826", "form_4136", "form_2439", "form_8611",
                "form_1118"}:
            raise refuse('Ui Session', 'n/a', "Invalid HOA review fields.", "Invalid HOA review fields.")
        review = deepcopy(payload)
        if not _same_json(review.pop("inputs", self.inputs), self.inputs):
            raise refuse('Ui Session', 'n/a', "Review inputs differ from the open return.", "Review inputs differ from the open return.")
        if isinstance(review.get("overpayment"), dict) and "deposit" in review["overpayment"]:
            raise refuse('Ui Session', 'n/a', "Use the standalone export for bank details. They are excluded from saved reviews.", "Use the standalone export for bank details. They are excluded from saved reviews.")
        review_pdf(inputs=self.inputs, **review)
        if _same_json(self._data.get("hoa_review"), review):
            return
        self._data["hoa_review"] = review
        self._generation += 1

    def hoa_pdf(self):
        from .hoa_pdf import review_pdf
        self._check_hoa()
        if self.dirty or self.pending or self.save_error or not self.revision:
            raise refuse('Ui Session', 'n/a', "Save the current revision before exporting.", "Save the current revision before exporting.")
        review = self._data.get("hoa_review")
        if not isinstance(review, dict) or "template" in review:
            raise refuse('Ui Session', 'n/a', "Load HOA review details before exporting.", "Load HOA review details before exporting.")
        return review_pdf(inputs=self.inputs, **review)

    def begin_save(self):
        if (self.context is None or not self.dirty or self._pending is not None
                or self._save_error is not None):
            return None
        self._request_sequence += 1
        submitted = deepcopy(self._data)
        submitted.setdefault("form", self.context.form)
        ticket = SaveTicket(self._request_sequence, self._epoch, self.context,
                            self._generation, self.revision, submitted)
        self._pending = ticket
        return ticket

    def _matches(self, ticket):
        return (self._pending is not None
                and ticket.request_id == self._pending.request_id
                and ticket.epoch == self._epoch
                and ticket.context == self.context)

    def acknowledge(self, ticket, snapshot):
        if not self._matches(ticket):
            return False
        try:
            if (type(snapshot) is not dict
                    or type(snapshot.get("tax_year")) is not int
                    or type(snapshot.get("revision")) is not int
                    or snapshot["tax_year"] != ticket.context.tax_year
                    or snapshot["revision"] != ticket.expected_revision + 1):
                raise refuse('Ui Session', 'n/a', "The saved revision does not match this edit batch.", "The saved revision does not match this edit batch.")
            data = _draft_copy(snapshot["data"])
            submitted = {key: value for key, value in ticket.data.items() if key != "_calculation"}
            returned = {key: value for key, value in data.items() if key != "_calculation"}
            if not _same_json(submitted, returned):
                raise refuse('Ui Session', 'n/a', "The saved payload does not match this edit batch.", "The saved payload does not match this edit batch.")
        except (ValueError, TypeError, KeyError) as exc:
            error = InvalidSaveAcknowledgement(str(exc))
            self.reject(ticket, error)
            raise error from exc
        self.revision = snapshot["revision"]
        self._base_data = deepcopy(data)
        self._persisted_generation = ticket.generation
        if self._generation == ticket.generation:
            self._data = data
        self._pending = None
        self._save_error = None
        return True

    def reject(self, ticket, error):
        if not self._matches(ticket):
            return False
        self._pending = None
        self._save_error = error
        return True

    def retry_save(self):
        if self._pending is not None:
            raise PendingEditsError("A save is already running.")
        if isinstance(self._save_error, VersionConflict):
            raise self._save_error
        self._save_error = None

    def rebase(self, snapshot, *, overwrite_conflicts=False):
        """Reapply local input edits to a newer snapshot without dropping remote data."""
        if self._pending is not None:
            raise PendingEditsError("Wait for the pending save before reviewing a conflict.")
        if not isinstance(self._save_error, VersionConflict):
            raise refuse('Ui Session', 'n/a', "There is no version conflict to resolve.", "There is no version conflict to resolve.")
        if (type(snapshot) is not dict or type(snapshot.get("tax_year")) is not int
                or snapshot["tax_year"] != self.context.tax_year
                or type(snapshot.get("revision")) is not int
                or snapshot["revision"] <= self.revision):
            raise refuse('Ui Session', 'n/a', "Load a newer saved revision before resolving this conflict.", "Load a newer saved revision before resolving this conflict.")
        latest = _draft_copy(snapshot["data"])
        if (("form" in self._base_data and "form" not in latest)
                or latest.get("form", "1120-H") != self.context.form):
            raise refuse('Ui Session', 'n/a', "The saved return type changed; edits cannot be applied across return types.", "The saved return type changed; edits cannot be applied across return types.")
        base_inputs = self._base_data.get("inputs", {})
        base_sources = self._base_data.get("input_sources", {})
        local_inputs = self._data.get("inputs", {})
        local_sources = self._data.get("input_sources", {})
        remote_inputs = latest.get("inputs", {})
        remote_sources = latest.get("input_sources", {})
        missing = object()

        def signature(inputs, sources, name):
            value = inputs.get(name, missing)
            return type(value), value, sources.get(name, missing)

        fields = set(base_inputs) | set(local_inputs) | set(base_sources) | set(local_sources)
        changed = sorted(name for name in fields
                         if signature(base_inputs, base_sources, name)
                         != signature(local_inputs, local_sources, name))
        conflicts = [
            name for name in changed
            if signature(remote_inputs, remote_sources, name)
            not in (signature(base_inputs, base_sources, name),
                    signature(local_inputs, local_sources, name))
        ]
        local_review = self._data.get("hoa_review")
        base_review = self._base_data.get("hoa_review")
        remote_review = latest.get("hoa_review")
        review_changed = not _same_json(local_review, base_review)
        if review_changed and not _same_json(remote_review, base_review) and not _same_json(remote_review, local_review):
            conflicts.append("hoa_review")
        if conflicts and not overwrite_conflicts:
            raise ConflictingFieldsError(conflicts)
        merged = deepcopy(latest)
        if review_changed:
            merged["hoa_review"] = deepcopy(local_review)
        merged.setdefault("form", self.context.form)
        for name in changed:
            for container in ("inputs", "input_sources"):
                original = self._data.get(container, {})
                if name in original:
                    merged.setdefault(container, {})[name] = deepcopy(original[name])
                elif container in merged:
                    merged[container].pop(name, None)
        base_history = self._base_data.get("_source_overrides", [])
        local_history = self._data.get("_source_overrides", [])[len(base_history):]
        for record in local_history:
            history = merged.setdefault("_source_overrides", [])
            if record not in history:
                history.append(deepcopy(record))
        for name in conflicts:
            if name in remote_inputs or name in remote_sources:
                merged.setdefault("_source_overrides", []).append({
                    "field": name,
                    "previous_value": deepcopy(remote_inputs.get(name)),
                    "previous_source": deepcopy(remote_sources.get(name)),
                    "replacement_kind": "confirmed conflict resolution",
                    "changed_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                })
        merged.pop("_calculation", None)
        self.revision = snapshot["revision"]
        self._base_data = latest
        self._data = merged
        self._save_error = None
        self._generation += 1
        return tuple(changed)
