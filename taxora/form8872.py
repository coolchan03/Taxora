"""Form 8872 (Rev. October 2014): schedule totals and report due dates.

Sources (pinned, data/irs-niche-2025-pdf-sha256.json): f8872.pdf (lines 9-10) and i8872.pdf (quarterly,
monthly, semiannual, pre-election and post-general due dates). Weekends move to Monday; legal holidays are
not applied. Itemization thresholds are not judged. Not built: the electronic filing itself.
"""
import datetime

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, amount, require_reviewed

FORM = "Form 8872"
SOURCES = {"f8872.pdf": "fc00ce200804affec9c8e476440410e916d9206720e82e11b8344595c02c4107", "i8872.pdf": "3f58a6b700801c7b12585433fbf027e1011f3c144785d8b4208774b8ba119e3f"}


def _business_day(day):
    while day.weekday() >= 5:
        day += datetime.timedelta(days=1)
    return day


def totals(*, contributions, expenditures, reviewed):
    require_reviewed(FORM, "9", reviewed)
    return {"9": sum((amount(FORM, "9", "contribution", c) for c in contributions), ZERO),
            "10": sum((amount(FORM, "10", "expenditure", e) for e in expenditures), ZERO),
            "sources": dict(SOURCES)}


def due_date(report, *, year, month=None, election_date=None, certified_mail=False):
    """report: q1, q2, q3, year_end, mid_year, monthly, pre_election or post_general."""
    even = year % 2 == 0
    if report in ("q1", "q2", "q3") and not even:
        raise refuse(FORM, "8", "Quarterly reports are for even-numbered years.", "Pick semiannual or monthly.")
    if report == "mid_year" and even:
        raise refuse(FORM, "8e", "The mid-year report is for non-election years.", "Pick quarterly or monthly.")
    fixed = {"q1": (year, 4, 15), "q2": (year, 7, 15), "q3": (year, 10, 15), "year_end": (year + 1, 1, 31),
             "mid_year": (year, 7, 31)}
    if report in fixed:
        return _business_day(datetime.date(*fixed[report]))
    if report == "monthly":
        if month not in range(1, 13) or (even and month in (10, 11)):
            raise refuse(FORM, "8f", "There is no monthly report for that month.",
                         "October and November of election years use the election reports.")
        day = datetime.date(year + 1, 1, 31) if month == 12 else datetime.date(year, month + 1, 20)
        return _business_day(day)
    if report in ("pre_election", "post_general") and election_date is not None:
        election = datetime.date.fromisoformat(str(election_date))
        shift = -(15 if certified_mail else 12) if report == "pre_election" else 30
        return _business_day(election + datetime.timedelta(days=shift))
    raise refuse(FORM, "8", "Unknown report type or a missing election date.", "Choose a box on line 8.")
