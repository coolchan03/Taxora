"""Form 6765 Section G entry: business components (pages 3-4) and lines 42-48.

A view over taxora.form6765_section_g through Workspace.set_section_g; nothing is computed here.
Keyboard: Enter adds or updates the component, Delete removes the selected one, Ctrl+S saves, Esc cancels.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from taxora import form6765_section_g as sg

TEXT_FIELDS = (("name", "49(c) Name"), ("ein", "49(a) EIN"), ("pba", "49(b) Activity code"))
AMOUNT_FIELDS = (("wages_research", "50 Wages, research"), ("wages_supervision", "51 Wages, supervision"),
                 ("wages_support", "52 Wages, support"), ("supplies", "54 Supplies"),
                 ("computers", "55 Computer rental"))
PAYEE_FIELDS = (("other", "56 Contract: other (65%)"), ("consortium", "56 Contract: consortium (75%)"),
                ("energy", "56 Contract: energy (100%)"))
COLUMNS = (("name", "Component", 220), ("type", "Type", 90), ("wages", "Wages", 100), ("other", "Other QREs", 100))
NONE = "(not software)"


class SectionGDialog:
    def __init__(self, parent, workspace, on_saved, *, palette=None):
        self.ws, self.on_saved = workspace, on_saved
        data = workspace.section_g_inputs()
        self.components = [dict(c) for c in data.get("components", [])]
        self.win = win = tk.Toplevel(parent)
        win.title("Form 6765 Section G - business components")
        win.transient(parent)
        if palette is not None:
            win.configure(background=palette.background)
        panel = ttk.Frame(win, padding=10)
        panel.pack(fill=tk.BOTH, expand=True)
        self.tree = ttk.Treeview(panel, columns=[c for c, _t, _w in COLUMNS], show="headings", height=7,
                                 selectmode="browse")
        for column, title, width in COLUMNS:
            self.tree.heading(column, text=title)
            self.tree.column(column, width=width, anchor="w" if column in ("name", "type") else "e")
        self.tree.grid(row=0, column=0, columnspan=4, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self.load_selected())
        self.tree.bind("<Delete>", lambda _e: self.remove())
        self.vars = {k: tk.StringVar() for k, _l in TEXT_FIELDS + AMOUNT_FIELDS + PAYEE_FIELDS}
        self.vars["type"], self.vars["software"] = tk.StringVar(value=sg.TYPES[0]), tk.StringVar(value=NONE)
        rows = [(k, label, None) for k, label in TEXT_FIELDS]
        rows += [("type", "49(d) Type", sg.TYPES), ("software", "49(e) Software type", (NONE,) + sg.SOFTWARE)]
        rows += [(k, label, None) for k, label in AMOUNT_FIELDS + PAYEE_FIELDS]
        self.first = None
        half = (len(rows) + 1) // 2
        for index, (key, label, choices) in enumerate(rows):
            column = 0 if index < half else 2
            row = 1 + (index if index < half else index - half)
            ttk.Label(panel, text=label).grid(row=row, column=column, sticky="w", padx=(0, 6), pady=2)
            if choices:
                widget = ttk.Combobox(panel, textvariable=self.vars[key], values=choices, state="readonly", width=22)
            else:
                widget = ttk.Entry(panel, textvariable=self.vars[key], width=25)
                widget.bind("<Return>", lambda _e: self.add())
                self.first = self.first or widget
            widget.grid(row=row, column=column + 1, sticky="w", padx=(0, 12), pady=2)
        row = half + 1
        self.net = tk.BooleanVar(value=False)
        ttk.Checkbutton(panel, variable=self.net,
                        text="Column 55 is already reduced by amounts received for the use of similar property").grid(
            row=row, column=0, columnspan=4, sticky="w")
        ttk.Button(panel, text="Add / update component  (Enter)", command=self.add).grid(row=row + 1, column=0,
                                                                                       columnspan=2, sticky="w", pady=4)
        ttk.Button(panel, text="Remove selected  (Delete)", command=self.remove).grid(row=row + 1, column=2,
                                                                                    columnspan=2, sticky="w", pady=4)
        ttk.Separator(panel).grid(row=row + 2, column=0, columnspan=4, sticky="ew", pady=4)
        self.basic = tk.StringVar(value=data.get("basic_research_payments", "0"))
        self.base = tk.StringVar(value=data.get("base_period_amount", "0"))
        for offset, (label, var) in enumerate((("Basic research payments", self.basic),
                                               ("Base period amount", self.base))):
            ttk.Label(panel, text=label).grid(row=row + 3, column=offset * 2, sticky="w")
            ttk.Entry(panel, textvariable=var, width=25).grid(row=row + 3, column=offset * 2 + 1, sticky="w")
        self.reviewed = tk.BooleanVar(value=False)   # asked again on every save
        ttk.Checkbutton(panel, text="I have reviewed these components", variable=self.reviewed).grid(
            row=row + 4, column=0, columnspan=4, sticky="w", pady=4)
        self.message = ttk.Label(panel, text="", wraplength=640, justify="left")
        self.message.grid(row=row + 5, column=0, columnspan=4, sticky="w")
        buttons = ttk.Frame(panel)
        buttons.grid(row=row + 6, column=0, columnspan=4, sticky="e", pady=(6, 0))
        ttk.Button(buttons, text="Cancel  (Esc)", command=win.destroy).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(buttons, text="Save  (Ctrl+S)", style="Primary.TButton", command=self.save).pack(side=tk.RIGHT)
        ttk.Button(buttons, text="Remove all Section G", command=self.clear).pack(side=tk.RIGHT, padx=6)
        win.bind("<Escape>", lambda _e: win.destroy())
        win.bind("<Control-s>", lambda _e: self.save())
        self._render()
        try:
            win.grab_set()
        except tk.TclError:
            pass
        self.first.focus_set()

    def _render(self):
        self.tree.delete(*self.tree.get_children())
        for index, c in enumerate(self.components):
            wages = ", ".join(str(c.get(k)) for k, _l in AMOUNT_FIELDS[:3] if c.get(k))
            other = ", ".join([str(c.get(k)) for k, _l in AMOUNT_FIELDS[3:] if c.get(k)] +
                              [str(x.get("amount")) for x in c.get("contract", [])])
            self.tree.insert("", "end", iid=str(index), values=(c.get("name", ""), c.get("type", ""), wages, other))

    def load_selected(self):
        selection = self.tree.selection()
        if not selection:
            return
        c = self.components[int(selection[0])]
        for key, _label in TEXT_FIELDS + AMOUNT_FIELDS:
            self.vars[key].set(c.get(key, ""))
        self.vars["type"].set(c.get("type", sg.TYPES[0]))
        self.vars["software"].set(c.get("software") or NONE)
        for payee, _label in PAYEE_FIELDS:
            self.vars[payee].set(next((x["amount"] for x in c.get("contract", []) if x.get("payee") == payee), ""))
        self.net.set(c.get("computers_net_confirmed") is True)

    def add(self):
        c = {k: self.vars[k].get().strip() for k, _l in TEXT_FIELDS + AMOUNT_FIELDS}
        c = {k: v for k, v in c.items() if v}
        if not c.get("name"):
            self.message.configure(text="Enter the component name (column 49(c)).")
            return "break"
        c["type"] = self.vars["type"].get()
        if self.vars["software"].get() != NONE:
            c["software"] = self.vars["software"].get()
        c["contract"] = [{"payee": p, "amount": self.vars[p].get().strip()} for p, _l in PAYEE_FIELDS
                         if self.vars[p].get().strip()]
        c["computers_net_confirmed"] = bool(self.net.get())
        same = [i for i, old in enumerate(self.components) if old.get("name", "").casefold() == c["name"].casefold()]
        if same:
            self.components[same[0]] = c
        else:
            self.components.append(c)
        for key, var in self.vars.items():
            var.set(sg.TYPES[0] if key == "type" else NONE if key == "software" else "")
        self.net.set(False)
        self.reviewed.set(False)
        self.message.configure(text=f"{len(self.components)} component(s). Not saved yet.")
        self._render()
        self.first.focus_set()
        return "break"

    def remove(self):
        selection = self.tree.selection()
        if selection:
            del self.components[int(selection[0])]
            self.reviewed.set(False)
            self._render()
        return "break"

    def save(self):
        inputs = {"components": self.components, "basic_research_payments": self.basic.get().strip() or "0",
                  "base_period_amount": self.base.get().strip() or "0", "reviewed": bool(self.reviewed.get())}
        try:
            result = self.ws.set_section_g(inputs)
        except ValueError as exc:
            self.message.configure(text=str(exc))
            return "break"
        self.win.destroy()
        self.on_saved(result)
        return "break"

    def clear(self):
        self.ws.set_section_g(None)
        self.win.destroy()
        self.on_saved(None)
