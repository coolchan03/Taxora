"""Headless autosave coordinator for a client draft.

The coordinator keeps the unsaved edit separate from the last acknowledged
revision.  It writes through ``ClientStore.autosave_draft`` with the expected
revision, so a stale save is refused and never overwrites a newer edit.  An
edit made while an autosave is in flight stays dirty after the earlier
snapshot is acknowledged.  Tk/UI wiring is intentionally outside this module.
"""

from __future__ import annotations
from taxora.diagnostics import DiagnosticError

import copy

from taxora.storage import VersionConflict

__all__ = ["AutosaveError", "AutosaveCoordinator"]


class AutosaveError(DiagnosticError):
    default_form = 'Autosave'
    default_fix = 'Supply the client store or non-empty actor named in the message, then retry.'
    pass


class AutosaveCoordinator:
    """Track dirty edits and acknowledge saved revisions for one client store."""

    def __init__(self, store, *, actor: str | None = None):
        if store is None:
            raise AutosaveError("An autosave coordinator needs a client store.")
        if actor is not None and (type(actor) is not str or not actor.strip()):
            raise AutosaveError("actor must be nonempty text when supplied.")
        self.store = store
        self.actor = actor
        self._states: dict[int, dict] = {}

    def _state(self, tax_year: int) -> dict:
        if type(tax_year) is not int:
            raise AutosaveError("tax_year must be an integer.")
        if tax_year not in self._states:
            self.load(tax_year)
        return self._states[tax_year]

    def load(self, tax_year: int) -> dict:
        """Load the stored draft as the clean baseline; returns its data."""
        if type(tax_year) is not int:
            raise AutosaveError("tax_year must be an integer.")
        draft = self.store.get_draft(tax_year)
        revision = draft["revision"] if draft is not None else 0
        data = copy.deepcopy(draft["data"]) if draft is not None else {}
        self._states[tax_year] = {
            "data": data,
            "generation": 0,
            "known_revision": revision,
            "saved_revision": revision,
            "dirty": False,
            "conflict": False,
            "last_error": None,
        }
        return copy.deepcopy(data)

    def edit(self, tax_year: int, data: dict) -> dict:
        """Record a dirty edit; later edits replace the pending snapshot."""
        if type(data) is not dict:
            raise AutosaveError("Draft data must be a dict.")
        state = self._state(tax_year)
        state["data"] = copy.deepcopy(data)
        state["generation"] += 1
        state["dirty"] = True
        state["conflict"] = False
        state["last_error"] = None
        return self.status(tax_year)

    def status(self, tax_year: int) -> dict:
        state = self._state(tax_year)
        return {
            "tax_year": tax_year,
            "dirty": state["dirty"],
            "conflict": state["conflict"],
            "known_revision": state["known_revision"],
            "saved_revision": state["saved_revision"],
            "generation": state["generation"],
            "last_error": copy.deepcopy(state["last_error"]),
        }

    def data(self, tax_year: int):
        """Return a copy of the current working data."""
        return copy.deepcopy(self._state(tax_year)["data"])

    def dirty_years(self) -> list[int]:
        return sorted(year for year, state in self._states.items() if state["dirty"])

    def flush(self, tax_year: int) -> dict:
        """Autosave the pending edit and acknowledge its revision.

        Returns a status dict with ``acknowledged_revision`` set on success.
        A stale revision raises ``VersionConflict`` and leaves the data dirty
        with ``conflict`` set.  If another edit arrives while the write runs,
        the acknowledged revision is kept but the newer edit stays dirty.
        """
        state = self._state(tax_year)
        if not state["dirty"]:
            result = self.status(tax_year)
            result["acknowledged_revision"] = state["saved_revision"]
            return result
        snapshot = copy.deepcopy(state["data"])
        generation = state["generation"]
        expected = state["known_revision"]
        kwargs = {"expected_revision": expected}
        if self.actor is not None:
            kwargs["actor"] = self.actor
        try:
            saved = self.store.autosave_draft(tax_year, snapshot, **kwargs)
        except VersionConflict as exc:
            state["conflict"] = True
            state["last_error"] = {
                "kind": "version_conflict",
                "expected_revision": exc.expected_revision,
                "actual_revision": exc.actual_revision,
            }
            raise
        except Exception as exc:
            state["last_error"] = {"kind": type(exc).__name__, "message": str(exc)}
            raise
        state["known_revision"] = saved["revision"]
        state["saved_revision"] = saved["revision"]
        state["conflict"] = False
        state["last_error"] = None
        if state["generation"] == generation:
            state["dirty"] = False
            state["data"] = snapshot
        # A newer edit arrived during the write: keep dirty and keep its data.
        result = self.status(tax_year)
        result["acknowledged_revision"] = saved["revision"]
        return result

    def flush_all(self) -> dict[int, dict]:
        """Flush every dirty year; stops at the first conflict/error."""
        results = {}
        for year in self.dirty_years():
            results[year] = self.flush(year)
        return results

    def resolve_conflict(self, tax_year: int, *, keep_mine: bool = True,
                         data: dict | None = None) -> dict:
        """Re-base after a conflict: keep the pending edit or reload the store."""
        state = self._state(tax_year)
        if not state["conflict"] and state["last_error"] is None:
            raise AutosaveError("There is no conflict to resolve for this year.")
        if data is not None and type(data) is not dict:
            raise AutosaveError("Replacement data must be a dict.")
        draft = self.store.get_draft(tax_year)
        latest_revision = draft["revision"] if draft is not None else 0
        latest_data = copy.deepcopy(draft["data"]) if draft is not None else {}
        state["known_revision"] = latest_revision
        state["conflict"] = False
        state["last_error"] = None
        if data is not None:
            state["data"] = copy.deepcopy(data)
            state["generation"] += 1
            state["dirty"] = True
        elif keep_mine:
            # Pending data stays; it can now be saved on top of latest_revision.
            state["dirty"] = True
        else:
            state["data"] = latest_data
            state["dirty"] = False
            state["saved_revision"] = latest_revision
            state["generation"] += 1
        return self.status(tax_year)

    def discard(self, tax_year: int) -> dict:
        """Drop pending edits and reload the last stored draft."""
        self.load(tax_year)
        return self.status(tax_year)
