from datetime import date

import pytest

from taxora.money import Money
from taxora.tracking import (
    DueDate,
    EstimatePayment,
    Extension,
    Notice,
    NoticeStatus,
    TrackingError,
    deadline_diagnostics,
    estimate_summary,
)

TODAY = date(2024, 3, 10)
SRC = "synthetic test due-date source"


def notice(**kw):
    base = dict(notice_id="N1", client_id="C", jurisdiction="US", notice_code="SYN-1", tax_year=2022,
                received_on=date(2024, 3, 1), respond_by=DueDate(date(2024, 3, 20), "date printed on the notice"),
                document_id="doc-n1")
    base.update(kw)
    return Notice(**base)


def test_notice_lifecycle_and_deadlines():
    n = notice()
    assert [d.code for d in deadline_diagnostics(TODAY, notices=[n])] == ["DEADLINE_SOON"]
    assert [d.code for d in deadline_diagnostics(date(2024, 3, 21), notices=[n])] == ["DEADLINE_PASSED"]
    n.respond("prep", "doc-r1", date(2024, 3, 15))
    assert deadline_diagnostics(date(2024, 3, 21), notices=[n]) == []
    n.resolve("prep", "agency accepted response")
    assert n.status is NoticeStatus.RESOLVED
    with pytest.raises(TrackingError):
        n.respond("prep", "x", TODAY)
    assert deadline_diagnostics(TODAY, notices=[notice(respond_by=None)])[0].code == "NOTICE_NO_DATE"
    with pytest.raises(TrackingError):
        notice(document_id="")


def test_due_dates_need_a_source():
    with pytest.raises(TrackingError):
        DueDate(date(2024, 1, 1), "")


def test_extensions():
    e = Extension("R1", "US", "7004", DueDate(date(2024, 3, 15), SRC), DueDate(date(2024, 9, 16), SRC))
    assert deadline_diagnostics(TODAY, extensions=[e])[0].code == "DEADLINE_SOON"
    with pytest.raises(TrackingError):
        e.record_filed(date(2024, 3, 16), "x")
    e.record_filed(date(2024, 3, 14), "SYN-ACK")
    assert deadline_diagnostics(TODAY, extensions=[e]) == []
    assert e.effective_due().on == date(2024, 3, 15)
    e.accepted = True
    assert e.effective_due().on == date(2024, 9, 16)


def test_estimates():
    p1 = EstimatePayment("US", 2024, 1, DueDate(date(2024, 4, 15), SRC), Money(1000))
    p2 = EstimatePayment("US", 2024, 2, DueDate(date(2024, 3, 1), SRC), Money(1000))
    codes = [d.code for d in deadline_diagnostics(TODAY, estimates=[p1, p2])]
    assert codes == ["DEADLINE_PASSED"]
    p2.record_payment(Money(900), date(2024, 3, 2), "SYN-CONF")
    s = estimate_summary([p1, p2])[("US", 2024)]
    assert s == {"planned": Money(2000), "paid": Money(900), "difference": Money(-1100)}
    with pytest.raises(TrackingError):
        p1.record_payment(Money(1), TODAY, "")
    with pytest.raises(TrackingError):
        EstimatePayment("US", 2024, 0, DueDate(date(2024, 4, 15), SRC), Money(1))
