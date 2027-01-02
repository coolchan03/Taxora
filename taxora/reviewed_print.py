"""Approve-then-print for any 2025 state form that has a checked print map.

The person approving is the reviewer: the copy carries Taxora's computed amounts, and the boxes
Taxora does not fill (names, SSN, check boxes) stay fillable or are completed by hand.
"""
import json
from decimal import Decimal
from hashlib import sha256

from . import entry_states, print_states
from .diagnostics import refuse
from .filing_approval import signed
from .reference_files import reference_path


def _no(key, message, fix="Correct the input."):
    return refuse(str(key), "filing copy", message, fix)


def _result(key, values):
    if key not in entry_states.FORMS:
        raise _no(key, "That is not a state form Taxora knows.", "Use a key such as 'IL IL-1040'.")
    if type(values) is not dict or any(type(v) is not str for v in values.values()):
        raise _no(key, "values must map each entry name to text.")
    result = entry_states.compute(key, values)
    if not print_states.parts(key):
        raise _no(key, "This form has no checked print map.", "Copy the amounts onto the official form by hand.")
    return result


def blanks(key):
    """The downloaded official PDFs this form's maps may use."""
    code = entry_states.FORMS[key].code
    out = [reference_path("state-local", f"US-{code}", "2025", part["file"]) for part in print_states.parts(key)]
    return sorted({p for p in out if p.is_file()})


def digest(key, values):
    content = {"form": key, "values": values, "result": _result(key, values),
               "templates": [p["sha256"] for p in print_states.parts(key)]}
    raw = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return sha256(raw.encode("utf-8")).hexdigest()


def approve(key, values, *, reviewer, date, digest):
    signed(reviewer, date)
    if digest != globals()["digest"](key, values):
        raise _no(key, "The return has changed since it was reviewed.", "Review the current draft and approve its digest.")
    return {"form": key, "tax_year": 2025, "reviewer": reviewer.strip(), "date": date, "digest": digest}


def check(approval, key, values):
    if type(approval) is not dict or approval.get("form") != key or approval.get("tax_year") != 2025:
        raise _no(key, "This is not an approval of this return.", "Approve this return and pass that approval.")
    signed(approval.get("reviewer"), approval.get("date"))
    if approval.get("digest") != digest(key, values):
        raise _no(key, "The return has changed since it was approved.", "Review it again and record a new approval.")


def not_printed(result, printed):
    """Amounts Taxora figured that no box on the printout received."""
    shown = {line for lines in printed.values() for line in lines}
    return {line: text for line, text in print_states.line_values(result).items()
            if line not in shown and Decimal(text) != 0}


def build_pdf(key, values, files, *, approval=None):
    """(pdf, {"printed": ..., "not_printed": ...}). Stamped unless ``approval`` matches this exact return."""
    result = _result(key, values)
    if approval is not None:
        check(approval, key, values)
    have = {sha256(p.read_bytes()).hexdigest() for p in files}
    absent = [p for p in print_states.needed(key, result) if p["sha256"] not in have]
    if absent:
        raise _no(key, "A needed official PDF is missing: " + "; ".join(f"{p['file']} ({p['url']})" for p in absent),
                  "Download it with scripts/fetch_pinned_references.py or pass --blanks.")
    stamp = print_states.STAMP if approval is None else None
    pdf, printed, _ = print_states.fill_set(key, files, result, stamp=stamp, keep_fields=True)
    return pdf, {"printed": printed, "not_printed": not_printed(result, printed)}
