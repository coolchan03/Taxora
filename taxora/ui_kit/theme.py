"""Headless theme tokens for Taxora's light and dark modes.

Light values mirror design-system/taxora/tokens.json (checked by tests).
Dark values and the extra interface roles (border-strong, selection, warning,
muted surface) come from design-system/taxora/pages/preparation.md.
Optional accents change only ``focus`` and ``selection`` (and the text drawn on
selection); diagnostic colours never change with the accent.
"""
from __future__ import annotations

import re

MODES = ("light", "dark")
BODY_TEXT_MIN_RATIO = 4.5
NON_TEXT_MIN_RATIO = 3.0

_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")

_LIGHT = {
    "primary": "#0F172A",
    "on-primary": "#FFFFFF",
    "secondary": "#334155",
    "on-secondary": "#FFFFFF",
    "accent": "#0369A1",
    "on-accent": "#FFFFFF",
    "background": "#F8FAFC",
    "foreground": "#020617",
    "card": "#FFFFFF",
    "card-foreground": "#020617",
    "muted": "#E8ECF1",
    "muted-foreground": "#475569",
    "border": "#E2E8F0",
    "destructive": "#DC2626",
    "on-destructive": "#FFFFFF",
    "ring": "#0F172A",
    # Interface roles not in tokens.json (preparation.md light palette).
    "border-strong": "#CBD5E1",
    "focus": "#1E3A5F",
    "selection": "#1E3A5F",
    "selection-foreground": "#FFFFFF",
    "warning": "#92400E",
    "font-heading": '"Atkinson Hyperlegible", sans-serif',
    "font-body": '"Atkinson Hyperlegible", sans-serif',
}

_DARK = {
    "primary": "#93C5FD",
    "on-primary": "#0F172A",
    "secondary": "#94A3B8",
    "on-secondary": "#0F172A",
    "accent": "#6EE7B7",
    "on-accent": "#0F172A",
    "background": "#111827",
    "foreground": "#F9FAFB",
    "card": "#1F2937",
    "card-foreground": "#F9FAFB",
    "muted": "#273449",
    "muted-foreground": "#CBD5E1",
    "border": "#334155",
    "destructive": "#FCA5A5",
    "on-destructive": "#0F172A",
    "ring": "#93C5FD",
    "border-strong": "#64748B",
    "focus": "#93C5FD",
    "selection": "#93C5FD",
    "selection-foreground": "#0F172A",
    "warning": "#FCD34D",
    "font-heading": '"Atkinson Hyperlegible", sans-serif',
    "font-body": '"Atkinson Hyperlegible", sans-serif',
}

_BASE = {"light": _LIGHT, "dark": _DARK}

# accent name -> mode -> (focus, selection, selection-foreground)
ACCENTS = {
    "blue": {
        "light": ("#0369A1", "#0369A1", "#FFFFFF"),
        "dark": ("#7DD3FC", "#7DD3FC", "#0F172A"),
    },
    "green": {
        "light": ("#047857", "#047857", "#FFFFFF"),
        "dark": ("#6EE7B7", "#6EE7B7", "#0F172A"),
    },
}


def resolve_tokens(mode: str, accent: str | None = None) -> dict[str, str]:
    """Return a fresh mapping of every token for ``mode`` with an optional accent."""
    if mode not in _BASE:
        raise ValueError(f"unknown theme mode: {mode!r}")
    tokens = dict(_BASE[mode])
    if accent is not None:
        if accent not in ACCENTS:
            raise ValueError(f"unknown accent: {accent!r}")
        focus, selection, selection_text = ACCENTS[accent][mode]
        tokens["focus"] = focus
        tokens["selection"] = selection
        tokens["selection-foreground"] = selection_text
    return tokens


def resolve_token(mode: str, name: str, accent: str | None = None) -> str:
    """Return one token value; raises KeyError for an unknown token name."""
    tokens = resolve_tokens(mode, accent)
    if name not in tokens:
        raise KeyError(name)
    return tokens[name]


def _luminance(colour: str) -> float:
    if not isinstance(colour, str) or not _HEX.match(colour):
        raise ValueError(f"expected #RRGGBB colour, got {colour!r}")
    channels = []
    for i in (1, 3, 5):
        value = int(colour[i:i + 2], 16) / 255
        channels.append(value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4)
    red, green, blue = channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(foreground: str, background: str) -> float:
    """WCAG 2.x contrast ratio between two #RRGGBB colours (1.0 to 21.0)."""
    lighter, darker = sorted((_luminance(foreground), _luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)
