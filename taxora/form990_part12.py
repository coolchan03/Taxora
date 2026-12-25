"""Form 990 (2025) Part XII, Financial Statements and Reporting: required answers, dependent sub-questions and the
Schedule O explanations the form asks for.

Source (pinned, data/irs-2025-pdf-sha256.json): f990--2025.pdf Part XII lines 1-3.
Dependencies as printed:
  line 1 accounting method: Cash, Accrual or Other; Schedule O explains a change of method or "Other";
  line 2a (compiled or reviewed) and 2b (audited): each with a basis (separate, consolidated, both) when Yes;
  line 2c (audit oversight committee) only when 2a or 2b is Yes; a change in oversight or selection process is
    explained on Schedule O;
  line 3a (Uniform Guidance audit required) and 3b (did the organization undergo the audit) only when 3a is Yes; a
    No on 3b is explained on Schedule O.
Returns the explanations Schedule O must carry.
Refused (ValueError): a missing required answer, an answer to a skipped sub-question, a basis given without the Yes
that asks for it (or missing with it), and an unreviewed input set.
Not built: the text of the Schedule O explanations and Schedule O itself.
"""

from .diagnostics import refuse


METHODS = ("Cash", "Accrual", "Other")
BASES = ("Separate basis", "Consolidated basis", "Both consolidated and separate basis")


def _yn(label, value):
    if not isinstance(value, bool):
        raise refuse('Form 990', 'see message', f"Form 990 Part XII line {label} needs an explicit Yes/No answer.", f"Form 990 Part XII line {label} needs an explicit Yes/No answer.")
    return value


def part12(*, line1, method_changed, line2a, basis2a, line2b, basis2b, line2c, oversight_changed, line3a, line3b,
           reviewed):
    """Answers are bools (True = Yes); line2c, oversight_changed and line3b are None when skipped."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Form 990 Part XII requires an explicitly reviewed input set.", "Form 990 Part XII requires an explicitly reviewed input set.")
    if line1 not in METHODS:
        raise refuse('Form 990', '1', "Form 990 Part XII line 1 must be Cash, Accrual or Other.", "Form 990 Part XII line 1 must be Cash, Accrual or Other.")
    _yn("1 method changed", method_changed)
    notes = []
    if method_changed or line1 == "Other":
        notes.append("Part XII line 1: explain the change of accounting method or the 'Other' method")
    for lab, ans, basis in (("2a", line2a, basis2a), ("2b", line2b, basis2b)):
        _yn(lab, ans)
        if ans and basis not in BASES:
            raise refuse('Form 990', 'see message', f"Form 990 Part XII line {lab} needs the basis (separate, consolidated or both) when Yes.", f"Form 990 Part XII line {lab} needs the basis (separate, consolidated or both) when Yes.")
        if not ans and basis is not None:
            raise refuse('Form 990', 'see message', f"Form 990 Part XII line {lab} basis applies only when {lab} is Yes.", f"Form 990 Part XII line {lab} basis applies only when {lab} is Yes.")
    if line2a or line2b:
        _yn("2c", line2c)
        _yn("2c oversight changed", oversight_changed)
        if oversight_changed:
            notes.append("Part XII line 2c: explain the change in oversight or selection process")
    elif line2c is not None or oversight_changed is not None:
        raise refuse('Form 990', '2c', "Form 990 Part XII line 2c applies only when 2a or 2b is Yes.", "Form 990 Part XII line 2c applies only when 2a or 2b is Yes.")
    _yn("3a", line3a)
    if line3a:
        _yn("3b", line3b)
        if not line3b:
            notes.append("Part XII line 3b: explain why the required audit wasn't undergone and the steps taken")
    elif line3b is not None:
        raise refuse('Form 990', '3b', "Form 990 Part XII line 3b applies only when 3a is Yes.", "Form 990 Part XII line 3b applies only when 3a is Yes.")
    return {"schedule_o_explanations": tuple(notes)}
