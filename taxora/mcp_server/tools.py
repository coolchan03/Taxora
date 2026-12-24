"""The tools the assistant may call. Read, and stage drafts. Nothing here approves, applies, deletes or exports.

Client files are opened read-only and are never written. The only file written is the client's draft
file (taxora.draft_entries), which no calculation reads and which a named person has to approve.
"""
from __future__ import annotations

import re
import tempfile
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path

from taxora import approved_inputs as ai
from taxora import draft_entries as de
from taxora import encrypted_storage as enc
from taxora import form_screens
from taxora.mcp_server.redact import redact_text
from taxora.storage import ClientStore, StorageError
from taxora.workspace import SUPPORTED_YEAR, Workspace

REPO_ROOT = Path(__file__).resolve().parents[2]
MAX_ITEMS = 50
MAX_REASON = 300
MAX_NOTE = 1000
MAX_AMOUNT = Decimal("999999999999.99")
# Boxes that hold identifiers or bank details even when a form map treats them as something else.
_PRIVATE_CAPTION = re.compile(
    r"social security n|identification|identifying|identity|routing|account n|\bssn\b|\bein\b|\btin\b|\bpin\b|phone|"
    r"address|password|passport|birth", re.IGNORECASE)
NOTE_PREFIX = "AI assistant"


class ToolError(ValueError):
    """Refusal shown to the assistant. Nothing was written."""


def _clean(text, field, limit=MAX_REASON):
    if not isinstance(text, str) or not text.strip():
        raise ToolError(f"{field} is required.")
    text = " ".join("".join(c if c.isprintable() else " " for c in text).split())
    if len(text) > limit:
        raise ToolError(f"{field} must be at most {limit} characters.")
    return redact_text(text)


def _amount(value):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ToolError('amount must be text such as "1234.50".')
    try:
        amount = Decimal(str(value).replace(",", "").strip())
    except InvalidOperation:
        raise ToolError("amount is not a number.") from None
    if not amount.is_finite() or amount < 0 or amount > MAX_AMOUNT or amount != amount.quantize(Decimal("0.01")):
        raise ToolError("amount must be zero or more, with at most two decimals.")
    return amount.quantize(Decimal("0.01"))


def _line_key(line):
    key = str(line or "").strip().lower().replace(" ", "")
    if key not in ai.SUPPORTED_LINES:
        raise ToolError("That line cannot take a proposed value. Lines that can: " + ", ".join(sorted(ai.SUPPORTED_LINES))
                        + ". Line 24b (meals) is excluded; tell the person instead.")
    return key


def _items(items):
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_ITEMS:
        raise ToolError(f"Give between 1 and {MAX_ITEMS} items.")
    if not all(isinstance(i, dict) for i in items):
        raise ToolError("Each item must be an object.")
    return items


