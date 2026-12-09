"""Basic entry screen for the individual Form 1040 draft.

The user types printed Form 1040 line amounts. Blank entries are left out, never zeroed.
The DRAFT text comes from taxora.draft_print.render_draft; this module adds no calculations.
Refusals from the print modules are shown as the error text.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from taxora import draft_print, form1040_chain, form1040_print
from taxora.diagnostics import DiagnosticError, make

BANNER_LINES = (draft_print.BANNER,)


def collect_values(entries):
    """Map entry text by line id to the supplied values; blank entries are omitted."""
    out = {}
    for line, text in entries.items():
        raw = (text or "").strip()
        if raw:
            out[line] = raw
    return out


CHAIN_OUTPUT = ("9", "11a", "14", "15", "18", "21", "22", "24", "32", "33", "34", "37")


class DraftEntryError(DiagnosticError):
    """Structured refusal for invalid draft Form 1040 entry data."""

    def __init__(self, message, line="entry"):
        super().__init__(make("blocker", "Form 1040", line, str(message),
                              "Correct the draft entry and recalculate."))


# --- Schedule C, dependents, and storage -----------------------------------------------
from taxora import schedule_c as _schedule_c
from taxora import storage as _storage

SCHEDULE_C_FIELDS = (
    ("schc_gross", "Schedule C line 1 gross receipts"),
    ("schc_returns", "Schedule C line 2 returns and allowances"),
    ("schc_cogs", "Schedule C line 4 cost of goods sold"),
    ("schc_other_exp", "Schedule C line 27a other expenses (total)"),
    ("schc_office", "Schedule C line 30 home office"),
)
DEPENDENT_FIELDS = (
    ("dep_children", "Qualifying children under 17 (count, for Schedule 8812)"),
    ("dep_other", "Other dependents (count, for Schedule 8812)"),
)
SCHEDULE_C_KEYS = tuple(k for k, _ in SCHEDULE_C_FIELDS)


def _schedule_c_profit(values):
    """Schedule C line 31 from the typed amounts; every field is required once any is entered."""
    missing = [label for key, label in SCHEDULE_C_FIELDS if key not in values]
    if missing:
        raise DraftEntryError(f"Schedule C needs every line; missing: {missing[0]}.")
    result = _schedule_c.schedule_c(
        gross_receipts=values["schc_gross"], returns=values["schc_returns"],
        other_income="0", cogs=values["schc_cogs"], expenses={},
        line27a=values["schc_other_exp"], other_expenses=[],
        home_office=values["schc_office"])
    return result["line31"]


def build_values(entries):
    values = collect_values(entries)
    schc_used = any(key in values for key in SCHEDULE_C_KEYS)
    chain_entries = {k: v for k, v in values.items() if k not in SCHEDULE_C_KEYS and not k.startswith("dep_")}
    if schc_used:
        if "8" in chain_entries:
            raise DraftEntryError("Form 1040 line 8 comes from Schedule C here; leave line 8 blank.")
        chain_entries["8"] = _schedule_c_profit(values)
    for line in CHAIN_OUTPUT:
        if line in values:
            raise DraftEntryError(f"Line {line} is computed from the other lines; leave it blank.")
    inputs = {k: v for k, v in chain_entries.items() if k in form1040_chain.INPUTS}
    computed = form1040_chain.chain(inputs)
    printed = {k: v for k, v in chain_entries.items() if k not in ("dep_children", "dep_other")}
    return {**printed, **computed}


def draft_text(entries):
    return draft_print.render_draft(build_values(entries))


def save_entries(path, tax_year, entries):
    """Save the entries as the next revision of the tax year in a synthetic .taxora file."""
    import os
    if not os.path.exists(path):
        _storage.ClientStore.create(path, client_number="SYN-0001", client_code="SYN",
                                    display_name="Synthetic sample", entity_type="individual").close()
    with _storage.ClientStore(path) as store:
        current = store.get_draft(tax_year)
        revision = current["revision"] if current else 0
        snap = store.save_draft(tax_year, dict(entries), expected_revision=revision)
    return snap["revision"]


def open_entries(path, tax_year):
    with _storage.ClientStore(path) as store:
        snap = store.get_draft(tax_year)
    return None if snap is None else snap["data"]


class DraftScreen(ttk.Frame):
    """Entry fields for the Form 1040 lines, Schedule C and dependents, with DRAFT view and save/open."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._vars = {}
        self.error = ttk.Label(self, text="")
        self.error.grid(row=0, column=0, columnspan=2, sticky="w", padx=8, pady=4)
        form = ttk.LabelFrame(self, text="Entries - leave blank to omit")
        form.grid(row=1, column=0, sticky="nsw", padx=8, pady=4)
        fields = [(line, caption) for line, caption in form1040_print.LINE_CAPTIONS]
        fields += list(SCHEDULE_C_FIELDS) + list(DEPENDENT_FIELDS)
        for i, (key, caption) in enumerate(fields):
            ttk.Label(form, text=f"{key}  {caption[:48]}").grid(row=i, column=0, sticky="w", padx=4)
            var = tk.StringVar()
            self._vars[key] = var
            ttk.Entry(form, textvariable=var, width=14).grid(row=i, column=1, padx=4, pady=1)
        ttk.Button(self, text="Show DRAFT", command=self.show).grid(row=2, column=0, sticky="w", padx=8)
        self.path_var = tk.StringVar()
        self.tax_year_var = tk.StringVar(value="2025")
        ttk.Entry(self, textvariable=self.path_var, width=48).grid(row=3, column=0, sticky="w", padx=8)
        ttk.Entry(self, textvariable=self.tax_year_var, width=8).grid(row=4, column=0, sticky="w", padx=8)
        ttk.Button(self, text="Save", command=self.save).grid(row=5, column=0, sticky="w", padx=8, pady=2)
        ttk.Button(self, text="Open", command=self.open).grid(row=6, column=0, sticky="w", padx=8, pady=2)
        self.output = tk.Text(self, width=96, height=40, wrap="none")
        self.output.grid(row=1, column=1, rowspan=6, sticky="nsew", padx=8, pady=4)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

    def entries(self):
        return {key: var.get() for key, var in self._vars.items()}

    def _set_entries(self, data):
        for key, var in self._vars.items():
            var.set(str(data.get(key, "")))

    def show(self):
        try:
            text = draft_text(self.entries())
        except (ValueError, form1040_print.UnknownLineError) as exc:
            self.error.configure(text=f"Not printed: {exc}")
            return None
        self.error.configure(text="DRAFT - not for filing")
        self.output.delete("1.0", tk.END)
        self.output.insert("1.0", text)
        return text

    def save(self):
        try:
            rev = save_entries(self.path_var.get(), int(self.tax_year_var.get()), self.entries())
        except (ValueError, OSError, _storage.StorageError) as exc:
            self.error.configure(text=f"Not saved: {exc}")
            return None
        self.error.configure(text=f"Saved revision {rev}")
        return rev

    def open(self):
        try:
            data = open_entries(self.path_var.get(), int(self.tax_year_var.get()))
        except (ValueError, OSError, _storage.StorageError) as exc:
            self.error.configure(text=f"Not opened: {exc}")
            return None
        if data is None:
            self.error.configure(text="No saved return for that year")
            return None
        self._set_entries(data)
        self.error.configure(text="Opened saved return")
        return data
