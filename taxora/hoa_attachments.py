"""Required attachments for Form 1120-H (2025), with a blocking check.

Source: 2025 Instructions for Form 1120-H (pinned in taxora/rules.py _SOURCE_META):
  line 5  -> Schedule D (Form 1120) must be attached
  line 6  -> Form 4797 must be attached
  line 7  -> statement listing other income by type and amount
  line 14 -> Form 4562 must be attached (depreciation / section 179)
  line 15 -> statement listing other deductions by type and amount
  line 21 -> the appropriate credit form(s) must be attached

An attachment is required when its driving line is nonzero. A required attachment
is satisfied only by a reference to the completed document (for example a document
id). Missing or blank references block filing; nothing is assumed attached.
"""
from dataclasses import dataclass

from taxora.money import money

SOURCE = "irs-1120h-2025-instructions"


@dataclass(frozen=True)
class Requirement:
    line: str
    form: str
    description: str
    citation: str


REQUIREMENTS = (
    Requirement("line5", "Schedule D (Form 1120)", "Capital gain net income", "Line 5: Attach Schedule D (Form 1120)."),
    Requirement("line6", "Form 4797", "Net gain or (loss) from Form 4797", "Line 6: Attach Form 4797."),
    Requirement("line7", "Other income statement", "Other income", "Line 7: List the type and amount of income on an attached statement."),
    Requirement("line14", "Form 4562", "Depreciation and section 179", "Line 14: Attach Form 4562."),
    Requirement("line15", "Other deductions statement", "Other deductions", "Line 15: Attach a statement listing by type and amount all allowable deductions."),
    Requirement("line21", "Credit form(s)", "Total applicable credits", "Line 21: Attach the appropriate form(s) for each credit."),
)


@dataclass(frozen=True)
class Finding:
    code: str
    line: str
    form: str
    message: str


def check(amounts: dict, attachments: dict) -> tuple:
    """amounts: line -> money string (for example "1200.00"); attachments: form -> reference.

    Returns a tuple of Findings. An empty tuple means every triggered attachment is present.
    A line with no amount given is treated as missing input, not zero.
    """
    findings = []
    for req in REQUIREMENTS:
        if req.line not in amounts:
            findings.append(Finding("MISSING_INPUT", req.line, req.form,
                                    f"{req.line} has no amount; enter 0.00 if it does not apply."))
            continue
        try:
            amount = money(amounts[req.line])
        except ValueError as exc:
            findings.append(Finding("INVALID_INPUT", req.line, req.form, f"{req.line}: {exc}"))
            continue
        if amount == 0:
            continue
        reference = attachments.get(req.form)
        if reference is None or str(reference).strip() == "":
            findings.append(Finding("ATTACHMENT_MISSING", req.line, req.form,
                                    f"{req.form} is required because {req.line} is {amount}. {req.citation}"))
    return tuple(findings)
