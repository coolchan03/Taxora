"""Schedule 3-A (Form 1040) 2026, Federal Public Benefit. UNVERIFIED: built from an IRS early-release draft.

Source: https://www.irs.gov/pub/irs-dft/f1040s3a--dft.pdf ("Created 6/24/26", "DRAFT - NOT FOR FILING"), downloaded
2026-12-22. No final form or instructions were posted (irs-pdf/f1040s3a.pdf returned 404). The draft is not pinned in
data/irs-2026-pdf-sha256.json and nothing here counts as verified (AGENTS.md secondary-source rule). See
KNOWN_ISSUES.md "2026 Schedule 3-A". The reviewer answers lines 7 and 8; "qualified alien" is not judged here.
"""
from __future__ import annotations

from .individual_payroll import cents, usd, guided

UNVERIFIED = ("UNVERIFIED: Schedule 3-A (2026) is figured from an IRS early-release draft (not for filing); no "
              "final form or instructions are posted.")
INPUTS = ("receive_benefit", "citizen_national_or_qualified_alien", "reviewed")


def schedule_3a_2026(*, line32a, line31, line24a, schedule2_line20, answers):
    """Lines 1a-8 for a Form 1040 / 1040-SR filer. Returns lines and "form1040_line32b"."""
    if type(answers) is not dict or set(answers) != set(INPUTS) or answers["reviewed"] is not True or any(
            type(answers[k]) is not bool for k in INPUTS):
        raise guided("Schedule 3-A (Form 1040)", "Lines 7 and 8",
                     "schedule3a needs receive_benefit, citizen_national_or_qualified_alien (True or False) and "
                     "reviewed=True.", "Answer the two Schedule 3-A questions and mark them reviewed.")
    a, b, tax, other = cents(line32a), cents(line31), cents(line24a), cents(schedule2_line20)
    l2 = a - b
    l5 = tax - other
    l6 = max(0, l2 - l5)
    lines = {"1a": a, "1b": b, "2": l2, "3": tax, "4": other, "5": l5, "6": l6}
    if l6 == 0:
        line32b = 0                                        # line 6 "No": stop
    elif not answers["receive_benefit"]:
        line32b = l6                                       # line 7 "No": line 6 goes to 32b
    else:
        line32b = 0 if answers["citizen_national_or_qualified_alien"] else l6
        lines["8"] = line32b
    return {"form": "Schedule 3-A", "lines": {k: usd(v) for k, v in lines.items()},
            "form1040_line32b": usd(line32b), "unverified": True, "note": UNVERIFIED}
