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
Optional reviewed items: questions A and B (yes/no with the election text), Part II explanation text (one line, up to 120
characters) and the carryback claim box. A request for a quick refund of estimated tax is refused and routed to Form 4466,
as the Form 1120-X instructions direct.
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


def _yesno_text(label, answer, election):
    if answer is None:
        if election not in (None, ""):
            raise refuse(FORM, label, f"Form 1120-X {label} needs a Yes or No answer before the election text.",
                         f"Answer Yes or No for Question {label[-1]} and enter the election text.")
        return {"answer": None, "election": None}
    value = str(answer).strip().lower()
    if value not in ("yes", "no"):
        raise refuse(FORM, label, f"Form 1120-X {label} must be yes or no.",
                     f"Answer Yes or No for {label}.")
    text = None if election is None else str(election).strip()
    if value == "yes" and not text:
        raise refuse(FORM, label, f"Form 1120-X {label} Yes needs the election identified in the entry space.",
                     "Enter the election identification, or answer No.")
    if value == "no" and text:
        raise refuse(FORM, label, f"Form 1120-X {label} No cannot also identify an election.",
                     "Clear the election text, or answer Yes.")
    if text is not None and (len(text) > 120 or any(ord(c) < 32 for c in text)):
        raise refuse(FORM, label, "The election identification must be one line of at most 120 characters.",
                     "Enter the election identification as one line of 120 characters or fewer.")
    return {"answer": value == "yes", "election": text or None}


def amend(*, original, corrected, paid_with_original_line6="0", prior_overpayment_line8="0", credited_to_estimated="0",
          refunded="0", question_a=None, election_a=None, question_b=None, election_b=None, explanation=None,
          carryback_claim=False, quick_refund_of_estimated_tax=False, reviewed):
    if quick_refund_of_estimated_tax is True:
        raise refuse(FORM, "n/a", "A quick refund of estimated tax uses Form 4466, not Form 1120-X.",
                     "File Form 4466 for the quick refund of estimated tax, or clear that request.")
    if type(quick_refund_of_estimated_tax) is not bool:
        raise refuse(FORM, "n/a", "Say whether the corporation is requesting a quick refund of estimated tax.",
                     "Set quick_refund_of_estimated_tax to true or false.")
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 1120-X requires an explicitly reviewed input set.",
                     "Review every line with the preparer, then mark the input set reviewed.")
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
    qa = _yesno_text("Question A", question_a, election_a)
    qb = _yesno_text("Question B", question_b, election_b)
    if type(carryback_claim) is not bool:
        raise refuse(FORM, "Carryback claim", "The carryback claim box must be true or false.",
                     "Set carryback_claim to true or false.")
    note = None if explanation is None else str(explanation).strip()
    if note is not None and (len(note) > 120 or any(ord(c) < 32 for c in note)):
        raise refuse(FORM, "Part II explanation", "The Part II explanation must be one line of at most 120 characters.",
                     "Enter the explanation as one line of 120 characters or fewer.")
    return {"columns": cols, "line5d": l5d, "line7": l7, "line9": l9, "line10": l10, "line11": l11, "line12": l12,
            "question_a": qa, "question_b": qb, "explanation": note or None, "carryback_claim": carryback_claim}
