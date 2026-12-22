"""Form 8288 (Rev. January 2023): the withholding amount and its due date.

Sources (pinned, data/irs-niche2-2025-pdf-sha256.json): f8288--2023.pdf (lines 6-22 and their rates) and
i8288--2023.pdf (residence exceptions at $300,000 and $1 million; due the 20th day after the transfer).
This is the revision in force during 2025; Rev. January 2026 is not used. Weekends move to Monday.

Foreign status, the amount realized and any withholding certificate are reviewed inputs. Not built: the
other exceptions, Forms 8288-B and 8288-C, penalties, interest and printing.
"""
import datetime
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, amount, require_reviewed

FORM = "Form 8288"
SOURCES = {"f8288--2023.pdf": "e6f8e61fe90a584d0019cb5f7c9f8dd70fe9388cdf6dc53ececb5e5b5806a163", "i8288--2023.pdf": "f2a42995301e3da5267ac95c1a1389cdb132845117ab22c24d63acae6201d7ee"}
ENTITY_RATES = ("0.10", "0.15", "0.21")


def withholding(*, kind, amount_realized, transfer_date, reviewed, residence_by_individuals=False,
                entity_rate=None, certificate_amount=None):
    """kind: 1445a (line 7), 1445e (line 11) or 1446f (line 14)."""
    require_reviewed(FORM, "6", reviewed)
    base = amount(FORM, "6", "amount subject to withholding", amount_realized)
    if kind == "1445a":
        rate, line = Decimal("0.15"), "7b"
        if residence_by_individuals and base <= 300000:
            rate, line = ZERO, "exempt"
        elif residence_by_individuals and base <= 1000000:
            rate, line = Decimal("0.10"), "7a"
    elif kind == "1445e":
        if str(entity_rate) not in ENTITY_RATES:
            raise refuse(FORM, "11", "Line 11 rates are 10%, 15% or 21%.", "Give entity_rate.")
        rate = Decimal(str(entity_rate))
        line = {"0.10": "11a", "0.15": "11b", "0.21": "11c"}[str(entity_rate)]
    elif kind == "1446f":
        rate, line = Decimal("0.10"), "14a"
    else:
        raise refuse(FORM, "6", "Unknown withholding type.", "Use 1445a, 1445e or 1446f.")
    tax = (base * rate).quantize(ZERO, ROUND_HALF_UP)
    if certificate_amount is not None:
        tax = amount(FORM, "7c", "certificate amount", certificate_amount)
        line = {"1445a": "7c", "1445e": "11d", "1446f": "14b"}[kind]
    due = datetime.date.fromisoformat(str(transfer_date)) + datetime.timedelta(days=20)
    while due.weekday() >= 5:
        due += datetime.timedelta(days=1)
    return {"line": line, "rate": rate, "tax": tax, "due": due if line != "exempt" else None,
            "sources": dict(SOURCES)}