class Tools:
    def __init__(self, folder, *, passwords=None, references_dir=None, data_dir=None):
        self.folder = Path(folder).resolve()
        if not self.folder.is_dir():
            raise ToolError("The client folder does not exist.")
        self._passwords = {str(Path(p).resolve()): v for p, v in (passwords or {}).items()}
        self.references_dir = Path(references_dir or REPO_ROOT / "references")
        self.data_dir = Path(data_dir or REPO_ROOT / "data")
        self._index = None

    # ---- client files, read-only ----
    @contextmanager
    def _open(self, path):
        """A read-only store. An encrypted file is decrypted to a private temporary copy that is removed after."""
        if enc.is_password_encrypted(path):
            password = self._passwords.get(str(path))
            if password is None:
                raise ToolError("That client file is encrypted and was not unlocked.")
            with tempfile.TemporaryDirectory(prefix="taxora-mcp-") as tmp:
                plain = Path(tmp) / "client.taxora"
                plain.write_bytes(enc._decrypt_password(path, password))
                with ClientStore.open_readonly(plain) as store:
                    yield store
        else:
            with ClientStore.open_readonly(path) as store:
                yield store

    def _clients(self):
        rows, locked, unreadable = [], 0, 0
        for path in sorted(self.folder.glob("*.taxora")):
            path = path.resolve()
            try:
                if enc.is_password_encrypted(path) and str(path) not in self._passwords:
                    locked += 1
                    continue
                with self._open(path) as store:
                    client = store.client
                    rows.append({"path": path, "client_id": client["client_id"], "number": client["client_number"],
                                 "name": client["display_name"], "entity": client["entity_type"],
                                 "years": store.list_years()})
            except (StorageError, enc.EncryptedStorageError, OSError, ValueError):
                unreadable += 1
        return rows, locked, unreadable

    def _client(self, number):
        if not isinstance(number, str) or not number.strip():
            raise ToolError("client_number is required.")
        rows, locked, _ = self._clients()
        found = [r for r in rows if r["number"].casefold() == number.strip().casefold()]
        if len(found) != 1:
            extra = (f" {locked} encrypted client file(s) are locked; only the person can unlock them, when starting "
                     "the server." if locked else "")
            raise ToolError("No single readable client has that number." + extra)
        return found[0]

    def _draft_store(self, client):
        return de.DraftStore(self.folder / de.DRAFT_DIR_NAME, f"{client['client_id']}-{SUPPORTED_YEAR}")

    @contextmanager
    def _workspace(self, client):
        """The client's saved 2025 entries, without any way to write them."""
        with self._open(client["path"]) as store:
            ws = Workspace(self.folder, template_dir=self.folder / "Form Library")
            ws.store = store
            ws._load_year(SUPPORTED_YEAR)
            try:
                yield ws
            finally:
                ws.store = None

    # ---- tools ----
    def list_clients(self):
        rows, locked, unreadable = self._clients()
        return {"clients": [{"client_number": r["number"], "name": r["name"], "entity": r["entity"], "years": r["years"],
                             "accepts_proposals": r["entity"] in ai.LINES_BY_ENTITY} for r in rows],
                "locked_encrypted_files": locked, "unreadable_files": unreadable}

    def get_return(self, client_number):
        client = self._client(client_number)
        forms, withheld = {}, 0
        with self._workspace(client) as ws:
            private = set()
            for form, values in ws._draft["screens"].items():
                try:
                    fields = {f.name: f for s in form_screens.sections_for(form) for f in s.fields}
                except ValueError:
                    withheld += len(values)
                    continue
                shown = []
                for name, text in values.items():
                    field = fields.get(name)
                    # Only amounts and check boxes leave the computer's Taxora files: names, addresses, SSNs and
                    # account numbers are text boxes.
                    if field is None or field.kind == "text" or _PRIVATE_CAPTION.search(field.caption):
                        private.add((form, name))
                        withheld += 1
                        continue
                    shown.append({"line": field.line, "caption": field.caption, "value": text})
                if shown:
                    forms[form] = shown
            diagnostics = []
            try:
                for d in ws.diagnostics():
                    hidden = d.target is not None and (d.target.screen, d.target.field) in private
                    diagnostics.append({"severity": d.severity, "form": d.form, "line": d.line,
                                        "message": "Problem in a private box (details withheld)." if hidden else d.message,
                                        "fix": "Check the box in Taxora." if hidden else d.fix})
            except ValueError:
                diagnostics.append({"severity": "warning", "form": "", "line": "",
                                    "message": "Diagnostics could not be computed here.", "fix": "Open the return in Taxora."})
        return {"client_number": client["number"], "tax_year": SUPPORTED_YEAR, "entity": client["entity"],
                "forms": forms, "withheld_private_boxes": withheld, "diagnostics": diagnostics,
                "note": "Saved values only. Diagnostics cover entry problems, not the whole return."}

    def list_drafts(self, client_number):
        client = self._client(client_number)
        store = self._draft_store(client)
        out = []
        for status, entries in (("draft", store.drafts()), ("approved", store.finalized()), ("rejected", store.rejected())):
            for e in entries:
                row = {"entry_id": e.entry_id, "status": status, "line": e.line_key, "value": e.value,
                       "source": e.form, "warnings": list(e.flags)}
                if e.form == de.ASSISTANT_FORM:  # document text can hold identifiers, so only the assistant's own notes go back
                    row["note"] = e.matched_text
                out.append(row)
        return {"client_number": client["number"], "entries": out}

    def _stage(self, client_number, proposals):
        """proposals: [(line_key, Decimal, reason text)]."""
        client = self._client(client_number)
        allowed = ai.LINES_BY_ENTITY.get(client["entity"])
        if allowed is None:
            raise ToolError(f"Proposals can only be staged for a {SUPPORTED_YEAR} Form "
                            f"{', '.join(ai.LINES_BY_ENTITY)} client; this one is {client['entity']}.")
        wrong = sorted(key for key, _amount_, _reason in proposals if key not in allowed)
        if wrong:
            raise ToolError(f"{', '.join(wrong)} is not on a Form {client['entity']} return. Lines that can: "
                            + ", ".join(sorted(allowed)))
        items = []
        with self._workspace(client) as ws:
            for line_key, amount, reason in proposals:
                form, name = ai.field_for(line_key)
                current = ws.values(form).get(name)
                kind = "proposal"
                held = ""
                if current is not None and ai._number(current) != amount:
                    kind, held = "correction", f" (return holds {redact_text(current)} now)"
                items.append({"line_key": line_key, "value": f"{amount:.2f}",
                              "note": f"{NOTE_PREFIX} {kind}{held}. Reason: {reason}"})
        result = de.stage_assistant(self._draft_store(client), items)
        return {"client_number": client["number"],
                "staged": [{"entry_id": e.entry_id, "line": e.line_key, "value": e.value, "note": e.matched_text}
                           for e in result.written],
                "skipped": list(result.skipped_unmapped), "replaced_earlier_assistant_drafts": result.replaced,
                "note": "Drafts only. Nothing is on the return. The person must approve them in Taxora (Approvals, Ctrl+8)."}

    def propose_line_values(self, client_number, items):
        proposals = {}
        for item in _items(items):
            key = _line_key(item.get("line"))
            if key in proposals:
                raise ToolError(f"{key} is listed twice.")
            proposals[key] = (key, _amount(item.get("amount")), _clean(item.get("reason"), "reason"))
        return self._stage(client_number, list(proposals.values()))

    def propose_categorizations(self, client_number, items):
        """Bookkeeping items assigned to Schedule C or business-return lines; each line's draft is its items' total."""
        grouped = {}
        for item in _items(items):
            key = _line_key(item.get("line"))
            if not key.startswith(("1040sc:", "1065:", "1120:", "1120s:")):
                raise ToolError("Categorizations go to Schedule C (1040sc:...), 1065:, 1120: or 1120s: lines.")
            label = _clean(item.get("item"), "item", 80)
            grouped.setdefault(key, []).append(
                (label, _amount(item.get("amount")), _clean(item.get("reason"), "reason")))
        proposals = []
        for key, rows in grouped.items():
            reason = "; ".join(f"{label} {amount:.2f}: {why}" for label, amount, why in rows)
            if len(reason) > MAX_NOTE:
                raise ToolError(f"The items and reasons for {key} are too long ({MAX_NOTE} characters in all); shorten them.")
            proposals.append((key, sum(amount for _l, amount, _w in rows), reason))
        return self._stage(client_number, proposals)

    def search_official_sources(self, question):
        from taxora.tax_assistant.answer import Assistant
        from taxora.tax_assistant.corpus import build_corpus
        from taxora.tax_assistant.retrieval import Index
        question = _clean(question, "question", 500)
        if self._index is None:
            self._index = Index(build_corpus(self.references_dir, self.data_dir).chunks)
        result = Assistant(self._index).answer(question)  # no model: retrieval only
        return {"status": "no_hit" if result.status == "no_hit" else "passages", "text": result.text,
                "citations": [c.render() for c in result.citations], "indexed_passages": len(self._index)}


