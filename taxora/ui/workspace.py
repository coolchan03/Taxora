"""Taxora workspace window: Clients, Forms, Problems, Print, Backup, Audit and Settings.

This is a thin Tk view over taxora.workspace.Workspace; every action is a method there and is tested without Tk
(tests/test_workspace.py). The window is also tested with a real Tk display when one is available.
Keyboard: Ctrl+1..8 switch screens, F8 live preview, Ctrl+N new client, Ctrl+O clients, Ctrl+F find a form, Ctrl+S save,
F6 / Shift+F6 move focus, Enter in a field moves to the next field.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from taxora import encrypted_storage, entry_grids, form_calcs, form_screens, release_scope, ui_theme
from taxora.ui_theme import column_width, empty_note, fit_window, use_real_pixels
from taxora.k1_prompt import parse_header_answers, prompt_help
from taxora.storage import InvalidStoreError, VersionConflict
from taxora.ui.approvals_screen import ApprovalsScreen
from taxora.ui.entry_states import open_states
from taxora.ui import icons as ui_icons
from taxora.ui.diagnostics_panel import DiagnosticsPanel
from taxora.ui.password_dialog import PasswordDialog
from taxora.ui.return_entry_screen import ReturnEntryScreen
from taxora.workspace import ENTITY_TYPES, Workspace

SEARCH_PAUSE_MS = 250
SCREENS = ("Clients", "Forms", "Problems", "Print", "Backup", "Audit", "Settings", "Approvals")
MODES = ("Light", "Dark")
ACCENTS = ("Green", "Blue")
AUTOSAVE_MS = 1800


class _Scrolled(ttk.Frame):
    """A vertically scrolling container, because a form page can hold 60 lines."""

    def __init__(self, master):
        super().__init__(master)
        background = None
        try:
            value = ttk.Style(master).lookup("TFrame", "background")
            if isinstance(value, str) and value:
                background = value
        except tk.TclError:
            pass
        options = {"highlightthickness": 0, "borderwidth": 0}
        if background:
            options["background"] = background
        self.canvas = tk.Canvas(self, **options)
        bar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        # The inner frame follows the visible width, so wide captions wrap instead of pushing the entry boxes off screen.
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(window, width=e.width))
        self.canvas.configure(yscrollcommand=bar.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        bar.pack(side=tk.RIGHT, fill=tk.Y)
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.bind_all(sequence, self._on_wheel, add="+")
        self.bind("<Destroy>", self._on_destroy)

    def _on_wheel(self, event):
        widget = self.winfo_containing(event.x_root, event.y_root)
        while widget is not None and widget is not self:
            if isinstance(widget, (tk.Listbox, ttk.Treeview, tk.Text)):
                return
            widget = getattr(widget, "master", None)
        num = getattr(event, "num", 0)
        if num == 4:
            delta = -1
        elif num == 5:
            delta = 1
        else:
            delta = int(-event.delta / 120) or (-1 if event.delta > 0 else 1)
        self.canvas.yview_scroll(delta, "units")

    def _on_destroy(self, event):
        if event.widget is self:
            for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                self.unbind_all(sequence)


class WorkspaceApp:
    def __init__(self, root: tk.Tk, workspace: Workspace):
        self.root, self.ws = root, workspace
        self.entry: ReturnEntryScreen | None = None
        self.hoa = None
        self.preview = None                    # the live preview panel while it is switched on
        self.preview_pref = False              # remembered: preview on at the last close
        self._window_geometry = ""
        self.grid_pane_ratio = None            # remembered split between grid and detail on grid screens
        self.grid = None                       # the open spreadsheet entry screen (taxora.ui.grid_screen)
        self.entry_form: str | None = None
        self.entry_baseline: dict = {}
        self._autosave_job = None
        self._save_pending = False
        self._last_save = None
        self._icon_canvases = []
        self._closing = False
        self.current_screen = None
        self.all_forms = []
        self.backup_key_path: Path | None = None
        self.settings_path = Path(workspace.folder) / "workspace-settings.json"
        self._load_settings()
        root.title("Taxora")
        fit_window(root, 1240, 800, 1000, 640)
        if self._window_geometry:
            try:
                root.geometry(self._window_geometry)
            except tk.TclError:
                pass
        self.palette = ui_theme.apply_theme(root, self.mode, self.accent)
        if self.palette is None:
            maker = getattr(ui_theme, "palette", None)
            self.palette = maker(self.mode, self.accent) if maker is not None else None
        self.status = tk.StringVar(value="Open or create a client to begin.")
        self.header_bar = ttk.Frame(root, style="Header.TFrame", padding=(14, 9))
        self.header_bar.pack(side=tk.TOP, fill=tk.X)
        ttk.Label(self.header_bar, text="TAXORA", style="Brand.TLabel").pack(side=tk.LEFT)
        self.header = ttk.Label(self.header_bar, text="No client open", style="HeaderMuted.TLabel", padding=(18, 0))
        self.header.pack(side=tk.LEFT)
        ttk.Label(self.header_bar, text="Review every figure before filing · No e-filing",
                  style="HeaderMuted.TLabel").pack(side=tk.RIGHT)
        ttk.Separator(root, orient=tk.HORIZONTAL).pack(side=tk.TOP, fill=tk.X)
        self.status_bar = ttk.Frame(root, style="Status.TFrame", padding=(10, 5))
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_icon = tk.Canvas(self.status_bar, width=16, height=16, highlightthickness=0, bd=0,
                                     background=self._icon_palette_color("surface", "#F8FAFC"))
        self.status_icon.pack(side=tk.LEFT, padx=(0, 6))
        self._icon_canvases.append((self.status_icon, "surface", 16))
        self.status_label = ttk.Label(self.status_bar, textvariable=self.status, style="Status.TLabel", anchor="w")
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(self.status_bar, text=release_scope.scope_label(), style="HeaderMuted.TLabel").pack(side=tk.RIGHT)
        self.main = ttk.Frame(root)
        self.main.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        side = ttk.Frame(self.main, style="Sidebar.TFrame", padding=(8, 10))
        side.pack(side=tk.LEFT, fill=tk.Y)
        ttk.Label(side, text="WORKSPACE", style="HeaderMuted.TLabel", padding=(8, 0, 8, 8)).pack(anchor="w")
        self.body = ttk.Frame(self.main, padding=(4, 0, 0, 0))
        self.body.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.frames, self.buttons = {}, {}
        for index, name in enumerate(SCREENS, start=1):
            b = ttk.Button(side, text=f"{name}   Ctrl+{index}", style="Nav.TButton",
                           command=lambda n=name: self.show(n))
            b.pack(fill=tk.X, pady=1)
            self.buttons[name] = b
            root.bind(f"<Control-Key-{index}>", lambda _e, n=name: self.show(n))
            self.frames[name] = ttk.Frame(self.body, padding=10)
        if release_scope.states_active():
            ttk.Button(side, text="State returns", style="Nav.TButton",
                       command=lambda: open_states(root, self)).pack(fill=tk.X, pady=(10, 1))
        self._window_2026 = None
        ttk.Button(side, text="2026 entry", style="Nav.TButton", command=self.open_2026).pack(fill=tk.X, pady=(10, 1))
        root.bind("<Control-s>", lambda _e: self.save())
        root.bind("<Control-n>", lambda _e: self.new_client())
        root.bind("<Control-o>", lambda _e: self._focus_clients())
        root.bind("<Control-f>", lambda _e: self._focus_form_search())
        root.bind("<F6>", lambda _e: self._move_focus(forward=True))
        root.bind("<Shift-F6>", lambda _e: self._move_focus(forward=False))
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        for name in SCREENS:
            getattr(self, f"_build_{name.lower()}")(self.frames[name])
        self._style_widgets()
        self.show("Clients")
        self.refresh_clients()
        self._update_title()
        self._refresh_save_icon()

    # ---- settings, theme and shell ----
    def _load_settings(self):
        self.mode, self.accent = "Light", "Green"
        self.preview_pref, self._window_geometry = False, ""
        try:
            data = json.loads(self.settings_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        if data.get("theme") in MODES:
            self.mode = data["theme"]
        if data.get("accent") in ACCENTS:
            self.accent = data["accent"]
        if data.get("preview") is True:
            self.preview_pref = True
        pane = data.get("grid_pane")
        if isinstance(pane, (int, float)) and not isinstance(pane, bool) and 0.15 <= pane <= 0.8:
            self.grid_pane_ratio = float(pane)
        geometry = data.get("window_geometry")
        if isinstance(geometry, str) and re.fullmatch(r"\d{3,5}x\d{3,5}[+-]\d+[+-]\d+", geometry):
            self._window_geometry = geometry
        if not self.ws.preparer and isinstance(data.get("preparer"), str):
            self.ws.preparer = data["preparer"].strip()
        template_dir = data.get("template_dir")
        if self.ws.template_dir is None and isinstance(template_dir, str) and template_dir.strip():
            self.ws.template_dir = Path(template_dir)
        key_path = data.get("backup_key_path")
        if self.ws.backup_key is None and isinstance(key_path, str) and key_path.strip():
            path = Path(key_path)
            try:
                key = path.read_bytes()
            except OSError:
                key = b""
            if len(key) == 32:
                self.ws.backup_key, self.backup_key_path = key, path

    def _save_settings(self):
        self.mode = self.mode if isinstance(self.mode, str) and self.mode in MODES else "Light"
        self.accent = self.accent if isinstance(self.accent, str) and self.accent in ACCENTS else "Green"
        preparer = self.ws.preparer if isinstance(self.ws.preparer, str) else ""
        template = self.ws.template_dir
        data = {"theme": self.mode, "accent": self.accent, "preparer": preparer,
                "template_dir": str(template) if isinstance(template, (str, Path)) and str(template) else "",
                "backup_key_path": str(self.backup_key_path) if self.backup_key_path else "",
                "preview": bool(getattr(self, "preview_pref", False)), "window_geometry": self._current_geometry(),
                "grid_pane": getattr(self, "grid_pane_ratio", None)}
        try:
            self.settings_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError as exc:
            self.say(f"Settings could not be saved: {exc}", error=True)

    def _current_geometry(self):
        try:
            value = self.root.geometry()
        except (tk.TclError, AttributeError):
            return ""
        return value if isinstance(value, str) and re.fullmatch(r"\d{3,5}x\d{3,5}[+-]\d+[+-]\d+", value) else ""

    def _style_widgets(self):
        p = self.palette
        if p is None:
            return
        try:
            self.form_list.configure(background=p.surface, foreground=p.text,
                                     selectbackground=p.selection, selectforeground=p.selection_text,
                                     highlightbackground=p.border, highlightcolor=p.focus)
        except (AttributeError, tk.TclError):
            pass
        for screen in (self.entry, self.grid, self.preview):
            if screen is not None and hasattr(screen, "apply_palette"):
                try:
                    screen.apply_palette(p)
                except tk.TclError:
                    pass

    def _apply_theme(self):
        self.palette = ui_theme.apply_theme(self.root, self.mode, self.accent)
        if self.palette is None:
            maker = getattr(ui_theme, "palette", None)
            self.palette = maker(self.mode, self.accent) if maker is not None else None
        self._style_widgets()
        self._refresh_save_icon()

    def _icon_palette_color(self, attr, fallback):
        color = getattr(self.palette, attr, None)
        return color if isinstance(color, str) and color else fallback

    def save_icon_state(self):
        """Current save icon name from the dirty flag, pending autosave and last save."""
        return ui_icons.save_icon_state(dirty=bool(self.ws.dirty), pending=self._save_pending,
                                        last=self._last_save)

    def _refresh_save_icon(self):
        state = self.save_icon_state()
        self._save_state = state
        attr = {"saved": "accent", "autosaved": "accent", "unsaved": "warning"}.get(state, "muted")
        color = self._icon_palette_color(attr, "#475569")
        for canvas, background_attr, size in getattr(self, "_icon_canvases", ()):
            background = self._icon_palette_color(background_attr, "#F8FAFC")
            try:
                canvas.configure(background=background)
                ui_icons.draw_icon(canvas, state, size=size, color=color, background=background)
            except (tk.TclError, AttributeError, TypeError):
                pass
        self._update_header()

    def _header_text(self):
        """Always show client, year, return type, save state, preparer and filing eligibility in the header."""
        client = self.ws.store.client if self.ws.store is not None else None
        if not client:
            return "No client open"
        if self.ws.encrypted:
            kind = "encrypted"
        elif self.ws.v2:
            kind = "synthetic, schema version 2"
        else:
            kind = "real data, file not encrypted" if not client["synthetic"] else "synthetic"
        saved = {"saved": "Saved", "autosaved": "Autosaved", "unsaved": "Unsaved changes"}.get(self.save_icon_state(), "Not saved")
        preparer = self.ws.preparer if isinstance(self.ws.preparer, str) else ""
        by = f"  -  Preparer: {preparer.strip()}" if preparer.strip() else ""
        return (f"{client['client_number']}  {client['display_name']}  -  {client['entity_type']}  -  {self.ws.year}"
                f"  ({kind})  -  {saved}  -  Draft, not for filing{by}")

    def _update_header(self):
        if getattr(self, "header", None) is None:
            return
        try:
            self.header.configure(text=self._header_text())
        except tk.TclError:
            pass

    def _update_title(self):
        client = self.ws.store.client if self.ws.store is not None else None
        if client:
            dirty = " *" if self.ws.dirty else ""
            self.root.title(f"Taxora — {client['display_name']} — {self.ws.year}{dirty}")
        else:
            self.root.title("Taxora — Tax Preparation")

    def _move_focus(self, *, forward=True):
        widget = self.root.focus_get() or self.root
        try:
            target = widget.tk_focusNext() if forward else widget.tk_focusPrev()
        except (AttributeError, tk.TclError):
            return "break"
        if target is not None:
            target.focus_set()
        return "break"

    def show(self, name):
        if name not in self.frames:
            return
        if name in ("Forms", "Problems", "Print", "Backup", "Audit", "Approvals") and self.ws.store is None:
            self.say("Open a client first.", error=True)
            name = "Clients"
        if self.current_screen is not None and name != self.current_screen:
            self._flush_entry()
            if self.ws.store is not None and self.ws.dirty:
                self._schedule_autosave()
        self.current_screen = name
        for screen, button in self.buttons.items():
            button.configure(style="NavActive.TButton" if screen == name else "Nav.TButton")
        for frame in self.frames.values():
            frame.pack_forget()
        self.frames[name].pack(fill=tk.BOTH, expand=True)
        if name == "Forms":
            self.refresh_forms()
        elif name == "Problems":
            self.refresh_problems()
        elif name == "Audit":
            self.refresh_audit()
        elif name == "Print":
            self.refresh_print()
        elif name == "Approvals":
            self._guard(self.approvals.refresh)

    def say(self, text, *, error=False):
        self.status.set(text)
        if hasattr(self, "status_label"):
            self.status_label.configure(style="StatusError.TLabel" if error else "Status.TLabel")
        if error:
            try:
                self.root.bell()
            except tk.TclError:
                pass

    def _show_error(self, exc):
        messagebox.showerror("Taxora", str(exc))
        self.say(str(exc), error=True)

    def _guard(self, action):
        try:
            return action()
        except VersionConflict as exc:
            messagebox.showerror("Saved elsewhere", f"{exc}\nReopen the client to load the newer version before editing.")
            self.say("The client was saved in another window. Reopen it before editing.", error=True)
        except Exception as exc:
            self._show_error(exc)
        return None

    def _focus_clients(self):
        self.show("Clients")
        try:
            self.client_tree.focus_set()
            rows = self.client_tree.get_children()
            if rows and not self.client_tree.selection():     # arrow keys and Enter do nothing until a row has the focus
                self.client_tree.selection_set(rows[0])
                self.client_tree.focus(rows[0])
        except tk.TclError:
            pass
        return "break"

    def _focus_form_search(self):
        if self.ws.store is None:
            self.say("Open a client first.", error=True)
            return "break"
        self.show("Forms")
        try:
            self.form_filter_entry.focus_set()
            self.form_filter_entry.select_range(0, tk.END)
        except (AttributeError, tk.TclError):
            pass
        return "break"

    # ---- Clients ----
    def _build_clients(self, f):
        cols = ("number", "code", "name", "entity", "years", "data")
        holder = ttk.Frame(f)
        holder.pack(fill=tk.BOTH, expand=True)
        self.client_tree = ttk.Treeview(holder, columns=cols, show="headings", selectmode="browse", height=18)
        for column, width in zip(cols, (90, 110, 320, 90, 140, 130)):
            self.client_tree.heading(column, text=column.capitalize(), anchor="w")
            self.client_tree.column(column, width=column_width(f, width), anchor="w")
        bar = ttk.Scrollbar(holder, orient=tk.VERTICAL, command=self.client_tree.yview)
        self.client_tree.configure(yscrollcommand=bar.set)
        self.client_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        bar.pack(side=tk.RIGHT, fill=tk.Y)
        self.client_tree.bind("<Double-1>", lambda _e: self.open_selected())
        self.client_tree.bind("<Return>", lambda _e: self.open_selected())
        actions = ttk.Frame(f)
        actions.pack(side=tk.BOTTOM, fill=tk.X, pady=(8, 0), before=holder)    # a short window shrinks the table, not the buttons
        ttk.Button(actions, text="Open  (Enter)", style="Primary.TButton", command=self.open_selected).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(actions, text="New client...  (Ctrl+N)", command=self.new_client).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="Refresh", command=self.refresh_clients).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="Encrypt selected...", command=self.encrypt_selected).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="Change password...", command=self.change_password_selected).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="Remove password...", command=self.remove_password_selected).pack(side=tk.LEFT, padx=2)
        self.client_paths = {}

    def refresh_clients(self):
        rows, problems = self.ws.clients()
        self.client_tree.delete(*self.client_tree.get_children())
        self.client_paths = {}
        for i, r in enumerate(rows):
            if r["encrypted"]:
                years, data = "", "ENCRYPTED"
            else:
                years = ", ".join(map(str, r["years"])) or "none"
                data = "REAL (unencrypted)" if r["real_data"] else "synthetic"
            self.client_tree.insert("", "end", iid=str(i), values=(r["number"], r["code"], r["name"], r["entity"], years, data))
            self.client_paths[str(i)] = r["path"]
        empty_note(self.client_tree, "No clients in this folder yet.\nChoose New client (Ctrl+N) to add the first one.")
        if problems:
            self.say(f"{len(problems)} file(s) in the folder are not valid client files.", error=True)

    def open_section_g(self):
        if self.ws.store is None or self.entry_form != "6765":
            return None
        from taxora.ui.section_g_screen import SectionGDialog

        def saved(result):
            self._save_now(announce=False)
            self.refresh_forms()
            if result is None:
                self.say("Section G entries removed.")
            else:
                note = " Rows past 15 need an attachment sheet." if result["attachment_sheet_required"] else ""
                self.say(f"Section G saved; line 48 is {result['lines']['48']:.2f}. It prints with Form 6765.{note}")

        return SectionGDialog(self.root, self.ws, saved, palette=self.palette)

    def _clear_entry(self):
        if hasattr(self, "section_g_button"):
            self.section_g_button.pack_forget()
        self.entry = None
        self.hoa = None
        self.grid = None
        if self.preview is not None:
            self.toggle_preview()
        self.entry_form = None
        self.entry_baseline = {}
        for child in self.form_host.winfo_children():
            child.destroy()

    def _open_path(self, path):
        try:
            protected = encrypted_storage.is_password_encrypted(path)
        except OSError as exc:
            self._show_error(exc)
            return
        if protected:
            PasswordDialog(self.root, "Open encrypted client", f"Password for {Path(path).name}",
                           lambda password: self.ws.open_client(path, password), self._client_opened,
                           action_label="Open", palette=self.palette)
            return
        client = self._guard(lambda: self.ws.open_client(path))
        if client:
            self._client_opened(client)

    def _client_opened(self, client):
        self._clear_entry()
        self.say(f"Opened {client['display_name']}.")
        self._last_save, self._save_pending = None, False
        self._refresh_save_icon()
        self._update_header()
        self.show("Forms")
        primary = self.ws.primary_form()
        if primary in self.form_keys:
            self.pick_form(primary)
        if self.preview_pref and self.preview is None:
            self.toggle_preview(remember=False)
        self._update_title()

    def open_selected(self):
        selection = self.client_tree.selection()
        if not selection:
            return
        if not self._confirm_leave():
            return
        path = self.client_paths.get(selection[0])
        if path:
            self._open_path(path)

    def encrypt_selected(self):
        selection = self.client_tree.selection()
        path = self.client_paths.get(selection[0]) if selection else None
        if not path:
            self.say("Select a client on the list first.", error=True)
            return
        try:
            if encrypted_storage.is_password_encrypted(path):
                self.say("That client file is already encrypted.")
                return
        except OSError as exc:
            self._show_error(exc)
            return
        if self.ws.store is not None and Path(self.ws.store.path) == Path(path).resolve():
            if not self._confirm_leave() or self._guard(lambda: self.ws.close() or True) is None:
                return
            self._clear_entry()
            self.header.configure(text="No client open")
            self._update_title()
        self.encrypt_path(path)

    def _selected_encrypted(self):
        """The selected encrypted client's path, closed if it was the open one; None (with a message) otherwise."""
        selection = self.client_tree.selection()
        path = self.client_paths.get(selection[0]) if selection else None
        if not path:
            self.say("Select a client on the list first.", error=True)
            return None
        try:
            if not encrypted_storage.is_password_encrypted(path):
                self.say("That client file is not encrypted.")
                return None
        except OSError as exc:
            self._show_error(exc)
            return None
        if self.ws.store is not None and Path(self.ws.store.path) == Path(path).resolve():
            if not self._confirm_leave() or self._guard(lambda: self.ws.close() or True) is None:
                return None
            self._clear_entry()
            self.header.configure(text="No client open")
            self._update_title()
        return path

    def change_password_selected(self):
        path = self._selected_encrypted()
        if not path:
            return

        def done(_result):
            self.refresh_clients()
            self.say("Password changed. Earlier backups still need the old password.")

        def check(current):
            encrypted_storage._decrypt_password(path, current)   # refuses a wrong password before asking for a new one
            return current

        def ask_new(current):
            PasswordDialog(self.root, "New password",
                           "A lost password cannot be recovered. Earlier backups keep the old password.",
                           lambda new: self.ws.change_password(path, current, new), done,
                           confirm=True, action_label="Change", palette=self.palette)

        PasswordDialog(self.root, "Current password", f"Current password for {Path(path).name}",
                       check, ask_new, action_label="Continue", palette=self.palette)

    def remove_password_selected(self):
        path = self._selected_encrypted()
        if not path:
            return
        if not messagebox.askyesno("Remove password", "The client file will be saved unencrypted on this computer. "
                                   "Continue?", default="no"):
            return

        def done(_result):
            self.refresh_clients()
            self.say("Password removed. The client file is now unencrypted.")

        PasswordDialog(self.root, "Remove password", f"Password for {Path(path).name}",
                       lambda password: self.ws.remove_password(path, password), done,
                       action_label="Remove", palette=self.palette)

    def encrypt_path(self, path):
        def done(_result):
            self.refresh_clients()
            self.say("Client file encrypted. Its password is now needed to open it.")

        PasswordDialog(self.root, "Encrypt client file",
                       "A lost password cannot be recovered: the client data would be lost.\n"
                       "The unencrypted file is replaced (ordinary delete, not a secure wipe). "
                       "Earlier backups and other copies stay as they are.",
                       lambda password: self.ws.encrypt_client(path, password), done,
                       confirm=True, action_label="Encrypt", palette=self.palette)

    def new_client(self):
        if not self._confirm_leave():
            return
        win = tk.Toplevel(self.root)
        win.title("New client")
        win.transient(self.root)
        win.configure(background=self.palette.background if self.palette is not None else None)
        win.resizable(False, False)
        panel = ttk.Frame(win, padding=14)
        panel.pack(fill=tk.BOTH, expand=True)
        vars_ = {k: tk.StringVar() for k in ("number", "code", "name")}
        entity, real = tk.StringVar(value=ENTITY_TYPES[0]), tk.BooleanVar(value=False)
        entries = []
        for row, (label, key) in enumerate((("Client number", "number"), ("Client code", "code"), ("Name", "name"))):
            ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", padx=(0, 10), pady=4)
            entry = ttk.Entry(panel, textvariable=vars_[key], width=38)
            entry.grid(row=row, column=1, padx=4, pady=4)
            entries.append(entry)
        ttk.Label(panel, text="Return type").grid(row=3, column=0, sticky="w", pady=4)
        ttk.Combobox(panel, textvariable=entity, values=ENTITY_TYPES, state="readonly", width=16).grid(
            row=3, column=1, sticky="w", padx=4, pady=4)
        ttk.Checkbutton(panel, variable=real, text="This is a real client (the file is created unencrypted)").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=8)
        buttons = ttk.Frame(panel)
        buttons.grid(row=5, column=0, columnspan=2, sticky="e", pady=(8, 0))

        def create(_event=None):
            number = vars_["number"].get() if isinstance(vars_["number"].get(), str) else ""
            code = vars_["code"].get() if isinstance(vars_["code"].get(), str) else ""
            name = vars_["name"].get() if isinstance(vars_["name"].get(), str) else ""
            if real.get() and not messagebox.askyesno("Real client data", "Real taxpayer data will be saved unencrypted on this computer. Continue?", parent=win):
                return
            path = self._guard(lambda: self.ws.create_client(number=number, code=code, name=name,
                                                             entity=entity.get(), real_data=real.get()))
            if path:
                win.destroy()
                self.refresh_clients()
                self.say("Client created. Select it and click Open. (Press Enter to open.)")
                if real.get() and messagebox.askyesno("Encrypt this client?",
                                                      "Protect the new client file with a password now?"):
                    self.encrypt_path(path)
            return "break"

        ttk.Button(buttons, text="Cancel", command=win.destroy).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(buttons, text="Create", style="Primary.TButton", command=create).pack(side=tk.RIGHT)
        for entry in entries:
            entry.bind("<Return>", create)
        win.bind("<Escape>", lambda _e: win.destroy())
        win.protocol("WM_DELETE_WINDOW", win.destroy)
        win.update_idletasks()
        if isinstance(entries[0].winfo_toplevel(), tk.Toplevel):
            x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - win.winfo_reqwidth()) // 2)
            y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - win.winfo_reqheight()) // 3)
            win.geometry(f"+{x}+{y}")
        win.grab_set()
        entries[0].focus_set()

    # ---- Forms ----
    def _build_forms(self, f):
        self.form_keys = []
        f.columnconfigure(1, weight=1)
        f.rowconfigure(0, weight=1)
        left = self.form_side = ttk.Frame(f)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        ttk.Label(left, text="Search forms, boxes or words such as wages",
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 3))
        self.form_filter = tk.StringVar(value="")
        self.form_filter_entry = ttk.Entry(left, textvariable=self.form_filter, width=34)
        self.form_filter_entry.pack(fill=tk.X, pady=(0, 5))
        self.form_filter.trace_add("write", lambda *_: self._search_soon())
        self._search_job = None
        self.form_filter_entry.bind("<Return>", lambda _e: self._search_now())
        list_frame = ttk.Frame(left)
        list_frame.pack(fill=tk.BOTH, expand=True)
        self.form_list = tk.Listbox(list_frame, width=34, exportselection=False, activestyle="none",
                                    font=("Segoe UI", 10), relief="flat", highlightthickness=1,
                                    selectmode="browse")
        self.form_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.form_list.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.form_list.configure(yscrollcommand=scrollbar.set)
        self.form_list.bind("<<ListboxSelect>>", lambda _e: self.pick_form())
        self.form_host = ttk.Frame(f)
        self.form_host.grid(row=0, column=1, sticky="nsew")
        bar = ttk.Frame(f)
        bar.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        self.save_icon_canvas = tk.Canvas(bar, width=18, height=18, highlightthickness=0, bd=0,
                                          background=self._icon_palette_color("background", "#F8FAFC"))
        self.save_icon_canvas.pack(side=tk.LEFT, padx=(0, 4))
        self._icon_canvases.append((self.save_icon_canvas, "background", 18))
        self._refresh_save_icon()
        ttk.Button(bar, text="Save  (Ctrl+S)", style="Primary.TButton", command=self.save).pack(side=tk.LEFT)
        self.form_title = ttk.Label(bar, text="Select a form", style="Heading.TLabel", padding=(12, 0))
        self.form_title.pack(side=tk.LEFT)
        self.calc_button = ttk.Button(bar, text="Calculate...", command=self.open_calculation, state="disabled")
        self.calc_button.pack(side=tk.RIGHT)
        self.section_g_button = ttk.Button(bar, text="Section G components...  (Alt+G)", command=self.open_section_g)
        self.preview_button = ttk.Button(bar, text="Live preview  (F8)", command=self.toggle_preview)
        self.preview_button.pack(side=tk.RIGHT, padx=6)
        self.list_button = ttk.Button(bar, text="Forms list", command=self.toggle_form_list)
        self.root.bind("<F8>", lambda _e: self.toggle_preview())
        self.root.bind("<Alt-g>", lambda _e: self.open_section_g())

    def toggle_preview(self, *, remember=True):
        """Switch the live preview on or off (F8). The last choice is remembered in workspace-settings.json."""
        if self.preview is not None:
            self.preview.destroy()
            self.preview = None
            self.list_button.pack_forget()
            self.form_side.grid()
            self.frames["Forms"].columnconfigure(2, weight=0, uniform="")
            self.frames["Forms"].columnconfigure(1, weight=1, uniform="")
            self.preview_button.configure(text="Live preview  (F8)")
            if remember:
                self.preview_pref = False
                self._save_settings()
        elif self.ws.store is None:
            return self.say("Open a client first.", error=True)
        else:
            from taxora.ui.preview_panel import PreviewPanel
            if self.current_screen != "Forms":
                self.show("Forms")
            f = self.frames["Forms"]
            self.preview = PreviewPanel(f, self.ws, palette=self.palette, on_close=self.toggle_preview)
            self.preview.grid(row=0, column=2, sticky="nsew", padx=(10, 0))
            f.columnconfigure(1, weight=5, uniform="work")
            f.columnconfigure(2, weight=4, uniform="work")
            if self.root.winfo_width() < 1700:
                self.form_side.grid_remove()               # the entry screen and the page need the room; Forms list brings it back
                self.list_button.pack(side=tk.RIGHT)
            self.preview_button.configure(text="Hide preview  (F8)")
            if remember:
                self.preview_pref = True
                self._save_settings()
            self._preview_form(self.entry_form)

    def toggle_form_list(self):
        if self.form_side.winfo_ismapped():
            self.form_side.grid_remove()
        else:
            self.form_side.grid()
            self.form_filter_entry.focus_set()

    def _preview_form(self, form, name=None):
        """Point the preview at what is being edited; name is an entry field such as 1040:p1:1a."""
        if self.preview is None or not form:
            return
        if name:
            _form, page, line = name.split(":", 2)
            self.preview.show(form, 0, int(page[1:]), line)
        elif form.startswith("grid:"):
            filled = [f for f, _line in self.grid.result.routed.get(form[5:], {})] if self.grid is not None else []
            self.preview.show("8949" if form == "grid:8949" and filled else filled[0] if filled else self.ws.primary_form())
        elif form in form_screens.TITLES:
            self.preview.show(form)

    def _follow_grid(self, row, part):
        """The preview follows the grid's active cell to the line it reaches."""
        if self.preview is None or self.grid is None:
            return
        from taxora.preview import entry_target
        found = entry_target(self.grid.key, row, part, self.grid.result)
        if found:
            form, sheet, page, line = found
            self.preview.show(form, sheet, page, line)

    def refresh_forms(self):
        self.all_forms = self.ws.forms()
        self._render_form_list()

    def _search_soon(self):
        """The search reads every form's captions (up to half a second), so it waits for a pause in the typing."""
        if self._search_job is not None:
            self.root.after_cancel(self._search_job)
        self._search_job = self.root.after(SEARCH_PAUSE_MS, self._search_now)

    def _search_now(self):
        if self._search_job is not None:
            self.root.after_cancel(self._search_job)
            self._search_job = None
            self._render_form_list()

    def _render_form_list(self):
        raw = self.form_filter.get() if hasattr(self, "form_filter") else ""
        needle = raw.strip().casefold() if isinstance(raw, str) else ""
        self.form_list.delete(0, tk.END)
        self.form_keys = []
        self.form_matches = {}
        if needle:
            # Also match field names, source boxes and plain words: "wages" finds Form 1040 line 1a
            # (W-2 box 1), "social security" finds line 6a, and so on.
            for form_key, _title, field_name, field_label in form_screens.find_fields(raw, limit=60):
                self.form_matches.setdefault(form_key, (field_name, field_label))
        for key, grid in entry_grids.GRIDS.items() if self.ws.grids_available() is True else ():
            words = " ".join([grid.title, grid.item] + [p.label for p in grid.parts]).casefold()
            if not needle or needle in words:
                rows = len(self.ws.grid_rows(key))
                self.form_keys.append("grid:" + key)
                self.form_list.insert(tk.END, f"{grid.title}   ({rows})" if rows else grid.title)
        for item in self.all_forms:
            label = f"{item['title']}   ({item['entered']})" if item["entered"] else item["title"]
            title_hit = not needle or needle in label.casefold() or needle in item["form"].casefold()
            match = self.form_matches.get(item["form"])
            if needle and not title_hit and match is None:
                continue
            if match is not None and needle:
                hint = match[1] if len(match[1]) <= 80 else match[1][:77] + "..."
                label = f"{label}  ·  {hint}"
            self.form_keys.append(item["form"])
            self.form_list.insert(tk.END, label)
        if self.entry_form in self.form_keys:
            index = self.form_keys.index(self.entry_form)
            self.form_list.selection_clear(0, tk.END)
            self.form_list.selection_set(index)
            self.form_list.see(index)

    def pick_form(self, form=None, focus=None):
        if form is None:
            selection = self.form_list.curselection()
            if not selection:
                return
            form = self.form_keys[selection[0]]
        if form.startswith("grid:"):
            return self.pick_grid(form[5:], focus)
        self._flush_entry()
        for widget in self.form_host.winfo_children():
            widget.destroy()
        scroll = _Scrolled(self.form_host)
        scroll.pack(fill=tk.BOTH, expand=True)
        try:
            self.entry = ReturnEntryScreen(scroll.inner, tax_year=self.ws.year, sections=form_screens.sections_for(form),
                                           values=self.ws.values(form), palette=self.palette, on_change=self._entry_changed)
        except TypeError:
            self.entry = ReturnEntryScreen(scroll.inner, tax_year=self.ws.year, sections=form_screens.sections_for(form),
                                           values=self.ws.values(form))
        self.entry.pack(fill=tk.BOTH, expand=True)
        self.hoa = self.grid = None
        self.entry_form = form
        self.entry_baseline = dict(self.entry.values())
        if hasattr(self, "calc_button"):
            self.calc_button.configure(state="normal" if form in form_calcs.CALCS else "disabled")
        if form == "6765":
            self.section_g_button.pack(side=tk.RIGHT)
        else:
            self.section_g_button.pack_forget()
        if focus is None and hasattr(self, "form_filter"):
            query = self.form_filter.get()
            if isinstance(query, str) and query.strip():
                match = getattr(self, "form_matches", {}).get(form)
                focus = match[0] if match else None
        if form in self.form_keys:
            index = self.form_keys.index(form)
            self.form_list.selection_clear(0, tk.END)
            self.form_list.selection_set(index)
            self.form_list.see(index)
        if hasattr(self, "form_title"):
            entered = next((item["entered"] for item in self.all_forms if item["form"] == form), 0)
            self.form_title.configure(text=f"{form_screens.TITLES.get(form, form)}" + (f" · {entered} lines entered" if entered else ""))
        if focus:
            self.entry.focus_field(focus)
        for name, widget in getattr(self.entry, "_entries", {}).items():
            widget.bind("<FocusIn>", lambda _e, n=name, k=form: self._preview_form(k, n), add="+")
        self._preview_form(form, focus)
        self._update_title()

    def pick_grid(self, key, focus=None):
        """Open a spreadsheet entry screen (W-2, 1099-R, sales and others)."""
        from taxora.ui.grid_screen import GridScreen
        self._flush_entry()
        for widget in self.form_host.winfo_children():
            widget.destroy()
        self.entry = self.hoa = None
        self.entry_baseline = {}
        self.entry_form = "grid:" + key
        self.grid = GridScreen(self.form_host, self.ws, key, palette=self.palette, on_change=self._grid_changed,
                               on_jump=self._jump_line, say=self.say, scroller=_Scrolled, on_place=self._follow_grid,
                               pane_ratio=getattr(self, "grid_pane_ratio", None), on_ratio=self._grid_ratio_changed)
        self.grid.pack(fill=tk.BOTH, expand=True)
        self.calc_button.configure(state="disabled")
        self.section_g_button.pack_forget()
        self.form_title.configure(text=entry_grids.GRIDS[key].title)
        self._mark_form(self.entry_form)
        if focus:
            self.grid.focus_field(focus)
        else:
            self.grid.select(0, 0)
        self._preview_form(self.entry_form)
        self._update_title()

    def _mark_form(self, key):
        if key in self.form_keys:
            index = self.form_keys.index(key)
            self.form_list.selection_clear(0, tk.END)
            self.form_list.selection_set(index)
            self.form_list.see(index)

    def _grid_changed(self):
        if self.preview is not None:
            self.preview.refresh()
        self._last_save = None
        self._schedule_autosave()
        self._update_title()

    def _grid_ratio_changed(self, ratio):
        """Keep the dragged grid/detail split in workspace-settings.json."""
        self.grid_pane_ratio = ratio
        self._save_settings()

    def _jump_line(self, form, line):
        if self.preview is not None:                       # with the preview open, the line is shown there and the grid stays
            name = self.ws._grid_field(form, line)
            return self._preview_form(form, name)
        self._flush_entry()
        self.refresh_forms()
        self.pick_form(form, focus=self.ws._grid_field(form, line))

    def pick_hoa(self, focus=None):
        """Open the Form 1120-H qualification entry screen (HOA diagnostics targets)."""
        from taxora.ui.hoa_screen import HoaScreen
        self._flush_entry()
        for widget in self.form_host.winfo_children():
            widget.destroy()
        scroll = _Scrolled(self.form_host)
        scroll.pack(fill=tk.BOTH, expand=True)
        self.hoa = HoaScreen(scroll.inner, mode=None)
        self.hoa.pack(fill=tk.BOTH, expand=True)
        self.entry = self.grid = None
        self.entry_form = "hoa_1120h"
        if hasattr(self, "calc_button"):
            self.calc_button.configure(state="disabled")
        self.entry_baseline = {}
        self.form_list.selection_clear(0, tk.END)
        if hasattr(self, "form_title"):
            self.form_title.configure(text="Form 1120-H · HOA qualification")
        if focus:
            self.hoa.focus_field(focus)
        self._update_title()

    def run_calculation(self, form, answers, reviewed):
        """Figure the open form and show the results; returns True when the screen was updated."""
        self._flush_entry()
        try:
            self.ws.calculate(form, answers, reviewed=reviewed)
        except ValueError as exc:
            messagebox.showerror("Not calculated", f"{exc}\n\nNothing was changed.")
            return False
        self.entry = None          # the rebuilt screen must not write the old widget values back over the results
        self.pick_form(form)
        self._schedule_autosave()
        self.say("Calculated. Check every figure against the form instructions before printing.")
        return True

    def open_calculation(self):
        """Ask the facts the printed boxes do not hold, then calculate (keyboard: Enter runs, Escape closes)."""
        form = self.entry_form
        calc = form_calcs.CALCS.get(form)
        if calc is None or self.ws.store is None:
            return
        win = tk.Toplevel(self.root)
        win.title(f"Calculate {form_screens.TITLES[form]}")
        win.transient(self.root)
        body = ttk.Frame(win, padding=12)
        body.pack(fill=tk.BOTH, expand=True)
        ttk.Label(body, text=calc.scope, wraplength=460).pack(anchor="w", pady=(0, 8))
        answers = {}
        for q in calc.questions:
            ttk.Label(body, text=q.label, wraplength=460).pack(anchor="w")
            var = tk.StringVar(value="no" if q.kind == "yesno" else "")
            if q.kind in ("money", "text"):
                widget = ttk.Entry(body, textvariable=var, width=30)
            else:
                widget = ttk.Combobox(body, textvariable=var, state="readonly", width=28,
                                      values=q.choices or ("no", "yes"))
            widget.pack(anchor="w", pady=(0, 6))
            answers[q.key] = var
        reviewed = tk.BooleanVar(value=False)
        ttk.Checkbutton(body, text="I have reviewed the entries on this form and these answers",
                        variable=reviewed).pack(anchor="w", pady=(4, 8))

        def go(_event=None):
            if self.run_calculation(form, {k: v.get().strip() for k, v in answers.items()}, bool(reviewed.get())):
                win.destroy()
            return "break"

        buttons = ttk.Frame(body)
        buttons.pack(fill=tk.X)
        ttk.Button(buttons, text="Cancel", command=win.destroy).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(buttons, text="Calculate", style="Primary.TButton", command=go).pack(side=tk.RIGHT)
        win.bind("<Return>", go)
        win.bind("<Escape>", lambda _e: win.destroy())
        self.root.eval(f"tk::PlaceWindow {win} widget {self.root}")   # Windows would put it in the corner of the screen
        win.grab_set()
        win.focus_set()

    def _flush_entry(self):
        if getattr(self, "grid", None) is not None:
            self.grid.flush()
        # Write back only what the preparer changed on this screen. Writing every widget would overwrite values that
        # reached the workspace another way (a calculation result, an import) while this screen was open.
        if self.entry is not None and self.entry_form:
            base = getattr(self, "entry_baseline", {})
            changed = False
            for name, value in self.entry.values().items():
                if base.get(name) != value:
                    self.ws.set_value(self.entry_form, name, value)
                    base[name] = value
                    changed = True
            self.entry_baseline = base
            if changed:
                self._update_title()

    def _entry_changed(self):
        if self.preview is not None:
            self.preview.refresh()
        self._flush_entry()
        self._last_save = None
        self._schedule_autosave()

    def _schedule_autosave(self):
        if self.ws.store is None:
            self._refresh_save_icon()
            return
        self._cancel_autosave()
        self._autosave_job = self.root.after(AUTOSAVE_MS, self._autosave)
        self._save_pending = True
        self._refresh_save_icon()

    def _cancel_autosave(self):
        if self._autosave_job is not None:
            try:
                self.root.after_cancel(self._autosave_job)
            except tk.TclError:
                pass
            self._autosave_job = None
        self._save_pending = False
        if hasattr(self, "_icon_canvases"):
            self._refresh_save_icon()

    def _autosave(self):
        self._autosave_job = None
        self._save_pending = False
        if self.ws.store is None or not self.ws.dirty:
            self._refresh_save_icon()
            return
        self._flush_entry()
        try:
            snap = self.ws.store.autosave_draft(self.ws.year, self.ws._draft,
                                               expected_revision=self.ws._revision)
        except VersionConflict:
            self.say("Autosave stopped: this client was saved in another window. Your edits stay on screen. Use Save to review.", error=True)
            self._refresh_save_icon()
            return
        except Exception as exc:
            self.say(f"Autosave failed: {exc}", error=True)
            self._refresh_save_icon()
            return
        self.ws._revision = snap["revision"]
        try:
            self.ws.persist()
        except Exception as exc:
            self.say(f"Autosave failed: the encrypted file was not written: {exc}", error=True)
            self._refresh_save_icon()
            return
        self.ws.dirty = False
        self._last_save = "autosaved"
        revision = snap["revision"]
        self.say(f"Autosaved (revision {revision}).")
        self._refresh_save_icon()
        self._update_title()

    def open_2026(self):
        """The 2026 entry screens of the open client, in their own window."""
        if self.ws.store is None:
            self.say("Open a client first; 2026 entries are saved in the client file.", error=True)
            return
        if not self._leave_2026():
            return
        from taxora.screens_2026 import run_window
        self._window_2026 = self._guard(lambda: run_window(self.mode, parent=self.root, workspace=self.ws))

    def _leave_2026(self):
        """Save and close the 2026 window. False when the user chose to keep it open."""
        window, self._window_2026 = self._window_2026, None
        if window is None or not window.winfo_exists() or window.leave():
            return True
        self._window_2026 = window
        return False

    def _confirm_leave(self):
        if not self._leave_2026():
            return False
        self._flush_entry()
        if self.ws.store is not None and self.ws.dirty:
            answer = messagebox.askyesnocancel("Unsaved changes", "Save changes to this client first?")
            if answer is None:
                return False
            if answer:
                return self._save_now(announce=False)
        return True

    def _save_now(self, *, announce=True):
        if self.ws.store is None:
            return False
        self._flush_entry()
        self._cancel_autosave()
        revision = self._guard(self.ws.save)
        if revision is None:
            self._refresh_save_icon()
            return False
        self._last_save = "saved"
        if announce:
            self.say(f"Saved (revision {revision}).")
        self._refresh_save_icon()
        self._update_title()
        return True

    def save(self):
        if self.ws.store is None:
            return
        self._save_now(announce=True)

    def on_close(self):
        if self._closing:
            return
        self._cancel_autosave()
        if not self._confirm_leave():
            if self.ws.store is not None and self.ws.dirty:
                self._schedule_autosave()
            return
        self._save_settings()
        try:
            self.ws.close()
        except Exception as exc:     # an encrypted client that cannot be written stays open so close can be retried
            self._show_error(exc)
            return
        self._closing = True
        self.root.destroy()

    # ---- Approvals ----
    def _build_approvals(self, f):
        self.approvals = ApprovalsScreen(self, f)

    # ---- Problems ----
    def _build_problems(self, f):
        ttk.Label(f, text="Enter or double-click a row to jump to the field that fixes it.",
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 4))
        self.panel = DiagnosticsPanel(f, self.jump)
        self.panel.pack(fill=tk.BOTH, expand=True)

    def refresh_problems(self):
        self._flush_entry()
        self.panel.set_diagnostics(self.ws.diagnostics())

    def jump(self, screen, field):
        if screen == "hoa_1120h":
            self.show("Forms")
            self.pick_hoa(focus=field)
            return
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
        ttk.Label(f, text="Forms to include", style="Heading.TLabel").pack(anchor="w")
        self.print_checks = {}
        self.print_frame = ttk.Frame(f)
        self.print_frame.pack(fill=tk.X, pady=4)
        self.copy = tk.StringVar(value="client")
        row = ttk.Frame(f)
        row.pack(fill=tk.X, pady=(8, 4))
        ttk.Label(row, text="Copy").pack(side=tk.LEFT, padx=(0, 8))
        for choice in ("government", "client", "preparer"):
            ttk.Radiobutton(row, text=choice.capitalize(), value=choice, variable=self.copy).pack(side=tk.LEFT, padx=4)
        ttk.Button(f, text="Load Form 8949 transactions (CSV)...", command=self.load_8949).pack(anchor="w", pady=2)
        ttk.Button(f, text="Load K-1s (partnership or S-corporation allocation workpaper JSON)...", command=self.load_k1s).pack(anchor="w", pady=2)
        ttk.Button(f, text="Create PDF...", style="Primary.TButton", command=self.make_pdf).pack(anchor="w", pady=(8, 6))
        self.print_note = ttk.Label(f, text="", wraplength=900, justify="left")
        self.print_note.pack(anchor="w")

    def refresh_print(self):
        self._flush_entry()
        for widget in self.print_frame.winfo_children():
            widget.destroy()
        self.print_checks = {}
        for item in self.ws.forms():
            if item["entered"]:
                variable = tk.BooleanVar(value=True)
                self.print_checks[item["form"]] = variable
                ttk.Checkbutton(self.print_frame, text=f"{item['title']}  ({item['entered']} lines)", variable=variable).pack(anchor="w")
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
        try:
            text = Path(path).read_text(encoding="utf-8")
        except OSError as exc:
            self._show_error(exc)
            return
        count = self._guard(lambda: self.ws.import_8949_csv(text, name, ssn, reviewed=True))
        if count:
            self.say(f"Loaded {count} Form 8949 pages.")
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
        for partner in partners:
            tin = simpledialog.askstring("Schedule K-1", f"{who1} {partner}: SSN or TIN (item E):")
            pn = simpledialog.askstring("Schedule K-1", f"{who1} {partner}: name, address, city, state and ZIP code (item F):")
            if not tin or not pn:
                return
            extra_text = simpledialog.askstring(
                "Schedule K-1",
                f"{who1} {partner}: optional item values, or leave blank. Use key=value pairs separated by commas.\n"
                f"Examples: {prompt_help(k1_form)}")
            if extra_text is None:
                return
            try:
                extra = parse_header_answers(extra_text, k1_form)
            except ValueError as exc:
                messagebox.showerror("Schedule K-1", str(exc))
                return
            headers[partner] = {"A": ein, "B": pname, "E": tin, name_line: pn, **extra}
        if scorp:
            count = self._guard(lambda: self.ws.set_scorp_k1_from_allocation(result, reviewed=True, headers=headers))
        else:
            count = self._guard(lambda: self.ws.set_k1_from_allocation(result, reviewed=True, headers=headers))
        if count:
            self.say(f"Loaded {count} {who1.lower()} K-1s.")
            self.refresh_print()

    def make_pdf(self):
        self._flush_entry()
        chosen = [key for key, variable in self.print_checks.items() if variable.get()]
        dest = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if not dest:
            return
        result = self._guard(lambda: self.ws.print_set(chosen, copy=self.copy.get(), output=dest))
        if result:
            _, manifest = result
            self.print_note.configure(text=f"Wrote {manifest['pages']} pages to {dest}: " + ", ".join(f"{x['form']} p{x['first_page']}-{x['last_page']}" for x in manifest["forms"]))
            self.say("PDF created.")

    # ---- Backup ----
    def _build_backup(self, f):
        ttk.Button(f, text="Back up this client...", style="Primary.TButton", command=self.do_backup).pack(anchor="w", pady=4)
        ttk.Button(f, text="Restore a client from a backup...", command=self.do_restore).pack(anchor="w", pady=4)
        ttk.Label(f, text="An encrypted client is backed up under its own password. Other clients are backed up with the "
                          "selected key file, remembered in Settings; keep it safe: without the password or key file a backup "
                          "cannot be opened.",
                  wraplength=900, style="Muted.TLabel").pack(anchor="w", pady=8)

    def do_backup(self):
        if getattr(self.ws, "v2", False):
            dest = filedialog.asksaveasfilename(title="Save a validated version 2 copy",
                                                defaultextension=".taxora",
                                                filetypes=[("Taxora version 2 client", "*.taxora")])
        else:
            dest = filedialog.asksaveasfilename(defaultextension=".bak", filetypes=[("Taxora backup", "*.bak")])
        if dest and self._guard(lambda: self.ws.backup(dest)):
            self.say(f"Backup written to {dest}.")

    def migrate_v2(self):
        if self.ws.store is None:
            return self.say("Open a client first.", error=True)
        dest = filedialog.asksaveasfilename(title="Save a separate version 2 copy (synthetic clients only)",
                                            defaultextension=".taxora",
                                            filetypes=[("Taxora version 2 candidate", "*.taxora")])
        if not dest:
            return
        self._flush_entry()
        if self.ws.dirty and not self._save_now(announce=False):
            return
        done = self._guard(lambda: self.ws.migrate_to_v2(dest))
        if done:
            self.refresh_audit()
            messagebox.showinfo(
                "Version 2 copy",
                f"Version 2 copy written to {done['destination']} with {len(done['returns'])} return(s). "
                "The original client file is unchanged. Open the copy from Clients to use it; "
                "no automatic switch was made.")
            self.say("Version 2 copy written. The original client file is unchanged.")

    def do_restore(self):
        src = filedialog.askopenfilename(filetypes=[("Taxora backup", "*.bak")])
        if not src:
            return
        try:
            protected = encrypted_storage.is_password_backup(src)
        except OSError as exc:
            self._show_error(exc)
            return
        if protected:
            PasswordDialog(self.root, "Restore encrypted backup", f"Password for {Path(src).name}",
                           lambda password: self._restore(src, password), self._restored,
                           action_label="Restore", palette=self.palette)
            return
        try:
            self._restored(self._restore(src))
        except Exception as exc:
            self._show_error(exc)

    def _restore(self, src, password=None):
        try:
            return self.ws.restore(src, password=password)
        except ValueError as exc:
            if "already exists" not in str(exc):
                raise
            if not messagebox.askyesno("Restore client", f"{exc}\n\nReplace the existing client file with this backup?"):
                return None
            return self.ws.restore(src, overwrite=True, password=password)

    def _restored(self, path):
        if path:
            self.refresh_clients()
            self.say("Restored. Open the client from the Clients screen.")

    # ---- Audit ----
    def _build_audit(self, f):
        controls = ttk.Frame(f)
        controls.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(controls, text="Saved revisions").pack(side=tk.LEFT)
        self.revision_var = tk.StringVar()
        self.revision_box = ttk.Combobox(controls, textvariable=self.revision_var, state="readonly", width=34)
        self.revision_box.pack(side=tk.LEFT, padx=6)
        ttk.Button(controls, text="Refresh", command=self.refresh_audit).pack(side=tk.LEFT)
        ttk.Button(controls, text="Restore this revision", command=self.restore_revision).pack(side=tk.LEFT, padx=6)
        ttk.Button(controls, text="Prior-year opening package...", command=self.load_prior_year).pack(side=tk.LEFT, padx=6)
        ttk.Button(controls, text="Save version 2 copy...", command=self.migrate_v2).pack(side=tk.LEFT, padx=6)
        self.opening_label = ttk.Label(controls, text="", style="Muted.TLabel")
        self.opening_label.pack(side=tk.LEFT, padx=6)
        self._revisions = []
        cols = ("sequence", "at", "actor", "action", "detail")
        holder = ttk.Frame(f)
        holder.pack(fill=tk.BOTH, expand=True)
        self.audit_tree = ttk.Treeview(holder, columns=cols, show="headings")
        for column, width in zip(cols, (70, 190, 120, 140, 520)):
            self.audit_tree.heading(column, text=column.capitalize(), anchor="w")
            self.audit_tree.column(column, width=column_width(f, width), anchor="w")
        bar = ttk.Scrollbar(holder, orient=tk.VERTICAL, command=self.audit_tree.yview)
        self.audit_tree.configure(yscrollcommand=bar.set)
        self.audit_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        bar.pack(side=tk.RIGHT, fill=tk.Y)

    def refresh_audit(self):
        if self.ws.store is None:
            return
        self.audit_tree.delete(*self.audit_tree.get_children())
        for entry in reversed(self.ws.audit()):
            self.audit_tree.insert("", "end", values=(entry["sequence"], entry["at"], entry["actor"], entry["action"], entry["detail"]))
        self.refresh_revisions()

    def refresh_revisions(self):
        if self.ws.store is None:
            return
        rows = self.ws.revisions()
        self._revisions = rows
        self.revision_box["values"] = [f"Revision {r['revision']} - {r['action']} - {r['saved_at']}" for r in rows]
        if rows:
            self.revision_box.current(len(rows) - 1)
        else:
            self.revision_box.set("")
        opening = self.ws.prior_year_opening()
        text = (f"Prior-year opening kept: {opening['prior_tax_year']} to {opening['tax_year']} (not posted)" if opening
                else "No prior-year opening kept.")
        self.opening_label.configure(text=text)

    def restore_revision(self):
        rows = getattr(self, "_revisions", [])
        index = self.revision_box.current()
        if index < 0 or index >= len(rows):
            return self.say("Choose a saved revision first.", error=True)
        chosen = rows[index]
        if not messagebox.askyesno("Restore revision",
                                   f"Restore revision {chosen['revision']} as a new revision? Earlier revisions stay in the history."):
            return
        self._flush_entry()
        if self.ws.dirty and not self._save_now(announce=False):
            return
        done = self._guard(lambda: self.ws.restore_revision(chosen["revision"]))
        if not done:
            return
        current = self.entry_form
        if current and self.entry is not None and not current.startswith(("grid:", "hoa_")):
            self.entry = None
            self.entry_form = None
            self.entry_baseline = {}
            self._guard(lambda: self.pick_form(current))
        self.refresh_audit()
        self._refresh_save_icon()
        self._update_title()
        self.say(f"Restored revision {done['restored_from']} as revision {done['revision']}. Earlier revisions are kept.")

    def load_prior_year(self):
        if self.ws.store is None:
            return self.say("Open a client first.", error=True)
        path = filedialog.askopenfilename(title="Prior-year return package (JSON)",
                                          filetypes=[("JSON files", "*.json"), ("All files", "*.*")])
        if not path:
            return
        try:
            prior = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            self._show_error(exc)
            return
        self._flush_entry()
        if self.ws.dirty and not self._save_now(announce=False):
            return
        existing = self.ws.prior_year_opening()
        replace = False
        if existing:
            if not messagebox.askyesno("Prior-year opening", "An opening record already exists for this client. Replace it?"):
                return
            replace = True
        made = self._guard(lambda: self.ws.import_prior_year(prior, replace=replace))
        if made:
            self.refresh_audit()
            self._update_title()
            self.say(f"Prior-year opening kept: {made['prior_tax_year']} to {made['tax_year']}. "
                     "It is not posted to current-year amounts.")

    # ---- Settings ----
    def _build_settings(self, f):
        self.mode_var = tk.StringVar(value=self.mode)
        self.accent_var = tk.StringVar(value=self.accent)
        self.preparer_var = tk.StringVar(value=self.ws.preparer if isinstance(self.ws.preparer, str) else "")
        self.tpl_var = tk.StringVar(value=str(self.ws.template_dir or ""))
        ttk.Label(f, text="Appearance", style="Heading.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        ttk.Label(f, text="Theme").grid(row=1, column=0, sticky="w", pady=3)
        theme_box = ttk.Combobox(f, textvariable=self.mode_var, values=MODES, state="readonly", width=12)
        theme_box.grid(row=1, column=1, sticky="w", padx=6, pady=3)
        theme_box.bind("<<ComboboxSelected>>", lambda _e: self.apply_settings())
        ttk.Label(f, text="Accent").grid(row=1, column=2, sticky="e")
        accent_box = ttk.Combobox(f, textvariable=self.accent_var, values=ACCENTS, state="readonly", width=12)
        accent_box.grid(row=1, column=3, sticky="w", padx=6, pady=3)
        accent_box.bind("<<ComboboxSelected>>", lambda _e: self.apply_settings())
        ttk.Label(f, text="Preparer name (recorded in the audit log)").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(f, textvariable=self.preparer_var, width=28).grid(row=2, column=1, columnspan=2, sticky="ew", padx=6)
        ttk.Label(f, text="Other folder for the blank PDFs\n(optional; leave empty to use the Form Library below)",
                  justify="left").grid(row=3, column=0, sticky="w", pady=4)
        ttk.Entry(f, textvariable=self.tpl_var, width=28).grid(row=3, column=1, columnspan=2, sticky="ew", padx=6)
        ttk.Button(f, text="Browse...", command=lambda: self.tpl_var.set(filedialog.askdirectory() or self.tpl_var.get())).grid(row=3, column=3, sticky="w", padx=4)
        ttk.Button(f, text="Apply", style="Primary.TButton", command=self.apply_settings).grid(row=4, column=1, sticky="w", pady=8)
        ttk.Separator(f).grid(row=5, column=0, columnspan=4, sticky="ew", pady=8)
        ttk.Label(f, text="Backup key", style="Heading.TLabel").grid(row=6, column=0, columnspan=4, sticky="w", pady=(0, 4))
        ttk.Button(f, text="Choose backup key file...", command=self.choose_key).grid(row=7, column=0, sticky="w", padx=(0, 6))
        ttk.Button(f, text="Create a new backup key file...", command=self.make_key).grid(row=7, column=1, sticky="w")
        self.key_label = ttk.Label(f, text=(f"Backup key loaded from {self.backup_key_path}." if self.backup_key_path else "No backup key chosen."),
                                   style="Muted.TLabel")
        self.key_label.grid(row=8, column=0, columnspan=4, sticky="w", pady=4)
        ttk.Separator(f).grid(row=9, column=0, columnspan=4, sticky="ew", pady=8)
        ttk.Label(f, text="Form library (blank official PDFs, checked against pinned revisions)", style="Heading.TLabel").grid(
            row=10, column=0, columnspan=4, sticky="w")
        self.lib_label = ttk.Label(f, text="", wraplength=900, justify="left", style="Muted.TLabel")
        self.lib_label.grid(row=11, column=0, columnspan=4, sticky="w", pady=4)
        f.bind("<Configure>", lambda e: self.lib_label.configure(wraplength=max(300, e.width - 30)))
        ttk.Button(f, text="Import PDFs from a folder...", command=self.import_library).grid(row=12, column=0, sticky="w", padx=(0, 6))
        ttk.Button(f, text="Download missing forms", command=self.download_library).grid(row=12, column=1, sticky="w")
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
        mode = self.mode_var.get()
        if isinstance(mode, str) and mode in MODES:
            self.mode = mode
        accent = self.accent_var.get()
        if isinstance(accent, str) and accent in ACCENTS:
            self.accent = accent
        preparer = self.preparer_var.get()
        if isinstance(preparer, str):
            self.ws.preparer = preparer.strip()
        template = self.tpl_var.get()
        if isinstance(template, str):
            self.ws.template_dir = Path(template) if template.strip() else None
        self._apply_theme()
        self._save_settings()
        self.refresh_library()
        self.say("Settings applied.")

    def choose_key(self):
        path = filedialog.askopenfilename()
        if not path:
            return
        try:
            data = Path(path).read_bytes()
        except OSError as exc:
            self._show_error(exc)
            return
        if len(data) != 32:
            self.say("A backup key file must be exactly 32 bytes.", error=True)
            messagebox.showwarning("Backup key", "A backup key file must be exactly 32 bytes.")
            return
        self.ws.backup_key = data
        self.backup_key_path = Path(path)
        self.key_label.configure(text=f"Backup key loaded from {path}.")
        self._save_settings()

    def make_key(self):
        path = filedialog.asksaveasfilename(defaultextension=".key")
        if not path:
            return
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as handle:
                key = os.urandom(32)
                handle.write(key)
        except OSError as exc:
            self._show_error(exc)
            return
        self.ws.backup_key = key
        self.backup_key_path = Path(path)
        self.key_label.configure(text=f"New backup key saved to {path}. Store a copy somewhere safe.")
        self._save_settings()


def main(folder, template_dir=None):
    use_real_pixels()
    root = tk.Tk()
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        root.iconbitmap(default=sys.executable)     # the exe's own icon instead of Tk's feather
    WorkspaceApp(root, Workspace(folder, template_dir=template_dir))
    root.mainloop()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(Path.home() / "Taxora"), sys.argv[2] if len(sys.argv) > 2 else None)
