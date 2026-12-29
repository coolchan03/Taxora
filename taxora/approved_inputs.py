"""Move approved values (never drafts) into a client's saved return inputs.

The saved inputs are the workspace draft's entry-screen values, {"screens": {form: {field: text}}}.
This module writes only the lines in LINES_BY_ENTITY, for a 2025 Form 1040, 1065, 1120 or 1120-S client,
from entries a named reviewer finalized. Only entry lines are listed: no total or computed line. Each written box records its source entries under
draft["approved_inputs"], saved in the same transaction as the value.

Rules:
* A line's value is the sum of its approved entries, so two W-2s add up.
* Applying twice changes nothing.
* A box that holds a value this module did not put there (or that was edited or cleared since) is
  never overwritten unless overwrite=True.
* Equal amounts on one line (the same form imported or scanned twice) and a line fed by both a
  document and the books are refused unless allow_possible_duplicates=True.
* Any refusal writes nothing.
Nothing is computed: totals such as line 1z or 9 are still the preparer's or the calculators' work.
"""
from __future__ import annotations
from taxora.diagnostics import DiagnosticError

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

from taxora import draft_entries as de
from taxora import form_screens, print_from_calc
from taxora.document_intake.pipeline import TARGET_LINES

PROVENANCE_KEY = "approved_inputs"
TAX_YEAR = 2025

# Schedule C fields of an Aera proposal that are the same printed line. Line 24b (meals) is left out:
# the books hold the full cost and the line takes only the deductible part.
AERA_SCHEDULE_C_LINES = {
    "gross_receipts": "1040sc:1", "returns": "1040sc:2", "cogs": "1040sc:4", "other_income": "1040sc:6",
    **{f"line_{n}": f"1040sc:{n}" for n in (
        "8", "9", "10", "11", "14", "15", "16a", "16b", "17", "18", "19", "20a", "20b", "21", "22",
        "23", "24a", "25", "26")},
}


def _keys(form, numbers):
    return frozenset(f"{form}:{n}" for n in numbers.split())


# Amount entry lines of the 2025 forms that have an entry screen. Totals and computed lines are left out.
LINES_BY_ENTITY = {
    "1040": (frozenset(f"{f}:{n}" for f, n in TARGET_LINES.values()) | frozenset(AERA_SCHEDULE_C_LINES.values())
             | _keys("1040", "1a 1b 1c 1d 1e 1f 1g 1h 1i 2a 2b 3a 3b 4a 4b 5a 5b 6a 25a 25b 25c 26")
             | _keys("1040s1", "1 2a 7 11 18 19a 21")
             | _keys("1040sa", "1 5a 5b 5c 8a 8b 8c 11 12")),
    "1065": _keys("1065", "4 5 7 9 10 11 12 13 14 15 16a 16b 17 18 19 20 21"),
    "1120": _keys("1120", "1a 1b 2 5 6 7 8 10 12 13 14 15 16 17 18 19 20 22 23 24 25 26"),
    "1120-S": _keys("1120s", "2 5 7 8 9 10 11 12 13 14 15 16 17 18 19 20"),
}
SUPPORTED_LINES = frozenset().union(*LINES_BY_ENTITY.values())


class ApplyError(DiagnosticError):
    """Refusal: nothing was written."""
    default_form = 'Approved inputs'
    default_fix = 'Apply approved values only to the matching client, year and form named in the message.'


@dataclass(frozen=True)
class ApplyResult:
    written: tuple[str, ...]      # "1040:1a = 100.00"
    cleared: tuple[str, ...]      # lines emptied because every approval behind them was revoked
    unchanged: tuple[str, ...]
    skipped: tuple[str, ...]      # approved entries or lines that did not reach the return, and why
    revision: int


def store_for(ws) -> de.DraftStore:
    """The draft file for the workspace's open client and year."""
    client = ws._need_store().client
    return de.DraftStore(Path(ws.folder) / de.DRAFT_DIR_NAME, f"{client['client_id']}-{ws.year}")


def require_supported_client(ws) -> None:
    client = ws._need_store().client
    if client["entity_type"] not in LINES_BY_ENTITY or ws.year != TAX_YEAR:
        raise ApplyError(f"Approved values go into a {TAX_YEAR} Form {', '.join(LINES_BY_ENTITY)} return only; this "
                         f"client is {client['entity_type']} for {ws.year}.")


def field_for(line_key: str) -> tuple[str, str]:
    form, line = line_key.split(":", 1)
    # Business forms take page 1; a later page can repeat the same line number (Schedule B, K).
    want = 1 if form in ("1065", "1120", "1120s") else None
    page = print_from_calc._page_of(form, line, want) if line_key in SUPPORTED_LINES else None
    if page is None:
        raise ApplyError(f"{line_key} is not a line approved values can go into.")
    return form, form_screens.field_name(form, page, line)


def _number(text):
    try:
        return Decimal(str(text).replace(",", "").strip())
    except InvalidOperation:
        return None


