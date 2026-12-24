"""Schedule E (Form 990), Schools: lines 1-7 and the required Part II explanations.

Sources (pinned, data/irs-990-schedules-pdf-sha256.json): f990se.pdf and i990se.pdf (Rev. December
2024, the continuous-use revision; checked 2026-12-22, no 2025-named file is posted). The 2025 Form
990 Part IV line 13 sends a school here.

Part II explanations: line 3 whether "Yes" or "No"; "4d" when any of lines 4a-4d is "No"; "5h" when
any of lines 5a-5h is "Yes"; "6b" when line 6a or 6b is "Yes"; line 7 when "No".

Refused (DiagnosticError): a missing or non-Yes/No answer, an unknown line, a missing explanation.
Not built: whether the school in fact meets Rev. Proc. 75-50 (the answers are reviewed inputs),
printing.
"""
from taxora.diagnostics import refuse

FORM = "Schedule E (Form 990)"
LINES = ("1", "2", "3", "4a", "4b", "4c", "4d", "5a", "5b", "5c", "5d", "5e", "5f", "5g", "5h",
         "6a", "6b", "7")


def schedule_e(answers, *, explanations=None, reviewed):
    """answers: {line: bool} for every line; explanations: {"3": text, "4d": text, ...}."""
    if reviewed is not True:
        raise refuse(FORM, "I", "Inputs are not reviewed.", "Review the school records and set reviewed.")
    for line in LINES:
        if type(answers.get(line)) is not bool:
            raise refuse(FORM, f"I line {line}", "Answer Yes or No.", f"Set line {line} to true or false.")
    extra = sorted(set(answers) - set(LINES))
    if extra:
        raise refuse(FORM, f"I line {extra[0]}", "Schedule E has no such line.", "Remove the answer.")
    text = {k: str(v).strip() for k, v in (explanations or {}).items() if str(v).strip()}
    needed = ["3"]
    if not all(answers[f"4{c}"] for c in "abcd"):
        needed.append("4d")
    if any(answers[f"5{c}"] for c in "abcdefgh"):
        needed.append("5h")
    if answers["6a"] or answers["6b"]:
        needed.append("6b")
    if not answers["7"]:
        needed.append("7")
    for line in needed:
        if line not in text:
            raise refuse(FORM, f"II line {line}", "Part II needs an explanation for this line.",
                         f"Add the line {line} explanation.")
    return {"I": {line: answers[line] for line in LINES}, "II": text, "revision": "Rev. December 2024"}
