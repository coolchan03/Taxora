"""Headless client list model: lists client identities, sorts and filters them.

Pure data logic with no Tk dependency. Records are plain dicts with
``client_number``, ``display_name`` and ``client_code`` keys (plus any extra
keys, such as ``path``, which are passed through unchanged).
"""
from __future__ import annotations

from pathlib import Path
import re

from .storage import ClientStore
from .diagnostics import refuse

SORTABLE_COLUMNS = ("client_number", "display_name")
_DIGITS = re.compile(r"(\d+)")


def natural_key(text: str) -> tuple:
    """Key that orders embedded digit runs by numeric value.

    "C-9" sorts before "C-10"; "007" and "7" compare equal, so a stable sort
    keeps their input order. Text runs compare case-insensitively.
    """
    key = []
    for part in _DIGITS.split(str(text)):
        if not part:
            continue
        if part.isdigit():
            key.append((0, int(part), ""))
        else:
            key.append((1, 0, part.casefold()))
    return tuple(key)


def sort_clients(records, column: str, *, descending: bool = False) -> list:
    """Return a new list sorted by ``column``; ties keep input order."""
    if column not in SORTABLE_COLUMNS:
        raise refuse('Client List', 'n/a', f"Cannot sort clients by {column!r}.", f"Cannot sort clients by {column!r}.")
    return sorted(records, key=lambda r: natural_key(r[column]), reverse=descending)


def filter_clients(records, query: str) -> list:
    """Return records whose display name contains ``query`` (case-insensitive)."""
    needle = str(query).strip().casefold()
    if not needle:
        return list(records)
    return [r for r in records if needle in str(r["display_name"]).casefold()]


def load_clients(paths) -> list[dict]:
    """Read the client identity from each ``.taxora`` store, in the order given."""
    records = []
    for path in paths:
        with ClientStore(Path(path)) as store:
            identity = dict(store.client)
        identity["path"] = str(path)
        records.append(identity)
    return records


class ClientListModel:
    """Holds client records together with the current sort and filter state."""

    def __init__(self, records):
        self._records = [dict(r) for r in records]
        self.sort_column = "client_number"
        self.descending = False
        self.query = ""

    def set_sort(self, column: str) -> None:
        """Choose a column; choosing the active column again reverses direction."""
        if column not in SORTABLE_COLUMNS:
            raise refuse('Client List', 'n/a', f"Cannot sort clients by {column!r}.", f"Cannot sort clients by {column!r}.")
        if column == self.sort_column:
            self.descending = not self.descending
        else:
            self.sort_column = column
            self.descending = False

    def set_filter(self, text: str) -> None:
        self.query = text

    def rows(self) -> list[dict]:
        visible = filter_clients(self._records, self.query)
        return sort_clients(visible, self.sort_column, descending=self.descending)
