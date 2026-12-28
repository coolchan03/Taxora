"""Section 7701(b) residency status for an alien individual: lawful permanent resident test, substantial presence test
(with the closer-connection exception) and the first-year election input.

Source (read 2026-12-17; 26 U.S.C. 7701(b)(1)(A), (3) and (4), Cornell LII, law.cornell.edu/uscode/text/26/7701):
  (1)(A) resident if (i) a lawful permanent resident at any time during the calendar year, (ii) meets the substantial
    presence test, or (iii) makes the first year election (an input here: the election's own conditions in (4) aren't
    tested);
  (3)(A) substantial presence: present in the United States on at least 31 days during the current year AND current
    year days x 1 + first preceding year days x 1/3 + second preceding year days x 1/6 equals or exceeds 183;
  (3)(B) an individual present fewer than 183 days in the current year isn't treated as meeting the test if the individual
    has a tax home in a foreign country and a closer connection to that country than to the United States;
  (3)(C) (B) doesn't apply if at any time during the year an application for adjustment of status was pending or other
    steps were taken to apply for lawful permanent resident status;
  (3)(D) days of an exempt individual, or days the individual couldn't leave because of a medical condition that arose in
    the United States, aren't days of presence (the caller removes them from the day counts).
The weighted sum is tested exactly: 6 x current + 2 x preceding + 1 x second preceding >= 1,098 (183 x 6).
Entered, not computed: the day counts net of exempt-individual and medical-condition days, the tax home / closer
connection facts, and the adjustment-of-status fact.
Refused (ValueError): a day count that isn't a whole number from 0 to 366 (the current year) or 0 to 366 for the earlier
years; an unreviewed input set; a closer-connection claim when days are 183 or more (no such exception).
Not built: the dual-status first and last year residency starting and ending dates, treaty tie-breakers, Form 8840 and
Form 8833 contents, the exempt individual categories.
"""

from .diagnostics import refuse


THRESHOLD_TIMES_6 = 183 * 6


def _days(label, v, cap=366):
    if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= cap:
        raise refuse('Substantial Presence Test', 'n/a', f"Residency {label} must be a whole number of days from 0 to {cap}.", f"Residency {label} must be a whole number of days from 0 to {cap}.")
    return v


def _flag(label, v):
    if not isinstance(v, bool):
        raise refuse('Substantial Presence Test', 'n/a', f"Residency {label} needs an explicit Yes/No answer.", f"Residency {label} needs an explicit Yes/No answer.")
    return v


def residency_status(*, lawful_permanent_resident, first_year_election, days_current, days_prior_1, days_prior_2,
                     tax_home_and_closer_connection_foreign, adjustment_of_status_steps, reviewed):
    if reviewed is not True:
        raise refuse('Substantial Presence Test', 'n/a', "Residency status requires an explicitly reviewed input set.", "Residency status requires an explicitly reviewed input set.")
    lpr = _flag("lawful_permanent_resident", lawful_permanent_resident)
    elect = _flag("first_year_election", first_year_election)
    closer = _flag("tax_home_and_closer_connection_foreign", tax_home_and_closer_connection_foreign)
    adjust = _flag("adjustment_of_status_steps", adjustment_of_status_steps)
    c, p1, p2 = _days("current year days", days_current), _days("preceding year days", days_prior_1), \
        _days("second preceding year days", days_prior_2)
    weighted_times_6 = 6 * c + 2 * p1 + p2
    sp_met = c >= 31 and weighted_times_6 >= THRESHOLD_TIMES_6
    if closer and c >= 183:
        raise refuse('Substantial Presence Test', 'n/a', "Residency: the closer-connection exception applies only when present fewer than 183 days "
                         "in the current year.", "Residency: the closer-connection exception applies only when present fewer than 183 days "
                         "in the current year.")
    exception = sp_met and closer and c < 183 and not adjust
    meets_substantial_presence = sp_met and not exception
    resident = lpr or meets_substantial_presence or elect
    return {"resident": resident, "lawful_permanent_resident": lpr,
            "substantial_presence_met": meets_substantial_presence,
            "closer_connection_exception_applied": exception,
            "weighted_days_times_6": weighted_times_6}
