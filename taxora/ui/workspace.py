"""Taxora workspace window: Clients, Forms, Problems, Print, Backup, Audit and Settings.

This is a thin Tk view over taxora.workspace.Workspace; every action is a method there and is tested without Tk
(tests/test_workspace.py). Not run or screenshot-checked in the build container (it has no Tk); see KNOWN_ISSUES.md V1-WSVIEW.
Keyboard: Ctrl+1..7 switch screens, Ctrl+S saves the open form, Enter in a field moves to the next field.
"""
from __future__ import annotations

import json
import os
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from taxora import form_screens
from taxora.k1_prompt import parse_header_answers, prompt_help
from taxora.storage import VersionConflict
from taxora.ui.diagnostics_panel import DiagnosticsPanel
from taxora.ui.return_entry_screen import ReturnEntryScreen
from taxora.ui_theme import apply_theme
from taxora.workspace import ENTITY_TYPES, Workspace

SCREENS = ("Clients", "Forms", "Problems", "Print", "Backup", "Audit", "Settings")


class _Scrolled(ttk.Frame):
    """A vertically scrolling container, because a form page can hold 60 lines."""

    def __init__(self, master):
        super().__init__(master)
        self.canvas = tk.Canvas(self, highlightthickness=0)
        bar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        # The inner frame follows the visible width, so wide captions wrap instead of pushing the entry boxes off screen.
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(window, width=e.width))
        self.canvas.configure(yscrollcommand=bar.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        bar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-e.delta / 120), "units"))


