"""2026 Forms 1065 and 1120-S as whole review sets: ties, open items, index page and printed boxes."""
import copy
import json
from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfReader

from taxora import business_return_2026 as br
from taxora import print_2026

ROOT = Path(__file__).resolve().parent.parent
HAVE_PDFS = all(print_2026.pdf_state(f) == "verified" for f in ("1065", "1120s"))
needs_pdfs = pytest.mark.skipif(not HAVE_PDFS, reason="pinned 2026 PDFs not in references/")


def example(form):
    return json.loads((ROOT / "examples" / f"{form}-return-2026-synthetic.json").read_text(encoding="utf-8"))


def page_text(pdf, page):
    return " ".join(PdfReader(BytesIO(pdf)).pages[page - 1].extract_text().split())


def test_1065_chain_ties_by_hand():
    # Page 1: 500,000 - 120,000 = 380,000 income; 90,000 + 60,000 + 24,000 + 6,000 deductions = 180,000; 200,000 left.
    out = br.compute("1065", example("1065"))
    assert str(out["parts"]["page1"]["lines"]["23"]) == "200000.00"
    # Analysis: 200,000 + 60,000 guaranteed payments + 1,000 interest - 5,000 cash contributions = 256,000.
    assert str(out["parts"]["schedule_k"]["analysis"]["line1"]) == "256000.00"
    # M-1: 189,500 books + 60,000 + 2,000 depreciation + 3,000 travel + 1,500 penalty = 256,000.
    assert str(out["parts"]["schedule_m1"]["lines"]["9"]) == "256000.00"
    assert str(out["parts"]["schedule_m2"]["lines"]["9"]) == "239500.00"
    assert out["can_file"] is False


def test_1120s_chain_ties_by_hand():
    out = br.compute("1120s", example("1120s"))
    # 400,000 - 150,000 - (80,000 + 50,000 + 10,000 + 10,000) = 100,000; line 18 = 100,000 + 500 - 2,000.
    assert str(out["parts"]["page1"]["lines"]["22"]) == "100000.00"
    assert str(out["parts"]["schedule_k"]["lines"]["18"]) == "98500.00"
    assert str(out["parts"]["schedule_m1"]["lines"]["8"]) == "98500.00"
    assert str(out["parts"]["schedule_m2"]["lines"]["a"]["8"]) == "107700.00"


@pytest.mark.parametrize("form,box,name", [("1065", "5", "Schedule K line 5"), ("1120s", "4", "Schedule K line 4")])
def test_k1_box_that_does_not_add_to_schedule_k_is_refused(form, box, name):
    q = example(form)
    next(iter(q["k1s"].values()))["boxes"][box] = "999"
    with pytest.raises(ValueError, match=name):
        br.compute(form, q)


def test_coded_k1_boxes_tie_to_the_sum_of_their_schedule_k_lines():
    q = example("1065")
    next(iter(q["k1s"].values()))["boxes"]["13"] = "0"
    with pytest.raises(ValueError, match="box 13"):
        br.compute("1065", q)


def test_schedules_may_be_left_out_only_when_question_4_says_so():
    q = example("1065")
    for part in ("schedule_l", "schedule_m1", "schedule_m2"):
        del q[part]
    with pytest.raises(ValueError, match="question 4"):
        br.compute("1065", q)
    del q["statements"]["M1.4"]
    q["schedule_b"].update({"4a": "yes", "4b": "yes", "4c": "yes", "4d": "yes"})
    assert "schedule_l" not in br.compute("1065", q)["parts"]


def test_1120s_schedule_m2_is_still_required_when_question_11_is_yes():
    q = example("1120s")
    q["schedule_b"]["11"] = "yes"
    del q["schedule_l"], q["schedule_m1"]
    br.compute("1120s", q)
    del q["schedule_m2"]
    with pytest.raises(ValueError, match="Schedule M-2"):
        br.compute("1120s", q)


def test_ordinary_income_must_reach_schedule_m2_column_a():
    q = example("1120s")
    q["schedule_m2"]["a"]["2"] = "90000"
    with pytest.raises(ValueError, match="M-2"):
        br.compute("1120s", q)


def test_attachments_the_entries_call_for_are_listed():
    out = br.compute("1065", example("1065"))
    omitted = {row["document"]: row["why"] for row in out["omitted"]}
    assert "page 1 line 2" in omitted["Form 1125-A"]
    assert "Schedule K-1 (Form 1065)" in omitted
    assert not any("line 21" in why for why in omitted.values())     # the line 21 statement was given


def test_a_statement_must_add_to_its_line():
    q = example("1065")
    q["statements"]["page1.21"][0][1] = "1"
    with pytest.raises(ValueError, match="page1.21"):
        br.compute("1065", q)


def test_an_unanswered_question_is_an_open_item_not_a_no():
    q = example("1065")
    del q["schedule_b"]["27"]
    assert any("Schedule B question 27" in item for item in br.compute("1065", q)["open_items"])


