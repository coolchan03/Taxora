"""Approvals screen: imported values wait here until a named reviewer approves them.

A view over taxora.approvals. Keyboard: Ctrl+A select all, Enter approve, Delete reject or withdraw.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from taxora import approvals, approved_inputs as ai, draft_entries as de
from taxora.ui_theme import column_width, empty_note

COLUMNS = (("status", 80), ("line", 90), ("value", 110), ("source", 150), ("warnings", 180), ("text", 360))


class ApprovalsScreen:
    def __init__(self, app, frame):
        self.app = app
        ttk.Label(frame, text="Imported values are drafts. Only approved values are written to the return.",
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 4))
        holder = ttk.Frame(frame)
        holder.pack(fill=tk.BOTH, expand=True)
        self.tree = ttk.Treeview(holder, columns=[c for c, _w in COLUMNS], show="headings", selectmode="extended")
        for column, width in COLUMNS:
            self.tree.heading(column, text=column.capitalize(), anchor="e" if column == "value" else "w")
            self.tree.column(column, width=column_width(frame, width), anchor="e" if column == "value" else "w")
        bar = ttk.Scrollbar(holder, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        bar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<Return>", lambda _e: self.approve())
        self.tree.bind("<Delete>", lambda _e: self.remove())
        self.tree.bind("<Control-a>", lambda _e: self.select_all())
        actions = ttk.Frame(frame)
        actions.pack(side=tk.BOTTOM, fill=tk.X, pady=(8, 0), before=holder)
        ttk.Button(actions, text="Approve selected  (Enter)", style="Primary.TButton",
                   command=self.approve).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(actions, text="Reject / withdraw  (Delete)", command=self.remove).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="Import document...", command=self.import_document).pack(side=tk.LEFT, padx=2)
        self.entries = {}

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        self.entries = {}
        store = ai.store_for(self.app.ws)
        for e in store.drafts() + store.finalized():
            status = "Draft" if e.status == de.DRAFT else "Approved"
            source = f"{e.form} {e.box}" + (f", p.{e.page}" if e.page else "")
            if e.form == de.ASSISTANT_FORM:
                source = "AI assistant"
            self.tree.insert("", "end", iid=e.entry_id, values=(
                status, e.line_key, e.value, source, ", ".join(e.flags), e.matched_text))
            self.entries[e.entry_id] = e
        empty_note(self.tree, "Nothing is waiting for approval.\nChoose Import document to read values from a file.")
        rows = list(self.entries)
        if rows:
            self.tree.selection_set(rows[0])
            self.tree.focus(rows[0])

    def select_all(self):
        self.tree.selection_set(tuple(self.entries))
        return "break"

    def _selected(self, status=None):
        return [i for i in self.tree.selection()
                if i in self.entries and (status is None or self.entries[i].status == status)]

    def _reviewer(self):
        return (simpledialog.askstring("Reviewer", "Your name (recorded with the approval):",
                                       initialvalue=self.app.ws.preparer) or "").strip()

    def _ready(self):
        """Put typed values on disk first, so an approval can't overwrite unsaved work."""
        self.app._flush_entry()
        return not self.app.ws.dirty or self.app._save_now(announce=False)

    def _apply(self, action):
        """Run an apply; on a refusal show why and offer to repeat with both override flags."""
        try:
            return action(False)
        except ai.ApplyError as exc:
            if not messagebox.askyesno("Not written", f"{exc}\n\nReplace or add these amounts anyway?", default="no"):
                self.app.say(str(exc), error=True)
                return None
            return action(True)

    def _done(self, result):
        self.app._clear_entry()  # the Forms screen reloads the new values
        self.refresh()
        if result is not None:
            text = f"{len(result.written)} line(s) written, {len(result.cleared)} cleared."
            if result.skipped:
                text += " Not applied: " + "; ".join(result.skipped)
            self.app.say(text, error=bool(result.skipped))

    def approve(self):
        ids = self._selected()
        if not ids or not self._ready():
            return "break"
        drafts = self._selected(de.DRAFT)
        reviewer = self._reviewer() if drafts else ""
        if drafts and not reviewer:
            return "break"
        flagged = [i for i in drafts if self.entries[i].flags]
        assistant = [self.entries[i] for i in drafts if self.entries[i].form == de.ASSISTANT_FORM]
        note = "".join(f"\n\n{e.line_key} = {e.value}\n{e.matched_text}" for e in assistant[:8])
        if len(assistant) > 8:
            note += f"\n\n...and {len(assistant) - 8} more from the AI assistant (see the list)."
        if flagged and not messagebox.askyesno(
                "Warnings", f"{len(flagged)} selected value(s) carry warnings (see the Warnings column). "
                "Have you checked the documents and records and want to approve them?" + note, default="no"):
            return "break"
        ws = self.app.ws

        def run():
            ai.require_supported_client(ws)
            if drafts:
                de.finalize(ai.store_for(ws), reviewer=reviewer, approvals={i: True for i in drafts})
            self._done(self._apply(lambda force: ai.apply(ws, overwrite=force, allow_possible_duplicates=force)))

        self.app._guard(run)
        return "break"

    def remove(self):
        drafts, approved = self._selected(de.DRAFT), self._selected(de.FINAL)
        if not (drafts or approved) or not self._ready():
            return "break"
        if not messagebox.askyesno("Reject or withdraw", f"Reject {len(drafts)} draft(s) and withdraw "
                                   f"{len(approved)} approval(s)?", default="no"):
            return "break"
        reviewer = self._reviewer()
        if not reviewer:
            return "break"
        ws = self.app.ws

        def run():
            store = ai.store_for(ws)
            if drafts:
                de.reject(store, reviewer=reviewer, entry_ids=drafts)
            result = None
            if approved:
                de.revoke(store, reviewer=reviewer, entry_ids=approved)
                result = self._apply(lambda force: ai.apply(ws, overwrite=force, allow_possible_duplicates=force))
            self._done(result)

        self.app._guard(run)
        return "break"

    def import_document(self):
        path = filedialog.askopenfilename(filetypes=[("Tax documents", "*.pdf *.png *.jpg *.jpeg"), ("All files", "*.*")])
        if not path:
            return
        tins = simpledialog.askstring("Identity check", "Taxpayer SSN(s), comma separated (not stored; "
                                      "blank flags every identifier for checking):")
        if tins is None:
            return

        def run():
            report, staged = approvals.import_document(
                self.app.ws, path, taxpayer_tins=[t for t in tins.split(",") if t.strip()])
            self.refresh()
            problems = [i.message for i in report.issues] + [p["refusal"] for p in report.page_status if p["refusal"]]
            text = f"{len(staged.written)} draft(s) staged."
            if problems or staged.skipped_unmapped:
                messagebox.showinfo("Import", "\n".join([text, *problems, *staged.skipped_unmapped]))
            self.app.say(text)

        self.app._guard(run)
