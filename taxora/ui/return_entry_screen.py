"""Tk view for the generic verified return-entry screen model."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..return_entry_screen import build_entry_screen
from ..ui_theme import palette


class ReturnEntryScreen(ttk.Frame):
    def __init__(self, master, *, tax_year, sections, values=None, **kwargs):
        super().__init__(master, **kwargs)
        self.tax_year = tax_year
        self.sections = tuple(sections)
        self._vars = {}
        self._entries = {}
        self._order = []
        self._guidance = ()
        self.model = None
        self._palette = palette("Light")
        self.summary = ttk.Label(self, text="")
        self.summary.grid(row=0, column=0, sticky="w", padx=8, pady=(8, 4))
        self._build_form(values or {})
        self._build_guidance()
        self.columnconfigure(0, weight=1)
        self.refresh()

    def _build_form(self, values):
        for row, section in enumerate(self.sections, start=1):
            frame = ttk.LabelFrame(self, text=section.title)
            frame.grid(row=row, column=0, sticky="ew", padx=8, pady=4)
            for index, field in enumerate(section.fields, start=1):
                ttk.Label(frame, text=f"{field.caption} ({field.form} line {field.line})").grid(
                    row=index, column=0, sticky="w", padx=4, pady=2)
                var = tk.StringVar(value=str(values.get(field.name, "") or ""))
                self._vars[field.name] = var
                if field.kind == "choice":
                    entry = ttk.Combobox(frame, textvariable=var, values=field.choices,
                                         state="readonly", width=18)
                else:
                    entry = ttk.Entry(frame, textvariable=var, width=20)
                entry.grid(row=index, column=1, sticky="w", padx=4, pady=2)
                self._entries[field.name] = entry
                self._order.append(field.name)
                entry.bind("<Return>", lambda _event, name=field.name: self._advance(name))
                entry.bind("<Control-r>", lambda _event: self.refresh())
            frame.columnconfigure(1, weight=1)

    def _build_guidance(self):
        frame = ttk.LabelFrame(self, text="Errors and guidance (Enter or double-click to focus)")
        frame.grid(row=len(self.sections) + 1, column=0, sticky="nsew", padx=8, pady=(4, 8))
        self.guidance_list = tk.Listbox(frame, height=7, exportselection=False, activestyle="dotbox")
        self.guidance_list.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        frame.columnconfigure(0, weight=1)
        self.guidance_list.bind("<Return>", lambda _event: self._go_to_selected())
        self.guidance_list.bind("<Double-Button-1>", lambda _event: self._go_to_selected())

    def values(self):
        return {name: value.get() for name, value in self._vars.items()}

    def refresh(self):
        self.model = build_entry_screen(self.values(), tax_year=self.tax_year, sections=self.sections)
        self._guidance = self.model.diagnostics
        blockers = len(self._guidance)
        self.summary.configure(text=(f"Tax year {self.tax_year}: ready for review"
                                     if self.model.ready else f"Tax year {self.tax_year}: {blockers} blocker(s)"))
        self.guidance_list.delete(0, tk.END)
        for index, diagnostic in enumerate(self._guidance):
            self.guidance_list.insert(tk.END, f"[{diagnostic.severity}] {diagnostic.form} line {diagnostic.line}: {diagnostic.message} Fix: {diagnostic.fix}")
            self.guidance_list.itemconfigure(index, foreground=self._palette.danger)
        if self.model.focus:
            self.focus_field(self.model.focus)
        return self.model

    def focus_field(self, name):
        entry = self._entries.get(name)
        if entry is not None:
            entry.focus_set()
            entry.icursor("end")

    def target_for(self, index):
        return self._guidance[index].field if 0 <= index < len(self._guidance) else None

    def _go_to_selected(self):
        selected = self.guidance_list.curselection()
        if selected:
            self.focus_field(self.target_for(selected[0]))
        return "break"

    def _advance(self, name):
        index = self._order.index(name)
        self.focus_field(self._order[(index + 1) % len(self._order)])
        return "break"
