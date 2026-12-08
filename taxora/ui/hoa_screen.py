"""Tk screen for the HOA user flow (Form 1120-H, item 3.9).

Renders taxora.hoa_screen.build_view with ttk. Keyboard-first: Enter in the amount field
adds the item, Delete removes the selected item, F5 re-checks. No network access.
Light and dark themes come from taxora.ui_theme.apply_theme.
"""
import tkinter as tk
from tkinter import ttk

from taxora.diagnostics import DiagnosticError
from taxora.hoa_income_classification import IncomeItem
from taxora.hoa_screen import (ASSOCIATION_TYPES, CATEGORY_CHOICES, CATEGORY_LABELS,
                               build_view, reviewed_return_inputs)
from taxora.ui_theme import apply_theme


class HoaScreen(ttk.Frame):
    def __init__(self, master, mode="Light", accent="Green", on_save=None,
                 on_apply=None, initial_record=None):
        super().__init__(master, padding=8)
        if on_save is not None and not callable(on_save):
            raise TypeError("on_save must be callable")
        if on_apply is not None and not callable(on_apply):
            raise TypeError("on_apply must be callable")
        self.on_save = on_save
        self.on_apply = on_apply
        self.items: list[IncomeItem] = []
        self.view = None
        self._label_to_key = {label: key for key, label, _ in CATEGORY_CHOICES}
        self._build()
        self._load_record(initial_record)
        self._refresh()
        if mode:
            try:
                apply_theme(master, mode=mode, accent=accent)
            except tk.TclError:
                pass

    # ----- layout -----
    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        head = ttk.Frame(self)
        head.grid(row=0, column=0, sticky="ew")
        ttk.Label(head, text="Form 1120-H  Items B and C").pack(side="left")
        self.status_var = tk.StringVar()
        ttk.Label(head, textvariable=self.status_var, font=("", 10, "bold")).pack(side="right")
        if self.on_save is not None:
            ttk.Button(head, text="Save review", command=self.save_review).pack(side="right", padx=(0, 8))
        if self.on_apply is not None:
            ttk.Button(head, text="Apply mapped inputs", command=self.apply_inputs).pack(
                side="right", padx=(0, 8))

        entry = ttk.LabelFrame(self, text="Income item (Alt+I to focus)", padding=4)
        entry.grid(row=1, column=0, sticky="ew", pady=4)
        self.label_var = tk.StringVar()
        self.category_var = tk.StringVar(value=CATEGORY_CHOICES[0][1])
        self.amount_var = tk.StringVar()
        ttk.Label(entry, text="Label").grid(row=0, column=0, sticky="w")
        self.label_entry = ttk.Entry(entry, textvariable=self.label_var, width=28)
        self.label_entry.grid(row=1, column=0, padx=(0, 6))
        ttk.Label(entry, text="Category").grid(row=0, column=1, sticky="w")
        self.category_box = ttk.Combobox(entry, textvariable=self.category_var, width=30,
                                         values=[label for _, label, _ in CATEGORY_CHOICES], state="readonly")
        self.category_box.grid(row=1, column=1, padx=(0, 6))
        ttk.Label(entry, text="Amount").grid(row=0, column=2, sticky="w")
        self.amount_entry = ttk.Entry(entry, textvariable=self.amount_var, width=14)
        self.amount_entry.grid(row=1, column=2, padx=(0, 6))
        self.amount_entry.bind("<Return>", lambda _e: self.add_item())
        ttk.Button(entry, text="Add item (Enter)", command=self.add_item).grid(row=1, column=3)

        ttk.Label(entry, text="Association type").grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.assoc_var = tk.StringVar(value="residential")
        ttk.Combobox(entry, textvariable=self.assoc_var, values=list(ASSOCIATION_TYPES),
                     state="readonly", width=14).grid(row=3, column=0, sticky="w")
        ttk.Label(entry, text="Total expenditures").grid(row=2, column=1, sticky="w", pady=(6, 0))
        self.expend_var = tk.StringVar()
        ttk.Entry(entry, textvariable=self.expend_var, width=14).grid(row=3, column=1, sticky="w")
        ttk.Label(entry, text="Qualifying expenditures").grid(row=2, column=2, sticky="w", pady=(6, 0))
        self.qualifying_var = tk.StringVar()
        ttk.Entry(entry, textvariable=self.qualifying_var, width=14).grid(row=3, column=2, sticky="w")
        ttk.Button(entry, text="Check (F5)", command=self._refresh).grid(row=3, column=3)

        body = ttk.Panedwindow(self, orient="vertical")
        body.grid(row=3, column=0, sticky="nsew")

        top = ttk.Frame(body)
        self.items_tree = ttk.Treeview(top, columns=("label", "category", "exempt", "amount"),
                                       show="headings", height=5, selectmode="browse")
        for col, text, width, anchor in (("label", "Label", 200, "w"), ("category", "Category", 220, "w"),
                                         ("exempt", "Exempt", 70, "center"), ("amount", "Amount", 110, "e")):
            self.items_tree.heading(col, text=text, anchor=anchor)
            self.items_tree.column(col, width=width, anchor=anchor, stretch=col == "label")
        self.items_tree.pack(fill="both", expand=True)
        self.items_tree.bind("<Delete>", lambda _e: self.remove_selected())
        self.items_tree.bind("<BackSpace>", lambda _e: self.remove_selected())
        body.add(top, weight=1)

        middle = ttk.Frame(body)
        self.tests_tree = ttk.Treeview(middle, columns=("test", "result", "ratio", "detail"),
                                       show="headings", height=3, selectmode="browse")
        for col, text, width, anchor in (("test", "Test", 180, "w"), ("result", "Result", 110, "w"),
                                         ("ratio", "Ratio", 80, "e"), ("detail", "Detail", 420, "w")):
            self.tests_tree.heading(col, text=text, anchor=anchor)
            self.tests_tree.column(col, width=width, anchor=anchor, stretch=col == "detail")
        self.tests_tree.pack(fill="both", expand=True)
        body.add(middle, weight=1)

        bottom = ttk.Frame(body)
        self.diag_tree = ttk.Treeview(bottom, columns=("sev", "where", "message", "fix"),
                                      show="headings", height=5, selectmode="browse")
        for col, text, width, anchor in (("sev", "Severity", 90, "w"), ("where", "Form / line", 160, "w"),
                                         ("message", "Error", 320, "w"), ("fix", "Fix", 360, "w")):
            self.diag_tree.heading(col, text=text, anchor=anchor)
            self.diag_tree.column(col, width=width, anchor=anchor, stretch=col in ("message", "fix"))
        self.diag_tree.pack(fill="both", expand=True)
        body.add(bottom, weight=1)

        self.bind_all("<F5>", lambda _e: self._refresh())
        self.bind_all("<Alt-i>", lambda _e: self.label_entry.focus_set())
        self.label_entry.focus_set()

    # ----- actions -----
    def _load_record(self, record):
        if type(record) is not dict:
            return
        association_type = record.get("association_type")
        if association_type in ASSOCIATION_TYPES:
            self.assoc_var.set(association_type)
        items = record.get("items")
        if type(items) is list:
            loaded = []
            for item in items:
                if type(item) is dict and all(type(item.get(key)) is str for key in ("label", "category", "amount")):
                    loaded.append(IncomeItem(item["label"], item["category"], item["amount"]))
            self.items = loaded
        for field, variable in (("expenditures", self.expend_var),
                                ("qualifying_expenditures", self.qualifying_var)):
            if type(record.get(field)) is str:
                variable.set(record[field])

    def add_item(self):
        label = self.label_var.get().strip() or f"Item {len(self.items) + 1}"
        key = self._label_to_key.get(self.category_var.get(), "")
        amount = self.amount_var.get().strip()
        self.items.append(IncomeItem(label=label, category=key, amount=amount))
        self.label_var.set("")
        self.amount_var.set("")
        self.label_entry.focus_set()
        self._refresh()

    def remove_selected(self):
        selection = self.items_tree.selection()
        if not selection:
            return
        index = self.items_tree.index(selection[0])
        del self.items[index]
        self._refresh()

    def _refresh(self):
        self.view = build_view(self.assoc_var.get(), self.items,
                               self.expend_var.get().strip() or None,
                               self.qualifying_var.get().strip() or None)
        self._render(self.view)

    def save_review(self):
        if self.on_save is None or self.view is None or self.view.status == "blocked":
            return False
        record = {
            "association_type": self.assoc_var.get(),
            "items": [{"label": item.label, "category": item.category, "amount": item.amount}
                      for item in self.items],
            "expenditures": self.expend_var.get().strip(),
            "qualifying_expenditures": self.qualifying_var.get().strip(),
            "status": self.view.status,
            "reviewed_return_inputs": reviewed_return_inputs(self.assoc_var.get(), self.items),
        }
        self.on_save(record)
        self.status_var.set("Saved review (screen only)")
        return True

    def apply_inputs(self):
        if self.on_apply is None or self.view is None or self.view.status == "blocked":
            return False
        mapped = reviewed_return_inputs(self.assoc_var.get(), self.items)
        self.on_apply(mapped["inputs"])
        self.status_var.set("Applied mapped inputs; review saved separately")
        return True

    # ----- rendering -----
    def _render(self, view):
        status = {"qualifies": "Qualifies (screen only)", "does_not_qualify": "Does not qualify",
                  "blocked": "Blocked: fix errors"}[view.status]
        self.status_var.set(status)

        self.items_tree.delete(*self.items_tree.get_children())
        # income_rows follow the entered items one-to-one when classification ran; otherwise exempt is blank
        rows = view.income_rows if len(view.income_rows) == len(self.items) else None
        for idx, item in enumerate(self.items):
            exempt = "" if rows is None else ("Yes" if rows[idx].exempt else "No")
            self.items_tree.insert("", "end", iid=str(idx),
                                   values=(item.label, CATEGORY_LABELS.get(item.category, item.category),
                                           exempt, item.amount))

        self.tests_tree.delete(*self.tests_tree.get_children())
        for test in view.tests:
            result = "Not evaluated" if test.met is None else ("Met" if test.met else "Not met")
            self.tests_tree.insert("", "end", values=(test.name, result, test.ratio, test.detail))

        self.diag_tree.delete(*self.diag_tree.get_children())
        for diag in view.diagnostics:
            self.diag_tree.insert("", "end", values=(diag.severity, f"{diag.form} line {diag.line}",
                                                     diag.message, diag.fix))
