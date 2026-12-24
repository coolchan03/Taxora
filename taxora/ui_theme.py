"""Reviewed native desktop tokens for Taxora's light and dark themes."""
from __future__ import annotations

from dataclasses import dataclass
import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk


@dataclass(frozen=True)
class Palette:
    background: str
    surface: str
    field: str
    text: str
    muted: str
    border: str
    primary: str
    primary_text: str
    focus: str
    accent: str
    accent_text: str
    danger: str
    warning: str
    selection: str
    selection_text: str


def palette(mode="Light", accent="Green"):
    if mode == "Dark":
        accent_color = {"Green": "#34D399", "Blue": "#93C5FD"}.get(accent, "#34D399")
        return Palette("#0F172A", "#172033", "#111B2E", "#E2E8F0", "#A6B5CA",
                       "#475569", "#93C5FD", "#0F172A", "#60A5FA", accent_color,
                       "#0F172A", "#FCA5A5", "#FCD34D", "#93C5FD", "#0F172A")
    accent_color = {"Green": "#059669", "Blue": "#60A5FA"}.get(accent, "#059669")
    return Palette("#F8FAFC", "#FFFFFF", "#FFFFFF", "#0F172A", "#475569",
                   "#CBD5E1", "#1E3A5F", "#FFFFFF", "#1E3A5F", accent_color,
                   "#0F172A", "#9F1239", "#92400E", "#1E3A5F", "#FFFFFF")


def control_border(mode="Light"):
    """Outline of boxes a person types in or presses: at least 3:1 on its background (WCAG 1.4.11)."""
    return "#94A3B8" if mode == "Dark" else "#64748B"


