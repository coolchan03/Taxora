"""Diagnostics panel: a compact ttk table that jumps to the input that fixes a diagnostic.

Ordering and target resolution live in taxora/diagnostics_panel_model.py. This widget only
shows rows and forwards activation (Enter or double click) to the navigation callable the
caller provides, so it does not depend on the navigation module.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
import tkinter as tk
from tkinter import ttk

from taxora import diagnostics_panel_model as model
from taxora.ui_theme import column_width, empty_note

COLUMNS = ("severity", "form", "line", "message")
HEADINGS = {"severity": "Severity", "form": "Form", "line": "Line", "message": "Message"}
WIDTHS = {"severity": 90, "form": 160, "line": 60, "message": 520}


class DiagnosticsPanel(ttk.Frame):
    def __init__(self, master, navigate: Callable[[str, str], object], diagnostics: Iterable = ()):
        super().__init__(master)
        self._navigate = navigate
        self._rows: list = []
        self.tree = ttk.Treeview(self, columns=COLUMNS, show="headings", selectmode="browse")
        for column in COLUMNS:
            self.tree.heading(column, text=HEADINGS[column], anchor="w")
            self.tree.column(column, width=column_width(self, WIDTHS[column]), anchor="w", stretch=column == "message")
        scroll = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.tree.bind("<Return>", self._on_activate_key)
        self.tree.bind("<Double-1>", self._on_double_click)
        if diagnostics:
            self.set_diagnostics(diagnostics)

    def set_diagnostics(self, diagnostics: Iterable) -> None:
        self._rows = model.sort_diagnostics(list(diagnostics))
        self.tree.delete(*self.tree.get_children())
        for index, d in enumerate(self._rows):
            self.tree.insert("", "end", iid=str(index), values=(d.severity, d.form, d.line, d.message))
        empty_note(self.tree, "No entry problems found.")

    def activate_row(self, iid: str):
        """Open the target of one row. Returns the resolved target."""
        return model.activate(self._rows, int(iid), self._navigate)

    def activate_selected(self):
        selection = self.tree.selection()
        if not selection:
            return None
        return self.activate_row(selection[0])

    def _on_activate_key(self, _event):
        self.activate_selected()
        return "break"

    def _on_double_click(self, event):
        iid = self.tree.identify_row(event.y)
        if iid:
            self.tree.selection_set(iid)
            self.activate_row(iid)
        return "break"
