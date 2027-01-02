"""Type a 2025 Form 1040 filing copy: the questions of `individual_filing_form`, one section at a time.

Nothing is calculated here. The window saves the same return file as the web app, and the filing copies window drafts it.
"""
from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from taxora import individual_filing_form as form
from taxora.ui_theme import fit_window

FILES = [("Return file (JSON)", "*.json"), ("All files", "*.*")]
LABEL_WIDTH, HELP_WIDTH = 290, 300


def _shown(when, answers):
    return not when or any(answers.get(path, "") == value for path, value in when)


class FilingFormWindow:
    def __init__(self, parent, on_saved=lambda path: None):
        self.screens = form.screens()
        self.on_saved = on_saved
        self.values = {"fields": {}, "tables": {}}
        self.changed = False
        self.index = 0
        self.vars, self.fields, self.inputs = {}, {}, {}    # of the section on show, by path or (table, row, path)
        self.top = tk.Toplevel(parent)
        self.top.title("Form 1040 for 2025")
        fit_window(self.top, 1080, 720, 1000, 480)
        self.top.columnconfigure(1, weight=1)
        self.top.rowconfigure(0, weight=1)
        self._build()
        self.top.protocol("WM_DELETE_WINDOW", self.close)
        self.top.bind("<Control-s>", lambda _e: self.save())
        self.top.bind("<Control-o>", lambda _e: self.load())
        self.top.bind("<F6>", lambda _e: self.sections.focus_set())
        self.show(0)

    def _build(self):
        side = ttk.Frame(self.top, padding=(12, 12, 0, 0))
        side.grid(row=0, column=0, sticky="ns")
        side.rowconfigure(0, weight=1)
        self.sections = ttk.Treeview(side, show="tree", selectmode="browse")
        self.sections.column("#0", width=330)
        self.sections.grid(row=0, column=0, sticky="ns")
        self.sections.bind("<<TreeviewSelect>>", self._picked)
        pane = ttk.Frame(self.top, padding=12)
        pane.grid(row=0, column=1, sticky="nsew")
        pane.columnconfigure(0, weight=1)
        pane.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(pane, highlightthickness=0, background=ttk.Style(self.top).lookup("TFrame", "background") or None)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        bar = ttk.Scrollbar(pane, orient="vertical", command=self.canvas.yview)
        bar.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=bar.set)
        self.across = ttk.Scrollbar(pane, orient="horizontal", command=self.canvas.xview)  # on show only when it is needed
        self.canvas.configure(xscrollcommand=self.across.set)
        self.canvas.bind("<Configure>", lambda _e: self._fit())
        foot = ttk.Frame(self.top, padding=(12, 0, 12, 12))
        foot.grid(row=1, column=0, columnspan=2, sticky="ew")
        foot.columnconfigure(5, weight=1)
        for n, (text, command) in enumerate((("Back", lambda: self.step(-1)), ("Next", lambda: self.step(1)),
                                             ("Save return file...", self.save), ("Load return file...", self.load),
                                             ("Start a new return", self.clear))):
            ttk.Button(foot, text=text, command=command).grid(row=0, column=n, padx=(0, 8))
        self.status = ttk.Label(foot, text="The return file holds SSNs. Keep it somewhere safe.", wraplength=900, justify="left")
        self.status.grid(row=1, column=0, columnspan=6, sticky="w", pady=(8, 0))
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.top.bind(sequence, self._wheel)

    # ---- the section list ----
    def _open_sections(self):
        return [n for n, s in enumerate(self.screens) if _shown(s["when"], self.values["fields"])]

    def _list(self):
        """Redraw the list: only the sections that apply, each with how many questions are left."""
        left = [n for n, _ in form.unanswered(self.values)]
        wanted = self._open_sections()
        if [int(i) for i in self.sections.get_children()] != wanted:
            self.sections.delete(*self.sections.get_children())
            for n in wanted:
                self.sections.insert("", "end", iid=str(n))
        for n in wanted:
            count = left.count(n)
            self.sections.item(str(n), text=self.screens[n]["title"] + (f"  ({count} left)" if count else ""))
        if self.sections.selection() != (str(self.index),):
            self.sections.selection_set(str(self.index))
            self.sections.see(str(self.index))

    def _picked(self, _event):
        chosen = self.sections.selection()
        if chosen and int(chosen[0]) != self.index:
            self.show(int(chosen[0]))

    def step(self, by):
        wanted = self._open_sections()
        place = wanted.index(self.index) + by
        if 0 <= place < len(wanted):
            self.show(wanted[place])

    # ---- the section on show ----
    def show(self, index):
        self.index = index
        screen = self.screens[index]
        self.vars, self.fields, self.inputs, self.parts = {}, {}, {}, []
        self.canvas.delete("all")
        for child in self.canvas.winfo_children():
            child.destroy()
        inner = ttk.Frame(self.canvas)
        self.canvas.create_window(0, 0, window=inner, anchor="nw")
        inner.bind("<Configure>", lambda _e: self._fit())
        inner.columnconfigure(0, weight=1)
        ttk.Label(inner, text=screen["title"], style="Heading.TLabel").grid(sticky="w", pady=(0, 8))
        if screen["note"]:
            ttk.Label(inner, text=screen["note"], style="Muted.TLabel", wraplength=600).grid(sticky="w", pady=(0, 8))
        answers = self.values["fields"]
        if screen["gate"]:
            self._field(inner, screen["gate"], answers, screen["gate"]["path"])
        body = ttk.Frame(inner)
        body.grid(sticky="w")
        self.parts.append((body, lambda: not screen["gate"] or answers.get(screen["gate"]["path"]) == "yes"))
        facts = [f for f in screen["fields"] if f["kind"] == "fact"]
        for field in screen["fields"]:
            if field not in facts:
                self._field(body, field, answers, field["path"])
        for table in screen["tables"]:
            self._table(body, table)
        if facts:
            ttk.Label(body, text="Check each statement that is true. Taxora can print this only when all of them are.",
                      style="Muted.TLabel", wraplength=600).grid(sticky="w", pady=(12, 4))
            for field in facts:
                self._field(body, field, answers, field["path"])
        if index == len(self.screens) - 1:
            ttk.Button(body, text="Answer No to the ones left blank", command=self.answer_no).grid(sticky="w", pady=8)
        self.canvas.yview_moveto(0)
        self._refresh()

    def _field(self, parent, field, values, key):
        """One question. Its variable holds what the control shows; `values` holds what the return file needs."""
        row, given = ttk.Frame(parent), values.get(field["path"], "")
        row.grid(sticky="w", pady=3)
        if field["kind"] == "fact":
            var = tk.BooleanVar(self.top, given == "yes")
            control = ttk.Checkbutton(row, variable=var)
            control.grid(row=0, column=0, sticky="nw")
            words = ttk.Label(row, text=field["label"], wraplength=560, justify="left")
            words.grid(row=0, column=1, sticky="w")
            words.bind("<Button-1>", lambda _e: (control.focus_set(), var.set(not var.get())))
            typed = lambda: "yes" if var.get() else ""
        else:
            optional = " (if any)" if field["optional"] and field["kind"] in ("text", "date") else ""
            ttk.Label(row, text=field["label"] + optional, wraplength=LABEL_WIDTH, justify="left").grid(
                row=0, column=0, sticky="nw", padx=(0, 12))
            row.columnconfigure(0, minsize=LABEL_WIDTH + 12)
            choices = {value: label for value, label in field["choices"]}
            var = tk.StringVar(self.top, choices.get(given, given))
            if choices:
                stored = {label: value for value, label in field["choices"]}
                control = ttk.Combobox(row, textvariable=var, values=list(stored), state="readonly", width=30)
                for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):  # scrolling must not change an answer
                    control.bind(sequence, lambda e: (self._wheel(e), "break")[1])
                typed = lambda: stored.get(var.get(), "")
            else:
                number = field["kind"] in ("money", "signed", "whole")
                control = ttk.Entry(row, textvariable=var, width=18 if number or field["kind"] == "date" else 32,
                                    justify="right" if number else "left", font=("Consolas", 10) if number else ("Segoe UI", 10))
                typed = var.get
            control.grid(row=0, column=1, sticky="w")
            notes = [field["help"]] if field["help"] else []
            if field["kind"] == "date":
                notes.append("YYYY-MM-DD.")
            if notes:
                ttk.Label(row, text=" ".join(notes), style="Muted.TLabel", wraplength=HELP_WIDTH, justify="left").grid(
                    row=1, column=1, sticky="w")
        control.bind("<FocusIn>", lambda _e: self._reveal(row), add="+")

        def keep(*_):
            if typed() != values.get(field["path"], ""):
                values[field["path"]] = typed()
                self.changed = True
                self._refresh()
        var.trace_add("write", keep)
        self.vars[key], self.fields[key], self.inputs[key] = var, row, control
        self.parts.append((row, lambda: _shown(field["when"], self.values["fields"])))

    def _table(self, parent, table):
        path = table["path"]
        rows = self.values["tables"].setdefault(path, [])
        for n, values in enumerate(rows):
            box = ttk.LabelFrame(parent, text=f"{table['title']} {n + 1}")
            box.grid(sticky="ew", pady=6)
            for field in table["fields"]:
                self._field(box, field, values, (path, n, field["path"]))
            ttk.Button(box, text=f"Remove {table['title'].lower()} {n + 1}", command=lambda n=n: self.remove_row(path, n)).grid(
                sticky="w", pady=4)
        add = ttk.Button(parent, text=table["add"], command=lambda: self.add_row(path))
        add.grid(sticky="w", pady=6)
        if len(rows) >= table["limit"]:
            add.state(["disabled"])
            ttk.Label(parent, text=f"The form holds {table['limit']}.", style="Muted.TLabel").grid(sticky="w")
        self.inputs[path] = add

    def add_row(self, path):
        table = next(t for s in self.screens for t in s["tables"] if t["path"] == path)
        rows = self.values["tables"].setdefault(path, [])
        if len(rows) < table["limit"]:
            rows.append({})
            self.changed = True
            self.show(self.index)
            self._focus((path, len(rows) - 1, table["fields"][0]["path"]))

    def remove_row(self, path, n):
        del self.values["tables"][path][n]
        self.changed = True
        self.show(self.index)
        self._focus(path)

    def answer_no(self):
        for field in self.screens[-1]["fields"]:
            if not self.values["fields"].get(field["path"]):
                self.values["fields"][field["path"]] = "no"
                self.changed = True
        self.show(len(self.screens) - 1)

    def _refresh(self):
        """Show the questions that apply to the answers so far."""
        for widget, on in self.parts:
            if on():
                widget.grid()
            else:
                widget.grid_remove()
        self._list()

    def _focus(self, key):
        self.top.update_idletasks()
        self.inputs[key].focus_set()
        self._reveal(self.inputs[key])

    def _reveal(self, widget):
        """Scroll until the whole widget is in view."""
        self.top.update_idletasks()
        bounds = self.canvas.bbox("all")
        if not bounds or bounds[3] <= self.canvas.winfo_height():
            return
        top = widget.winfo_rooty() - self.canvas.winfo_rooty() + self.canvas.canvasy(0)
        bottom, height = top + widget.winfo_height(), self.canvas.winfo_height()
        if top < self.canvas.canvasy(0) or bottom > self.canvas.canvasy(0) + height:
            self.canvas.yview_moveto(max(top - height / 3, 0) / bounds[3])

    def _fit(self):
        bounds = self.canvas.bbox("all")
        if not bounds:
            return
        self.canvas.configure(scrollregion=bounds)
        if bounds[2] > self.canvas.winfo_width():
            self.across.grid(row=1, column=0, sticky="ew")
        else:
            self.across.grid_remove()

    def _wheel(self, event):
        bounds = self.canvas.bbox("all")
        if event.widget is self.sections or not bounds or bounds[3] <= self.canvas.winfo_height():
            return
        up = event.num == 4 or getattr(event, "delta", 0) > 0
        self.canvas.yview_scroll(-3 if up else 3, "units")

    # ---- the return file ----
    def _say(self, text, wrong=False):
        self.status.configure(text=text, style="Error.TLabel" if wrong else "TLabel")

    def save(self):
        left = form.unanswered(self.values)
        if left:
            number, place = left[0]
            self.show(number)
            self._focus(place if len(place) > 1 else place[0])
            self._say("1 question still needs an answer. It is on show." if len(left) == 1 else
                      f"{len(left)} questions still need an answer. The first one is on show.", wrong=True)
            return
        try:
            text = json.dumps(form.to_return(self.values), indent=2, ensure_ascii=False)
        except ValueError as exc:
            self._say(str(exc), wrong=True)
            return
        path = filedialog.asksaveasfilename(parent=self.top, defaultextension=".json", initialfile="return-1040.json", filetypes=FILES)
        if not path:
            return
        try:
            Path(path).write_text(text, encoding="utf-8")
        except OSError as exc:
            self._say(f"The file was not saved: {exc}", wrong=True)
            return
        self.changed = False
        self._say(f"Saved to {path}. It holds SSNs, so keep it somewhere safe. Make the draft in the filing copies window.")
        self.on_saved(path)

    def load(self):
        if not self._may_discard():
            return
        path = filedialog.askopenfilename(parent=self.top, filetypes=FILES)
        if not path:
            return
        try:
            self.values = form.from_return(json.loads(Path(path).read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            self._say(f"The return file was not loaded: {exc}", wrong=True)
            return
        self.changed = False
        self.show(0)
        self._say(f"Loaded {path}.")

    def clear(self):
        if self._may_discard():
            self.values, self.changed = {"fields": {}, "tables": {}}, False
            self.show(0)
            self._say("Started a new return.")

    def _may_discard(self):
        return not self.changed or messagebox.askyesno(
            "Form 1040 for 2025", "The typed return is not in a saved file. Discard it?", parent=self.top)

    def close(self):
        if self._may_discard():
            self.top.destroy()
