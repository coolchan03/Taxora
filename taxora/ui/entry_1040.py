"""Fill in a simple Form 1040 on screen and save it as the return file the filing window takes."""
from __future__ import annotations

import json
import tkinter as tk
from tkinter import filedialog, ttk

from taxora import individual_entry


class EntryWindow:
    def __init__(self, parent, done):
        self.done = done
        self.top = tk.Toplevel(parent)
        self.top.title("Type a 2026 Form 1040")
        self.top.geometry("640x640")
        self.top.bind("<Escape>", lambda _e: self.top.destroy())
        canvas = tk.Canvas(self.top, highlightthickness=0)
        bar = ttk.Scrollbar(self.top, orient=tk.VERTICAL, command=canvas.yview)
        body = ttk.Frame(canvas, padding=12)
        window = canvas.create_window((0, 0), window=body, anchor="nw")
        canvas.configure(yscrollcommand=bar.set)
        body.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
        for event, step in (("<MouseWheel>", None), ("<Button-4>", -2), ("<Button-5>", 2)):
            self.top.bind(event, lambda e, step=step: canvas.yview_scroll(step or (-2 if e.delta > 0 else 2), "units"))
        bottom = ttk.Frame(self.top, padding=8)
        bottom.pack(side=tk.BOTTOM, fill=tk.X)
        bar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        body.columnconfigure(0, weight=1)
        self.vars, row = {}, 0
        for title, fields in individual_entry.SECTIONS:
            group = ttk.LabelFrame(body, text=title, padding=8)
            group.grid(row=row, column=0, sticky="ew", pady=4)
            group.columnconfigure(1, weight=1)
            row += 1
            for line, (name, label, kind) in enumerate(fields):
                var = self.vars[name] = tk.StringVar(master=self.top)
                if kind == "bool":
                    ttk.Checkbutton(group, variable=var, onvalue="1", offvalue="").grid(row=line, column=0, sticky="ne")
                    ttk.Label(group, text=label, wraplength=480, justify="left").grid(row=line, column=1, sticky="w")
                    continue
                ttk.Label(group, text=label, wraplength=220).grid(row=line, column=0, sticky="w", pady=2)
                widget = (ttk.Entry(group, textvariable=var) if kind == "text"
                          else ttk.Combobox(group, textvariable=var, values=list(kind), state="readonly"))
                widget.grid(row=line, column=1, sticky="ew", padx=(8, 0))
        self.vars["tax_year"].set("2026")
        ttk.Button(bottom, text="Save as return file...", style="Primary.TButton", command=self.save).pack(side=tk.LEFT)

    def values(self):
        return {name: var.get() for name, var in self.vars.items()}

    def save(self):
        path = filedialog.asksaveasfilename(parent=self.top, defaultextension=".json", initialfile="1040-return.json",
                                            filetypes=[("Return file", "*.json")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(individual_entry.build(self.values()), handle, indent=2)
        self.done(path)
        self.top.destroy()