def _approved_by_line(entries, allowed=SUPPORTED_LINES):
    """{line_key: [entry, ...]} and the skip reasons. For Aera, only the latest approved export counts per line."""
    lines, skipped, seen = {}, [], set()
    latest_books = {e.line_key: e.source_document_id for e in entries if e.form == de.AERA_FORM}
    for e in entries:
        if e.status != de.FINAL or e.reviewer == de.NO_REVIEWER or e.entry_id in seen:
            continue
        seen.add(e.entry_id)
        value = _number(e.value)
        if e.line_key not in SUPPORTED_LINES:
            skipped.append(f"{e.entry_id}: {e.line_key} is not a line approved values can go into")
        elif e.line_key not in allowed:
            skipped.append(f"{e.entry_id}: {e.line_key} is not a line of this return")
        elif "tax_year_mismatch" in e.flags:
            skipped.append(f"{e.entry_id}: the document is for another tax year")
        elif value is None or not value.is_finite() or value < 0 or value != value.quantize(Decimal("0.01")):
            skipped.append(f"{e.entry_id}: {e.value} is not a non-negative amount in cents")
        elif e.form == de.AERA_FORM and e.source_document_id != latest_books[e.line_key]:
            skipped.append(f"{e.entry_id}: replaced by a later approved export")
        else:
            lines.setdefault(e.line_key, []).append(e)
    return lines, skipped


def apply(ws, *, overwrite: bool = False, allow_possible_duplicates: bool = False) -> ApplyResult:
    """Put every approved value on the client's return inputs and save once. See the module rules."""
    require_supported_client(ws)
    if ws.dirty:
        raise ApplyError("Save the client's other changes first.")
    allowed = LINES_BY_ENTITY[ws.store.client["entity_type"]]
    lines, skipped = _approved_by_line(store_for(ws).finalized(), allowed)
    provenance = dict(ws._draft.get(PROVENANCE_KEY, {}))
    writes, clears, unchanged, conflicts, records = [], [], [], [], {}

    for line_key, entries in sorted(lines.items()):
        form, name = field_for(line_key)
        total = f"{sum(Decimal(e.value) for e in entries):.2f}"
        ids = sorted(e.entry_id for e in entries)
        record = {"line": line_key, "value": total, "entries": [
            {"entry_id": e.entry_id, "value": e.value, "form": e.form, "box": e.box, "page": e.page,
             "source_document_id": e.source_document_id, "reviewer": e.reviewer}
            for e in sorted(entries, key=lambda e: e.entry_id)]}
        prior = provenance.get(name)
        existing = ws.values(form).get(name)
        ours = prior is not None and existing is not None and _number(existing) == _number(prior["value"])
        same_sources = prior is not None and sorted(x["entry_id"] for x in prior["entries"]) == ids
        if existing is not None and _number(existing) == Decimal(total):
            unchanged.append(f"{line_key} = {total}")
            if not same_sources:
                records[name] = record
            if same_sources or ours:
                continue
        elif not (ours or (existing is None and prior is None) or overwrite):
            held = "was cleared since it was filled" if existing is None else f"holds {existing}"
            conflicts.append(f"{line_key} {held}; approved total is {total}")
            continue
        if not allow_possible_duplicates:
            if len({Decimal(e.value) for e in entries}) != len(entries):
                conflicts.append(f"{line_key} has two approved entries with the same amount (same document twice?)")
                continue
            if len({e.form == de.AERA_FORM for e in entries}) > 1:
                conflicts.append(f"{line_key} is fed by both a tax document and the books (counted twice?)")
                continue
        if existing is None or _number(existing) != Decimal(total):
            writes.append((form, name, line_key, total))
            records[name] = record

    for name, prior in sorted(provenance.items()):
        if prior["line"] in lines:
            continue
        form = prior["line"].split(":", 1)[0]
        existing = ws.values(form).get(name)
        if existing is None:
            records[name] = None
        elif _number(existing) == _number(prior["value"]) or overwrite:
            clears.append((form, name, prior["line"]))
            records[name] = None
        else:
            conflicts.append(f"{prior['line']} was edited to {existing} after its approval was withdrawn")

    if conflicts:
        raise ApplyError("Nothing was written. " + "; ".join(conflicts) +
                         ". Check the return, then repeat with the overwrite or duplicate flag if it is right.")
    if not records and not writes:
        return ApplyResult((), (), tuple(unchanged), tuple(skipped), ws._revision)

    try:
        for form, name, _line, total in writes:
            ws.set_value(form, name, total)
        for form, name, _line in clears:
            ws.set_value(form, name, "")
        for name, record in records.items():
            if record is None:
                provenance.pop(name, None)
            else:
                provenance[name] = record
        ws._draft[PROVENANCE_KEY] = provenance
        ws.dirty = True
        revision = ws.save()
    except BaseException:
        ws._load_year(ws.year)  # drop the unsaved changes; the stored file is unchanged
        raise
    written = tuple(f"{line} = {total}" for _f, _n, line, total in writes)
    cleared = tuple(line for _f, _n, line in clears)
    if written or cleared:
        reviewers = sorted({x["reviewer"] for r in records.values() if r for x in r["entries"]})
        ws.store.record_audit(", ".join(reviewers) or ws.preparer or "unknown", "approved-values",
                              "; ".join(written + tuple(f"{c} cleared" for c in cleared)))
    return ApplyResult(written, cleared, tuple(unchanged), tuple(skipped), revision)
