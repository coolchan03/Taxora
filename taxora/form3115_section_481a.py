"""Form 3115 (Rev. 12-2022), Application for Change in Accounting Method: Part IV section 481(a) adjustment and its spread.

Sources (pinned): f3115 and i3115 (current posting, Rev. December 2022, the latest revision), data/irs-v1-sources-sha256.json.
  line 26 net section 481(a) adjustment = sum of the entered components (positive increases income, negative decreases it);
  the instructions' example nets +$40,000 and ($8,000) to +$32,000.
  adjustment period (line 25): generally 1 tax year (the year of change) for a negative adjustment and 4 tax years (the year of
  change and the next 3) for a positive adjustment; 2 tax years for a positive adjustment when the applicant is under
  examination (unless the 3-month window, 120-day window, method-not-before-the-director or CAP categories apply, which this
  module refuses).
  The spread is ratable: equal cent amounts, with any odd cents added to the last year of the period.
Refused (ValueError): negative-signed counts; a section 985 functional currency change (no section 481(a) spread); the
exam special categories; an unreviewed input; no components entered.
Entered, not computed: each component of the adjustment (the instructions' computations depend on the method being changed).
Not built: the rest of Form 3115 (Parts I-III, Schedules A-F), user fees, eligibility under Rev. Proc. 2023-1.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")


def section_481a(*, components, year_of_change, under_examination=False, exam_special_category=False,
                 functional_currency_change=False, reviewed=False):
    if not reviewed:
        raise refuse('Form 3115', 'n/a', "Form 3115 input must be reviewed.", "Form 3115 input must be reviewed.")
    if functional_currency_change:
        raise refuse('Form 3115', 'n/a', "Form 3115: a section 985 functional currency change has no section 481(a) spread; not supported.", "Form 3115: a section 985 functional currency change has no section 481(a) spread; not supported.")
    if under_examination and exam_special_category:
        raise refuse('Form 3115', '7b', "Form 3115: the examination special categories (line 7b) need their own period rules; not supported.", "Form 3115: the examination special categories (line 7b) need their own period rules; not supported.")
    if not components:
        raise refuse('Form 3115', 'n/a', "Form 3115 needs at least one section 481(a) component.", "Form 3115 needs at least one section 481(a) component.")
    if not isinstance(year_of_change, int) or year_of_change < 2018:
        raise refuse('Form 3115', 'n/a', "Form 3115 year of change must be a tax year from 2018.", "Form 3115 year of change must be a tax year from 2018.")
    amounts = [money(c if isinstance(c, str) else str(c)) for c in components]
    net = sum(amounts, ZERO)
    if net < 0:
        years = 1
    elif net == 0:
        years = 0
    else:
        years = 2 if under_examination else 4
    schedule = {}
    if years:
        base = (net / years).quantize(Decimal("0.01"), rounding="ROUND_DOWN")
        for i in range(years):
            schedule[year_of_change + i] = base
        schedule[year_of_change + years - 1] = net - base * (years - 1)
    return {"line26_net_adjustment": net, "period_years": years, "schedule": schedule,
            "direction": "positive" if net > 0 else "negative" if net < 0 else "none"}
