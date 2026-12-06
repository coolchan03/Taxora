"""Basic entry screen for the individual Form 1040 draft.

The user types printed Form 1040 line amounts. Blank entries are left out, never zeroed.
The DRAFT text comes from taxora.draft_print.render_draft; this module adds no calculations.
Refusals from the print modules are shown as the error text.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from taxora import draft_print, form1040_chain, form1040_print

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


class DraftEntryError(ValueError):
    pass


def build_values(entries):
    """Entries plus the chain-computed lines. Chain inputs must be entered (zero explicitly)."""
    values = collect_values(entries)
    for line in CHAIN_OUTPUT:
        if line in values:
            raise DraftEntryError(f"Line {line} is computed from the other lines; leave it blank.")
    inputs = {k: v for k, v in values.items() if k in form1040_chain.INPUTS}
    computed = form1040_chain.chain(inputs)
    return {**values, **computed}


def draft_text(entries):
    """Return the DRAFT print text for the entries, or raise the print module's refusal."""
    return draft_print.render_draft(build_values(entries))


class DraftScreen(ttk.Frame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._vars = {}
        self.error = ttk.Label(self, text="")
        self.error.grid(row=0, column=0, columnspan=2, sticky="w", padx=8, pady=4)
        form = ttk.LabelFrame(self, text="Form 1040 (2025) lines - leave blank to omit")
        form.grid(row=1, column=0, sticky="nsw", padx=8, pady=4)
        for i, (line, caption) in enumerate(form1040_print.LINE_CAPTIONS):
            ttk.Label(form, text=f"{line}  {caption[:48]}").grid(row=i, column=0, sticky="w", padx=4)
            var = tk.StringVar()
            self._vars[line] = var
            ttk.Entry(form, textvariable=var, width=14).grid(row=i, column=1, padx=4, pady=1)
        ttk.Button(self, text="Show DRAFT", command=self.show).grid(row=2, column=0, sticky="w", padx=8)
        self.output = tk.Text(self, width=96, height=40, wrap="none")
        self.output.grid(row=1, column=1, sticky="nsew", padx=8, pady=4)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

    def entries(self):
        return {line: var.get() for line, var in self._vars.items()}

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
