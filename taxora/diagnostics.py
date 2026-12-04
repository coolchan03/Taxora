"""Return diagnostics. Every diagnostic must name its form line and the exact fix.

A diagnostic without a form, line, message or fix is refused, so no blocker can be shown
without a location and a way to clear it.
"""
from dataclasses import dataclass

SEVERITIES = ("blocker", "warning", "info")


@dataclass(frozen=True)
class Diagnostic:
    severity: str
    form: str
    line: str
    message: str
    fix: str

    def text(self) -> str:
        return f"[{self.severity}] {self.form} line {self.line}: {self.message} Fix: {self.fix}"


def make(severity: str, form: str, line: str, message: str, fix: str) -> Diagnostic:
    if severity not in SEVERITIES:
        raise ValueError(f"Severity must be one of {SEVERITIES}; not {severity!r}.")
    for name, value in (("form", form), ("line", line), ("message", message), ("fix", fix)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Diagnostic {name} is required.")
    return Diagnostic(severity, form.strip(), line.strip(), message.strip(), fix.strip())
