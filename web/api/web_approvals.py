"""Read a tax document and approve its values, in the web and Android app.

The same draft store and apply rules as the desktop (taxora.draft_entries, taxora.approved_inputs). The
desktop keeps the draft file beside the client files; here nothing unencrypted is kept, so the draft file is
held inside the encrypted client file between calls.
"""
from __future__ import annotations

import json
from contextlib import contextmanager
from pathlib import Path

import web_clients
from taxora import approved_inputs as ai
from taxora import draft_entries as de
from taxora.approvals import import_document
from taxora.diagnostics import refuse
from taxora_web import method

KEPT = "approval_entries"


@contextmanager
def _drafts():
    """(workspace, draft store) filled from the client file; what the call changes is saved back into it."""
    web_clients._current()
    ws = web_clients.ws()
    ai.require_supported_client(ws)
    store = ai.store_for(ws)
    kept = ws._draft.get(KEPT)
    store.directory.mkdir(parents=True, exist_ok=True)
    if kept:
        store.path.write_text(json.dumps(kept), encoding="utf-8")
    else:
        store.path.unlink(missing_ok=True)
    try:
        yield ws, store
        if store.path.exists():
            data = json.loads(store.path.read_text(encoding="utf-8"))
            if data != ws._draft.get(KEPT):
                ws._draft[KEPT] = data
                ws.dirty = True
                ws.save()
    finally:
        store.path.unlink(missing_ok=True)


def _named(reviewer):
    if not str(reviewer).strip():
        raise refuse("Approvals", "Reviewer", "Type the name of the person who checked these values.",
                     "Enter a name, then approve again.")
    return reviewer.strip()


def _chosen(ids, entries):
    known = {e.entry_id: e for e in entries}
    if type(ids) is not list or not ids or any(i not in known for i in ids):
        raise refuse("Approvals", "Selection", "Choose values from the list.", "Select at least one value.")
    return [known[i] for i in ids]


def _result(result):
    return {"written": list(result.written), "cleared": list(result.cleared), "skipped": list(result.skipped)}


@method
def approvals_list():
    with _drafts() as (_ws, store):
        entries = store.drafts() + store.finalized()
    return {"entries": [{"id": e.entry_id, "line": e.line_key, "value": e.value,
                         "status": "Draft" if e.status == de.DRAFT else "Approved",
                         "source": f"{e.form} {e.box}" + (f", page {e.page}" if e.page else ""),
                         "text": e.matched_text, "flags": list(e.flags)} for e in entries]}


@method
def approvals_import(path, tins=""):
    source = Path(path)
    try:
        with _drafts() as (ws, _store):
            report, staged = import_document(ws, source, taxpayer_tins=[t for t in str(tins).split(",") if t.strip()])
    finally:
        source.unlink(missing_ok=True)          # the picked document is not kept
    problems = [i.message for i in report.issues] + [p["refusal"] for p in report.page_status if p["refusal"]]
    return {"message": f"{len(staged.written)} value(s) waiting for approval.",
            "problems": problems + list(staged.skipped_unmapped)}


@method
def approvals_approve(ids, reviewer, accept_flags=False, overwrite=False):
    with _drafts() as (ws, store):
        drafts = _chosen(ids, store.drafts())
        name = _named(reviewer)
        if not accept_flags and any(e.flags for e in drafts):
            raise refuse("Approvals", "Warnings", "A selected value carries a warning.",
                         "Check the document, tick that you have checked the warnings, and approve again.")
        de.finalize(store, reviewer=name, approvals={e.entry_id: True for e in drafts})
    # Saved first, so a refused apply leaves the approvals in place to be applied again.
    with _drafts() as (ws, _store):
        return _result(ai.apply(ws, overwrite=overwrite is True, allow_possible_duplicates=overwrite is True))


@method
def approvals_remove(ids, reviewer, overwrite=False):
    with _drafts() as (ws, store):
        chosen = _chosen(ids, store.drafts() + store.finalized())
        name = _named(reviewer)
        drafts = [e.entry_id for e in chosen if e.status == de.DRAFT]
        approved = [e.entry_id for e in chosen if e.status == de.FINAL]
        if drafts:
            de.reject(store, reviewer=name, entry_ids=drafts)
        if approved:
            de.revoke(store, reviewer=name, entry_ids=approved)
    with _drafts() as (ws, _store):
        if not approved:
            return {"written": [], "cleared": [], "skipped": []}
        return _result(ai.apply(ws, overwrite=overwrite is True, allow_possible_duplicates=overwrite is True))
