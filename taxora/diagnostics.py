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
        raise DiagnosticError(Diagnostic(
            "blocker", "Diagnostic", "target", "Diagnostic target must be a Target.",
            "Pass a taxora.diagnostics.Target with a screen and a field."))
    for name, value in (("screen", target.screen), ("field", target.field)):
        if not isinstance(value, str) or not value.strip():
            raise DiagnosticError(Diagnostic(
                "blocker", "Diagnostic", name, f"Diagnostic target {name} is required.",
                f"Give the target's {name} as a non-blank string."))
    return Target(target.screen.strip(), target.field.strip())


def make(severity: str, form: str, line: str, message: str, fix: str, target: Target | None = None) -> Diagnostic:
    if severity not in SEVERITIES:
        raise DiagnosticError(Diagnostic(
            "blocker", "Diagnostic", "severity", f"Severity must be one of {SEVERITIES}; not {severity!r}.",
            "Use blocker, warning or info."))
    for name, value in (("form", form), ("line", line), ("message", message), ("fix", fix)):
        if not isinstance(value, str) or not value.strip():
            raise DiagnosticError(Diagnostic(
                "blocker", "Diagnostic", name, f"Diagnostic {name} is required.",
                f"Give the diagnostic {name} as a non-blank string."))
    return Diagnostic(severity, form.strip(), line.strip(), message.strip(), fix.strip(), _checked_target(target))


def navigation_target(diagnostic: Diagnostic) -> Target | None:
    """Return the screen and field that fix this diagnostic, or None if it has no target."""
    return diagnostic.target


class DiagnosticError(ValueError):
    """A refusal that carries its diagnostic. Still a ValueError for existing callers.

    Existing custom ``*Error`` classes pass a message string.  That message is
    wrapped in a Diagnostic through the shared adapter, so the panel still gets a
    form, line and fix; ``str(error)`` keeps the original message for callers.
    New refusals should pass an explicit Diagnostic from ``make`` or use ``refuse``.

    A custom subclass may name the form context it belongs to with ``default_form``
    and give its own concrete fix text with ``default_fix``.  The adapter still reads
    a form and line out of the message when the message names them; the class
    attributes apply only when the message itself gives no form (or no explicit
    ``Fix:`` text).  This keeps converted legacy classes from falling back to the
    generic ``Return`` form.
    """

    default_form: str | None = None
    default_fix: str | None = None

    def __init__(self, diagnostic: Diagnostic | str):
        raw = None
        if not isinstance(diagnostic, Diagnostic):
            raw = str(diagnostic)
            from taxora.diagnostic_adapter import _EXPLICIT_FIX, from_exception
            base = from_exception(ValueError(raw), default_form=self.default_form or "Return")
            fix = base.fix
            if self.default_fix and not _EXPLICIT_FIX.search(raw):
                fix = self.default_fix
            diagnostic = make(base.severity, base.form, base.line, base.message, fix, base.target)
        super().__init__(diagnostic.text())
        self.diagnostic = diagnostic
        self._raw = raw

    def __str__(self) -> str:
        return self._raw if self._raw is not None else super().__str__()


def refuse(form: str, line: str, message: str, fix: str, target: Target | None = None) -> DiagnosticError:
    return DiagnosticError(make("blocker", form, line, message, fix, target))
