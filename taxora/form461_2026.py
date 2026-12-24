"""Form 461 (2026), Limitation on Business Losses, lines 1-16 for a Form 1040 filer, from reviewed entries.

Sources (pinned, data/irs-2026-pdf-sha256.json): f461--2026.pdf and i461--2026.pdf. Line 9 = lines 2-6 plus 8 (lines 1 and 7 are
reserved); 12 = 10 - 11; 13 = line 12 with the sign reversed; 14 = 9 + 13; 15 = $256,000 ($512,000 joint return);
16 = 14 + 15, and when it is below zero the amount (positive) goes to Schedule 1, line 8p.
Not built: returns other than Form 1040 (estates, trusts, Form 1040-NR), the farm-loss allocation of the threshold, and the
order with the at-risk and passive rules: the entered losses are the reviewed amounts allowed after those limits.
The 2025 workpaper (taxora/excess_business_loss.py) is separate and is not reused.
"""
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Form 461"
ZERO = Decimal("0.00")
THRESHOLD = {"mfj": Decimal("512000.00"), "single": Decimal("256000.00"), "mfs": Decimal("256000.00"),
             "hoh": Decimal("256000.00"), "qss": Decimal("256000.00")}
ENTRY = ("2", "3", "4", "5", "6", "8", "10", "11")


def excess_business_loss_2026(*, filing_status, lines, reviewed):
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 461 requires an explicitly reviewed input set.",
                     "Review lines 2-11 after the at-risk and passive limits, then mark the input set reviewed.")
    if filing_status not in THRESHOLD:
        raise refuse(FORM, "15", "Form 461 needs the filing status.", "Use single, mfj, mfs, hoh or qss.")
    unknown = sorted(set(lines) - set(ENTRY))
    if unknown:
        raise refuse(FORM, unknown[0], f"Form 461 line {unknown[0]} is not an entry line.",
                     "Enter lines 2-6, 8, 10 and 11; lines 1 and 7 are reserved and the rest are computed.")
    v = {k: money(str(lines.get(k, "0"))) for k in ENTRY}
    for k in ("10", "11"):
        if v[k] < 0:
            raise refuse(FORM, k, f"Form 461 line {k} cannot be negative.", "Enter a positive amount.")
    v["9"] = sum((v[k] for k in ("2", "3", "4", "5", "6", "8")), ZERO)
    v["12"] = v["10"] - v["11"]
    v["13"] = -v["12"]
    v["14"] = v["9"] + v["13"]
    v["15"] = THRESHOLD[filing_status]
    v["16"] = v["14"] + v["15"]
    return {"tax_year": 2026, "form": FORM, "lines": v, "schedule1_line_8p": max(ZERO, -v["16"]),
            "excess_business_loss": v["16"] < 0}
