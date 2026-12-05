"""Tk view for the personal return screen. Renders personal_return_screen.ScreenModel.

Keyboard-first: Enter moves to the next field, Ctrl+R re-runs the checks, and
Enter or double-click on a guidance row jumps to the field that fixes it.
All decisions come from the view model; this file only lays them out.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .personal_return_screen import DEFAULT_CHECKS, FIELDS, SECTIONS, build_screen
from .ui_theme import palette

_PALETTE = palette("Light")

STATUS_TEXT = {"ok": "OK", "warning": "Review", "blocked": "Blocked"}
FIELD_TEXT = {"missing": "Missing", "invalid": "Invalid", "warning": "Review", "empty": "", "ok": ""}


class PersonalReturnScreen(ttk.Frame):
    def __init__(self, master, values=None, checks=DEFAULT_CHECKS, **kwargs):
        super().__init__(master, **kwargs)
        self._checks = tuple(checks)
        self._vars = {}
        self._entries = {}
        self._field_status = {}
        self._section_status = {}
        self._order = []
        self._guidance = ()
        self.model = None
        self.summary = ttk.Label(self, text="")
        self.summary.grid(row=0, column=0, sticky="w", padx=8, pady=(8, 4))
        self._build_form(values or {})
        self._build_guidance()
        self.columnconfigure(1, weight=1)
        self.refresh()

    # ----- layout -----
    def _build_form(self, values):
        row = 1
        for spec in SECTIONS:
            frame = ttk.LabelFrame(self, text=spec.title)
            frame.grid(row=row, column=0, sticky="ew", padx=8, pady=4)
            status = ttk.Label(frame, text="")
            status.grid(row=0, column=2, sticky="e", padx=4)
            self._section_status[spec.key] = status
            for i, f in enumerate(spec.fields, start=1):
                ttk.Label(frame, text=f"{f.label} ({f.form} line {f.line})").grid(
                    row=i, column=0, sticky="w", padx=4, pady=2)
                var = tk.StringVar(value=str(values.get(f.name, "") or ""))
                self._vars[f.name] = var
                if f.kind == "choice":
                    entry = ttk.Combobox(frame, textvariable=var, values=f.choices,
                                         state="readonly", width=16)
                else:
                    entry = ttk.Entry(frame, textvariable=var, width=18)
                entry.grid(row=i, column=1, sticky="w", padx=4, pady=2)
                state = ttk.Label(frame, text="")
                state.grid(row=i, column=2, sticky="e", padx=4)
                self._field_status[f.name] = state
                self._entries[f.name] = entry
                self._order.append(f.name)
                self._bind_keys(entry, f.name)
            frame.columnconfigure(1, weight=1)
            row += 1

    def _build_guidance(self):
        frame = ttk.LabelFrame(self, text="Errors and guidance (Enter or double-click to go to the field)")
        frame.grid(row=len(SECTIONS) + 1, column=0, sticky="nsew", padx=8, pady=(4, 8))
        self.guidance_list = tk.Listbox(frame, height=7, exportselection=False, activestyle="dotbox")
        self.guidance_list.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        frame.columnconfigure(0, weight=1)
        self.guidance_list.bind("<Return>", lambda e: self._go_to_selected())
        self.guidance_list.bind("<Double-Button-1>", lambda e: self._go_to_selected())
        self.guidance_list.bind("<Control-r>", lambda e: self.refresh())

    def _bind_keys(self, entry, name):
        entry.bind("<Return>", lambda e, n=name: self._advance(n))
        entry.bind("<Control-r>", lambda e: self.refresh())

    # ----- behavior -----
    def values(self):
        return {name: var.get() for name, var in self._vars.items()}

    def refresh(self):
        """Gather the current inputs, run the checks, and render the result."""
        self.model = build_screen(self.values(), checks=self._checks)
        self._render(self.model)
        return self.model

    def target_for(self, index):
        """Field name that fixes guidance row `index`, or None."""
        if 0 <= index < len(self._guidance):
            return self._guidance[index].field
        return None

    def focus_field(self, name):
        entry = self._entries.get(name)
        if entry is not None:
            entry.focus_set()
            entry.icursor("end")

    def _advance(self, name):
        index = self._order.index(name)
        nxt = self._order[(index + 1) % len(self._order)]
        self.focus_field(nxt)
        return "break"

    def _go_to_selected(self):
        sel = self.guidance_list.curselection()
        if sel:
            name = self.target_for(sel[0])
            if name:
                self.focus_field(name)
        return "break"

    def _render(self, model):
        blockers = sum(1 for g in model.guidance if g.severity == "blocker")
        warnings = sum(1 for g in model.guidance if g.severity == "warning")
        if model.ready:
            self.summary.configure(text=f"Tax year {model.tax_year}: ready for review"
                                        + (f" ({warnings} warning(s))" if warnings else ""))
        else:
            self.summary.configure(text=f"Tax year {model.tax_year}: {blockers} blocker(s), "
                                        f"{warnings} warning(s)")
        for section in model.sections:
            self._section_status[section.key].configure(text=STATUS_TEXT[section.status])
            for field in section.fields:
                self._field_status[field.name].configure(text=FIELD_TEXT.get(field.status, ""))
        self._guidance = model.guidance
        self.guidance_list.delete(0, tk.END)
        colours = {"blocker": _PALETTE.danger, "warning": _PALETTE.warning}
        for i, g in enumerate(model.guidance):
            self.guidance_list.insert(tk.END, f"[{g.severity}] {g.form} line {g.line}: {g.message} Fix: {g.fix}")
            self.guidance_list.itemconfigure(i, foreground=colours.get(g.severity, _PALETTE.text))
        if model.focus:
            self.focus_field(model.focus)
