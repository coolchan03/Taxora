"""Tk view for the generic verified return-entry screen model."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..return_entry_screen import build_entry_screen
from ..form709_entry import Form709EntryError, build_donee_entry
from ..ui_theme import palette as default_palette


class ReturnEntryScreen(ttk.Frame):
    def __init__(self, master, *, tax_year, sections, values=None, palette=None, on_change=None, **kwargs):
        super().__init__(master, **kwargs)
        self.tax_year = tax_year
        self.sections = tuple(sections)
        self._vars = {}
        self._entries = {}
        self._order = []
        self._guidance = ()
        self.model = None
        self._palette = palette or default_palette("Light")
        self._on_change = on_change
        self.summary = ttk.Label(self, text="", style="Muted.TLabel")
        self.summary.grid(row=0, column=0, sticky="w", padx=8, pady=(8, 4))
        self._build_form(values or {})
        self._build_guidance()
        self.columnconfigure(0, weight=1)
        self._apply_palette()
        for var in self._vars.values():
            var.trace_add("write", self._variable_changed)
        self.refresh()

    def _build_form(self, values):
        for row, section in enumerate(self.sections, start=1):
            frame = ttk.LabelFrame(self, text=section.title)
            frame.grid(row=row, column=0, sticky="ew", padx=8, pady=4)
            for index, field in enumerate(section.fields, start=1):
                caption = field.caption
                if field.line == "-" or caption.strip().lower().startswith(f"line {field.line}".lower()):
                    text = caption                          # the caption already names the line; do not repeat it
                else:
                    text = f"{caption} ({field.form} line {field.line})"
                ttk.Label(frame, text=text, wraplength=450, justify="left").grid(
                    row=index, column=0, sticky="w", padx=4, pady=2)
                var = tk.StringVar(value=str(values.get(field.name, "") or ""))
                self._vars[field.name] = var
                if field.kind == "choice":
                    entry = ttk.Combobox(frame, textvariable=var, values=field.choices,
                                         state="readonly", width=18)
                elif field.kind == "money":
                    entry = ttk.Entry(frame, textvariable=var, width=18, justify="right",
                                      font=("Consolas", 10))
                else:
                    entry = ttk.Entry(frame, textvariable=var, width=20, font=("Segoe UI", 10))
                entry.grid(row=index, column=1, sticky="e", padx=4, pady=2)
                self._entries[field.name] = entry
                self._order.append(field.name)
                entry.bind("<Return>", lambda _event, name=field.name: self._advance(name))
                entry.bind("<Control-r>", lambda _event: self.refresh())
            frame.columnconfigure(0, weight=1)

    def _build_guidance(self):
        frame = ttk.LabelFrame(self, text="Errors and guidance (Enter or double-click to focus)")
        frame.grid(row=len(self.sections) + 1, column=0, sticky="nsew", padx=8, pady=(4, 8))
        self.guidance_list = tk.Listbox(frame, height=6, exportselection=False, activestyle="none",
                                        font=("Consolas", 9), relief="flat", highlightthickness=1)
        self.guidance_list.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        bar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.guidance_list.yview)
        bar.grid(row=0, column=1, sticky="ns", pady=4)
        self.guidance_list.configure(yscrollcommand=bar.set)
        frame.columnconfigure(0, weight=1)
        self.guidance_list.bind("<Return>", lambda _event: self._go_to_selected())
        self.guidance_list.bind("<Double-Button-1>", lambda _event: self._go_to_selected())

    def _apply_palette(self):
        p = self._palette
        self.guidance_list.configure(background=p.surface, foreground=p.text,
                                     selectbackground=p.selection, selectforeground=p.selection_text,
                                     highlightbackground=p.border, highlightcolor=p.focus)

    def apply_palette(self, p):
        """Switch the non-ttk widgets to a new light/dark palette."""
        self._palette = p
        self._apply_palette()
        self.refresh(focus=False)

    def _variable_changed(self, *_):
        self.refresh(focus=False)
        if self._on_change is not None:
            self._on_change()

    def values(self):
        return {name: value.get() for name, value in self._vars.items()}

    def refresh(self, *, focus=True):
        self.model = build_entry_screen(self.values(), tax_year=self.tax_year, sections=self.sections)
        self._guidance = self.model.diagnostics
        blockers = len(self._guidance)
        self.summary.configure(text=(f"Tax year {self.tax_year}: ready for review · review-only, non-fileable"
                                     if self.model.ready else f"Tax year {self.tax_year}: {blockers} blocker(s) · review-only, non-fileable"))
        self.guidance_list.delete(0, tk.END)
        for index, diagnostic in enumerate(self._guidance):
            self.guidance_list.insert(tk.END, f"[{diagnostic.severity}] {diagnostic.form} line {diagnostic.line}: {diagnostic.message} Fix: {diagnostic.fix}")
            colour = {"blocker": self._palette.danger, "warning": self._palette.warning}.get(
                diagnostic.severity, self._palette.text)
            self.guidance_list.itemconfigure(index, foreground=colour)
        if focus and self.model.focus:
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
        if not self._order:
            return "break"
        index = self._order.index(name)
        self.focus_field(self._order[(index + 1) % len(self._order)])
        return "break"


class Form709DoneeScreen(ttk.Frame):
    """Reusable repeatable donee editor for the reviewed Form 709 workpaper."""

    def __init__(self, master, *, rows=None, **kwargs):
        super().__init__(master, **kwargs)
        self._rows = []
        self._entry_pairs = []
        self._body = ttk.Frame(self)
        self._body.grid(row=0, column=0, sticky="ew")
        self._body.columnconfigure(0, weight=1)
        self._body.columnconfigure(1, weight=1)
        ttk.Label(self._body, text="Donee").grid(row=0, column=0, sticky="w", padx=4)
        ttk.Label(self._body, text="Present-interest gift").grid(row=0, column=1, sticky="w", padx=4)
        self._controls = ttk.Frame(self)
        self._controls.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        ttk.Button(self._controls, text="Add donee", command=self.add_row).grid(row=0, column=0, padx=4)
        self.status = ttk.Label(self._controls, text="")
        self.status.grid(row=0, column=1, sticky="w", padx=8)
        for row in rows or ({"donee": "", "gift": ""},):
            self.add_row(row.get("donee", ""), row.get("gift", ""))
        self.refresh()

    def add_row(self, donee="", gift=""):
        row = len(self._rows) + 1
        donee_var = tk.StringVar(self, value=str(donee or ""))
        gift_var = tk.StringVar(self, value=str(gift or ""))
        donee_entry = ttk.Entry(self._body, textvariable=donee_var, width=28)
        donee_entry.grid(row=row, column=0, sticky="ew", padx=4, pady=2)
        gift_entry = ttk.Entry(self._body, textvariable=gift_var, width=20)
        gift_entry.grid(row=row, column=1, sticky="ew", padx=4, pady=2)
        donee_entry.bind("<Return>", lambda event, index=row - 1: self._focus_gift(index))
        gift_entry.bind("<Return>", lambda event, index=row - 1: self._focus_next_donee(index))
        ttk.Button(self._body, text="Remove", command=lambda: self.remove_row(donee_var, gift_var)).grid(
            row=row, column=2, padx=4, pady=2)
        donee_var.trace_add("write", lambda *_: self._changed())
        gift_var.trace_add("write", lambda *_: self._changed())
        self._rows.append((donee_var, gift_var))
        self._entry_pairs.append((donee_entry, gift_entry))
        self.refresh()
        self._notify()

    def remove_row(self, donee_var, gift_var):
        if len(self._rows) <= 1:
            return
        self._rows = [row for row in self._rows if row != (donee_var, gift_var)]
        for child in self._body.grid_slaves():
            if int(child.grid_info().get("row", 0)) > 0:
                child.destroy()
        current = [(donee.get(), gift.get()) for donee, gift in self._rows]
        self._rows = []
        self._entry_pairs = []
        for donee, gift in current:
            self.add_row(donee, gift)
        self.refresh()
        self._notify()

    def values(self):
        return [{"donee": donee.get(), "gift": gift.get()} for donee, gift in self._rows]

    def refresh(self):
        try:
            build_donee_entry(self.values())
        except Form709EntryError as exc:
            self.status.configure(text=exc.diagnostic.message)
            return False
        self.status.configure(text="Ready for Form 709 review")
        return True

    def set_enabled(self, enabled):
        state = "!disabled" if enabled else "disabled"
        for container in (self._body, self._controls):
            for child in container.winfo_children():
                if isinstance(child, (ttk.Entry, ttk.Button)):
                    child.state([state])

    def _focus_gift(self, index):
        if index < len(self._entry_pairs):
            self._entry_pairs[index][1].focus_set()
        return "break"

    def _focus_next_donee(self, index):
        if self._entry_pairs:
            next_index = (index + 1) % len(self._entry_pairs)
            self._entry_pairs[next_index][0].focus_set()
        return "break"

    def _notify(self):
        callback = getattr(self, "_on_change", None)
        if callback is not None:
            callback()

    def _changed(self):
        self.refresh()
        self._notify()
