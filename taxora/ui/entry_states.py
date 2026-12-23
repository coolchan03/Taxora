"""Tk window for the state workpapers: one screen built from taxora.entry_states.

Opened from the workspace with a client open, every box is kept in that client's file (autosaved with the return) and comes
back when the form is chosen again. Opened alone, entries are cleared when the window closes. No network access.
Keyboard: Tab moves between fields, Ctrl+Enter calculates, Ctrl+S saves.
"""
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from taxora import entry_state_tables, entry_states
from taxora import print_states


class StateScreen(ttk.Frame):
    def __init__(self, parent, app=None):
        """`app` is the workspace window (its .ws holds the client file); None: nothing is saved."""
        super().__init__(parent, padding=10)
        self.app, self.client, self.loading, self.rows = app, None, False, {}
        self.vars, self.result, self.key = {}, None, None
        top = ttk.Frame(self)
        top.pack(fill=tk.X)
        ttk.Label(top, text="State form").pack(side=tk.LEFT)
        self.choice = tk.StringVar(self)
        box = ttk.Combobox(top, textvariable=self.choice, state="readonly", width=28, values=list(entry_states.FORMS))
        box.pack(side=tk.LEFT, padx=6)
        box.bind("<<ComboboxSelected>>", lambda _e: self.load(self.choice.get()))
        ttk.Button(top, text="Calculate  (Ctrl+Enter)", style="Primary.TButton", command=self.calculate).pack(side=tk.LEFT)
        self.print_button = ttk.Button(top, text="Print on official form...", command=self.print_form, state="disabled")
        self.print_button.pack(side=tk.LEFT, padx=6)
        self.banner = ttk.Label(self, text="Choose a state form.", wraplength=900, padding=(0, 8))
        self.banner.pack(anchor="w")
        panes = ttk.Panedwindow(self, orient=tk.HORIZONTAL)
        panes.pack(fill=tk.BOTH, expand=True)
        left = ttk.Frame(panes)
        self.canvas = tk.Canvas(left, highlightthickness=0, width=640,
                                background=ttk.Style(self).lookup("TFrame", "background") or "#F8FAFC")
        bar = ttk.Scrollbar(left, orient=tk.VERTICAL, command=self.canvas.yview)
        self.form = ttk.Frame(self.canvas)
        self.form.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.form, anchor="nw")
        self.canvas.configure(yscrollcommand=bar.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        bar.pack(side=tk.RIGHT, fill=tk.Y)
        panes.add(left, weight=3)
        self.tree = ttk.Treeview(panes, columns=("line", "value"), show="headings")
        self.tree.heading("line", text="Line")
        self.tree.heading("value", text="Amount")
        self.tree.column("line", width=220, anchor="w")
        self.tree.column("value", width=130, anchor="e")
        panes.add(self.tree, weight=2)
        self.status = ttk.Label(self, text="", wraplength=900, padding=(0, 6))
        self.status.pack(anchor="w")

    def _store(self):
        """The open workspace, or None when there is no client file to save in."""
        ws = getattr(self.app, "ws", None)
        return ws if ws is not None and ws.store is not None else None

    def load(self, key):
        self._keep()
        self.choice.set(key)
        for child in self.form.winfo_children():
            child.destroy()
        self.vars, self.rows, self.result, self.key = {}, {}, None, None
        self.tree.delete(*self.tree.get_children())
        self.print_button.configure(state="disabled")
        self.status.configure(text="")
        try:
            fields = entry_states.fields(key)
        except ValueError as exc:
            self.banner.configure(text=str(exc))
            return
        self.key = key
        self.banner.configure(text=entry_states.FORMS[key].label)
        ws, saved = self._store(), {}
        self.client = None if ws is None else str(ws.store.path)
        if ws is not None:
            saved = ws.state_entries(key)
        self.loading = True
        for row, field in enumerate(fields):
            if field.kind == "table":
                box = ttk.LabelFrame(self.form, text=field.caption + (" *" if field.required else ""))
                box.grid(row=row, column=0, columnspan=2, sticky="we", pady=4)
                self._table(box, field.table, field.name, saved)
                continue
            if field.kind != "bool":
                ttk.Label(self.form, text=field.caption + (" *" if field.required else ""), wraplength=300).grid(
                    row=row, column=0, sticky="w", padx=(0, 8), pady=1)
            self._widget(self.form, field.name, field.kind, field.default, field.choices, field.caption).grid(
                row=row, column=1, sticky="w", pady=1)
        lost = [name for name in saved if name not in self.vars]
        for name, text in saved.items():
            if name in self.vars:
                self.vars[name].set(text)
        self.loading = False
        if lost:
            self.status.configure(text=f"{len(lost)} saved entries belong to boxes this form no longer has and were not loaded: "
                                  + ", ".join(sorted(lost)[:6]))
        elif ws is None:
            self.status.configure(text="No client is open: these entries are not saved.")
        self.canvas.yview_moveto(0)

    def _widget(self, parent, name, kind, default="", choices=(), text="", width=20):
        var = self.vars[name] = tk.StringVar(self, value=default)
        var.trace_add("write", lambda *_: self._changed())
        if kind == "bool":
            widget = ttk.Checkbutton(parent, text=text, variable=var, onvalue="1", offvalue="")
        elif kind == "choice":
            widget = ttk.Combobox(parent, textvariable=var, values=choices, state="readonly", width=width)
        else:
            widget = ttk.Entry(parent, textvariable=var, width=width, justify="right")
        widget.bind("<Control-Return>", lambda _e: self.calculate())
        widget.bind("<FocusIn>", self._show_focused)
        return widget

    def _table(self, parent, table, path, saved):
        """Named boxes for a table entry; a repeating table starts with its saved rows and grows with "Add row"."""
        if table.shape in ("record", "pair"):
            for row, box in enumerate(table.boxes):
                name = f"{path}.{box.name}"
                if isinstance(box.kind, entry_state_tables.Table):
                    inner = ttk.LabelFrame(parent, text=box.caption)
                    inner.grid(row=row, column=0, columnspan=2, sticky="we", pady=3)
                    self._table(inner, box.kind, name, saved)
                    continue
                if box.kind != "bool":
                    ttk.Label(parent, text=box.caption + (" *" if box.required else ""), wraplength=280).grid(
                        row=row, column=0, sticky="w", padx=(0, 8), pady=1)
                self._widget(parent, name, box.kind, box.default, (), box.caption).grid(row=row, column=1, sticky="w", pady=1)
            return
        first = 0 if table.shape == "values" else 1
        for column, box in enumerate(table.boxes):
            ttk.Label(parent, text=box.caption + (" *" if box.required else ""), wraplength=130).grid(
                row=0, column=column + first, sticky="sw", padx=2)
        if table.shape == "grid":
            for row, (name, text) in enumerate(table.lines, start=1):
                ttk.Label(parent, text=text, wraplength=220).grid(row=row, column=0, sticky="w", padx=(0, 6))
                self._cells(parent, table, f"{path}.{name}", row)
            return
        self.rows[path] = 0
        button = ttk.Button(parent, text="Add row", command=lambda: self._add_row(parent, table, path, button))
        for _ in range(max(2, entry_state_tables.row_count(path, saved)) if table.limit != 1 else 1):
            self._add_row(parent, table, path, button)

    def _cells(self, parent, table, path, row, first=1):
        for column, box in enumerate(table.boxes):
            text = "Yes" if box.kind == "bool" else ""
            self._widget(parent, f"{path}.{box.name}", box.kind, box.default, (), text, width=14).grid(
                row=row, column=column + first, sticky="w", padx=2, pady=1)

    def _add_row(self, parent, table, path, button):
        self.rows[path] = number = self.rows[path] + 1
        first = 0 if table.shape == "values" else 1
        if first:
            ttk.Label(parent, text=str(number)).grid(row=number, column=0, sticky="e", padx=(0, 6))
        self._cells(parent, table, f"{path}.{number}", number, first)
        button.grid(row=number + 1, column=first, sticky="w", pady=(2, 0))
        if table.limit and number >= table.limit:
            button.grid_remove()

    # ---- saving in the client file ----
    def _changed(self):
        if not self.loading and self._keep():
            schedule = getattr(self.app, "_schedule_autosave", None)
            if schedule is not None:
                schedule()

    def _keep(self):
        """Put the boxes in the open client's draft. Never writes one client's entries into another client's file."""
        ws = self._store()
        if ws is None or self.key is None or self.client is None:
            return False
        if str(ws.store.path) != self.client:
            self.status.configure(text="Another client is open now. Choose the form again to enter that client's amounts.")
            return False
        try:
            ws.set_state_entries(self.key, self.values())
        except ValueError as exc:
            self.status.configure(text=str(exc))
            return False
        return True

    def save(self):
        if self._keep() and hasattr(self.app, "save"):
            self.app.save()
            self.status.configure(text="Saved in the client file.")

    def _show_focused(self, event):
        height = max(1, self.form.winfo_height())
        y, view = event.widget.winfo_rooty() - self.form.winfo_rooty(), self.canvas.yview()
        if not view[0] * height <= y <= view[1] * height - 30:
            self.canvas.yview_moveto(max(0, y - 40) / height)

    def values(self):
        return {name: var.get() for name, var in self.vars.items()}

    def calculate(self):
        if self.key is None:
            return
        self.tree.delete(*self.tree.get_children())
        self.result = None
        self.print_button.configure(state="disabled")
        try:
            self.result = entry_states.compute(self.key, self.values())
        except ValueError as exc:
            self.status.configure(text=str(exc))
            return
        for label, value in entry_states.result_rows(self.result):
            self.tree.insert("", tk.END, values=(label, value))
        note = ""
        if print_states.printable(self.key):
            self.print_button.configure(state="normal")
        else:
            note = " No official-form printing for this form."
        self.status.configure(text="Calculated. " + entry_states.FORMS[self.key].label + note)

    def print_form(self):
        if self.key is None or self.result is None or print_states.printable(self.key) is None:
            return
        names = ", ".join(part["file"] for part in print_states.needed(self.key, self.result))
        folder = filedialog.askdirectory(parent=self, title=f"Choose the folder with the blank official PDFs: {names}")
        if not folder:
            return
        target = filedialog.asksaveasfilename(parent=self, title="Save the review copy to a new file",
                                              defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if not target:
            return
        try:
            pdf, printed, missing = print_states.fill_set(self.key, sorted(Path(folder).glob("*.pdf")), self.result)
            with open(target, "xb") as handle:
                handle.write(pdf)
        except (ValueError, OSError) as exc:
            messagebox.showerror("State form", str(exc), parent=self)
            return
        done = "; ".join(f"{name} ({len(lines)} amounts)" for name, lines in printed.items())
        first = print_states.printable(self.key)
        main = printed.get(first.get("title") or first["file"], ())
        missed = sorted(set(print_states.line_values(self.result)) - set(main))
        self.status.configure(text=f"Saved a review copy: {done}. Names and check boxes are blank."
                              + (f" Not found in the folder: {', '.join(missing)}." if missing else "")
                              + (f" Not on a mapped box, copy by hand if the form asks: {', '.join(missed)}." if missed else ""))


def open_states(parent=None, app=None):
    window = tk.Tk() if parent is None else tk.Toplevel(parent)
    window.title("Taxora | 2025 state workpapers")
    window.geometry("1240x760")
    screen = StateScreen(window, app)
    screen.pack(fill=tk.BOTH, expand=True)
    window.bind("<Control-s>", lambda _e: screen.save())
    window.screen = screen
    return window
