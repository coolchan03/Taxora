"""Adapter that lets the active desktop workspace open one schema-v2 return instance (BUG-020).

`taxora.return_store.ReturnStore` keeps independent return instances in a synthetic-only,
unencrypted SQLite file. The active workspace and its screens use a small part of the v1
`ClientStore` interface: client metadata, one draft per tax year, revision history, restore
and audit. `ReturnStoreClient` maps those calls to `ReturnStore` for the selected return; it
does not change the v2 schema and never writes outside the v2 file.

Limits: v2 files are synthetic development data only and are not encrypted. Opening a v2 file
never changes a v1 client file; `Workspace.migrate_to_v2` makes a separate, verified copy.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from . import storage as v1
from .diagnostics import refuse
from .return_store import InvalidStoreError, ReturnStore, ReturnVersionConflict

FORM = "Client file"


def is_v2_file(path) -> bool:
    """True when the file is a Taxora SQLite file at schema version 2. It does not validate the file."""
    path = Path(path)
    if not path.is_file():
        return False
    try:
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2.0)
    except sqlite3.Error:
        return False
    try:
        application = db.execute("PRAGMA application_id").fetchone()[0]
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if application != v1.APPLICATION_ID or version != 2:
            return False
        row = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='return_instances'").fetchone()
        return row is not None
    except sqlite3.Error:
        return False
    finally:
        db.close()


def _return_summary(item):
    return {
        "return_id": item["return_id"],
        "tax_year": item["identity"]["tax_year"],
        "revision": item["revision"],
        "saved_at": item["saved_at"],
        "filing_kind": item["identity"].get("filing_kind"),
        "primary_form": item["identity"].get("primary_form"),
    }


def v2_summary(path) -> tuple[dict, list[dict]]:
    """Client metadata and return summaries of a validated v2 file."""
    with ReturnStore(path) as store:
        client = dict(store.client)
        returns = [_return_summary(item) for item in store.list_returns()]
    return client, returns


def open_v2_client(path, *, year: int, return_id: str | None = None) -> "ReturnStoreClient":
    """Open a v2 file and select the return for the workspace tax year.

    With one return for that year it is selected. With more than one, `return_id` is required.
    """
    store = ReturnStore(path)
    try:
        rows = store.list_returns()
        chosen = None
        if return_id is not None:
            chosen = next((item for item in rows if item["return_id"] == return_id), None)
            if chosen is None:
                raise refuse(FORM, "Return", f"Return {return_id} is not in this version 2 file.",
                             "Choose a return id that this version 2 file lists.")
            if chosen["identity"]["tax_year"] != year:
                raise refuse(FORM, "Tax year",
                             f"Return {return_id} is for tax year {chosen['identity']['tax_year']}; "
                             f"this app shows tax year {year}.",
                             f"Open a tax year {year} return.")
        else:
            for_year = [item for item in rows if item["identity"]["tax_year"] == year]
            if len(for_year) == 1:
                chosen = for_year[0]
            elif not for_year:
                years = ", ".join(sorted({str(item["identity"]["tax_year"]) for item in rows})) or "none"
                raise refuse(FORM, "Tax year",
                             f"This version 2 file has no tax year {year} return (it has: {years}).",
                             f"Open a version 2 file with a tax year {year} return.")
            else:
                raise refuse(FORM, "Return",
                             f"This version 2 file has {len(for_year)} tax year {year} returns; "
                             "choose which return to open.",
                             "Pass return_id with one of this file's return ids.")
        return ReturnStoreClient(store, chosen["return_id"])
    except BaseException:
        store.close()
        raise


def _snapshot(item) -> dict:
    return {
        "tax_year": item["identity"]["tax_year"],
        "revision": item["revision"],
        "data": item["data"],
        "digest": item["digest"],
        "saved_at": item["saved_at"],
    }


class ReturnStoreClient:
    """v1-style facade over one ReturnStore return instance for the active workspace."""

    storage = "v2"

    def __init__(self, store: ReturnStore, return_id: str):
        self._store = store
        self.path = store.path
        self.return_id = return_id
        self._actions: dict[int, str] = {}
        self._audit: list[dict] = []

    @property
    def client(self) -> dict:
        return dict(self._store.client)

    def returns(self) -> list[dict]:
        return [_return_summary(item) for item in self._store.list_returns()]

    def get_draft(self, tax_year: int):
        item = self._store.get_return(self.return_id)
        if item is None or item["identity"]["tax_year"] != tax_year:
            return None
        return _snapshot(item)

    def list_years(self) -> list[int]:
        item = self._store.get_return(self.return_id)
        return [item["identity"]["tax_year"]] if item is not None else []

    def _save(self, tax_year: int, data: dict, expected_revision: int, action: str) -> dict:
        item = self._store.get_return(self.return_id)
        if item is None or item["identity"]["tax_year"] != tax_year:
            raise refuse(FORM, "Tax year",
                         f"This return is not a tax year {tax_year} return.",
                         f"Use the tax year of the open return.")
        try:
            saved = self._store.save_return(self.return_id, data, expected_revision=expected_revision)
        except ReturnVersionConflict as exc:
            raise v1.VersionConflict(tax_year, expected_revision, exc.actual_revision) from None
        self._actions[saved["revision"]] = action
        return _snapshot(saved)

    def save_draft(self, tax_year: int, data: dict, *, expected_revision: int, actor=None) -> dict:
        return self._save(tax_year, data, expected_revision, "save_draft")

    def autosave_draft(self, tax_year: int, data: dict, *, expected_revision: int, actor=None) -> dict:
        return self._save(tax_year, data, expected_revision, "autosave_draft")

    def get_revision(self, tax_year: int, revision: int) -> dict:
        if type(revision) is not int or revision < 1:
            raise refuse(FORM, "Revision", "Revision numbers start at one.",
                         "Choose a revision number from the revision list.")
        item = self._store.get_return(self.return_id, revision)
        if item is None or item["identity"]["tax_year"] != tax_year:
            raise refuse(FORM, "Revision", f"Tax year {tax_year} has no revision {revision}.",
                         "Choose a revision number from the revision list.")
        return _snapshot(item)

    def revision_history(self, tax_year: int) -> list[dict]:
        rows = []
        for item in self._store.history(self.return_id):
            if item["identity"]["tax_year"] != tax_year:
                continue
            rows.append({
                "tax_year": tax_year,
                "revision": item["revision"],
                "digest": item["digest"],
                "saved_at": item["saved_at"],
                "action": self._actions.get(
                    item["revision"], "created" if item["revision"] == 1 else "saved"),
            })
        return rows

    def restore_revision(self, tax_year: int, revision: int, *, expected_revision: int, actor=None) -> dict:
        old = self.get_revision(tax_year, revision)
        return self._save(tax_year, old["data"], expected_revision, "restore_revision")

    def audit_entries(self) -> list[dict]:
        actor = self.client.get("preparer") or "unknown"
        rows = []
        for item in self._store.history(self.return_id):
            action = self._actions.get(
                item["revision"], "created" if item["revision"] == 1 else "saved")
            rows.append({
                "sequence": item["revision"],
                "at": item["saved_at"],
                "actor": actor,
                "action": action,
                "detail": f"return {self.return_id[:8]} revision {item['revision']} "
                          f"digest {item['digest'][:12]}",
            })
        base = max((row["sequence"] for row in rows), default=0)
        for index, entry in enumerate(self._audit, 1):
            rows.append({**entry, "sequence": base + index})
        return rows

    def record_audit(self, actor: str, action: str, detail: str = "") -> dict:
        """Keep a session audit entry. Schema v2 has no audit table; saved versions are the durable history."""
        if not actor or not str(actor).strip() or not action or not str(action).strip():
            raise refuse(FORM, "Audit", "Audit entries need an actor and an action.",
                         "Give the preparer name and the action.")
        entry = {"at": v1._now(), "actor": str(actor), "action": str(action), "detail": str(detail)}
        self._audit.append(entry)
        return {"sequence": len(self._audit), "entry_hash": ""}

    def update_client(self, **changes):
        raise refuse(FORM, "Client details",
                     "Client details in a version 2 file cannot be changed in this app.",
                     "Change client details in a version 1 client before making a version 2 copy.")

    def backup(self, destination) -> Path:
        return self._store.backup(destination)

    def close(self) -> None:
        self._store.close()


__all__ = [
    "InvalidStoreError", "ReturnStoreClient", "is_v2_file", "open_v2_client", "v2_summary",
]
