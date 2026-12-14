"""Headless model for the diagnostics panel: sort order and jump-target resolution.

No tkinter here. The panel in taxora/ui/diagnostics_panel.py calls into this module and
hands the resolved (screen, field) to a navigation callable supplied by the caller.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import re
from typing import Any

from taxora.diagnostics import SEVERITIES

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


def resolve_target(diagnostic: Any) -> PanelTarget:
    """Screen and field that fix a diagnostic.

    Uses the diagnostic's explicit ``target`` when present (a mapping with ``screen`` and
    ``field``, or a (screen, field) pair). Otherwise the form is the screen and the line
    is the field. An explicit target with a blank part is refused.
    """
    target = getattr(diagnostic, "target", None)
    if target is None:
        return PanelTarget(diagnostic.form.strip(), diagnostic.line.strip())
    if isinstance(target, Mapping):
        screen, field = target.get("screen", ""), target.get("field", "")
    else:
        screen, field = target
    for name, value in (("screen", screen), ("field", field)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Diagnostic target {name} is required.")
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
