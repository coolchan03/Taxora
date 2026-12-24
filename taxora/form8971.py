"""Form 8971 (Rev. August 2025): line 9 total and the filing due date.

Sources (pinned, data/irs-niche-2025-pdf-sha256.json): f8971--2025.pdf (lines 7-9 match the Schedules A)
and i8971--2025.pdf (due 30 days after the earlier of the date Form 706 or 706-NA is required to be filed,
with extensions, or is filed; weekends move to Monday, legal holidays are not applied). Not built: Schedule
A basis entries, supplements and printing.
"""
import datetime

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, amount, require_reviewed

FORM = "Form 8971"
SOURCES = {"f8971--2025.pdf": "4b35ac21f35033b1cff939c88ce85481649e595b8ffdcb5eadc9c1089b29e2dd", "i8971--2025.pdf": "49fb5333b3d85965919f248005ebdc13cb14050724649dab8478ef59f33023df"}


def report(*, beneficiary_values, schedule_a_values, return_due, reviewed, return_filed=None):
    require_reviewed(FORM, "9", reviewed)
    total = sum((amount(FORM, "7", "estate tax value", v) for v in beneficiary_values), ZERO)
    schedules = sum((amount(FORM, "9", "Schedule A value", v) for v in schedule_a_values), ZERO)
    if total != schedules:
        raise refuse(FORM, "9", f"Part II total {total} does not match the Schedules A {schedules}.",
                     "Reconcile the values.")
    due = datetime.date.fromisoformat(str(return_due))
    if return_filed is not None:
        due = min(due, datetime.date.fromisoformat(str(return_filed)))
    due += datetime.timedelta(days=30)
    while due.weekday() >= 5:
        due += datetime.timedelta(days=1)
    return {"9": total, "due": due, "sources": dict(SOURCES)}
