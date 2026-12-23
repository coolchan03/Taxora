"""The live preview beside the entry screen: official form pages redrawn shortly after an entry changes.

Filling and drawing run on one worker thread, so typing never waits. Only the newest request is drawn; an older one that
finishes late is thrown away. A refusal replaces the page, so a page on screen always matches the entries.
"""
from __future__ import annotations

import queue
import threading
import tkinter as tk
from tkinter import ttk

from .. import form_screens, preview
from ..ui_theme import palette as default_palette

WAIT_MS = 500
POLL_MS = 60
ZOOMS = (0.75, 1.0, 1.25, 1.5, 2.0, 3.0)


class PreviewPanel(ttk.Frame):
    def __init__(self, master, workspace, *, palette=None, on_close=None):
        super().__init__(master)
        self.ws, self._palette = workspace, palette or default_palette("Light")
        self.form, self.sheet, self.page, self.pages, self.sheets, self.zoom = None, 0, 0, 1, 1, 1
        self.target = None                 # (page or None, line) to outline
        self.photo, self._job, self._pdf, self._drawn = None, None, None, None
        self._ticket, self._busy, self._waiting = 0, False, None
        self._results = queue.Queue()
        bar = ttk.Frame(self)
        bar.pack(fill=tk.X)
        ttk.Label(bar, text="Draft preview", style="Heading.TLabel").pack(side=tk.LEFT)
        ttk.Label(bar, text="Not for filing", style="Warning.TLabel").pack(side=tk.LEFT, padx=8)
        if on_close:
            ttk.Button(bar, text="Hide  (F8)", command=on_close).pack(side=tk.RIGHT)
        self.choice = ttk.Combobox(self, state="readonly")
        self.choice.pack(fill=tk.X, pady=(6, 4))
        self.choice.bind("<<ComboboxSelected>>", self._picked)
        tools = ttk.Frame(self)
        tools.pack(fill=tk.X, pady=(0, 4))
        self.back = ttk.Button(tools, text="Previous", command=lambda: self.turn(-1), width=9)
        self.back.pack(side=tk.LEFT)
        self.where = ttk.Label(tools, anchor="center")
        self.where.pack(side=tk.LEFT, padx=6)
        self.next = ttk.Button(tools, text="Next", command=lambda: self.turn(1), width=6)
        self.next.pack(side=tk.LEFT)
        ttk.Button(tools, text="+", width=3, command=lambda: self.set_zoom(1)).pack(side=tk.RIGHT)
        self.zoom_label = ttk.Label(tools, anchor="center", width=6)
        self.zoom_label.pack(side=tk.RIGHT)
        ttk.Button(tools, text="-", width=3, command=lambda: self.set_zoom(-1)).pack(side=tk.RIGHT)
        self.message = ttk.Label(self, justify="left", wraplength=320)
        holder = ttk.Frame(self)
        holder.pack(fill=tk.BOTH, expand=True)
        holder.columnconfigure(0, weight=1)
        holder.rowconfigure(0, weight=1)
        self.holder = holder
        self.canvas = tk.Canvas(holder, width=200, highlightthickness=1, borderwidth=0, takefocus=1)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        ybar = ttk.Scrollbar(holder, orient=tk.VERTICAL, command=self.canvas.yview)
        ybar.grid(row=0, column=1, sticky="ns")
        xbar = ttk.Scrollbar(holder, orient=tk.HORIZONTAL, command=self.canvas.xview)
        xbar.grid(row=1, column=0, sticky="ew")
        self.canvas.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        for seq, action in (("<Up>", lambda: self.canvas.yview_scroll(-1, "units")), ("<Down>", lambda: self.canvas.yview_scroll(1, "units")),
                            ("<Left>", lambda: self.canvas.xview_scroll(-1, "units")), ("<Right>", lambda: self.canvas.xview_scroll(1, "units")),
                            ("<Prior>", lambda: self.turn(-1)), ("<Next>", lambda: self.turn(1)), ("<plus>", lambda: self.set_zoom(1)),
                            ("<minus>", lambda: self.set_zoom(-1))):
            self.canvas.bind(seq, lambda _e, a=action: (a(), "break")[1])
        self.canvas.bind("<Button-1>", lambda _e: self.canvas.focus_set())
        for seq, step in (("<Button-4>", -2), ("<Button-5>", 2)):
            self.canvas.bind(seq, lambda _e, n=step: self.canvas.yview_scroll(n, "units"))
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        self._width = 0
        self.canvas.bind("<Configure>", self._resized)
        self.bind("<Destroy>", self._destroyed)
        self.apply_palette(self._palette)
        self._labels()
        self._poll = self.after(POLL_MS, self._collect)

    def apply_palette(self, p):
        self._palette = p
        self.canvas.configure(background=p.border, highlightbackground=p.border, highlightcolor=p.focus)

    # ---- what to show ----
    def refresh(self, *, soon=True):
        """Entries changed: draw again shortly, or at once."""
        if self._job is not None:
            self.after_cancel(self._job)
        self._pdf = None
        self._job = self.after(WAIT_MS if soon else 1, self._request)

    def show(self, form, sheet=0, page=None, line=None):
        """Show a form and, when its map has the line, outline it."""
        if form not in form_screens.TITLES:
            return
        if (form, sheet) != (self.form, self.sheet):
            self._pdf = None
            self.page = 0
        self.form, self.sheet = form, sheet
        self.target = None
        if line:
            for number in ([page] if page else range(1, 9)):
                box = preview.line_box(self.ws.library_dir, form, self.ws.year, number, line)
                if box:
                    self.target, self.page = box, box[0]
                    break
        if self._job is not None:
            self.after_cancel(self._job)
        self._job = self.after(120, self._request)

    def _picked(self, _event):
        self.show(self._forms[self.choice.current()][0])

    def turn(self, step):
        page = self.page + step
        if page < 0 and self.sheet > 0:
            self.sheet, self.page, self._pdf = self.sheet - 1, self.pages - 1, None
        elif page >= self.pages and self.sheet < self.sheets - 1:
            self.sheet, self.page, self._pdf = self.sheet + 1, 0, None
        elif 0 <= page < self.pages:
            self.page = page
        else:
            return
        self._request()

    def set_zoom(self, step):
        self.zoom = max(0, min(len(ZOOMS) - 1, self.zoom + step))
        self._request()

    # ---- drawing ----
    def _request(self):
        self._job = None
        self._forms = preview.forms(self.ws) if self.ws.store is not None else []
        if self.form is None or self.form not in dict(self._forms):
            wanted = self.form
            self.form = wanted if wanted else (self._forms[0][0] if self._forms else None)
        self.choice.configure(values=[t for _f, t in self._forms])
        self.choice.set(form_screens.TITLES.get(self.form, ""))
        self._labels()
        self._ticket += 1
        if self.form is None:
            return self._refuse("Nothing is entered yet. The form pages appear here as you type.")
        try:
            job = preview.job(self.ws, self.form, self.sheet)
        except ValueError as exc:
            return self._refuse(str(exc))
        self.sheet, self.sheets = job.sheet, job.sheets
        # A page that no longer matches the entries leaves the screen at once if the new one is slow.
        width = max(200, self.canvas.winfo_width() - 4)
        self._waiting = (self._ticket, job, self.page, width * ZOOMS[self.zoom], self._pdf)
        self._start()

    def _start(self):
        if self._busy or self._waiting is None:
            return
        work, self._waiting, self._busy = self._waiting, None, True
        threading.Thread(target=self._work, args=work, daemon=True).start()

    def _work(self, ticket, job, page, width, pdf):
        try:
            pdf = pdf or preview.fill(job)
            image, pages = preview.page_image(pdf, page, width / 612)
            self._results.put((ticket, pdf, image, pages, None))
        except preview.PreviewError as exc:
            self._results.put((ticket, None, None, 1, str(exc)))
        except Exception as exc:                       # shown, never swallowed: a blank panel would look like an empty form
            self._results.put((ticket, None, None, 1, f"The preview could not be drawn: {exc}"))

    def _collect(self):
        try:
            while True:
                ticket, pdf, image, pages, problem = self._results.get_nowait()
                self._busy = False
                if ticket != self._ticket:
                    continue
                if problem:
                    self._refuse(problem)
                else:
                    self._pdf, self.pages, self.page = pdf, pages, min(self.page, pages - 1)
                    self._draw(image)
        except queue.Empty:
            pass
        self._start()
        self._poll = self.after(POLL_MS, self._collect)

    def _draw(self, image):
        from PIL import ImageTk
        self.message.pack_forget()
        self.photo = ImageTk.PhotoImage(image, master=self)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")
        self.canvas.configure(scrollregion=(0, 0, image.width, image.height))
        if self.target and self.target[0] == self.page:
            _n, a, b, c, d = self.target
            x0, y0, x1, y1 = a * image.width, b * image.height, c * image.width, d * image.height
            self.canvas.create_rectangle(x0 - 3, y0 - 3, x1 + 3, y1 + 3, outline="#1E3A5F", width=3)
            self.canvas.yview_moveto(max(0, y0 - self.canvas.winfo_height() / 2) / image.height)
            self.canvas.xview_moveto(max(0, x0 - self.canvas.winfo_width() / 2) / image.width)
        self._labels()

    def _refuse(self, text):
        self.photo = self._pdf = None
        self.canvas.delete("all")
        self.pages = 1
        self.message.configure(text=text, wraplength=max(200, self.winfo_width() - 20))
        self.message.pack(fill=tk.X, before=self.holder, pady=8)
        self._labels()

    def _labels(self):
        at = f"Page {self.page + 1} of {self.pages}"
        if self.sheets > 1:
            at += f", sheet {self.sheet + 1} of {self.sheets}"
        self.where.configure(text=at if self.photo else "No page")
        self.zoom_label.configure(text=f"{int(ZOOMS[self.zoom] * 100)}%")
        first, last = self.page == 0 and self.sheet == 0, self.page >= self.pages - 1 and self.sheet >= self.sheets - 1
        self.back.configure(state="disabled" if first or not self.photo else "normal")
        self.next.configure(state="disabled" if last or not self.photo else "normal")

    def _resized(self, event):
        if abs(event.width - self._width) > 8:
            self._width = event.width
            if self._job is None:
                self._job = self.after(200, self._request)

    def _destroyed(self, event):
        if event.widget is self:
            self._ticket += 1
            for job in (self._job, self._poll):
                if job is not None:
                    try:
                        self.after_cancel(job)
                    except tk.TclError:
                        pass


__all__ = ["PreviewPanel"]
