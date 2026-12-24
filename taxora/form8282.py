"""Form 8282 (Rev. October 2021): whether the donee must file, and by when.

Source (pinned, data/irs-niche-2025-pdf-sha256.json): f8282.pdf (file when charitable deduction property is
disposed of within 3 years after the original donee received it; exceptions for items of $500 or less under
the donor's signed Form 8283 statement and items consumed or distributed for a charitable purpose; due
within 125 days after the disposition).

Not built: the late-awareness 60-day rule and the form itself. Money and publicly traded securities are not
charitable deduction property; the caller says whether the item is.
"""
import datetime

from taxora.diagnostics import refuse
from taxora.niche_inputs import require_reviewed

FORM = "Form 8282"
SOURCES = {
    "f8282.pdf": "57f5a2124f72193eaf75d40f37d4d4304c3ded6cbaf3f4753d9632ba33f14b1c",
}


def _date(value, label):
    try:
        return datetime.date.fromisoformat(str(value))
    except ValueError:
        raise refuse(FORM, "III", f"{label} must be YYYY-MM-DD.", f"Enter the {label}.")


def filing_requirement(*, original_received, disposed, charitable_deduction_property, value_stated_500_or_less,
                       consumed_for_exempt_purpose, reviewed):
    require_reviewed(FORM, "III", reviewed)
    start, end = _date(original_received, "date received"), _date(disposed, "date of disposition")
    if end < start:
        raise refuse(FORM, "III-7", "The disposition is before the receipt.", "Correct the dates.")
    for value in (charitable_deduction_property, value_stated_500_or_less, consumed_for_exempt_purpose):
        if not isinstance(value, bool):
            raise refuse(FORM, "III", "Each exception needs a yes or no answer.", "Answer them.")
    try:
        anniversary = start.replace(year=start.year + 3)
    except ValueError:  # received on February 29
        anniversary = datetime.date(start.year + 3, 3, 1)
    required = (charitable_deduction_property and end <= anniversary
                and not value_stated_500_or_less and not consumed_for_exempt_purpose)
    return {"required": required, "due": end + datetime.timedelta(days=125) if required else None,
            "sources": dict(SOURCES)}
