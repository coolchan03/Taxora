"""Headless model for the diagnostics panel: sort order and jump-target resolution.

No tkinter here. The panel in taxora/ui/diagnostics_panel.py calls into this module and
hands the resolved (screen, field) to a navigation callable supplied by the caller.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import re
from typing import Any

from taxora import form_screens
from taxora.diagnostics import SEVERITIES
from .diagnostics import refuse

_SEVERITY_RANK = {name: index for index, name in enumerate(SEVERITIES)}
_LINE_PARTS = re.compile(r"(\d+)")


@dataclass(frozen=True)
class PanelTarget:
    screen: str
    field: str


def _line_key(line: str) -> tuple:
    """Natural sort key so line '9' precedes '24' and '2' precedes '2a'."""
    parts = _LINE_PARTS.split(line.strip().lower())
    key = []
    for index, part in enumerate(parts):
        if index % 2:
            key.append((0, int(part), ""))
        elif part:
            key.append((1, 0, part))
    return tuple(key)


def sort_diagnostics(diagnostics: Sequence[Any]) -> list[Any]:
    """Blockers first, then warnings, then info; within each, by form then line."""
    return sorted(
        diagnostics,
        key=lambda d: (
            _SEVERITY_RANK[d.severity],
            d.form.strip().lower(),
            _line_key(d.line),
        ),
    )


def _form_screen_target(screen: str, field: str, line: str | None = None) -> PanelTarget | None:
    """Resolve a form display label/line to its entry-screen key and field name."""
    try:
        resolved = form_screens.resolve_target(screen, field)
    except (ValueError, TypeError):
        return None
    if resolved is None and line is not None and line.strip() != field.strip():
        try:
            resolved = form_screens.resolve_target(screen, line)
        except (ValueError, TypeError):
            resolved = None
    if resolved is None:
        return None
    key, name = resolved
    fallback = "" if field is None else str(field).strip()
    if not fallback and line is not None:
        fallback = str(line).strip()
    if not fallback or fallback.lower() == "n/a":
        fallback = "form"
    return PanelTarget(key, name if name else fallback)


def resolve_target(diagnostic: Any) -> PanelTarget:
    """Screen and field that fix a diagnostic.

    Uses the diagnostic's explicit ``target`` when present (a mapping with ``screen`` and
    ``field``, or a (screen, field) pair). Otherwise the form and line are used.  A form
    label that matches a verified entry screen resolves to that screen's key and field
    name (for example Form 8829 line 38 -> ("8829", "8829:p1:38")); a form with no entry
    screen keeps the plain target so callers that own another screen (such as the HOA
    editor) still receive it.  An explicit target with a blank part is refused.
    """
    target = getattr(diagnostic, "target", None)
    if target is None:
        mapped = _form_screen_target(diagnostic.form, diagnostic.line)
        if mapped is not None:
            return mapped
        return PanelTarget(diagnostic.form.strip(), diagnostic.line.strip())
    if isinstance(target, Mapping):
        screen, field = target.get("screen", ""), target.get("field", "")
    elif hasattr(target, "screen") and hasattr(target, "field"):
        screen, field = target.screen, target.field
    else:
        screen, field = target
    for name, value in (("screen", screen), ("field", field)):
        if not isinstance(value, str) or not value.strip():
            raise refuse('Diagnostics Panel Model', 'n/a', f"Diagnostic target {name} is required.", f"Diagnostic target {name} is required.")
    mapped = _form_screen_target(screen, field, getattr(diagnostic, "line", None))
    if mapped is not None:
        return mapped
    return PanelTarget(screen.strip(), field.strip())


def activate(
    diagnostics: Sequence[Any],
    index: int,
    navigate: Callable[[str, str], Any],
) -> PanelTarget:
    """Open the target of the diagnostic at ``index`` (already in panel order)."""
    if not 0 <= index < len(diagnostics):
        raise IndexError(f"No diagnostic at row {index}.")
    target = resolve_target(diagnostics[index])
    navigate(target.screen, target.field)
    return target
