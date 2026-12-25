"""Form 706 Schedule W (Continuation Schedule), 2025: the Total line carried to the continued main schedule.

Source (pinned): f706sw--2025.pdf (Schedule W, Aug. 2025). One Schedule W per continued main schedule (A-M, O);
the Total line adds the "value at date of death or amount deductible" column, and the alternate value column when
the alternate valuation date is elected. The result is the amount entered on the main schedule's Schedule W line
(for example form706_gross_estate's schedule_w input).
Refused (ValueError): a schedule letter other than A-M or O; a negative amount; alternate values on some rows but
not all (the election is all-or-nothing for the continued schedule); an unreviewed input set.
Not built: item descriptions, CUSIP/EIN checks, Schedule E Part II percentage includible handling (enter the
includible amount) and Schedule O character of institution.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
LETTERS = tuple("ABCDEFGHIJKLM") + ("O",)


def schedule_w_total(*, schedule, rows, reviewed):
    """rows: [{"value": amount} or {"value": amount, "alt": amount}]. Returns (date-of-death total,
    alternate total or None)."""
    if reviewed is not True:
        raise refuse('Form 706', 'n/a', "Schedule W requires an explicitly reviewed input set.", "Schedule W requires an explicitly reviewed input set.")
    if schedule not in LETTERS:
        raise refuse('Form 706', 'n/a', "Schedule W continues schedule A-M or O only.", "Schedule W continues schedule A-M or O only.")
    if not rows:
        raise refuse('Form 706', 'n/a', "Schedule W needs at least one row; enter 0 rows are not allowed.", "Schedule W needs at least one row; enter 0 rows are not allowed.")
    with_alt = ["alt" in r for r in rows]
    if any(with_alt) and not all(with_alt):
        raise refuse('Form 706', 'n/a', "Schedule W: alternate values must be on every row or on none.", "Schedule W: alternate values must be on every row or on none.")
    total, alt = ZERO, ZERO
    for r in rows:
        v = r["value"]
        m = money(v if isinstance(v, str) else str(v))
        if m < 0:
            raise refuse('Form 706', 'n/a', "Schedule W amounts cannot be negative.", "Schedule W amounts cannot be negative.")
        total += m
        if all(with_alt):
            a = r["alt"]
            am = money(a if isinstance(a, str) else str(a))
            if am < 0:
                raise refuse('Form 706', 'n/a', "Schedule W amounts cannot be negative.", "Schedule W amounts cannot be negative.")
            alt += am
    return total, (alt if all(with_alt) else None)
