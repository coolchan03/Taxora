"""Section 7701(b)(2) residency starting and termination dates for a dual-status alien individual (tax year 2025).

Sources (read 2026-12-24): 26 U.S.C. 7701(b)(2) (Cornell LII, law.cornell.edu/uscode/text/26/7701) and 26 CFR
301.7701(b)-4(a)-(c)(1) (eCFR).
  Starting date (not a resident at any time in 2024): the first day present in 2025 for the substantial presence test;
  the first day physically present as a lawful permanent resident for the green card test; the earlier of the two when
  both are met; the first day treated as resident under a first-year election. A resident in 2024 starts on January 1.
  Termination date (not a resident at any time in 2026): December 31, unless for the rest of 2025 the individual's tax
  home was in a foreign country with a closer connection to it: then the last day physically present (substantial
  presence test), the first day no longer a lawful permanent resident (green card test), or the later of those two when
  both are met.
  De minimis presence, (b)(2)(C) and (c)(1): up to 10 days in all, from one or more periods, with a foreign tax home and a
  closer connection, are disregarded for the substantial-presence starting and termination dates (never for the test
  itself); a period of consecutive days counts only whole.
Readings: presence is given as date ranges (both ends included); a disregarded period must be one of them and lie before
  the first counted day (start) or after the last counted day (termination).
Entered, not computed: whether each test is met (see substantial_presence_test), the green card dates, the closer-connection
  facts, the election's start. Not built: the dual-status return itself (26 CFR 1.871-13), which stays entered.
"""
from datetime import date

YEAR_START, YEAR_END = date(2025, 1, 1), date(2025, 12, 31)


def _day(label, v):
    if isinstance(v, date):
        d = v
    else:
        try:
            d = date.fromisoformat(str(v).strip())
        except ValueError:
            raise ValueError(f"Residency dates {label}: give the date as YYYY-MM-DD.") from None
    if not YEAR_START <= d <= YEAR_END:
        raise ValueError(f"Residency dates {label}: the date must fall in 2025.")
    return d


def _periods(label, rows):
    out = []
    for row in rows or ():
        a, b = _day(label, row[0]), _day(label, row[1])
        if b < a:
            raise ValueError(f"Residency dates {label}: a period ends before it starts.")
        out.append((a, b))
    out.sort()
    for (a1, b1), (a2, _b2) in zip(out, out[1:]):
        if a2 <= b1:
            raise ValueError(f"Residency dates {label}: periods overlap.")
    return out


def residency_dates(*, presence, meets_substantial_presence=False, green_card_from=None, green_card_until=None,
                    resident_in_2024=False, resident_in_2026=False, closer_connection_after_departure=False,
                    disregarded_periods=(), first_year_election_start=None):
    """presence: [(first day, last day), ...] in 2025; green_card_from / green_card_until: the first day as a lawful
    permanent resident and the first day no longer one (blank: all year); disregarded_periods: presence periods claimed
    as de minimis (foreign tax home and closer connection)."""
    stay = _periods("presence", presence)
    skip = _periods("disregarded periods", disregarded_periods)
    for p in skip:
        if p not in stay:
            raise ValueError("Residency dates: a disregarded period must be one of the presence periods, whole.")
    if sum(((b - a).days + 1 for a, b in skip), 0) > 10:
        raise ValueError("Residency dates: at most 10 days of presence can be disregarded.")
    green = green_card_from not in (None, "") or green_card_until not in (None, "")
    gc_from = _day("green card from", green_card_from) if green_card_from not in (None, "") else YEAR_START
    gc_until = _day("green card until", green_card_until) if green_card_until not in (None, "") else None
    election = _day("first-year election start", first_year_election_start) if first_year_election_start not in (None, "") else None
    if not (meets_substantial_presence or green or election):
        return {"resident": False}
    counted = [p for p in stay if p not in skip]
    if skip and counted and any(counted[0][0] < a and b < counted[-1][1] for a, b in skip):
        raise ValueError("Residency dates: a disregarded period must come before the first counted day or after the last one.")
    out = {"resident": True}
    # Starting date.
    if resident_in_2024:
        start = YEAR_START
    else:
        options = []
        if meets_substantial_presence:
            if not counted:
                raise ValueError("Residency dates: the substantial presence test needs days present that are not disregarded.")
            options.append(counted[0][0])
        if green:
            first_lpr = next((max(a, gc_from) for a, b in stay if b >= gc_from and (gc_until is None or a < gc_until)), None)
            if first_lpr is None:
                raise ValueError("Residency dates: the green card test needs a day present as a lawful permanent resident.")
            options.append(first_lpr)
        if election and not options:
            options.append(election)
        start = min(options)
    # Termination date.
    end = YEAR_END
    if not resident_in_2026 and closer_connection_after_departure:
        options = []
        if meets_substantial_presence:
            last = counted[-1][1]
            options.append(last)
        if green:
            if gc_until is None:
                options.append(YEAR_END)
            else:
                options.append(gc_until)
        if options:
            end = max(options)
    out.update(start=start, end=end, days_resident=(end - start).days + 1,
               dual_status=start != YEAR_START or end != YEAR_END)
    return out