def _object(properties, required):
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


_CLIENT = {"type": "string", "description": "Client number from list_clients."}
_LINE = {"type": "string", "description": "Return line key such as 1040:1a, 1040sc:18, 1040sa:11, 1065:14, 1120:13 or 1120s:8."}
_AMOUNT = {"type": "string", "description": "Amount, zero or more, two decimals at most."}
_REASON = {"type": "string", "description": "Why; shown to the person who approves. No SSNs."}

# (name, description, input schema, writes drafts)
DEFINITIONS = (
    ("list_clients", "List clients: number, name, entity type, years.", _object({}, []), False),
    ("get_return", "Saved 2025 amounts and check boxes of a client's return, and entry diagnostics.",
     _object({"client_number": _CLIENT}, ["client_number"]), False),
    ("list_drafts", "Draft, approved and rejected entries for a client.",
     _object({"client_number": _CLIENT}, ["client_number"]), False),
    ("propose_line_values", "Propose values or corrections as DRAFTS for the person to approve. The amount is the full "
     "amount for the line, not an adjustment.",
     _object({"client_number": _CLIENT, "items": {"type": "array", "maxItems": MAX_ITEMS, "items": _object(
         {"line": _LINE, "amount": _AMOUNT, "reason": _REASON}, ["line", "amount", "reason"])}},
         ["client_number", "items"]), True),
    ("propose_categorizations", "Assign bookkeeping items to Schedule C, 1065, 1120 or 1120-S lines as DRAFTS. Send every item of a line in one "
     "call: the draft is the line's total and replaces the earlier assistant draft for it.",
     _object({"client_number": _CLIENT, "items": {"type": "array", "maxItems": MAX_ITEMS, "items": _object(
         {"item": {"type": "string", "description": "Account or transaction name."}, "amount": _AMOUNT,
          "line": _LINE, "reason": _REASON}, ["item", "amount", "line", "reason"])}}, ["client_number", "items"]), True),
    ("search_official_sources", "Search indexed official IRS and state sources; returns cited passages only.",
     _object({"question": {"type": "string"}}, ["question"]), False),
)