def apply_theme(root, mode="Light", accent="Green"):
    p, control = palette(mode, accent), control_border(mode)
    style = ttk.Style(root)
    if style.theme_use() != "clam":
        style.theme_use("clam")
    root.configure(background=p.background)
    root.option_add("*Font", ("Segoe UI", 10))
    root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 10))
    root.option_add("*TCombobox*Listbox.background", p.field)
    root.option_add("*TCombobox*Listbox.foreground", p.text)
    root.option_add("*TCombobox*Listbox.selectBackground", p.selection)
    root.option_add("*TCombobox*Listbox.selectForeground", p.selection_text)
    style.configure(".", font=("Segoe UI", 10), background=p.background,
                    foreground=p.text, bordercolor=p.border, focuscolor=p.focus,
                    lightcolor=p.border, darkcolor=p.border)
    row = max(28, int(tkfont.Font(root=root, font=("Segoe UI", 10)).metrics("linespace") * 1.7))
    style.configure("TFrame", background=p.background)
    style.configure("Surface.TFrame", background=p.surface)
    style.configure("Header.TFrame", background=p.surface)
    style.configure("Sidebar.TFrame", background=p.surface)
    style.configure("Status.TFrame", background=p.surface)
    style.configure("TLabel", background=p.background, foreground=p.text)
    style.configure("Surface.TLabel", background=p.surface, foreground=p.text)
    style.configure("Muted.TLabel", foreground=p.muted)
    style.configure("SurfaceMuted.TLabel", background=p.surface, foreground=p.muted)
    style.configure("Title.TLabel", font=("Segoe UI Semibold", 16))
    style.configure("Brand.TLabel", background=p.surface, foreground=p.text, font=("Segoe UI Semibold", 16))
    style.configure("Empty.TLabel", background=p.surface, foreground=p.muted)
    style.configure("Heading.TLabel", font=("Segoe UI Semibold", 11))
    style.configure("HeaderMuted.TLabel", background=p.surface, foreground=p.muted, font=("Segoe UI", 9))
    style.configure("Status.TLabel", background=p.surface, foreground=p.muted, font=("Segoe UI", 9))
    style.configure("StatusError.TLabel", background=p.surface, foreground=p.danger, font=("Segoe UI", 9))
    style.configure("Error.TLabel", foreground=p.danger)
    style.configure("Warning.TLabel", foreground=p.warning)
    style.configure("TButton", background=p.surface, foreground=p.text,
                    borderwidth=1, padding=(10, 6), focusthickness=2,
                    focuscolor=p.focus, bordercolor=control, lightcolor=p.surface, darkcolor=p.surface)
    style.map("TButton", background=[("active", p.background), ("pressed", p.border)],
              foreground=[("disabled", p.muted)], bordercolor=[("focus", p.focus)])
    style.configure("Primary.TButton", background=p.primary, foreground=p.primary_text,
                    padding=(12, 6))
    style.map("Primary.TButton",
              background=[("pressed", p.primary), ("active", p.primary)],
              foreground=[("disabled", p.muted), ("!disabled", p.primary_text)])
    style.configure("Nav.TButton", background=p.surface, foreground=p.text,
                    borderwidth=0, padding=(12, 8), anchor="w")
    style.map("Nav.TButton",
              background=[("active", p.background), ("pressed", p.border)],
              foreground=[("active", p.text), ("disabled", p.muted)],
              bordercolor=[("focus", p.focus)])
    style.configure("NavActive.TButton", background=p.primary, foreground=p.primary_text,
                    borderwidth=0, padding=(12, 8), anchor="w")
    style.map("NavActive.TButton",
              background=[("active", p.primary), ("pressed", p.primary)],
              foreground=[("active", p.primary_text), ("disabled", p.muted)])
    style.configure("TEntry", fieldbackground=p.field, foreground=p.text,
                    insertcolor=p.text, borderwidth=1, padding=5,
                    bordercolor=control, lightcolor=p.field, darkcolor=p.field,
                    selectbackground=p.selection, selectforeground=p.selection_text)
    style.map("TEntry", fieldbackground=[("readonly", p.background)], bordercolor=[("focus", p.focus)],
              lightcolor=[("focus", p.focus)], darkcolor=[("focus", p.focus)])
    style.configure("TCombobox", fieldbackground=p.field, foreground=p.text,
                    arrowcolor=p.text, padding=4, background=p.surface,
                    bordercolor=control, lightcolor=p.field, darkcolor=p.field)
    style.map("TCombobox", fieldbackground=[("readonly", p.field)], background=[("active", p.background)],
              lightcolor=[("focus", p.focus)], darkcolor=[("focus", p.focus)],
              foreground=[("readonly", p.text)], bordercolor=[("focus", p.focus)],
              selectbackground=[("readonly", p.field)],
              selectforeground=[("readonly", p.text)])
    style.configure("TCheckbutton", background=p.background, foreground=p.text, focuscolor=p.focus,
                    indicatorbackground=p.field, indicatorforeground=p.text, upperbordercolor=control, lowerbordercolor=control)
    style.map("TCheckbutton", background=[("active", p.background)], indicatorbackground=[("pressed", p.border)],
              foreground=[("disabled", p.muted)])
    style.configure("TRadiobutton", background=p.background, foreground=p.text, focuscolor=p.focus,
                    indicatorbackground=p.field, indicatorforeground=p.text, upperbordercolor=control, lowerbordercolor=control)
    style.map("TRadiobutton", background=[("active", p.background)], indicatorbackground=[("pressed", p.border)],
              foreground=[("disabled", p.muted)])
    style.configure("TNotebook", background=p.background, borderwidth=0)
    style.configure("TNotebook.Tab", background=p.background, padding=(12, 7))
    style.map("TNotebook.Tab", background=[("selected", p.surface)],
              foreground=[("selected", p.text)],
              bordercolor=[("focus", p.focus)])
    style.configure("Treeview", background=p.surface, fieldbackground=p.surface,
                    foreground=p.text, rowheight=row, borderwidth=1)
    style.map("Treeview", background=[("selected", p.selection)],
              foreground=[("selected", p.selection_text)])
    style.configure("Treeview.Heading", background=p.background,
                    foreground=p.text, font=("Segoe UI Semibold", 10), padding=(6, 6))
    style.configure("TLabelframe", background=p.background, bordercolor=p.border, padding=6)
    style.configure("TLabelframe.Label", background=p.background, foreground=p.text,
                    font=("Segoe UI Semibold", 10))
    style.configure("TSeparator", background=p.border)
    style.configure("Vertical.TScrollbar", background=p.background,
                    troughcolor=p.surface, arrowcolor=p.muted, bordercolor=p.border)
    style.configure("Horizontal.TScrollbar", background=p.background,
                    troughcolor=p.surface, arrowcolor=p.muted, bordercolor=p.border)
    style.configure("TScale", background=p.background, troughcolor=p.border)
    return p


def use_real_pixels():
    """Windows draws a program that does not declare this at 100 % and stretches the picture, which blurs all text at
    125-150 %. Call it before the first window exists; Tk then sizes its fonts for the display. No effect elsewhere."""
    if sys.platform != "win32":
        return
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass                                    # older Windows, or already declared by the program's manifest


def fit_window(root, width, height, min_width, min_height):
    """Opens at the wanted size, or smaller when the screen (less its title and task bars) is smaller."""
    try:
        room_x, room_y = int(root.winfo_screenwidth()) - 16, int(root.winfo_screenheight()) - 80
    except (TypeError, ValueError):
        room_x, room_y = width, height
    if room_x < 400 or room_y < 300:            # no usable answer from the display
        room_x, room_y = width, height
    root.geometry(f"{min(width, room_x)}x{min(height, room_y)}")
    root.minsize(min(min_width, room_x), min(min_height, room_y))


def column_width(widget, width):
    """A table column width given for 100 %, in the pixels of this display."""
    try:
        return max(width, int(width * int(widget.tk.call("font", "measure", "TkDefaultFont", "0")) / 7))
    except (TypeError, ValueError, tk.TclError):
        return width


def empty_note(tree, text):
    """Says inside an empty table why it is empty and what to do next. Call after every refill."""
    if not hasattr(tree, "note"):
        tree.note = ttk.Label(tree, justify="center", style="Empty.TLabel")
    if tree.get_children():
        tree.note.place_forget()
    else:
        tree.note.configure(text=text)
        tree.note.place(relx=0.5, rely=0.4, anchor="center")
