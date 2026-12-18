"""Reviewed native desktop tokens for Taxora's light and dark themes."""
from __future__ import annotations

from dataclasses import dataclass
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


def apply_theme(root, mode="Light", accent="Green"):
    p = palette(mode, accent)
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
                    foreground=p.text, bordercolor=p.border, focuscolor=p.focus)
    style.configure("TFrame", background=p.background)
    style.configure("Surface.TFrame", background=p.surface)
    style.configure("TLabel", background=p.background, foreground=p.text)
    style.configure("Surface.TLabel", background=p.surface, foreground=p.text)
    style.configure("Muted.TLabel", foreground=p.muted)
    style.configure("SurfaceMuted.TLabel", background=p.surface, foreground=p.muted)
    style.configure("Title.TLabel", font=("Segoe UI Semibold", 16))
    style.configure("Heading.TLabel", font=("Segoe UI Semibold", 11))
    style.configure("Error.TLabel", foreground=p.danger)
    style.configure("Warning.TLabel", foreground=p.warning)
    style.configure("TButton", background=p.surface, foreground=p.text,
                    borderwidth=1, padding=(9, 5), focusthickness=2,
                    focuscolor=p.focus, bordercolor=p.border)
    style.map("TButton", background=[("active", p.background), ("pressed", p.border)],
              foreground=[("disabled", p.muted)], bordercolor=[("focus", p.focus)])
    style.configure("Primary.TButton", background=p.primary, foreground=p.primary_text)
    style.map("Primary.TButton",
              background=[("pressed", p.primary), ("active", p.primary)],
              foreground=[("disabled", p.muted), ("!disabled", p.primary_text)])
    style.configure("TEntry", fieldbackground=p.field, foreground=p.text,
                    insertcolor=p.text, borderwidth=1, padding=5)
    style.map("TEntry", bordercolor=[("focus", p.focus)],
              lightcolor=[("focus", p.focus)], darkcolor=[("focus", p.focus)])
    style.configure("TCombobox", fieldbackground=p.field, foreground=p.text,
                    arrowcolor=p.text, padding=4)
    style.map("TCombobox", fieldbackground=[("readonly", p.field)],
              foreground=[("readonly", p.text)], bordercolor=[("focus", p.focus)],
              selectbackground=[("readonly", p.field)],
              selectforeground=[("readonly", p.text)])
    style.configure("TNotebook", background=p.background, borderwidth=0)
    style.configure("TNotebook.Tab", background=p.background, padding=(12, 7))
    style.map("TNotebook.Tab", background=[("selected", p.surface)],
              foreground=[("selected", p.text)],
              bordercolor=[("focus", p.focus)])
    style.configure("Treeview", background=p.surface, fieldbackground=p.surface,
                    foreground=p.text, rowheight=27, borderwidth=1)
    style.map("Treeview", background=[("selected", p.selection)],
              foreground=[("selected", p.selection_text)])
    style.configure("Treeview.Heading", background=p.background,
                    foreground=p.text, font=("Segoe UI Semibold", 10), padding=(6, 5))
    style.configure("TLabelframe", background=p.background, bordercolor=p.border)
    style.configure("TLabelframe.Label", font=("Segoe UI Semibold", 10))
    style.configure("TSeparator", background=p.border)
    style.configure("Vertical.TScrollbar", background=p.background,
                    troughcolor=p.surface, arrowcolor=p.muted, bordercolor=p.border)
    style.configure("Horizontal.TScrollbar", background=p.background,
                    troughcolor=p.surface, arrowcolor=p.muted, bordercolor=p.border)
    return p
