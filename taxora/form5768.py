"""Form 5768 (Rev. September 2016): whether an election or revocation is signed in time.

Source (pinned, data/irs-niche-2025-pdf-sha256.json): f5768.pdf (an election is signed and postmarked
within the first tax year to which it applies; a revocation before the first day of that year). Eligibility
under section 501(h) is a reviewed answer. Data only; no tax is figured.
"""
import datetime

from taxora.diagnostics import refuse
from taxora.niche_inputs import require_reviewed

FORM = "Form 5768"
SOURCES = {"f5768.pdf": "77f6eb4b0a1108da668d410640c0a8624cec9fe56c9ccbc5969f295fa6565fee"}


def election(*, action, first_year_start, first_year_end, postmarked, eligible, reviewed):
    require_reviewed(FORM, "1", reviewed)
    if action not in ("elect", "revoke"):
        raise refuse(FORM, "1", "The form elects or revokes.", "Use elect or revoke.")
    if eligible is not True:
        raise refuse(FORM, "1", "A disqualified organization or private foundation cannot elect.",
                     "Do not file the election.")
    try:
        start, end, sent = (datetime.date.fromisoformat(str(d))
                            for d in (first_year_start, first_year_end, postmarked))
    except ValueError:
        raise refuse(FORM, "1", "Dates must be YYYY-MM-DD.", "Correct the dates.")
    if end <= start:
        raise refuse(FORM, "1", "The tax year ends before it starts.", "Correct the dates.")
    timely = start <= sent <= end if action == "elect" else sent < start
    return {"line": "1" if action == "elect" else "2", "tax_year_ending": end, "timely": timely,
            "sources": dict(SOURCES)}
