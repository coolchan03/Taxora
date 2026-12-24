"""Form 1120-X (Rev. December 2025), Amended U.S. Corporation Income Tax Return: Part I lines 1-12 with columns (a) original,
(b) net change and (c) correct amount.

Sources (pinned): f1120x and i1120x (Rev. December 2025), data/irs-v1b-sources-sha256.json.
  line 3 = 1 - 2 (per column); line 5d = 5a + 5b - 5c; line 7 = column (c) of lines 5d through 6 (5d + 5e + 5f + 5g + 6);
  line 9 = 7 - 8; line 10 tax due = line 4 column (c) - line 9 when positive; line 11 overpayment = line 9 - line 4 column (c)
  when positive; line 12 credited to estimated tax plus refunded must equal line 11.
  column (b) = column (c) - column (a) for the entered lines.
Refused (ValueError): a changed line missing either column; negative amounts on payment lines; a negative line 9; line 12 not equal to
line 11; both tax due and an overpayment; an unreviewed input.
Entered, not computed: the corrected amounts, line 6 (payments with or after the original return), line 8 (original overpayment).
Column (c) lines 1, 2 and 4 can come from a corrected Form 1120 figured by ``form1120_chain.compute``
(i1120x: column (c) "must equal the amounts that would be entered on the applicable lines of the tax return";
line 1 = Form 1120 line 11, line 2 = lines 27 + 29c, line 4 = line 31). Questions A and B take the election
named; Part II takes an explanation per changed line and the carryback box, which lists the copies to attach.
Form 4466 is line 5c as entered.
"""
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Form 1120-X"
ZERO = Decimal("0.00")
LINES = ("1", "2", "4", "5a", "5b", "5c", "5e", "5f", "5g")


def _s(v):
    return money(v if isinstance(v, str) else str(v))


def _col(d):
    for k in LINES:
        if k not in d:
            raise refuse(FORM, k, f"Form 1120-X needs line {k} in both column (a) and column (c) (use 0 for none).",
                         f"Enter line {k} in column (a) (original) and column (c) (correct), using 0 for none.")
    v = {k: _s(d[k]) for k in LINES}
    for k in LINES[3:]:
        if v[k] < 0:
            raise refuse(FORM, k, f"Form 1120-X line {k} can't be negative.",
                         f"Enter Form 1120-X line {k} as zero or a positive amount.")
    return v


CARRYBACK_ATTACHMENTS = (
    "Copies of Form 1120 page 1 and the tax computation page for the year the loss or credit arose, "
    "marked Copy Only-Do Not Process.",
    "Copies of Form 1120 page 1 and the tax computation page for the carryback year, marked Copy Only-Do Not Process.",
    "A statement of all adjustments required to figure any NOL carried back.",
)


def from_form1120(result):
    """Column (c) lines 1, 2 and 4 from a corrected ``form1120_chain.compute`` result."""
    try:
        return {"1": result["11"], "2": result["27"] + result["29c"], "4": result["31"]}
    except (TypeError, KeyError):
        raise refuse(FORM, "1", "The corrected return must be a Form 1120 computation with lines 11, 27, 29c and 31.",
                     "Figure the corrected Form 1120 first.")


def amend(*, original, corrected, paid_with_original_line6="0", prior_overpayment_line8="0", credited_to_estimated="0",
          refunded="0", reviewed, corrected_return=None, election_a=None, election_b=None, explanations=None,
          carryback=False):
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 1120-X requires an explicitly reviewed input set.",
                     "Review every line with the preparer, then mark the input set reviewed.")
    if corrected_return is not None:
        figured = from_form1120(corrected_return)
        if type(corrected) is not dict:
            raise refuse(FORM, "1", "Give the corrected payment lines as a dict.", "Enter column (c) lines 5a-5g.")
        for line, value in figured.items():
            if line in corrected and _s(corrected[line]) != value:
                raise refuse(FORM, line, f"Column (c) line {line} doesn't match the corrected Form 1120 ({value}).",
                             f"Leave line {line} out of column (c) or enter the corrected return's amount.")
        corrected = {**corrected, **{k: str(v) for k, v in figured.items()}}
    for label, text in (("A", election_a), ("B", election_b)):
        if text is not None and (type(text) is not str or not text.strip()):
            raise refuse(FORM, label, f"Question {label} is Yes: identify the election.", "Name the election.")
    if type(carryback) is not bool:
        raise refuse(FORM, "Part II", "The carryback box is True or False.", "Check the box only for a carryback claim.")
    a, c = _col(original), _col(corrected)
    l6, l8 = _s(paid_with_original_line6), _s(prior_overpayment_line8)
    if l6 < 0 or l8 < 0:
        raise refuse(FORM, "6", "Form 1120-X lines 6 and 8 can't be negative.",
                     "Enter lines 6 and 8 as zero or positive amounts.")
    l5d = c["5a"] + c["5b"] - c["5c"]
    l7 = l5d + c["5e"] + c["5f"] + c["5g"] + l6
    l9 = l7 - l8
    if l9 < 0:
        raise refuse(FORM, "9", "Form 1120-X line 9 is less than zero; see the instructions.",
                     "Correct line 7 or line 8 so line 9 is zero or more; see the instructions if line 9 is below zero.")
    tax = c["4"]
    l10, l11 = max(ZERO, tax - l9), max(ZERO, l9 - tax)
    l12 = _s(credited_to_estimated) + _s(refunded)
    if l11 > 0 and l12 != l11:
        raise refuse(FORM, "12", "Form 1120-X line 12 (credited plus refunded) must equal line 11.",
                     "Correct line 12 (credited to estimated tax plus refunded) so it equals line 11.")
    if l11 == 0 and l12 != 0:
        raise refuse(FORM, "11", "Form 1120-X line 12 needs an overpayment on line 11.",
                     "Correct line 9 so line 11 shows an overpayment, or enter 0 on line 12.")
    cols = {k: {"a": a[k], "c": c[k], "b": c[k] - a[k]} for k in LINES}
    cols["3"] = {"a": a["1"] - a["2"], "c": c["1"] - c["2"]}
    cols["3"]["b"] = cols["3"]["c"] - cols["3"]["a"]
    cols["5d"] = {"a": a["5a"] + a["5b"] - a["5c"], "c": l5d}
    cols["5d"]["b"] = cols["5d"]["c"] - cols["5d"]["a"]
    changed = [k for k in ("1", "2", "3", "4", "5a", "5b", "5c", "5d", "5e", "5f", "5g") if cols[k]["b"] != 0]
    if explanations is not None:
        if type(explanations) is not dict or set(explanations) != set(changed) \
                or any(not str(v).strip() for v in explanations.values()):
            raise refuse(FORM, "Part II", "Part II needs one explanation for each changed line: "
                         + (", ".join(changed) or "none") + ".",
                         "Give the reason for each change, with its computation.")
    return {"columns": cols, "line5d": l5d, "line7": l7, "line9": l9, "line10": l10, "line11": l11, "line12": l12,
            "question_a": election_a, "question_b": election_b, "changed_lines": changed,
            "part2": explanations, "carryback_box": carryback,
            "attachments": list(CARRYBACK_ATTACHMENTS) if carryback else []}
