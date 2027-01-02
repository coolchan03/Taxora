"""Filing copies window: draft, check, then approve a return to print and mail."""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, ttk

from taxora import filing_copy

FILES = [("Return file (JSON)", "*.json"), ("All files", "*.*")]


class FilingWindow:
    def __init__(self, parent):
        self.top = tk.Toplevel(parent)
        self.top.title("Filing copies to mail")
        self.top.columnconfigure(1, weight=1)
        self.top.minsize(560, 0)
        self.digest = ""
        self.blanks = ()
        self.form = tk.StringVar(master=self.top, value=filing_copy.RETURNS[0][1])
        self.source = tk.StringVar(master=self.top)
        self.reviewer = tk.StringVar(master=self.top)
        self.blank_names = tk.StringVar(master=self.top, value="Only needed for state forms")
        body = ttk.Frame(self.top, padding=12)
        body.grid(sticky="nsew")
        body.columnconfigure(1, weight=1)
        labels = [name for _key, name in filing_copy.RETURNS]
        ttk.Label(body, text="Return").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Combobox(body, textvariable=self.form, values=labels, state="readonly", width=52).grid(
            row=0, column=1, columnspan=2, sticky="ew", padx=(8, 0))
        ttk.Label(body, text="Return file").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(body, textvariable=self.source).grid(row=1, column=1, sticky="ew", padx=8)
        ttk.Button(body, text="Choose...", command=self.choose_source).grid(row=1, column=2)
        ttk.Button(body, text="Type a 2025 Form 1040...", command=self.type_return).grid(row=1, column=3, padx=(8, 0))
        ttk.Button(body, text="Type a 2026 Form 1040...", command=self.fill_in).grid(row=2, column=3, padx=(8, 0))
        ttk.Label(body, text="State blank PDFs").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Label(body, textvariable=self.blank_names, wraplength=360).grid(row=2, column=1, sticky="w", padx=8)
        ttk.Button(body, text="Choose...", command=self.choose_blanks).grid(row=2, column=2)
        ttk.Button(body, text="1. Make draft...", command=self.draft).grid(row=3, column=0, columnspan=3, sticky="w", pady=(8, 4))
        ttk.Label(body, text="Check every page of the draft. Then type your name to approve it.").grid(
            row=4, column=0, columnspan=3, sticky="w")
        ttk.Label(body, text="Reviewer name").grid(row=5, column=0, sticky="w", pady=4)
        ttk.Entry(body, textvariable=self.reviewer).grid(row=5, column=1, columnspan=2, sticky="ew", padx=(8, 0))
        self.approve_button = ttk.Button(body, text="2. Approve and save filing copy...", command=self.approve)
        self.approve_button.grid(row=6, column=0, columnspan=3, sticky="w", pady=4)
        self.status = ttk.Label(body, text="", wraplength=520, justify="left")
        self.status.grid(row=7, column=0, columnspan=3, sticky="w", pady=(8, 0))
        for var in (self.form, self.source):
            var.trace_add("write", lambda *_: self.void())
        self.top.bind("<Escape>", lambda _e: self.top.destroy())
        self.refresh()

    def key(self):
        return next(k for k, name in filing_copy.RETURNS if name == self.form.get())

    def refresh(self):
        self.approve_button.state(["!disabled"] if self.digest else ["disabled"])

    def void(self):
        """A changed input means the draft that was checked no longer matches."""
        self.digest = ""
        self.refresh()

    def choose_source(self):
        path = filedialog.askopenfilename(parent=self.top, filetypes=FILES)
        if path:
            self.source.set(path)

    def type_return(self):
        from .filing_form_window import FilingFormWindow

        FilingFormWindow(self.top, self.use_typed)

    def use_typed(self, path):
        """The return saved from the typed form is the one to draft."""
        self.form.set(filing_copy.RETURNS[0][1])
        self.source.set(path)
        self.void()
        self.status.configure(text="The typed return is ready. Make a draft to check it.", style="TLabel")

    def fill_in(self):
        from taxora.ui.entry_1040 import EntryWindow
        EntryWindow(self.top, self.use_file)

    def use_file(self, path):
        self.use_typed(path)

    def choose_blanks(self):
        paths = filedialog.askopenfilenames(parent=self.top, filetypes=[("PDF", "*.pdf")])
        if paths:
            self.blanks = tuple(paths)
            self.blank_names.set(", ".join(os.path.basename(p) for p in paths))
            self.void()

    def _make(self, name, **approval):
        if not self.source.get().strip():
            self.status.configure(text="Choose the return file first.", style="Error.TLabel")
            return None
        target = filedialog.asksaveasfilename(parent=self.top, defaultextension=".pdf", initialfile=name,
                                              filetypes=[("PDF", "*.pdf")])
        if not target:
            return None
        self.status.configure(text="Working...", style="TLabel")
        self.top.update_idletasks()
        try:
            result = filing_copy.make(self.key(), self.source.get().strip(), target, blanks=self.blanks, **approval)
        except (OSError, ValueError) as exc:
            self.status.configure(text=str(exc), style="Error.TLabel")
            return None
        if hasattr(os, "startfile"):
            os.startfile(result["path"])
        return result

    def draft(self):
        self.void()
        result = self._make("draft.pdf")
        if result:
            self.digest = result["digest"]
            self.refresh()
            self.status.configure(text=f"Draft saved to {result['path']}. {result['message']}", style="TLabel")

    def approve(self):
        if not self.reviewer.get().strip():
            self.status.configure(text="Type the name of the person who checked the draft.", style="Error.TLabel")
            return
        result = self._make("filing-copy.pdf", reviewer=self.reviewer.get().strip(), digest=self.digest)
        if result:
            self.status.configure(text=f"Filing copy saved to {result['path']}. Sign it by hand before mailing. "
                                       f"{result['message']}", style="TLabel")
