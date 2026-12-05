"""Client list view: a ttk Treeview driven by ClientListModel (item 14.2).

Sorting: click a column heading, or use Ctrl+N (client number) / Ctrl+D (name).
Choosing the active column again reverses direction. The model holds the sort
and filter state, so the view only renders what the model reports.
"""
from __future__ import annotations

from tkinter import ttk

from ..client_list import ClientListModel

COLUMNS = (
    ("client_number", "Client no.", 110),
    ("display_name", "Name", 280),
    ("client_code", "Code", 90),
)
SORT_SHORTCUTS = {"<Control-Key-n>": "client_number", "<Control-Key-d>": "display_name"}
_ARROWS = {False: "▲", True: "▼"}


class ClientListView(ttk.Frame):
    def __init__(self, master, model: ClientListModel | None = None, **kwargs):
        super().__init__(master, padding=(12, 8), **kwargs)
        self.model = model if model is not None else ClientListModel([])
        self.filter_var_text = ""
        self.filter_entry = ttk.Entry(self)
        self.filter_entry.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.filter_entry.bind("<KeyRelease>", lambda _e: self.set_filter(self.filter_entry.get()))
        self.tree = ttk.Treeview(self, columns=[c for c, _, _ in COLUMNS], show="headings",
                                 selectmode="browse")
        for column, title, width in COLUMNS:
            self.tree.heading(column, text=title, command=lambda c=column: self.heading_clicked(c))
            self.tree.column(column, width=width, stretch=column == "display_name")
        self.tree.grid(row=1, column=0, sticky="nsew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        for sequence, column in SORT_SHORTCUTS.items():
            self.tree.bind(sequence, lambda _e, c=column: self._shortcut_sort(c))
        self.refresh()

    def heading_clicked(self, column: str) -> None:
        self.model.set_sort(column)
        self.refresh()

    def set_filter(self, text: str) -> None:
        self.model.set_filter(text)
        self.refresh()

    def _shortcut_sort(self, column: str) -> str:
        self.heading_clicked(column)
        return "break"

    def refresh(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for index, row in enumerate(self.model.rows()):
            self.tree.insert("", "end", iid=str(index),
                             values=[row[c] for c, _, _ in COLUMNS])
        for column, title, _ in COLUMNS:
            label = title
            if column == self.model.sort_column:
                label = f"{title} {_ARROWS[self.model.descending]}"
            self.tree.heading(column, text=label)
