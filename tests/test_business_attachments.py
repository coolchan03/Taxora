"""Official Forms 4562 and 4797 filled for a business return from its reviewed entries."""
import io
from decimal import Decimal

import pytest
from pypdf import PdfReader

from taxora import business_attachments as ba
from taxora.form4562_pdf import default_template_dir
from taxora.print_set import build_print_set
from test_form1120_sources import sources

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
