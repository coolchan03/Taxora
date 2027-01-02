"""Form 8949 sales on business returns: totals by Schedule D line, checks, and the filled forms."""
from decimal import Decimal

import pytest

from taxora import business_8949, business_attachments as ba, corporate_schedule_d
from taxora.diagnostics import DiagnosticError
from test_form1120_sources import sources

HEADER = {"name": "Synthetic Tiny Co.", "ein": "00-0000098"}


def sale(box="B", **change):
    return {"box": box, "description": "10 sh. EXAMPLE", "acquired": "02/01/2025", "sold": "06/30/2025",
            "proceeds": "100", "cost": "60", "adjustment": "0", "code": "", "reviewed": True, **change}


def long_sale(box="E", **change):
    return sale(box, **{"acquired": "01/02/2020", **change})


def test_rows_add_up_by_schedule_d_line():
    got = business_8949.totals([sale(), sale("H", adjustment="5", code="W"), long_sale()])
    assert got == {"2": {"d": 200, "e": 120, "g": 5, "h": 85}, "9": {"d": 100, "e": 60, "g": 0, "h": 40}}


@pytest.mark.parametrize("row,why", [
    (sale(reviewed=False), "reviewed"),
    (sale(box="Z"), "box"),
    (sale(sold="06/30/2024"), "2025"),
    (sale(sold="2025-06-30"), "MM/DD/YYYY"),
    (sale(acquired="01/02/2020"), "one year"),
    (long_sale(acquired="07/01/2024"), "one year"),
    (long_sale(acquired="06/30/2024"), "one year"),  # held exactly one year is still short-term
    (sale(acquired="07/01/2025"), "before"),
    (sale(adjustment="5"), "code"),
    (sale(code="Z"), "opportunity"),
    (sale(proceeds="-1"), ""),
    ({"box": "A"}, "fields"),
])
def test_rows_that_cannot_be_filed_as_entered_are_refused(row, why):
    with pytest.raises((DiagnosticError, ValueError), match=f"(?i){why}"):
        business_8949.totals([row])


@pytest.mark.parametrize("acquired", ["VARIOUS", "INHERITED"])
def test_the_two_words_form_8949_takes_for_a_date(acquired):
    assert business_8949.totals([long_sale(acquired=acquired)])["9"]["h"] == 40


def test_inherited_property_is_long_term():
    with pytest.raises((DiagnosticError, ValueError), match="INHERITED"):
        business_8949.totals([sale(acquired="INHERITED")])


def with_sales(*rows):
    return dict(sources()["schedule_d"], form_8949=list(rows))


def test_corporate_schedule_d_takes_form_8949_sales():
    got = corporate_schedule_d.figure(with_sales(sale(), long_sale()))
    assert (got["7"], got["15"], got["18"]) == (-3000 + 40, 40, 0)
    assert corporate_schedule_d.figure({"form_8949": [long_sale()]})["18"] == 40  # no direct sales entered


def test_both_corporate_schedules_d_print_the_form_8949_lines():
    given = with_sales(sale(), long_sale("F", adjustment="-5", code="O"))
    c = ba.schedule_d_1120(given, None, HEADER)
    s = ba.schedule_d_1120s(given, HEADER)
    assert [Decimal(c[(1, f"w{n}")]) for n in (11, 12, 13, 14)] == [100, 60, 0, 40]   # line 2
    assert [Decimal(c[(1, f"w{n}")]) for n in (32, 33, 34, 35)] == [100, 60, -5, 35]  # line 10
    assert [Decimal(s[(1, f"10.{k}")]) for k in "degh"] == [100, 60, -5, 35]
    assert Decimal(s[(1, "15")]) == 35 and (1, "w7") not in c and (1, "1b.d") not in s


def test_form_8949_pages_carry_the_rows():
    form, = ba.form8949([sale(), long_sale()], HEADER)
    assert form[(1, "box.B")] == "X" and form[(2, "box.E")] == "X" and form[(2, "ssn")] == HEADER["ein"]
    assert form[(1, "r1.c")] == "06/30/2025"
    assert ba.form8949(None, HEADER) == []


def test_a_code_prints_even_without_an_adjustment():
    form, = ba.form8949([sale(code="B")], HEADER)
    assert form[(1, "r1.f")] == "B"
