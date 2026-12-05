"""Credits, recapture, payments and balance for Form 1120-H (2025), lines 21-25.

Source: 2025 Instructions for Form 1120-H (pinned in taxora/rules.py _SOURCE_META):
  line 21  Enter total applicable credits and attach the form(s). Homeowners
           associations generally cannot claim the investment credit (sections 48,
           48C, 48E); they can only make the elective payment election (line 23f).
  line 22  Recapture of LIHTC, QEV, NMTC or excessive payments from Form 4255 is added
           to total tax, labelled "LIHTC", "QEV" or "NMTC", "recapture", with the amount.
  line 23b Estimated tax payments.
  line 23d Credit from Form 2439.
  line 23e Credit for federal tax on fuels; attach Form 4136.
  line 23f Elective payment amount from Form 3800, Part III, line 6, column (j).
  backup   Backup withholding is added to line 23g and labelled "Backup Withholding".
  line 23g Total payments and credits = lines 23a through 23f.
  line 24  Amount owed; line 25 overpayment.

Lines 23a and 23c are not covered by the instruction text this module was built from,
so a nonzero value there is blocked rather than assumed. Line 22 is an input here:
the arithmetic that produces it is handled by the total-tax calculation, not this module.
"""
from dataclasses import dataclass
from decimal import Decimal

from taxora.money import money
from taxora.diagnostics import Target, refuse

HOA_SCREEN = "hoa_1120h"

RECAPTURE_LABELS = ("LIHTC", "QEV", "NMTC")
ZERO = Decimal("0.00")


@dataclass(frozen=True)
class Finding:
    code: str
    line: str
    message: str


def _amount(value, name: str, field: str) -> Decimal:
    target = Target(HOA_SCREEN, field)
    if value is None:
        raise refuse("Form 1120-H", "23", f"{name} is required; a missing amount is not zero.",
                     f"Enter {name} from the payment records.", target)
    result = money(value)
    if result < 0:
        raise refuse("Form 1120-H", "23", f"{name} cannot be negative.",
                     f"Enter {name} as zero or a positive amount.", target)
    return result


def settle(*, line22: str, estimated: str = "0.00", form2439: str = "0.00",
           fuel4136: str = "0.00", elective3800: str = "0.00", backup: str = "0.00",
           line23a: str = "0.00", line23c: str = "0.00", attachments: dict | None = None):
    """Return (lines, findings). lines carries 23g, 24 and 25; findings lists blockers."""
    attachments = attachments or {}
    findings = []

    tax = _amount(line22, "line22", "line22")
    b = _amount(estimated, "line23b", "estimated")
    d = _amount(form2439, "line23d", "form2439")
    e = _amount(fuel4136, "line23e", "fuel4136")
    f = _amount(elective3800, "line23f", "elective3800")
    w = _amount(backup, "backup withholding", "backup")

    for name, value in (("line23a", line23a), ("line23c", line23c)):
        if _amount(value, name, name) != 0:
            findings.append(Finding("UNSUPPORTED_PAYMENT", name,
                                    f"{name} is not supported by the 2025 instruction text; remove or review manually."))

    if d != 0 and "Form 2439" not in attachments:
        findings.append(Finding("ATTACHMENT_MISSING", "line23d", "Form 2439 is required for a line 23d credit."))
    if e != 0 and "Form 4136" not in attachments:
        findings.append(Finding("ATTACHMENT_MISSING", "line23e", "Form 4136 must be attached for a line 23e credit."))
    if f != 0 and "Form 3800" not in attachments:
        findings.append(Finding("ATTACHMENT_MISSING", "line23f", "Form 3800 Part III must be referenced for a line 23f election."))

    total_23g = b + d + e + f + w
    owed = max(ZERO, tax - total_23g)
    overpaid = max(ZERO, total_23g - tax)
    lines = {"line23g": str(total_23g), "line24": str(owed), "line25": str(overpaid)}
    return lines, tuple(findings)


def recapture_findings(label: str, amount: str) -> tuple:
    """Line 22 recapture must carry one of the printed labels and a nonzero amount."""
    findings = []
    if label not in RECAPTURE_LABELS:
        findings.append(Finding("INVALID_RECAPTURE", "line22",
                                f"Recapture label must be one of {', '.join(RECAPTURE_LABELS)}."))
    if _amount(amount, "recapture", "amount") == 0:
        findings.append(Finding("INVALID_RECAPTURE", "line22", "A recapture of zero is not a recapture; leave it out."))
    return tuple(findings)


def credit_findings(investment_credit: str) -> tuple:
    """Investment credits are not claimable on line 21 for an association."""
    if _amount(investment_credit, "investment credit", "investment_credit") != 0:
        return (Finding("INVESTMENT_CREDIT_NOT_ALLOWED", "line21",
                        "Homeowners associations generally cannot claim the investment credit (sections 48, 48C, 48E). Use the line 23f election or remove it."),)
    return ()
