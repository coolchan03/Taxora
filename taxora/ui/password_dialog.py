"""Modal password prompt for encrypted client files.

The password lives only in the masked entry and in the argument passed to the action: it is not stored in settings,
written to disk or logged, and the fields are cleared after every attempt. Errors are shown under the fields.
The layout follows design-system/taxora (compact, labelled fields, keyboard first, visible focus, no motion).
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from taxora.encrypted_storage import EncryptedStorageError

WRONG_PASSWORD = ("Wrong password, or the file is damaged or was changed. Nothing was opened or changed. "
                  "Check Caps Lock and try again.")


def explain(exc):
    """The message shown under the fields. It never contains the password."""
    text = str(exc)
    return WRONG_PASSWORD if text.startswith("wrong password") else text


class PasswordDialog:
    def __init__(self, parent, title, message, action, on_success, *, confirm=False, action_label="OK", palette=None):
        self.action, self.on_success, self.confirm = action, on_success, confirm
        win = self.win = tk.Toplevel(parent)
        win.title(title)
        win.transient(parent)
        win.resizable(False, False)
        if palette is not None:
            win.configure(background=palette.background)
        panel = ttk.Frame(win, padding=14)
        panel.pack(fill=tk.BOTH, expand=True)
        ttk.Label(panel, text=message, wraplength=420, justify="left").grid(row=0, column=0, columnspan=2,
                                                                            sticky="w", pady=(0, 8))
        self.password = tk.StringVar(win)
        self.repeat = tk.StringVar(win)
        fields = [("New password" if confirm else "Password", self.password)]
        if confirm:
            fields.append(("Repeat password", self.repeat))
        self.entries = []
        for row, (label, variable) in enumerate(fields, start=1):
            ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", padx=(0, 10), pady=4)
            entry = ttk.Entry(panel, textvariable=variable, show="\u2022", width=32)
            entry.grid(row=row, column=1, sticky="we", pady=4)
            entry.bind("<Return>", self.submit)
            self.entries.append(entry)
        self.error = ttk.Label(panel, text="", style="Error.TLabel", wraplength=420, justify="left")
        self.error.grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))
        buttons = ttk.Frame(panel)
        buttons.grid(row=4, column=0, columnspan=2, sticky="e", pady=(8, 0))
        ttk.Button(buttons, text="Cancel", command=self.cancel).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(buttons, text=action_label, style="Primary.TButton", command=self.submit).pack(side=tk.RIGHT)
        win.bind("<Escape>", self.cancel)
        win.protocol("WM_DELETE_WINDOW", self.cancel)
        win.update_idletasks()
        try:
            x = parent.winfo_rootx() + max(0, (parent.winfo_width() - win.winfo_reqwidth()) // 2)
            y = parent.winfo_rooty() + max(0, (parent.winfo_height() - win.winfo_reqheight()) // 3)
            win.geometry(f"+{x}+{y}")
            win.grab_set()
        except (tk.TclError, TypeError):
            pass
        self.entries[0].focus_set()

    def _clear(self):
        self.password.set("")
        self.repeat.set("")

    def _fail(self, text):
        self._clear()
        self.error.configure(text=text)
        self.entries[0].focus_set()

    def submit(self, _event=None):
        password = self.password.get()
        if not password:
            self._fail("Enter a password.")
            return "break"
        if self.confirm and password != self.repeat.get():
            self._fail("The two passwords do not match. Nothing was changed.")
            return "break"
        self.error.configure(text="Working...")
        self.win.update_idletasks()      # key derivation takes a moment
        try:
            result = self.action(password)
        except (EncryptedStorageError, ValueError, OSError, RuntimeError) as exc:
            self._fail(explain(exc))
            return "break"
        finally:
            password = None
        self.cancel()
        self.on_success(result)
        return "break"

    def cancel(self, _event=None):
        self._clear()
        self.win.destroy()
        return "break"
