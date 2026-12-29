"""Turn a calculation refusal into a Diagnostic the panel can show and jump from.

Most modules refuse with a plain ValueError whose message starts "Form 8839 line 38 cannot ..." or
"Schedule J line 5a ...". This adapter reads the form and line out of such a message so the diagnostics panel can list
the problem and jump to that form's input screen and line. A refusal that already carries a Diagnostic
(DiagnosticError) is returned unchanged. A message with no recognisable line is still shown, with the line "n/a"
and the message text as the fix, so nothing is silently dropped.

When the message has no explicit "Fix: ..." text, a concrete fix is chosen from the words in the
message (negative amount, unmatched totals, unreviewed input, missing value, limit, attachment, choice).
Every fallback fix ends with "then recalculate." so the user always has a next step.
"""
import re

from taxora.diagnostics import Diagnostic, DiagnosticError, Target, make

_FORM = r"(?P<form>(?:Form|Schedule)\s+[A-Za-z0-9][A-Za-z0-9\-\u2013/]*(?:\s+(?:Schedule|Part|Section)\s+[A-Za-z0-9\-]+)?)"
_LINE = re.compile(_FORM + r"[^.\n]*?\bline[s]?[ ]+(?P<line>[0-9]+[A-Za-z]?(?:[-\u2013][0-9]+[A-Za-z]?)?)", re.IGNORECASE)
_FORM_ONLY = re.compile(r"^" + _FORM, re.IGNORECASE)
_EXPLICIT_FIX = re.compile(r"\bFix:\s*(?P<fix>.+)$", re.IGNORECASE)
_RECALCULATE = "then recalculate."

# Ordered rules: the first pattern that matches the refusal message picks the fix.
_FIX_RULES = (
    (re.compile(r"\b(?:attach|attached|attachment)\b", re.IGNORECASE),
     "Attach the document named in the message, then recalculate."),
    (re.compile(r"\b(?:cannot|can't|may not)\s+exceed\b|\b(?:is|are)\s+more than\b|"
                r"\b(?:can't|cannot)\s+be\s+more than\b|\blimited to\b|\bover\s+\$", re.IGNORECASE),
     "Reduce or correct the amount named in the message so it stays within the limit, then recalculate."),
    (re.compile(r"\bmust equal\b|\bmust match\b|\b(?:does|do|is|are) not (?:equal|match|reconcile)\b|"
                r"\bmust (?:add up|tie|reconcile)\b|\bdisagree", re.IGNORECASE),
     "Correct the figures named in the message so they match, then recalculate."),
    (re.compile(r"\bnegative\b|\bless than zero\b|\bbelow zero\b", re.IGNORECASE),
     "Enter zero or a positive amount in the field named in the message, then recalculate."),
    (re.compile(r"\bunreviewed\b|\bmust be reviewed\b|\breviewed\b", re.IGNORECASE),
     "Review the input named in the message, mark it reviewed, then recalculate."),
    (re.compile(r"\bnot built\b|\bnot supported\b|\bunsupported\b|\bnot verified\b|"
                r"\bonly (?:supports?|built|for)\b|\bnot implemented\b", re.IGNORECASE),
     "Use a supported input: correct or remove the item named in the message, then recalculate."),
    (re.compile(r"\bchoose\b|\bselect\b|\bmust be one of\b|\bunknown\b|\binvalid\b", re.IGNORECASE),
     "Choose a valid option named in the message, then recalculate."),
    (re.compile(r"\b(?:is|are) required\b|\bmissing\b|\brequires?\b|\bneeds?\b|"
                r"\bmust (?:provide|enter|give|supply)\b", re.IGNORECASE),
     "Enter the missing value named in the message, then recalculate."),
    (re.compile(r"\benter\b", re.IGNORECASE),
     "Enter the value named in the message, then recalculate."),
    (re.compile(r"\bmust be\b|\bcannot\b|\bcan't\b|\brefuses?\b", re.IGNORECASE),
     "Correct the value named in the message, then recalculate."),
)
_DEFAULT_FIX = "Correct the input named in the message, then recalculate."


def classify_message(text: str) -> str:
    """Classify a refusal message by how much location it names.

    Returns "form_line" when the message names a form and a line, "form_only" when it names a form
    but no line, and "none" for everything else (including an empty message or a dynamic message
    with no readable text).
    """
    if not isinstance(text, str) or not text.strip():
        return "none"
    if _LINE.search(text):
        return "form_line"
    if _FORM_ONLY.search(text):
        return "form_only"
    return "none"


def extract_location(text: str, *, default_form: str = "Return") -> tuple[str, str]:
    """Return (form, line) read from a refusal message; line is "n/a" when the message has none.

    When the message names no Form/Schedule, a custom ``default_form`` supplied by a
    converted error class is used. If the message then names that same form followed by
    "line N" (for example "Louisiana IT-540 line 4"), the printed line is read too.
    """
    m = _LINE.search(text)
    if m:
        return " ".join(m.group("form").split()), m.group("line")
    f = _FORM_ONLY.search(text)
    if f:
        return " ".join(f.group("form").split()), "n/a"
    if default_form and default_form != "Return":
        own = re.compile(
            re.escape(default_form) + r"[^.\n]*?\bline[s]?[ ]+"
            r"(?P<line>[0-9]+[A-Za-z]?(?:[-\u2013][0-9]+[A-Za-z]?)?)", re.IGNORECASE)
        own_match = own.search(text)
        if own_match:
            return default_form, own_match.group("line")
    return default_form, "n/a"


def fix_for(text: str) -> str:
    """Return a concrete fix sentence for a refusal message.

    An explicit "Fix: ..." tail wins; otherwise the words in the message select a next step.
    """
    explicit = _EXPLICIT_FIX.search(text)
    if explicit:
        tail = explicit.group("fix").strip().rstrip(".")
        return tail + "."
    for pattern, fix in _FIX_RULES:
        if pattern.search(text):
            return fix
    return _DEFAULT_FIX


def from_exception(exc: BaseException, *, default_form: str = "Return") -> Diagnostic:
    carried = getattr(exc, "diagnostic", None)
    if isinstance(carried, Diagnostic):
        return carried
    text = " ".join(str(exc).split())
    if not text:
        text = "The calculation refused this input without a message."
    form, line = extract_location(text, default_form=default_form)
    fix = fix_for(text)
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
