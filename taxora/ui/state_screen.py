"""Tk window for the state workpapers: one screen built from taxora.state_screens.

Standalone: entries are not saved in the client file and are cleared when the window closes. No network access.
Keyboard: Tab moves between fields, Ctrl+Enter calculates.
"""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from taxora import state_screens


class StateScreen(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=10)
        self.vars, self.result, self.key = {}, None, None
        top = ttk.Frame(self)
        top.pack(fill=tk.X)
        ttk.Label(top, text="State form").pack(side=tk.LEFT)
        self.choice = tk.StringVar(self)
        box = ttk.Combobox(top, textvariable=self.choice, state="readonly", width=28, values=list(state_screens.FORMS))
        box.pack(side=tk.LEFT, padx=6)
        box.bind("<<ComboboxSelected>>", lambda _e: self.load(self.choice.get()))
        ttk.Button(top, text="Calculate  (Ctrl+Enter)", style="Primary.TButton", command=self.calculate).pack(side=tk.LEFT)
        self.banner = ttk.Label(self, text="Choose a state form.", wraplength=900, padding=(0, 8))
        self.banner.pack(anchor="w")
        panes = ttk.Panedwindow(self, orient=tk.HORIZONTAL)
        panes.pack(fill=tk.BOTH, expand=True)
        left = ttk.Frame(panes)
        self.canvas = tk.Canvas(left, highlightthickness=0, width=500,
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
        self.status = ttk.Label(self, text="Lists and tables: name=value pairs, or JSON.", wraplength=900, padding=(0, 6))
        self.status.pack(anchor="w")

    def load(self, key):
        self.choice.set(key)
        for child in self.form.winfo_children():
            child.destroy()
        self.vars, self.result, self.key = {}, None, None
        self.tree.delete(*self.tree.get_children())
        try:
            fields = state_screens.fields(key)
        except ValueError as exc:
            self.banner.configure(text=str(exc))
            return
        self.key = key
        self.banner.configure(text=state_screens.FORMS[key].label)
        for row, field in enumerate(fields):
            var = self.vars[field.name] = tk.StringVar(self, value=field.default)
            if field.kind == "bool":
                widget = ttk.Checkbutton(self.form, text=field.caption, variable=var, onvalue="1", offvalue="")
                widget.grid(row=row, column=1, sticky="w", pady=1)
            else:
                ttk.Label(self.form, text=field.caption + (" *" if field.required else ""), wraplength=270).grid(
                    row=row, column=0, sticky="w", padx=(0, 8), pady=1)
                if field.kind == "choice":
                    widget = ttk.Combobox(self.form, textvariable=var, values=field.choices, state="readonly", width=22)
                else:
                    widget = ttk.Entry(self.form, textvariable=var, width=24)
                widget.grid(row=row, column=1, sticky="w", pady=1)
            widget.bind("<Control-Return>", lambda _e: self.calculate())
            widget.bind("<FocusIn>", self._show_focused)
        self.canvas.yview_moveto(0)

    def _show_focused(self, event):
        height = max(1, self.form.winfo_height())
        y, view = event.widget.winfo_y(), self.canvas.yview()
        if not view[0] * height <= y <= view[1] * height - 30:
            self.canvas.yview_moveto(max(0, y - 40) / height)

    def values(self):
        return {name: var.get() for name, var in self.vars.items()}

    def calculate(self):
        if self.key is None:
            return
        self.tree.delete(*self.tree.get_children())
        self.result = None
        try:
            self.result = state_screens.compute(self.key, self.values())
        except ValueError as exc:
            self.status.configure(text=str(exc))
            return
        for label, value in state_screens.result_rows(self.result):
            self.tree.insert("", tk.END, values=(label, value))
        self.status.configure(text="Calculated. " + state_screens.FORMS[self.key].label)


def open_states(parent=None):
    window = tk.Tk() if parent is None else tk.Toplevel(parent)
    window.title("Taxora | 2025 state workpapers")
    window.geometry("1100x720")
    screen = StateScreen(window)
    screen.pack(fill=tk.BOTH, expand=True)
    window.screen = screen
    return window