class WorkspaceApp:
    def __init__(self, root: tk.Tk, workspace: Workspace):
        self.root, self.ws = root, workspace
        self.entry: ReturnEntryScreen | None = None
        self.entry_form: str | None = None
        root.title("Taxora")
        root.geometry("1240x780")
        apply_theme(root, "Light")
        self.status = tk.StringVar(value="Open or create a client to begin.")
        side = ttk.Frame(root, padding=6)
        side.pack(side=tk.LEFT, fill=tk.Y)
        self.header = ttk.Label(root, text="No client open", font=("TkDefaultFont", 12, "bold"), padding=(10, 8))
        self.header.pack(side=tk.TOP, fill=tk.X)
        ttk.Label(root, textvariable=self.status, relief=tk.SUNKEN, anchor="w", padding=(8, 2)).pack(side=tk.BOTTOM, fill=tk.X)
        self.body = ttk.Frame(root)
        self.body.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.frames, self.buttons = {}, {}
        for index, name in enumerate(SCREENS, start=1):
            b = ttk.Button(side, text=f"{name}  (Ctrl+{index})", command=lambda n=name: self.show(n), width=22)
            b.pack(fill=tk.X, pady=2)
            self.buttons[name] = b
            root.bind(f"<Control-Key-{index}>", lambda _e, n=name: self.show(n))
            self.frames[name] = ttk.Frame(self.body, padding=8)
        root.bind("<Control-s>", lambda _e: self.save())
        for name in SCREENS:
            getattr(self, f"_build_{name.lower()}")(self.frames[name])
        self.show("Clients")
        self.refresh_clients()

    # ---- shell ----
    def show(self, name):
        if name in ("Forms", "Problems", "Print", "Backup", "Audit") and self.ws.store is None:
            self.say("Open a client first.", error=True)
            name = "Clients"
        for f in self.frames.values():
            f.pack_forget()
        self.frames[name].pack(fill=tk.BOTH, expand=True)
        if name == "Forms":
            self.refresh_forms()
        elif name == "Problems":
            self.refresh_problems()
        elif name == "Audit":
            self.refresh_audit()
        elif name == "Print":
            self.refresh_print()

    def say(self, text, *, error=False):
        self.status.set(text)
        if error:
            self.root.bell()

    def _guard(self, action):
        try:
            return action()
        except VersionConflict as exc:
            messagebox.showerror("Saved elsewhere", f"{exc}\nReopen the client to load the newer version before editing.")
        except (ValueError, OSError) as exc:
            messagebox.showerror("Taxora", str(exc))
            self.say(str(exc), error=True)

    # ---- Clients ----
    def _build_clients(self, f):
        cols = ("number", "code", "name", "entity", "years", "data")
        self.client_tree = ttk.Treeview(f, columns=cols, show="headings", selectmode="browse", height=18)
        for c, w in zip(cols, (90, 110, 320, 80, 140, 110)):
            self.client_tree.heading(c, text=c.capitalize())
            self.client_tree.column(c, width=w, anchor="w")
        self.client_tree.pack(fill=tk.BOTH, expand=True)
        self.client_tree.bind("<Double-1>", lambda _e: self.open_selected())
        self.client_tree.bind("<Return>", lambda _e: self.open_selected())
        bar = ttk.Frame(f)
        bar.pack(fill=tk.X, pady=6)
        ttk.Button(bar, text="Open", command=self.open_selected).pack(side=tk.LEFT, padx=2)
        ttk.Button(bar, text="New client...", command=self.new_client).pack(side=tk.LEFT, padx=2)
        ttk.Button(bar, text="Refresh", command=self.refresh_clients).pack(side=tk.LEFT, padx=2)
        self.client_paths = {}

    def refresh_clients(self):
        rows, problems = self.ws.clients()
        self.client_tree.delete(*self.client_tree.get_children())
        self.client_paths = {}
        for i, r in enumerate(rows):
            self.client_tree.insert("", "end", iid=str(i), values=(r["number"], r["code"], r["name"], r["entity"],
                                    ", ".join(map(str, r["years"])) or "none", "REAL (unencrypted)" if r["real_data"] else "synthetic"))
            self.client_paths[str(i)] = r["path"]
        if problems:
            self.say(f"{len(problems)} file(s) in the folder are not valid client files.", error=True)

    def open_selected(self):
        sel = self.client_tree.selection()
        if not sel:
            return
        if not self._confirm_leave():
            return
        client = self._guard(lambda: self.ws.open_client(self.client_paths[sel[0]]))
        if client:
            kind = "real data, file not encrypted" if not client["synthetic"] else "synthetic"
            self.header.configure(text=f"{client['client_number']}  {client['display_name']}  -  {client['entity_type']}  -  {self.ws.year}  ({kind})")
            self.say(f"Opened {client['display_name']}.")
            self.show("Forms")

    def new_client(self):
        win = tk.Toplevel(self.root)
        win.title("New client")
        vars_ = {k: tk.StringVar() for k in ("number", "code", "name")}
        entity, real = tk.StringVar(value=ENTITY_TYPES[0]), tk.BooleanVar(value=False)
        for r, (label, key) in enumerate((("Client number", "number"), ("Client code", "code"), ("Name", "name"))):
            ttk.Label(win, text=label).grid(row=r, column=0, sticky="w", padx=8, pady=3)
            ttk.Entry(win, textvariable=vars_[key], width=34).grid(row=r, column=1, padx=8, pady=3)
        ttk.Label(win, text="Return type").grid(row=3, column=0, sticky="w", padx=8)
        ttk.Combobox(win, textvariable=entity, values=ENTITY_TYPES, state="readonly", width=12).grid(row=3, column=1, sticky="w", padx=8)
        ttk.Checkbutton(win, variable=real, text="This is a real client (the file is not encrypted in version 1.0)").grid(
            row=4, column=0, columnspan=2, sticky="w", padx=8, pady=6)

        def create():
            if real.get() and not messagebox.askyesno("Real client data", "Real taxpayer data will be saved unencrypted on this computer. Continue?", parent=win):
                return
            ok = self._guard(lambda: self.ws.create_client(number=vars_["number"].get(), code=vars_["code"].get(),
                                                           name=vars_["name"].get(), entity=entity.get(), real_data=real.get()))
            if ok:
                win.destroy()
                self.refresh_clients()
        ttk.Button(win, text="Create", command=create).grid(row=5, column=1, sticky="e", padx=8, pady=8)

    # ---- Forms ----
    def _build_forms(self, f):
        f.columnconfigure(1, weight=1)
        f.rowconfigure(0, weight=1)
        self.form_list = tk.Listbox(f, width=34, exportselection=False, activestyle="dotbox")
        self.form_list.grid(row=0, column=0, sticky="ns", padx=(0, 8))
        self.form_list.bind("<<ListboxSelect>>", lambda _e: self.pick_form())
        self.form_host = ttk.Frame(f)
        self.form_host.grid(row=0, column=1, sticky="nsew")
        bar = ttk.Frame(f)
        bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=6)
        ttk.Button(bar, text="Save  (Ctrl+S)", command=self.save).pack(side=tk.LEFT, padx=2)
        self.form_keys = []

    def refresh_forms(self):
        self.form_list.delete(0, tk.END)
        self.form_keys = []
        for item in self.ws.forms():
            self.form_keys.append(item["form"])
            self.form_list.insert(tk.END, f"{item['title']}   ({item['entered']})" if item["entered"] else item["title"])

    def pick_form(self, form=None, focus=None):
        if form is None:
            sel = self.form_list.curselection()
            if not sel:
                return
            form = self.form_keys[sel[0]]
        self._flush_entry()
        for w in self.form_host.winfo_children():
            w.destroy()
        scroll = _Scrolled(self.form_host)
        scroll.pack(fill=tk.BOTH, expand=True)
        self.entry = ReturnEntryScreen(scroll.inner, tax_year=self.ws.year, sections=form_screens.sections_for(form), values=self.ws.values(form))
        self.entry.pack(fill=tk.BOTH, expand=True)
        self.entry_form = form
        self.entry_baseline = dict(self.entry.values())
        if form in self.form_keys:
            self.form_list.selection_clear(0, tk.END)
            self.form_list.selection_set(self.form_keys.index(form))
        if focus:
            self.entry.focus_field(focus)

    def _flush_entry(self):
        # Write back only what the preparer changed on this screen. Writing every widget would overwrite values that
        # reached the workspace another way (a calculation result, an import) while this screen was open.
        if self.entry is not None and self.entry_form:
            base = getattr(self, "entry_baseline", {})
            for name, value in self.entry.values().items():
                if base.get(name) != value:
                    self.ws.set_value(self.entry_form, name, value)
                    base[name] = value
            self.entry_baseline = base

    def _confirm_leave(self):
        self._flush_entry()
        if self.ws.store is not None and self.ws.dirty:
            answer = messagebox.askyesnocancel("Unsaved changes", "Save changes to this client first?")
            if answer is None:
                return False
            if answer:
                return self._guard(self.ws.save) is not None
        return True

    def save(self):
        if self.ws.store is None:
            return
        self._flush_entry()
        rev = self._guard(self.ws.save)
        if rev is not None:
            self.say(f"Saved (revision {rev}).")

    # ---- Problems ----
    def _build_problems(self, f):
        self.panel = DiagnosticsPanel(f, self.jump)
        self.panel.pack(fill=tk.BOTH, expand=True)
        ttk.Label(f, text="Enter or double-click a row to jump to the field that fixes it.").pack(anchor="w", pady=4)

    def refresh_problems(self):
        self._flush_entry()
        self.panel.set_diagnostics(self.ws.diagnostics())

    def jump(self, screen, field):
        key = form_screens.screen_key(screen)
        if key is None:
            self.say(f"No entry screen is installed for {screen}.", error=True)
            return
        self.show("Forms")
        if key in self.form_keys:
            self.pick_form(key, focus=field)
        else:
            self.say(f"No entry screen is installed for {screen}.", error=True)

    # ---- Print ----
    def _build_print(self, f):
        ttk.Label(f, text="Forms to include").pack(anchor="w")
        self.print_checks = {}
        self.print_frame = ttk.Frame(f)
        self.print_frame.pack(fill=tk.X, pady=4)
        self.copy = tk.StringVar(value="client")
        row = ttk.Frame(f)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Copy").pack(side=tk.LEFT)
        for c in ("government", "client", "preparer"):
            ttk.Radiobutton(row, text=c.capitalize(), value=c, variable=self.copy).pack(side=tk.LEFT, padx=6)
        ttk.Button(f, text="Load Form 8949 transactions (CSV)...", command=self.load_8949).pack(anchor="w", pady=2)
        ttk.Button(f, text="Load K-1s (partnership or S-corporation allocation workpaper JSON)...", command=self.load_k1s).pack(anchor="w", pady=2)
        ttk.Button(f, text="Create PDF...", command=self.make_pdf).pack(anchor="w", pady=6)
        self.print_note = ttk.Label(f, text="", wraplength=900, justify="left")
        self.print_note.pack(anchor="w")

    def refresh_print(self):
        self._flush_entry()
        for w in self.print_frame.winfo_children():
            w.destroy()
        self.print_checks = {}
        for item in self.ws.forms():
            if item["entered"]:
                v = tk.BooleanVar(value=True)
                self.print_checks[item["form"]] = v
                ttk.Checkbutton(self.print_frame, text=f"{item['title']}  ({item['entered']} lines)", variable=v).pack(anchor="w")
        if not self.print_checks:
            ttk.Label(self.print_frame, text="No values entered yet. Enter lines on the Forms screen.").pack(anchor="w")

    def load_8949(self):
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if not path:
            return
        if not messagebox.askyesno("Form 8949", "Have you reviewed every row in this file? Unreviewed rows must not be printed."):
            return
        name = simpledialog.askstring("Form 8949", "Name as shown on the return:")
        ssn = simpledialog.askstring("Form 8949", "Taxpayer identification number:")
        if not name or not ssn:
            return
        text = Path(path).read_text(encoding="utf-8")
        n = self._guard(lambda: self.ws.import_8949_csv(text, name, ssn, reviewed=True))
        if n:
            self.say(f"Loaded {n} Form 8949 pages.")
            self.refresh_print()

    def load_k1s(self):
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            result = json.loads(Path(path).read_text(encoding="utf-8"))
            partners = sorted(result.get("owners", {}))
            scorp = str(result.get("schema", "")).startswith("taxora/scorp-allocation")
        except (ValueError, AttributeError, OSError):
            messagebox.showerror("Schedule K-1", "That file is not a partnership or S-corporation allocation workpaper.")
            return
        who = "shareholders" if scorp else "partners"
        if not messagebox.askyesno("Schedule K-1", f"Have you reviewed the K-1 amounts for all {len(partners)} {who}? Unreviewed amounts must not be printed."):
            return
        entity = "Corporation" if scorp else "Partnership"
        ein = simpledialog.askstring("Schedule K-1", f"{entity} employer identification number (item A):")
        pname = simpledialog.askstring("Schedule K-1", f"{entity} name, address, city, state and ZIP code (item B):")
        if not ein or not pname:
            return
        headers = {}
        who1 = "Shareholder" if scorp else "Partner"
        name_line = "F1" if scorp else "F"
        k1_form = "1120ssk" if scorp else "1065sk1"
        for p in partners:
            tin = simpledialog.askstring("Schedule K-1", f"{who1} {p}: SSN or TIN (item E):")
            pn = simpledialog.askstring("Schedule K-1", f"{who1} {p}: name, address, city, state and ZIP code (item F):")
            if not tin or not pn:
                return
            extra_text = simpledialog.askstring(
                "Schedule K-1",
                f"{who1} {p}: optional item values, or leave blank. Use key=value pairs separated by commas.\n"
                f"Examples: {prompt_help(k1_form)}")
            if extra_text is None:
                return
            try:
                extra = parse_header_answers(extra_text, k1_form)
            except ValueError as exc:
                messagebox.showerror("Schedule K-1", str(exc))
                return
            headers[p] = {"A": ein, "B": pname, "E": tin, name_line: pn, **extra}
        if scorp:
            n = self._guard(lambda: self.ws.set_scorp_k1_from_allocation(result, reviewed=True, headers=headers))
        else:
            n = self._guard(lambda: self.ws.set_k1_from_allocation(result, reviewed=True, headers=headers))
        if n:
            self.say(f"Loaded {n} {who1.lower()} K-1s.")
            self.refresh_print()

    def make_pdf(self):
        self._flush_entry()
        chosen = [k for k, v in self.print_checks.items() if v.get()]
        dest = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if not dest:
            return
        result = self._guard(lambda: self.ws.print_set(chosen, copy=self.copy.get(), output=dest))
        if result:
            _, m = result
            self.print_note.configure(text=f"Wrote {m['pages']} pages to {dest}: " + ", ".join(f"{x['form']} p{x['first_page']}-{x['last_page']}" for x in m["forms"]))
            self.say("PDF created.")

    # ---- Backup ----
    def _build_backup(self, f):
        ttk.Button(f, text="Back up this client...", command=self.do_backup).pack(anchor="w", pady=4)
        ttk.Button(f, text="Restore a client from a backup...", command=self.do_restore).pack(anchor="w", pady=4)
        ttk.Label(f, text="Backups are encrypted with the key file chosen in Settings. Keep the key file safe: without it a backup cannot be opened.",
                  wraplength=900).pack(anchor="w", pady=8)

    def do_backup(self):
        dest = filedialog.asksaveasfilename(defaultextension=".bak", filetypes=[("Taxora backup", "*.bak")])
        if dest and self._guard(lambda: self.ws.backup(dest)):
            self.say(f"Backup written to {dest}.")

    def do_restore(self):
        src = filedialog.askopenfilename(filetypes=[("Taxora backup", "*.bak")])
        if not src:
            return
        path = self._guard(lambda: self.ws.restore(src))
        if path:
            self.refresh_clients()
            self.say("Restored. Open the client from the Clients screen.")

    # ---- Audit ----
    def _build_audit(self, f):
        cols = ("sequence", "at", "actor", "action", "detail")
        self.audit_tree = ttk.Treeview(f, columns=cols, show="headings")
        for c, w in zip(cols, (70, 190, 120, 140, 520)):
            self.audit_tree.heading(c, text=c.capitalize())
            self.audit_tree.column(c, width=w, anchor="w")
        self.audit_tree.pack(fill=tk.BOTH, expand=True)

    def refresh_audit(self):
        self.audit_tree.delete(*self.audit_tree.get_children())
        for e in reversed(self.ws.audit()):
            self.audit_tree.insert("", "end", values=(e["sequence"], e["at"], e["actor"], e["action"], e["detail"]))

    # ---- Settings ----
    def _build_settings(self, f):
        self.preparer_var = tk.StringVar(value=self.ws.preparer)
        self.tpl_var = tk.StringVar(value=str(self.ws.template_dir or ""))
        for r, (label, var) in enumerate((("Preparer name (recorded in the audit log)", self.preparer_var),
                                          ("Other folder for the blank PDFs (optional; leave empty to use the Form Library below)", self.tpl_var))):
            ttk.Label(f, text=label).grid(row=r, column=0, sticky="w", pady=4)
            ttk.Entry(f, textvariable=var, width=60).grid(row=r, column=1, padx=6)
        ttk.Button(f, text="Browse...", command=lambda: self.tpl_var.set(filedialog.askdirectory() or self.tpl_var.get())).grid(row=1, column=2)
        ttk.Button(f, text="Apply", command=self.apply_settings).grid(row=2, column=1, sticky="w", pady=8)
        ttk.Separator(f).grid(row=3, column=0, columnspan=3, sticky="ew", pady=8)
        ttk.Button(f, text="Choose backup key file...", command=self.choose_key).grid(row=4, column=0, sticky="w")
        ttk.Button(f, text="Create a new backup key file...", command=self.make_key).grid(row=4, column=1, sticky="w")
        self.key_label = ttk.Label(f, text="No backup key chosen.")
        self.key_label.grid(row=5, column=0, columnspan=3, sticky="w", pady=4)
        ttk.Separator(f).grid(row=6, column=0, columnspan=3, sticky="ew", pady=8)
        ttk.Label(f, text="Form library (blank official PDFs, checked against pinned revisions)").grid(row=7, column=0, columnspan=3, sticky="w")
        self.lib_label = ttk.Label(f, text="", wraplength=900, justify="left")
        self.lib_label.grid(row=8, column=0, columnspan=3, sticky="w", pady=4)
        ttk.Button(f, text="Import PDFs from a folder...", command=self.import_library).grid(row=9, column=0, sticky="w")
        ttk.Button(f, text="Download missing forms", command=self.download_library).grid(row=9, column=1, sticky="w")
        self.refresh_library()

    def refresh_library(self):
        st = self.ws.library_status()
        bad = sorted(k for k, v in st.items() if v != "ok")
        self.lib_label.configure(text=f"{len(st) - len(bad)} of {len(st)} forms ready in {self.ws.library_dir}." +
                                 (f" Missing or wrong revision: {', '.join(bad)}." if bad else " All forms are ready to print."))

    def import_library(self):
        folder = filedialog.askdirectory(title="Folder with the IRS PDFs")
        if folder:
            res = self._guard(lambda: self.ws.import_library([folder]))
            if res:
                self.say(f"Imported {len(res['imported'])} forms; {len(res['rejected'])} files did not match a pinned revision.")
            self.refresh_library()

    def download_library(self):
        res = self._guard(self.ws.download_library)
        if res:
            self.say(f"Downloaded {len(res['downloaded'])} forms; {len(res['failed'])} could not be fetched or did not match the pinned revision.")
        self.refresh_library()

    def apply_settings(self):
        self.ws.preparer = self.preparer_var.get().strip()
        self.ws.template_dir = Path(self.tpl_var.get()) if self.tpl_var.get().strip() else None
        self.say("Settings applied.")

    def choose_key(self):
        p = filedialog.askopenfilename()
        if p:
            data = Path(p).read_bytes()
            if len(data) != 32:
                self.say("A backup key file must be exactly 32 bytes.", error=True)
                return
            self.ws.backup_key = data
            self.key_label.configure(text=f"Backup key loaded from {p}.")

    def make_key(self):
        p = filedialog.asksaveasfilename(defaultextension=".key")
        if p:
            fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as h:
                self.ws.backup_key = os.urandom(32)
                h.write(self.ws.backup_key)
            self.key_label.configure(text=f"New backup key saved to {p}. Store a copy somewhere safe.")


def main(folder, template_dir=None):
    root = tk.Tk()
    WorkspaceApp(root, Workspace(folder, template_dir=template_dir))
    root.mainloop()


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else str(Path.home() / "Taxora"), sys.argv[2] if len(sys.argv) > 2 else None)