def test_yes_to_an_ownership_question_needs_its_table():
    q = example("1065")
    q["schedule_b"]["3a"] = "yes"
    assert any("3a" in item for item in br.compute("1065", q)["open_items"])
    q["tables"] = {"3a": [["Sample Corp", "00-0000003", "USA", "25"]]}
    assert not any("3a" in item for item in br.compute("1065", q)["open_items"])


def test_unknown_parts_and_missing_header_are_named():
    q = example("1065")
    q["page_1"] = {}
    with pytest.raises(ValueError, match="page_1"):
        br.compute("1065", q)
    q = example("1065")
    del q["header"]["ein"]
    assert any("ein" in item for item in br.compute("1065", q)["open_items"])


def test_requiring_a_complete_set_names_what_is_missing():
    with pytest.raises(ValueError, match="Form 1125-A"):
        br.build_pdf("1065", example("1065"), require_complete=True)


def test_input_is_not_changed():
    q = example("1120s")
    before = copy.deepcopy(q)
    br.compute("1120s", q)
    assert q == before


@needs_pdfs
def test_1065_set_prints_amounts_on_the_official_pages():
    pdf, manifest = br.build_pdf("1065", example("1065"))
    index = page_text(pdf, 1)
    assert "NOT FOR FILING" in index and "Form 1125-A" in index
    first = next(p for p in manifest["included"] if p["document"] == "Form 1065 (2026)")["first_page"]
    page1, page5, page6 = (page_text(pdf, first + n) for n in (0, 4, 5))
    assert "Sample Partners LLC" in page1 and "200,000.00" in page1
    assert "60,000.00" in page5 and "5,000.00" in page5
    assert "256,000.00" in page6 and "239,500.00" in page6
    assert manifest["pages"] == len(PdfReader(BytesIO(pdf)).pages)
    for page in PdfReader(BytesIO(pdf)).pages:
        assert "NOT FOR FILING" in page.extract_text()


@needs_pdfs
def test_1120s_set_prints_amounts_on_the_official_pages():
    pdf, manifest = br.build_pdf("1120s", example("1120s"))
    first = next(p for p in manifest["included"] if p["document"] == "Form 1120-S (2026)")["first_page"]
    assert "98,500.00" in page_text(pdf, first + 3) and "107,700.00" in page_text(pdf, first + 4)


@needs_pdfs
def test_shaded_cells_and_unanswered_boxes_stay_blank():
    values = br.print_values("1120s", br.compute("1120s", example("1120s")), example("1120s"))
    assert not [k for k in values if k[1] in ("L.1.a", "L.2a.b", "M2.2.b", "M2.4.c")]
    assert (2, "B.4a.no") in values and (2, "B.4a.yes") not in values


@needs_pdfs
def test_text_that_does_not_fit_its_box_is_refused():
    q = example("1065")
    q["header"]["city"] = "A very long town name that can not fit"
    with pytest.raises(ValueError, match="city"):
        br.build_pdf("1065", q)


def test_command_line_reports_a_bad_file_without_a_traceback(tmp_path, capsys):
    bad = tmp_path / "in.json"
    bad.write_text("[]")
    assert br.main(["1065", str(bad), str(tmp_path / "out.pdf")]) == 2
    assert "Cannot continue" in capsys.readouterr().err


def test_analysis_by_partner_type_must_add_to_line_1():
    q = example("1065")
    q["analysis"]["2a"]["ii"] = "1"
    with pytest.raises(ValueError, match="Analysis"):
        br.compute("1065", q)
    del q["analysis"]
    assert any("Analysis" in item for item in br.compute("1065", q)["open_items"])


def test_an_overpayment_must_be_split_on_line_28():
    q = example("1120s")
    q["page1"]["24a"] = "700"
    assert any("28a" in item for item in br.compute("1120s", q)["open_items"])
    q["payments"] = {"28a": "200", "28b": "400"}
    with pytest.raises(ValueError, match="28a"):
        br.compute("1120s", q)
    q["payments"]["28b"] = "500"
    out = br.compute("1120s", q)
    assert br.print_values("1120s", out, q)[(1, "28b")] == "500.00"


def test_form_2220_box_lists_the_form():
    q = example("1120s")
    q["payments"] = {"form2220": True}
    out = br.compute("1120s", q)
    assert "Form 2220" in [row["document"] for row in out["omitted"]]
    assert br.print_values("1120s", out, q)[(1, "25.form2220")] == "X"


def test_entered_zeros_stay_blank_but_figured_totals_print():
    q = example("1065")
    values = br.print_values("1065", br.compute("1065", q), q)
    assert (1, "26") not in values and values[(1, "28")] == "0.00"


@pytest.mark.parametrize("form,path,junk", [("1065", ("representative", "pr"), "abc"), ("1065", ("header", "name"), ["x"]),
                                            ("1120s", ("schedule_b", "1b"), {})])
def test_junk_is_refused_with_a_message(form, path, junk):
    q = example(form)
    q[path[0]][path[1]] = junk
    with pytest.raises(ValueError):
        br.compute(form, q)
