"""Turn a calculation refusal into a Diagnostic the panel can show and jump from.

Most modules refuse with a plain ValueError whose message starts "Form 8839 line 38 cannot ..." or
"Schedule J line 5a ...". This adapter reads the form and line out of such a message so the diagnostics panel can list
the problem and jump to that form's input screen and line. A refusal that already carries a Diagnostic
(DiagnosticError) is returned unchanged. A message with no recognisable line is still shown, with the line "n/a"
and the message text as the fix, so nothing is silently dropped.
"""
import re

from taxora.diagnostics import Diagnostic, DiagnosticError, Target, make

_FORM = r"(?P<form>(?:Form|Schedule)\s+[A-Za-z0-9][A-Za-z0-9\-\u2013/]*(?:\s+(?:Schedule|Part|Section)\s+[A-Za-z0-9\-]+)?)"
_LINE = re.compile(_FORM + r"[^.\n]*?\bline[s]?\s+(?P<line>[0-9]+[A-Za-z]?(?:[-\u2013][0-9]+[A-Za-z]?)?)", re.IGNORECASE)
_FORM_ONLY = re.compile(r"^" + _FORM, re.IGNORECASE)
_FIX_HINT = re.compile(r"(?:Fix|Use|Enter|Attach|Complete|Review|Check)[: ].*$", re.IGNORECASE)


def from_exception(exc: BaseException, *, default_form: str = "Return") -> Diagnostic:
    if isinstance(exc, DiagnosticError):
        return exc.diagnostic
    text = " ".join(str(exc).split())
    if not text:
        text = "The calculation refused this input without a message."
    m = _LINE.search(text)
    if m:
        form, line = " ".join(m.group("form").split()), m.group("line")
    else:
        f = _FORM_ONLY.search(text)
        form, line = (" ".join(f.group("form").split()) if f else default_form), "n/a"
    hint = _FIX_HINT.search(text)
    fix = hint.group(0).rstrip(".") + "." if hint else "Correct the input named in the message, then recalculate."
    target = Target(form, line) if line != "n/a" else Target(form, "form")
    return make("blocker", form, line, text, fix, target)


def collect(calls, *, default_form: str = "Return") -> list:
    """Run each zero-argument call; return (results, diagnostics). A ValueError becomes a diagnostic."""
    results, diagnostics = [], []
    for call in calls:
        try:
            results.append(call())
        except ValueError as exc:
            diagnostics.append(from_exception(exc, default_form=default_form))
    return results, diagnostics
