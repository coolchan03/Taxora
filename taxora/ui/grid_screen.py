"""Spreadsheet entry: a grid of rows across the top, every box of the selected row below, and what reaches the return.

View over taxora.entry_grids; the workspace stores rows and figures the totals. The active cell always holds the editor,
so the keyboard works like a worksheet: Tab and Shift+Tab move by cell, Enter and the up and down arrows by row, Left and
Right leave the cell at its first or last character. Tab after the last cell goes to the detail below, so focus is never
trapped. Ctrl+Insert adds a row, Ctrl+D duplicates, Ctrl+Delete deletes, Ctrl+Z brings a deleted row back, Ctrl+V pastes
rows copied in Excel, F2 goes to the detail.
"""
from __future__ import annotations

import copy
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .. import entry_grids, form_screens
from ..entry_grids import Repeat
from ..ui_theme import palette as default_palette

SETTLE_MS = 250
MARKS = {"error": "!", "check": "?", "unused": ""}


class GridScreen(ttk.Frame):
    """workspace needs grid_rows(key) and set_grid(key, rows) -> entry_grids.Result."""

    def __init__(self, master, workspace, key, *, palette=None, on_change=None, on_jump=None, say=None, scroller=None, on_place=None,
                 pane_ratio=None, on_ratio=None):
        super().__init__(master)
        self.ws, self.key, self.grid_def = workspace, key, entry_grids.GRIDS[key]
        self._palette = palette or default_palette("Light")
        self._on_place = on_place
        self.pane_ratio = pane_ratio if isinstance(pane_ratio, (int, float)) and not isinstance(pane_ratio, bool) and 0.15 <= pane_ratio <= 0.8 else None
        self._on_ratio = on_ratio
        self._ratio_pending = self.pane_ratio is not None
        self._on_change, self._on_jump, self._say = on_change, on_jump, say or (lambda text, error=False: None)
        self.rows = workspace.grid_rows(key) or [{}]
        self.result = entry_grids.Result()
        self.row, self.col, self._deleted, self._redone, self._job = 0, 0, [], [], None
        self._loading = False
        self.columns = self.grid_def.columns
        self.unit = tkfont.nametofont("TkDefaultFont").measure("0") / 7     # widths follow the display scaling
        self.head_font = tkfont.Font(font=("Segoe UI", 9))
        self.line = tkfont.Font(font=("Segoe UI", 10)).metrics("linespace")
        self._styles()
        self._build(scroller)
        self._fill()
        self._refresh_result(self.ws.set_grid(key, self._kept()))
        self.select(0, 0, focus=False)
        self.bind("<Destroy>", self._destroyed)

    # ---- layout ----
    def _styles(self):
        style, p = ttk.Style(self), self._palette
        style.configure("Grid.Treeview", rowheight=int(self.line * 1.7), background=p.surface, fieldbackground=p.surface)
        style.configure("Cell.TEntry", padding=(3, 0))
        style.configure("Cell.TCombobox", padding=(3, 0))
        style.configure("GridTotal.Treeview", rowheight=int(self.line * 1.7), background=p.background,
                        fieldbackground=p.background, font=("Segoe UI Semibold", 10))
        style.map("GridTotal.Treeview", background=[("selected", p.background)], foreground=[("selected", p.text)])
        style.configure("Error.TLabel", foreground=p.danger, background=p.background)
        style.configure("Check.TLabel", foreground=p.warning, background=p.background)

    def _build(self, scroller):
        bar = ttk.Frame(self)
        bar.pack(fill=tk.X, pady=(0, 6))
        self.count = ttk.Label(bar, style="Heading.TLabel")
        self.count.pack(side=tk.LEFT, padx=(0, 10))
        self.buttons = {}
        actions = [("Add row", self.add_row), ("Duplicate", self.duplicate_row), ("Paste", self.paste_rows)]
        if self.key == "8949":
            actions.append(("Mark all reviewed", self.mark_reviewed))
        for text, command in actions:
            self.buttons[text] = ttk.Button(bar, text=text, command=command, width=0)
            self.buttons[text].pack(side=tk.LEFT, padx=2)
        self.buttons["Delete row"] = ttk.Button(bar, text="Delete row", command=self.delete_row, width=0)
        self.buttons["Delete row"].pack(side=tk.RIGHT, padx=(14, 0))
        self.buttons["Undo delete"] = ttk.Button(bar, text="Undo", command=self.undo_delete, state="disabled", width=0)    # shown once there is something to undo
        self.buttons["Redo delete"] = ttk.Button(bar, text="Redo", command=self.redo_delete, state="disabled", width=0)    # shown once there is something to redo

        self.pane = ttk.Panedwindow(self, orient=tk.VERTICAL)
        self.pane.pack(fill=tk.BOTH, expand=True)
        top = ttk.Frame(self.pane)
        self.pane.add(top, weight=1)
        top.columnconfigure(0, weight=1)
        top.rowconfigure(1, weight=1)
        ids = ["row"] + [c.id for c in self.columns]
        self.tree = ttk.Treeview(top, columns=ids, show="", height=5, selectmode="browse", style="Grid.Treeview",
                                 takefocus=False)
        self.total = ttk.Treeview(top, columns=ids, show="", height=1, selectmode="none", style="GridTotal.Treeview",
                                  takefocus=False)
        for tree in (self.tree, self.total):
            tree.column("row", width=int(52 * self.unit), minwidth=int(40 * self.unit), stretch=False, anchor="center")
            for c in self.columns:
                tree.column(c.id, width=int(c.col * self.unit), minwidth=int(c.col * self.unit), stretch=c is self.columns[0],
                            anchor="e" if self._money(c) else "w")
        # A Treeview heading holds one line; the printed box labels need two or three, so the heading is drawn here.
        self.head = tk.Canvas(top, height=int(self.head_font.metrics("linespace") * 3 + 8), highlightthickness=0, borderwidth=0)
        self.head.grid(row=0, column=0, sticky="ew")
        self.tree.grid(row=1, column=0, sticky="nsew")
        self.total.grid(row=2, column=0, sticky="ew")
        self.ybar = ttk.Scrollbar(top, orient=tk.VERTICAL, command=self.tree.yview)
        self.ybar.grid(row=1, column=1, sticky="ns")
        self.xbar = ttk.Scrollbar(top, orient=tk.HORIZONTAL, command=self._xview)
        self.xbar.grid(row=3, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=self._yset, xscrollcommand=self._xset)
        self.tree.bind("<Button-1>", self._clicked)
        self.tree.bind("<Configure>", lambda _e: self.after_idle(self._widths))
        self.tree.tag_configure("error", foreground=self._palette.danger)
        self.total.insert("", "end", iid="t")

        self.editor_var = tk.StringVar()
        self.entry = ttk.Entry(self.tree, textvariable=self.editor_var, style="Cell.TEntry")
        self.combo = ttk.Combobox(self.tree, textvariable=self.editor_var, state="readonly", style="Cell.TCombobox")
        self.editor = self.entry
        for w in (self.entry, self.combo):
            for seq, action in (
                    ("<Tab>", lambda: self.move(0, 1)), ("<Shift-Tab>", lambda: self.move(0, -1)),
                    ("<ISO_Left_Tab>", lambda: self.move(0, -1)), ("<Return>", self._enter), ("<Up>", lambda: self.move(-1, 0)),
                    ("<Down>", lambda: self.move(1, 0)), ("<Prior>", lambda: self.move(-10, 0)), ("<Next>", lambda: self.move(10, 0)),
                    ("<Control-Home>", lambda: self.select(0, 0)), ("<Control-End>", lambda: self.select(len(self.rows) - 1, 0)),
                    ("<Control-Insert>", self.add_row), ("<Control-d>", self.duplicate_row), ("<Control-Delete>", self.delete_row),
                    ("<Control-z>", self.undo_delete), ("<Control-y>", self.redo_delete), ("<F2>", self.focus_detail),
                    ("<Escape>", self._revert)):
                try:
                    w.bind(seq, lambda _e, a=action: (a(), "break")[1])
                except tk.TclError:
                    pass                       # ISO_Left_Tab exists only under X11
            w.bind("<FocusOut>", lambda _e: self._commit())
            w.bind("<Control-v>", self._paste_key)
        self.entry.bind("<Left>", lambda _e: self._edge(-1))
        self.entry.bind("<Right>", lambda _e: self._edge(1))
        self.entry.bind("<space>", self._space)
        self.combo.bind("<<ComboboxSelected>>", lambda _e: self._commit())
        self.combo.bind("<Key>", self._combo_key)

        self.pane.bind("<Configure>", self._pane_configured, add="+")
        self.pane.bind("<ButtonRelease-1>", self._pane_dragged, add="+")
        lower = ttk.Frame(self.pane)
        self.pane.add(lower, weight=3)
        self.flow = ttk.Frame(lower)
        self.flow.pack(fill=tk.X, pady=(6, 2))
        self._flow_width = 0
        self.flow.bind("<Configure>", self._flow_resized)
        host = scroller(lower) if scroller else None
        if host is not None:
            host.pack(fill=tk.BOTH, expand=True)
        self.scroll = host
        self.detail = host.inner if host is not None else ttk.Frame(lower)
        if host is None:
            self.detail.pack(fill=tk.BOTH, expand=True)
        self._build_detail()

    def _pane_configured(self, _event=None):
        """Put the split back where the user left it, once the pane has a real height."""
        if not self._ratio_pending:
            return
        height = self.pane.winfo_height()
        if height > 120:
            self._ratio_pending = False
            try:
                self.pane.sashpos(0, int(height * self.pane_ratio))
            except tk.TclError:
                pass

    def _pane_dragged(self, _event=None):
        """Remember a dragged split ratio so the grid opens the same way next time."""
        height = self.pane.winfo_height()
        if height <= 120 or self._on_ratio is None:
            return
        try:
            ratio = round(self.pane.sashpos(0) / height, 4)
        except tk.TclError:
            return
        if 0.15 <= ratio <= 0.8 and (self.pane_ratio is None or abs(ratio - self.pane_ratio) >= 0.005):
            self.pane_ratio = ratio
            self._on_ratio(ratio)

    def _build_detail(self):
        self.row_title = ttk.Label(self.detail, style="Heading.TLabel")
        self.row_title.pack(anchor="w", padx=4, pady=(2, 0))
        self.whole = ttk.Label(self.detail, style="Check.TLabel", justify="left")
        self.whole.pack(anchor="w", padx=4)
        self.vars, self.widgets, self.hints, self.repeats, self.labels = {}, {}, {}, {}, []
        self.blocks = []
        for heading, parts in self.grid_def.sections:
            frame = ttk.LabelFrame(self.detail, text=heading)
            frame.pack(fill=tk.X, padx=4, pady=4)
            block = []
            for part in parts:
                holder = ttk.Frame(frame)
                block.append((holder, part))
                if isinstance(part, Repeat):
                    body = ttk.Frame(holder)
                    body.pack(fill=tk.X)
                    ttk.Button(holder, text=part.add, command=lambda p=part: self._add_item(p)).pack(anchor="w", pady=(2, 0))
                    self.repeats[part.id] = body
                else:
                    self._detail_field(holder, part)
                hint = ttk.Label(holder, style="Muted.TLabel", justify="left")
                self.hints[part.id] = hint
            self.blocks.append((frame, block))
            frame.bind("<Configure>", lambda e, b=block, f=frame: self._flow_block(f, b, e.width))

    def _detail_field(self, holder, part):
        var = self.vars[part.id] = tk.StringVar()
        if part.kind == "check":
            # The label is separate because a Checkbutton's own text cannot wrap.
            line = ttk.Frame(holder)
            line.pack(fill=tk.X)
            w = ttk.Checkbutton(line, variable=var, onvalue="X", offvalue="")
            w.pack(side=tk.LEFT, anchor="n")
            label = ttk.Label(line, text=part.label, justify="left")
            label.pack(side=tk.LEFT, anchor="w", fill=tk.X, expand=True)
            label.bind("<Button-1>", lambda _e, b=w: b.invoke())
        else:
            label = ttk.Label(holder, text=part.label, justify="left")
            label.pack(anchor="w")
            self.labels.append(label)
            if part.kind == "choice":
                w = ttk.Combobox(holder, textvariable=var, state="readonly", values=self._menu(part))
            elif part.kind == "computed":
                w = ttk.Entry(holder, textvariable=var, state="readonly", justify="right")
            else:
                w = ttk.Entry(holder, textvariable=var, justify="right" if part.kind == "money" else "left")
                if part.kind == "money":
                    w.bind("<FocusOut>", lambda _e, p=part, v=var: self._tidy_detail(p, v))
            w.pack(fill=tk.X)
        w.bind("<Return>", lambda e: (e.widget.tk_focusNext().focus_set(), "break")[1])
        w.bind("<F2>", lambda _e: (self.select(self.row, self.col), "break")[1])
        w.bind("<FocusIn>", self._show_widget, add="+")
        w.bind("<FocusIn>", lambda _e, p=part: self._on_place and self._on_place(self.row, p), add="+")
        self.widgets[part.id] = w
        if part.kind != "computed":
            var.trace_add("write", lambda *_a, p=part, v=var: self._detail_changed(p, v))

    def _flow_block(self, frame, block, width):
        """As many columns as fit; a repeated list takes the whole width."""
        columns = max(1, min(4, int(width / (230 * self.unit))))
        if getattr(frame, "_columns", None) == (columns, width):
            return
        frame._columns = (columns, width)
        for i in range(4):
            frame.columnconfigure(i, weight=1 if i < columns else 0, uniform="d" if i < columns else "")
        r = c = 0
        cell = int(width / columns) - 30
        for holder, part in block:
            wide = isinstance(part, Repeat)
            if wide and c:
                r, c = r + 1, 0
            holder.grid(row=r, column=c, columnspan=columns if wide else 1, sticky="new", padx=6, pady=3)
            for child in holder.winfo_children():
                if isinstance(child, ttk.Label):
                    child.configure(wraplength=(width - 24) if wide else cell)
                elif getattr(part, "kind", "") == "check":
                    child.winfo_children()[1].configure(wraplength=cell - 26)
            c += 1
            if wide or c >= columns:
                r, c = r + 1, 0
        self.whole.configure(wraplength=max(200, width - 10))

    @staticmethod
    def _money(c):
        return getattr(c, "kind", "") in ("money", "computed")

    @staticmethod
    def _menu(part):
        return [""] + [f"{v}  {m}" if m else v for v, m in part.choices]

    def _shown(self, part, value):
        """A money cell shows separators; the stored text has none."""
        if self._money(part) and value:
            try:
                return f"{entry_grids.number(value):,.2f}"
            except ValueError:
                return value
        return value

    # ---- rows ----
    def _kept(self):
        """Rows to store: trailing blank rows are only on screen."""
        rows = list(self.rows)
        while rows and entry_grids.is_blank(rows[-1]):
            rows.pop()
        return rows

    def _line(self, i):
        worst = self.marks.get(i, "")
        return [f"{i + 1} {worst}".strip()] + [self._shown(c, entry_grids.cell(c, self.rows[i])) for c in self.columns]

    def _fill(self):
        self.marks = getattr(self, "marks", {})
        self.tree.delete(*self.tree.get_children())
        for i in range(len(self.rows)):
            self.tree.insert("", "end", iid=str(i), values=self._line(i))
        self._totals()

    def _repaint(self, i):
        if self.tree.exists(str(i)):
            self.tree.item(str(i), values=self._line(i), tags=("error",) if self.marks.get(i) == "!" else ())

    def _totals(self):
        sums = entry_grids.totals(self.key, self.rows)
        self.total.item("t", values=["Total"] + [sums.get(c.id, "") for c in self.columns])
        n = sum(1 for r in self.rows if not entry_grids.is_blank(r))
        self.count.configure(text=f"{n} {self.grid_def.plural(n)}")

    def select(self, row, col, *, focus=True):
        self._commit()
        self.row = max(0, min(row, len(self.rows) - 1))
        self.col = max(0, min(col, len(self.columns) - 1))
        self.tree.selection_set(str(self.row))
        self.tree.see(str(self.row))
        self._reveal_column()
        self._load_detail()
        self._place(focus=focus)
        if focus and self._on_place:
            self._on_place(self.row, self.columns[self.col])

    def _reveal_column(self):
        self.update_idletasks()
        names = ["row"] + [c.id for c in self.columns]
        widths = [self.tree.column(n, "width") for n in names]
        left, total, view = sum(widths[:self.col + 1]), sum(widths) or 1, self.tree.winfo_width()
        first, last = self.tree.xview()
        if left < first * total or self.col == 0:
            self._xview("moveto", 0 if self.col == 0 else left / total)
        elif left + widths[self.col + 1] > last * total:
            self._xview("moveto", (left + widths[self.col + 1] - view) / total)

    def _place(self, focus=False):
        """Put the editor over the active cell. A cell scrolled out of sight has no editor on screen."""
        if not self.winfo_exists():
            return
        part = self.columns[self.col]
        box = self.tree.bbox(str(self.row), part.id) if self.tree.exists(str(self.row)) else ""
        want = self.combo if getattr(part, "kind", "") == "choice" else self.entry
        if want is not self.editor or not box:
            self.editor.place_forget()
        self.editor = want
        if focus or not self._editing():
            self._load_editor()
        if box:
            want.place(x=box[0], y=box[1], width=box[2], height=box[3])
            if focus:
                want.focus_set()
                if want is self.entry:
                    want.select_range(0, tk.END)
                    want.icursor(tk.END)

    def _editing(self):
        try:
            return self.focus_get() is self.editor
        except KeyError:                       # a combobox's own list has focus
            return True

    def _load_editor(self):
        part = self.columns[self.col]
        value = entry_grids.cell(part, self.rows[self.row])
        if self.editor is self.combo:
            self.combo.configure(values=self._menu(part), state="readonly")
        else:
            locked = isinstance(part, Repeat) or part.kind == "computed"
            self.entry.configure(state="readonly" if locked else "normal", justify="right" if self._money(part) else "left")
            value = self._shown(part, value) if locked else value
        self.editor_var.set(value)
        self._loaded = (self.row, self.col, value)

    def _commit(self):
        """Store the active cell when it changed. Called before every move and when focus leaves."""
        loaded = getattr(self, "_loaded", None)
        if loaded is None or loaded[0] >= len(self.rows):
            return
        part, text = self.columns[loaded[1]], self.editor_var.get()
        if isinstance(part, Repeat) or part.kind == "computed" or text == loaded[2]:
            return
        if part.kind == "choice":
            text = text.split("  ", 1)[0]
        text = entry_grids.tidy(part, text)
        self._loaded = (loaded[0], loaded[1], text)
        self.editor_var.set(text)
        self._store(loaded[0], part, text)
        if loaded[0] == self.row:
            self._load_detail()

    def _store(self, row, part, text):
        if text:
            self.rows[row][part.id] = text
        else:
            self.rows[row].pop(part.id, None)
        self._changed(row)

    def _changed(self, row=None):
        if row is not None:
            self._repaint(row)
        self._totals()
        if self._job is not None:
            self.after_cancel(self._job)
        self._job = self.after(SETTLE_MS, self.settle)

    def settle(self):
        """Store the rows and put the totals on the return."""
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        self._refresh_result(self.ws.set_grid(self.key, self._kept()))
        if self._on_change:
            self._on_change()

    def flush(self):
        """Everything typed so far reaches the workspace: called before a save and before the screen is left."""
        self._commit()
        if self._job is not None:
            self.settle()

    def _refresh_result(self, result):
        self.result = result
        notes = result.notes.get(self.key, [])
        marks = {}
        for n in notes:
            if n.row >= 0 and MARKS[n.kind] and marks.get(n.row) != "!":
                marks[n.row] = MARKS[n.kind]
        changed = {i for i in set(marks) | set(self.marks) if marks.get(i) != self.marks.get(i)}
        self.marks = marks
        for i in changed:
            if i < len(self.rows):
                self._repaint(i)
        self._show_flow(notes)
        self._show_notes()

    def _flow_resized(self, event):
        if event.width != self._flow_width:
            self._flow_width = event.width
            self._show_flow(self.result.notes.get(self.key, []))

    def _show_flow(self, notes):
        for w in self.flow.winfo_children():
            w.destroy()
        share = [(k, v) for k, v in self.result.routed.get(self.key, {}).items() if not k[1].startswith(("w", "cb", "p2:"))]
        errors = sum(1 for n in notes if n.kind == "error" and n.row >= 0)
        checks = sum(1 for n in notes if n.kind == "check")
        unused = len({(n.row, n.field) for n in notes if n.kind == "unused"})
        counts = [(errors, "to fix", "Error.TLabel"), (checks, "to check", "Check.TLabel"), (unused, "kept, not used", "Muted.TLabel")]
        for n, words, style in reversed(counts):               # packed first, so a narrow window cannot hide them
            if n:
                ttk.Label(self.flow, text=f"{n} {words}", style=style).pack(side=tk.RIGHT, padx=(10, 0))
        named = lambda form: {"1040s1": "Sch. 1", "1040sb": "Sch. B", "1040sc": "Sch. C", "1040sd": "Sch. D",
                              "1040se": "Sch. E"}.get(form, form)
        share.sort(key=lambda kv: kv[0][0] != "1040")          # the return's own lines first
        filled = sorted({f for f, _n in self.result.routed.get(self.key, {})})
        text = "On the return:" if share else f"On the return: Form {filled[0]}" if filled else "Nothing from this grid is on the return yet."
        ttk.Label(self.flow, text=text).pack(side=tk.LEFT)
        for at, ((form, line), value) in enumerate(share[:3]):
            button = ttk.Button(self.flow, text=f"{named(form)} line {line}: {self._comma(value)}", width=0,
                                command=lambda f=form, n=line: self._on_jump and self._on_jump(f, n))
            used = sum(w.winfo_reqwidth() + 6 for w in self.flow.winfo_children())
            if 1 < self.flow.winfo_width() < used:
                button.destroy()                               # an amount is shown whole or not at all
                ttk.Label(self.flow, text=f"+{len(share) - at} more", style="Muted.TLabel").pack(side=tk.LEFT, padx=(6, 0))
                break
            button.pack(side=tk.LEFT, padx=(6, 0))
        if len(share) > 3:
            ttk.Label(self.flow, text=f"and {len(share) - 3} more", style="Muted.TLabel").pack(side=tk.LEFT, padx=8)

    @staticmethod
    def _comma(value):
        try:
            return f"{entry_grids.number(value):,.2f}"
        except (ValueError, TypeError):
            return value

    # ---- detail ----
    def _load_detail(self):
        self._loading = True
        row = self.rows[self.row]
        try:
            for part in self.grid_def.parts:
                if isinstance(part, Repeat):
                    self._load_items(part)
                elif part.kind == "computed":
                    self.vars[part.id].set(self._shown(part, entry_grids.cell(part, row)))
                else:
                    self.vars[part.id].set(row.get(part.id, ""))
        finally:
            self._loading = False
        self.row_title.configure(text=f"{self.grid_def.item[0].upper()}{self.grid_def.item[1:]} {self.row + 1} of {len(self.rows)}")
        self._show_notes()

    def _load_items(self, part):
        body, items = self.repeats[part.id], self.rows[self.row].get(part.id, [])
        shape = (self.row, len(items))
        if getattr(body, "_shape", None) == shape and all(
                {k: v.get() for k, v in vs.items() if v.get()} == item for vs, item in zip(body._vars, items)):
            return
        for w in body.winfo_children():
            w.destroy()
        body._shape, body._vars = shape, []
        if not items:
            return
        for c, f in enumerate(part.fields):
            head = ttk.Label(body, text=f.label, style="Muted.TLabel", wraplength=int(150 * self.unit), justify="left")
            head.grid(row=0, column=c, sticky="sw", padx=(0, 6))
            body.columnconfigure(c, weight=1)
        for n, item in enumerate(items):
            vs = {}
            for c, f in enumerate(part.fields):
                var = vs[f.id] = tk.StringVar(value=item.get(f.id, ""))
                if f.kind == "choice":
                    w = ttk.Combobox(body, textvariable=var, values=self._menu(f), state="readonly", width=8)
                else:
                    w = ttk.Entry(body, textvariable=var, justify="right" if f.kind == "money" else "left", width=10)
                w.grid(row=n + 1, column=c, sticky="ew", padx=(0, 6), pady=2)
                w.bind("<Return>", lambda e: (e.widget.tk_focusNext().focus_set(), "break")[1])
                w.bind("<FocusIn>", self._show_widget, add="+")
                var.trace_add("write", lambda *_a, p=part, i=n, f=f, v=var: self._item_changed(p, i, f, v))
                if (part.id, n, c) == getattr(self, "_focus_item", None):
                    w.after_idle(w.focus_set)
                    self._focus_item = None
            body._vars.append(vs)
            ttk.Button(body, text="Remove", command=lambda p=part, i=n: self._remove_item(p, i)).grid(
                row=n + 1, column=len(part.fields), pady=2)

    def _add_item(self, part):
        items = self.rows[self.row].setdefault(part.id, [])
        items.append({})
        self._focus_item = (part.id, len(items) - 1, 0)
        self._load_items(part)

    def _remove_item(self, part, i):
        items = self.rows[self.row].get(part.id, [])
        if i < len(items):
            items.pop(i)
        if not items:
            self.rows[self.row].pop(part.id, None)
        self.repeats[part.id]._shape = None
        self._load_items(part)
        self._changed(self.row)

    def _item_changed(self, part, i, f, var):
        text = var.get()
        if f.kind == "choice" and "  " in text:
            var.set(text.split("  ", 1)[0])
            return
        item = self.rows[self.row][part.id][i]
        text = entry_grids.tidy(f, text)
        if text:
            item[f.id] = text
        else:
            item.pop(f.id, None)
        self._changed(self.row)

    def _detail_changed(self, part, var):
        if self._loading:
            return
        text = var.get()
        if part.kind == "choice" and "  " in text:
            var.set(text.split("  ", 1)[0])
            return
        self._store(self.row, part, entry_grids.tidy(part, text))
        if self.columns[self.col] is part:
            self._load_editor()
        for p in self.grid_def.parts:
            if getattr(p, "kind", "") == "computed":
                self.vars[p.id].set(self._shown(p, entry_grids.cell(p, self.rows[self.row])))

    def _tidy_detail(self, part, var):
        self._loading = True
        var.set(entry_grids.tidy(part, var.get()))
        self._loading = False

    def _show_notes(self):
        by_field, whole = {}, []
        for n in self.result.notes.get(self.key, []):
            if n.row == self.row:
                by_field.setdefault(n.field, []).append(n)
            elif n.row < 0:
                whole.append(n)
        self.whole.configure(text="\n".join(n.text for n in whole),
                             style="Error.TLabel" if any(n.kind == "error" for n in whole) else "Check.TLabel")
        for name, label in self.hints.items():
            notes = by_field.get(name, [])
            worst = next((k for k in ("error", "check", "unused") if any(n.kind == k for n in notes)), None)
            if worst is None:
                label.pack_forget()
                continue
            words = {"error": "Fix: ", "check": "Check: ", "unused": "Not used in the calculation. "}
            label.configure(text="\n".join(words[n.kind] + n.text for n in notes),
                            style={"error": "Error.TLabel", "check": "Check.TLabel", "unused": "Muted.TLabel"}[worst])
            label.pack(anchor="w")

    def _show_widget(self, event):
        """Keep the focused detail field in view."""
        if self.scroll is None:
            return
        w, canvas = event.widget, self.scroll.canvas
        top = w.winfo_rooty() - self.detail.winfo_rooty()
        height, total = canvas.winfo_height(), max(1, self.detail.winfo_height())
        first = canvas.canvasy(0)
        if top < first + 20 or top + w.winfo_height() > first + height - 10:
            canvas.yview_moveto(max(0, top - height / 3) / total)

    # ---- actions ----
    def add_row(self):
        self._commit()
        blank = next((i for i in range(len(self.rows) - 1, -1, -1) if entry_grids.is_blank(self.rows[i])), None)
        if blank != len(self.rows) - 1:
            if len(self.rows) >= entry_grids.MAX_ROWS:
                return self._say(f"This grid holds at most {entry_grids.MAX_ROWS} rows.", error=True)
            self.rows.append({})
            self.tree.insert("", "end", iid=str(len(self.rows) - 1), values=self._line(len(self.rows) - 1))
        self.select(len(self.rows) - 1, 0)

    def _room_for(self, count, message=None):
        """One row-limit guard for every insertion route: add, duplicate, paste and undo."""
        if len(self.rows) + count > entry_grids.MAX_ROWS:
            self._say(message or f"This grid holds at most {entry_grids.MAX_ROWS} rows.", error=True)
            return False
        return True

    def _delete_buttons(self):
        undo, redo = self.buttons["Undo delete"], self.buttons["Redo delete"]
        if self._deleted:
            undo.configure(state="normal")
            undo.pack(side=tk.RIGHT, padx=2)
        else:
            undo.configure(state="disabled")
            undo.pack_forget()
        if self._redone:
            redo.configure(state="normal")
            redo.pack(side=tk.RIGHT, padx=2, before=undo) if self._deleted else redo.pack(side=tk.RIGHT, padx=2)
        else:
            redo.configure(state="disabled")
            redo.pack_forget()

    def duplicate_row(self):
        self._commit()
        if not self._room_for(1, f"This grid holds at most {entry_grids.MAX_ROWS} rows. Nothing was duplicated."):
            return
        made = copy.deepcopy(self.rows[self.row])
        made.pop("reviewed", None)
        source = self.row + 1
        self.rows.insert(self.row + 1, made)
        self._rebuild(self.row + 1)
        self._say(f"Row {source} copied to row {source + 1}. The copy is not reviewed: check its amounts before you continue.")

    def delete_row(self):
        self._commit()
        self._loaded = None
        self._deleted.append((self.row, self.rows.pop(self.row)))
        self._redone.clear()
        if not self.rows:
            self.rows.append({})
        self._delete_buttons()
        self._rebuild(min(self.row, len(self.rows) - 1))
        self._say("Row deleted. Undo (Ctrl+Z) brings it back.")

    def undo_delete(self):
        if not self._deleted:
            return
        self._commit()
        at, row = self._deleted[-1]
        blank_first = len(self.rows) == 1 and entry_grids.is_blank(self.rows[0])
        if not blank_first and not self._room_for(1, f"This grid holds at most {entry_grids.MAX_ROWS} rows. The row was not brought back."):
            return
        self._deleted.pop()
        if blank_first:
            self.rows.clear()
        self.rows.insert(min(at, len(self.rows)), row)
        self._redone.append((min(at, len(self.rows) - 1), row))
        self._delete_buttons()
        self._rebuild(min(at, len(self.rows) - 1))

    def redo_delete(self):
        if not self._redone:
            return
        self._commit()
        at, _row = self._redone.pop()
        at = min(at, len(self.rows) - 1)
        self._deleted.append((at, self.rows.pop(at)))
        if not self.rows:
            self.rows.append({})
        self._delete_buttons()
        self._rebuild(min(at, len(self.rows) - 1))
        self._say("Row deleted again. Undo (Ctrl+Z) brings it back.")

    def mark_reviewed(self):
        self._commit()
        for row in self.rows:
            if not entry_grids.is_blank(row):
                row["reviewed"] = "X"
        self._rebuild(self.row)
        self._say("Every sale is marked reviewed.")

    def _rebuild(self, at):
        self._loaded = None
        for body in self.repeats.values():
            body._shape = None
        self._fill()
        self._changed()
        self.row = at
        self.select(at, self.col)

    def paste_rows(self, text=None):
        self._commit()
        if text is None:
            try:
                text = self.clipboard_get()
            except tk.TclError:
                return self._say("The clipboard holds no text. Copy cells in Excel first.", error=True)
        start = getattr(self.columns[self.col], "id", None)
        try:
            rows = entry_grids.parse_paste(self.key, text, start)
        except ValueError as exc:
            return self._say(str(exc), error=True)
        if not rows:
            return self._say("The clipboard holds no rows.", error=True)
        replace = entry_grids.is_blank(self.rows[self.row])
        if not self._room_for(len(rows) - (1 if replace else 0),
                              f"This grid holds at most {entry_grids.MAX_ROWS} rows. Nothing was pasted."):
            return
        at = self.row if replace else self.row + 1
        if entry_grids.is_blank(self.rows[self.row]):
            self.rows.pop(self.row)
        self.rows[at:at] = rows
        self._rebuild(at)
        self._say(f"Pasted {len(rows)} row{'' if len(rows) == 1 else 's'}. Check them against the documents.")

    def _paste_key(self, _event):
        try:
            text = self.clipboard_get()
        except tk.TclError:
            return "break"
        if "\t" in text or "\n" in text.strip():
            self.paste_rows(text)
            return "break"
        return None

    # ---- keyboard ----
    def move(self, rows, cols):
        row, col = self.row + rows, self.col + cols
        if cols:
            if col >= len(self.columns):
                if self.row == len(self.rows) - 1:
                    return self.focus_detail()
                row, col = row + 1, 0
            elif col < 0:
                if self.row == 0:
                    self._commit()
                    return self.buttons["Delete row"].focus_set()
                row, col = row - 1, len(self.columns) - 1
        self.select(row, col)

    def _enter(self):
        self._commit()
        if self.row == len(self.rows) - 1:
            if not entry_grids.is_blank(self.rows[self.row]):
                self.add_row()
            return
        self.select(self.row + 1, self.col)

    def _edge(self, step):
        at = self.entry.index(tk.INSERT)
        whole = self.entry.selection_present()
        if step < 0 and (at == 0 or whole) or step > 0 and (at == len(self.editor_var.get())):
            if 0 <= self.col + step < len(self.columns):
                self.select(self.row, self.col + step)
            return "break"
        return None

    def _space(self, _event):
        if getattr(self.columns[self.col], "kind", "") != "check":
            return None
        self.editor_var.set("" if self.editor_var.get() else "X")
        self._commit()
        return "break"

    def _combo_key(self, event):
        """Typing a code's letters chooses it."""
        ch = (event.char or "").upper()
        if event.keysym in ("BackSpace", "Delete"):
            self.editor_var.set("")
        elif ch and ch.isalnum():
            values = [v for v, _m in self.columns[self.col].choices]
            now = self.editor_var.get().split("  ", 1)[0]
            pick = next((v for v in values if v.upper() == now + ch), None) or next((v for v in values if v.upper().startswith(ch)), None)
            if pick:
                self.editor_var.set(pick)
        else:
            return None
        self._commit()
        return "break"

    def _revert(self):
        if self._loaded:
            self.editor_var.set(self._loaded[2])
            if self.editor is self.entry:
                self.entry.select_range(0, tk.END)

    def focus_detail(self):
        self._commit()
        first = next((w for w in self.widgets.values()), None)
        if first is not None:
            first.focus_set()

    def focus_field(self, name):
        if name in self.widgets:
            self.widgets[name].focus_set()

    # ---- scrolling ----
    def _clicked(self, event):
        item, column = self.tree.identify_row(event.y), self.tree.identify_column(event.x)
        if not item or self.tree.identify_region(event.x, event.y) != "cell":
            return None
        self.select(int(item), max(0, int(column[1:]) - 2))
        return "break"

    def _yset(self, a, b):
        self.ybar.set(a, b)
        self.after_idle(self._place)

    def _xset(self, a, b):
        self.xbar.set(a, b)
        self.total.xview_moveto(a)
        self.head.xview_moveto(a)
        self.after_idle(self._place)

    def _xview(self, *args):
        self.tree.xview(*args)
        self.total.xview(*args)
        self.head.xview_moveto(self.tree.xview()[0])
        self._place()

    def _widths(self):
        """Line the headings and the totals up with the columns."""
        if not self.winfo_exists():
            return
        p, x, height = self._palette, 0, int(self.head.cget("height"))
        self.head.delete("all")
        self.head.configure(background=p.background)
        for name, label, right in [("row", "Row", False)] + [(c.id, c.label, self._money(c)) for c in self.columns]:
            width = self.tree.column(name, "width")
            self.total.column(name, width=width)
            self.head.create_text(x + (width - 5 if right else 5), height - 4, text=label, width=width - 8, font=self.head_font,
                                  anchor="se" if right else "sw", justify="right" if right else "left", fill=p.text)
            x += width
            self.head.create_line(x - 1, 0, x - 1, height, fill=p.border)
        self.head.create_line(0, height - 1, x, height - 1, fill=p.border)
        self.head.configure(scrollregion=(0, 0, x, height))
        self.head.xview_moveto(self.tree.xview()[0])
        self._place()

    def apply_palette(self, p):
        self._palette = p
        self._styles()
        self.tree.tag_configure("error", foreground=p.danger)
        self._widths()
        self._show_notes()

    def _destroyed(self, event):
        if event.widget is self and self._job is not None:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None


__all__ = ["GridScreen"]
