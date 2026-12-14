"""Return diagnostics. Every diagnostic must name its form line and the exact fix.

A diagnostic without a form, line, message or fix is refused, so no blocker can be shown
without a location and a way to clear it.

A diagnostic may also carry a target: the input screen id and field id that fixes it.
The target is plain data; the UI decides how to navigate to it.
"""
from dataclasses import dataclass

SEVERITIES = ("blocker", "warning", "info")


@dataclass(frozen=True)
class Target:
    screen: str
    field: str

    def as_dict(self) -> dict:
        return {"screen": self.screen, "field": self.field}


@dataclass(frozen=True)
class Diagnostic:
    severity: str
    form: str
    line: str
    message: str
    fix: str
    target: Target | None = None

    def text(self) -> str:
        return f"[{self.severity}] {self.form} line {self.line}: {self.message} Fix: {self.fix}"


def _checked_target(target):
    if target is None:
        return None
    if not isinstance(target, Target):
        raise ValueError("Diagnostic target must be a Target.")
    for name, value in (("screen", target.screen), ("field", target.field)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Diagnostic target {name} is required.")
    return Target(target.screen.strip(), target.field.strip())


def make(severity: str, form: str, line: str, message: str, fix: str, target: Target | None = None) -> Diagnostic:
    if severity not in SEVERITIES:
        raise ValueError(f"Severity must be one of {SEVERITIES}; not {severity!r}.")
    for name, value in (("form", form), ("line", line), ("message", message), ("fix", fix)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Diagnostic {name} is required.")
    return Diagnostic(severity, form.strip(), line.strip(), message.strip(), fix.strip(), _checked_target(target))


def navigation_target(diagnostic: Diagnostic) -> Target | None:
    """Return the screen and field that fix this diagnostic, or None if it has no target."""
    return diagnostic.target


class DiagnosticError(ValueError):
    """A refusal that carries its diagnostic. Still a ValueError for existing callers."""

    def __init__(self, diagnostic: Diagnostic):
        super().__init__(diagnostic.text())
        self.diagnostic = diagnostic


def refuse(form: str, line: str, message: str, fix: str, target: Target | None = None) -> DiagnosticError:
    return DiagnosticError(make("blocker", form, line, message, fix, target))
