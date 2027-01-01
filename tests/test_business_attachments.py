"""Official Forms 4562 and 4797 filled for a business return from its reviewed entries."""
import io
from decimal import Decimal

import pytest
from pypdf import PdfReader

from taxora import business_attachments as ba
from taxora.form4562_pdf import default_template_dir
from taxora.print_set import build_print_set
from test_form1120_sources import sources
from test_form8825 import prop, q as rentals, run

HEADER = {"name": "Synthetic Tiny Co.", "ein": "00-0000098"}
TEMPLATES = default_template_dir()


def test_an_equipment_sale_fills_parts_1_to_3_of_form_4797():
    form = ba.form4797(sources()["form_4797"], HEADER)
    assert form[(1, "w1")] == HEADER["name"] and form[(1, "w2")] == HEADER["ein"]
    # 50,000 gain: 40,000 recapture is ordinary (lines 13 and 17), 10,000 is section 1231 (lines 6 and 7).
    got = {line: Decimal(form[(1, line)]) for line in ("1a", "6", "7", "13", "17")}
    assert got == {"1a": 60000, "6": 10000, "7": 10000, "13": 40000, "17": 40000}
    assert "Lathe" in form.values()


def test_equipment_fills_form_4562_and_ties_to_line_22():
    form = ba.form4562(sources()["form_4562"], None, HEADER, "Form 1120 trade or business")
    assert Decimal(form[(2, "22")]) == 2000 and Decimal(form[(1, "w21")]) == 2000


def test_nothing_entered_prints_nothing():
    assert ba.form4562(None, None, HEADER, "x") == {} and ba.form4797(None, HEADER) == {}


@pytest.mark.skipif(TEMPLATES is None, reason="pinned 2025 corporate PDFs not downloaded")
def test_both_forms_print_on_the_official_pages():
    values = {"1120": {(1, "w4"): HEADER["name"]}, "4797": ba.form4797(sources()["form_4797"], HEADER),
              "4562": ba.form4562(sources()["form_4562"], None, HEADER, "Form 1120 trade or business")}
    pdf, _ = build_print_set("1120", values, TEMPLATES)
    text = "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages)
    assert "Lathe" in text and "Form 1120 trade or business" in text


def rental_model(count=6):
    props = [prop(f"P{n}", rent=f"{n}000", **{"10": "500"}) for n in range(1, count + 1)]
    return run(rentals(props, k1s=[{"name": "Upper LP", "ein": "00-0000001", "activity_id": "ACT1", "amount": "250"}]))


def test_form_8825_puts_each_property_in_its_own_column():
    form = ba.form8825(rental_model(), HEADER)
    assert (form[(1, "w1")], form[(1, "w2")]) == (HEADER["name"], HEADER["ein"])
    # Gross rents: A on line 2a, then B to D; E and F on page 2.
    assert [Decimal(form[key]) for key in ((1, "2a"), (1, "w23"), (1, "w25"), (2, "2a"), (2, "w29"))] \
        == [1000, 2000, 4000, 5000, 6000]
    assert [Decimal(form[key]) for key in ((1, "19"), (1, "w82"), (2, "19"), (2, "w86"))] == [500, 3500, 4500, 5500]
    assert form[(1, "w18")].startswith("P4") and form[(2, "w7")].startswith("P6")
    assert (form[(2, "w6")], form[(2, "w12")], form[(2, "w25")], form[(2, "w26")]) == ("E", "F", "E", "F")
    assert [Decimal(form[(1, line)]) for line in ("20a", "20b", "22a", "23")] == [21000, 3000, 250, 18250]
    assert (form[(1, "w83")], form[(1, "w84")]) == ("Upper LP", "00-0000001")
    assert (1, "15") not in form and (2, "w30") not in form  # reserved line, unused column


def test_form_8825_refuses_more_than_eight_properties():
    from taxora.diagnostics import DiagnosticError

    with pytest.raises(DiagnosticError, match="eight"):
        ba.form8825(rental_model(9), HEADER)


def test_schedule_d_of_form_1120_takes_the_equipment_gain():
    given = sources()
    form = ba.schedule_d_1120(given["schedule_d"], given["form_4797"], HEADER)
    got = {line: Decimal(form[(1, line)]) for line in ("7", "11", "15", "17", "18")}
    assert got == {"7": -3000, "11": 10000, "15": 10000, "17": 7000, "18": 7000}
    assert (Decimal(form[(1, "w4")]), Decimal(form[(1, "w5")])) == (5000, 8000) and form[(1, "cb2")] == "X"


def test_schedule_d_of_form_1065_fills_each_column():
    import test_form1065_schedule_d as d

    model = d.run(d.q())
    form = ba.schedule_d_1065(model, HEADER)
    assert form[(1, "w1")] == HEADER["name"]
    for line, first in (("1a", 3), ("1b", 7), ("2", 11), ("3", 15), ("8a", 19), ("8b", 23), ("9", 27), ("10", 31)):
        for offset, column in enumerate("degh"):
            amount = Decimal(model["lines"][line][column])
            assert Decimal(form.get((1, f"w{first + offset}"), "0")) == amount
    assert form[(1, "7")] == model["lines"]["7"] and form[(1, "15")] == model["lines"]["15"]
