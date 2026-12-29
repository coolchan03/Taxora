"""Connect niche 2025 calculations to whole-return builders.

Each helper returns a new request dictionary or result bundle.  It adds no tax
rules: it moves a value the existing engine produced into the input field that
the existing whole-return builder reads, after checking that the two agree and
that a hand-entered value does not conflict.
"""
from __future__ import annotations

from decimal import Decimal

from .diagnostics import refuse


def _copy_request(q):
    if not isinstance(q, dict) or not isinstance(q.get("page1"), dict):
        raise refuse("Form 1120", "n/a", "Form 1120 request needs a page1 object.",
                     "Pass the Form 1120 build request with its page1 object.")
    out = dict(q)
    out["page1"] = dict(q["page1"])
    inputs = q["page1"].get("schedule_j_inputs")
    if inputs is None:
        inputs = {}
    if not isinstance(inputs, dict):
        raise refuse("Form 1120", "Schedule J", "schedule_j_inputs must be an object.",
                     "Give the Schedule J inputs as an object.")
    out["page1"]["schedule_j_inputs"] = dict(inputs)
    return out


def form1120_with_camt(q, camt_result):
    """Return a Form 1120 request with Schedule J line 3 set from Form 4626.

    ``camt_result`` is the result of ``taxora.form4626.corporate_amt`` or a
    wrapper with a ``result`` key.  A non-applicable corporation returns zero
    for line 3.  A different hand-entered ``camt`` is refused.
    """
    raw = camt_result.get("result", camt_result) if isinstance(camt_result, dict) else camt_result
    if not isinstance(raw, dict):
        raise refuse("Form 4626", "n/a", "Form 4626 result must be an object.",
                     "Calculate Form 4626 first, then pass its result.")
    if raw.get("applicable") is False:
        line13 = Decimal("0.00")
    else:
        part_ii = raw.get("part_ii")
        if not isinstance(part_ii, dict) or "13" not in part_ii:
            raise refuse("Form 4626", "13", "Form 4626 result has no Part II line 13.",
                         "Calculate the applicable Form 4626 Part II, then pass its result.")
        try:
            line13 = Decimal(str(part_ii["13"]))
        except Exception:
            raise refuse("Form 4626", "13", "Form 4626 Part II line 13 is not a number.",
                         "Recalculate Form 4626.") from None
    if line13 < 0:
        raise refuse("Form 4626", "13", "Form 4626 line 13 cannot be negative.",
                     "Recalculate Form 4626.")
    out = _copy_request(q)
    inputs = out["page1"]["schedule_j_inputs"]
    if "camt" in inputs and inputs["camt"] is not None:
        try:
            existing = Decimal(str(inputs["camt"]))
        except Exception:
            raise refuse("Form 1120", "Schedule J 3", "Entered CAMT is not a number.",
                         "Remove the hand-entered Schedule J line 3 or correct it.") from None
        if existing != line13:
            raise refuse("Form 1120", "Schedule J 3",
                         f"Schedule J line 3 ({existing}) differs from Form 4626 line 13 ({line13}).",
                         "Remove the hand-entered Schedule J line 3; Form 4626 sets it.")
    inputs["camt"] = f"{line13:.2f}"
    return out


def form1120_with_1118(q, form1118_input):
    """Return a Form 1120 request with a reviewed Form 1118 input set on Schedule J.

    ``form1118_input`` is the reviewed input set accepted by
    ``taxora.form1118.compute`` (not its computed result).  The existing
    Schedule J builder computes the credit and ties it to line 4.
    """
    if not isinstance(form1118_input, dict) or not form1118_input:
        raise refuse("Form 1118", "n/a", "Pass the reviewed Form 1118 input set as an object.",
                     "Give the Form 1118 input set (not only a computed result).")
    out = _copy_request(q)
    inputs = out["page1"]["schedule_j_inputs"]
    if inputs.get("form_1118") is not None and inputs["form_1118"] != form1118_input:
        raise refuse("Form 1120", "Schedule J 5a",
                     "Form 1120 already carries a different Form 1118 input set.",
                     "Remove the existing form_1118 input or pass the same one.")
    if isinstance(inputs.get("credit_lines"), dict) and "5a" in inputs["credit_lines"]:
        raise refuse("Form 1120", "Schedule J 5a",
                     "Schedule J line 5a is already hand-entered; Form 1118 figures it.",
                     "Remove line 5a from credit_lines.")
    inputs["form_1118"] = form1118_input
    return out


def form8804_with_8805_statements(q, partnership, partners):
    """Calculate Form 8804 and build each foreign partner's Form 8805 statement.

    Returns ``{"form_8804": result, "forms_8805": statements}``.  The digest
    check and partner allocation are the existing reviewed engines.
    """
    from .form8804 import calculate as form8804_calculate
    from .form8805_print import statements
    from .individual_payroll import digest

    if not isinstance(q, dict):
        raise refuse("Form 8804", "n/a", "Form 8804 request must be an object.",
                     "Pass the reviewed Form 8804 request.")
    result = form8804_calculate(q, digest(q))
    forms = statements(result, partnership, list(partners or ()))
    return {"form_8804": result, "forms_8805": forms}
