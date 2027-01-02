"""A reviewer's approval of one exact Form 1065 is what removes the draft stamp."""
import copy
import io
import json
from pathlib import Path

import pytest
from pypdf import PdfReader

from taxora import filing_approval as fa
from taxora.diagnostics import DiagnosticError
from taxora.form1065_pdf import build_1065_pdf, default_template_dir
from taxora.print_set import PrintSetError

CASE = Path(__file__).resolve().parent.parent / "examples" / "1065-return-2025-synthetic.json"
TEMPLATES = default_template_dir()
needs_templates = pytest.mark.skipif(TEMPLATES is None, reason="pinned 2025 Form 1065 PDFs not downloaded")


ADDRESS = "Example Partners LLC, 1 Main St, Austin, TX 78701"


def case():
    """The synthetic partnership with what a mailed return also needs: a full address and a service center."""
    q = json.loads(CASE.read_text(encoding="utf-8"))
    q["k1_parts"]["partnership"].update(name_address=ADDRESS, irs_center="Ogden, UT")
    return q


def approved(q):
    return fa.approve_1065(q, reviewer="R. Reviewer", date="2026-12-30", digest=fa.digest_1065(q))


def pages(pdf):
    return [page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages]


@needs_templates
def test_without_approval_the_copy_stays_stamped():
    _, pdf, manifest = build_1065_pdf(case(), TEMPLATES, copy="government")
    assert "NOT FOR FILING" in pages(pdf)[0]
    assert "filing_copy" not in manifest


@needs_templates
def test_approved_return_prints_with_no_draft_wording_on_any_page():
    q = case()
    approval = fa.approve_1065(q, reviewer="R. Reviewer", date="2026-12-30", digest=fa.digest_1065(q))
    _, pdf, manifest = build_1065_pdf(q, TEMPLATES, copy="government", approval=approval)
    text = pages(pdf)
    assert [n for n, page in enumerate(text) if "DRAFT" in page.upper() and "NOT FOR FILING" in page.upper()] == []
    assert "Example Partners LLC" in text[0]
    assert len(text) == 11
    assert manifest["filing_copy"] == {"reviewer": "R. Reviewer", "date": "2026-12-30"}


@needs_templates
def test_approval_lapses_when_the_return_changes():
    q = case()
    approval = fa.approve_1065(q, reviewer="R. Reviewer", date="2026-12-30", digest=fa.digest_1065(q))
    changed = copy.deepcopy(q)
    changed["header"]["A"] = "Advising"
    with pytest.raises(DiagnosticError, match="changed since it was approved"):
        build_1065_pdf(changed, TEMPLATES, approval=approval)


def test_approval_needs_the_digest_of_what_was_reviewed():
    with pytest.raises(DiagnosticError, match="changed since it was reviewed"):
        fa.approve_1065(case(), reviewer="R. Reviewer", date="2026-12-30", digest="0" * 64)


@pytest.mark.parametrize("reviewer,date", [("  ", "2026-12-30"), ("R. Reviewer", "yesterday")])
def test_approval_needs_a_reviewer_and_a_real_date(reviewer, date):
    q = case()
    with pytest.raises(DiagnosticError):
        fa.approve_1065(q, reviewer=reviewer, date=date, digest=fa.digest_1065(q))


def test_a_return_with_open_items_cannot_be_approved():
    q = case()
    del q["k1_parts"]
    with pytest.raises(DiagnosticError, match="open"):
        fa.approve_1065(q, reviewer="R. Reviewer", date="2026-12-30", digest=fa.digest_1065(q))


@needs_templates
def test_command_shows_the_digest_then_writes_the_filing_copy(tmp_path, capsys):
    source, out = tmp_path / "return.json", tmp_path / "return.pdf"
    source.write_text(json.dumps(case()), encoding="utf-8")
    assert fa.main([str(source), str(out)]) == 0
    assert "NOT FOR FILING" in pages(out.read_bytes())[0]  # the draft to review
    digest = capsys.readouterr().out.split("Digest: ")[1].split()[0]
    assert fa.main([str(source), str(out), "--reviewer", "R. Reviewer", "--digest", digest]) == 0
    assert "NOT FOR FILING" not in pages(out.read_bytes())[0]


def test_k1_box_20_shows_the_code_that_points_to_a_statement():
    from taxora.form1065_pdf import K1_SLOTS, k1_fields
    from taxora.form1065_return import build

    fields = k1_fields(build(case())["forms"]["k1s"]["A"])
    printed = [(fields.get(code), fields.get(amount)) for code, amount in K1_SLOTS["20"]]
    assert ("Z*", "STMT") in printed  # i1065: code and asterisk when the box says STMT


@needs_templates
@pytest.mark.parametrize("extra", [{"attachments": {"8825": {(1, "10"): "not approved"}}},
                                   {"unverified": ["8867"]}])
def test_a_filing_copy_takes_no_pages_that_were_not_approved(extra):
    q = case()
    with pytest.raises(PrintSetError, match="filing copy"):
        build_1065_pdf(q, TEMPLATES, approval=approved(q), **extra)


def test_a_yes_answer_that_calls_for_another_form_blocks_approval():
    q = case()
    q["schedule_b"]["answers"]["24a"] = True
    with pytest.raises(DiagnosticError, match="(?i)not printed|open"):
        approved(q)


@pytest.mark.parametrize("change,word", [
    (lambda q, r: r.update(attachments=["Form 8990"]), "8990"),
    (lambda q, r: q["header"].update(J=True), "M-3"),
    (lambda q, r: q["page1"].update(cost_of_goods_sold="10000.00"), "1125-A"),
    (lambda q, r: q["page1"].update(other_income="10000.00"), "line 7"),
    (lambda q, r: q["page1"].update(ordinary_income_other_partnerships="5.00"), "line 4"),
    (lambda q, r: q["page1"].update(net_farm_profit="5.00"), "Schedule F"),
    (lambda q, r: q["schedule_b"]["answers"].update({"10a": True}), "10a"),
    (lambda q, r: q["schedule_b"]["answers"].update({"13a": "1"}), "13a"),
])
def test_everything_the_set_cannot_print_is_named(change, word):
    from taxora.form1065_return import build

    q = case()
    result = build(q)
    assert fa.not_printed(q, result) == []
    change(q, result)
    assert word in "; ".join(fa.not_printed(q, result))


@pytest.mark.parametrize("address", ["Example Partners LLC", "1", "Example Partners LLC, 1 Main St",
                                     "Example Partners, LLC, 1 Main St, Austin, TX 78701"])
def test_approval_needs_a_complete_partnership_address(address):
    q = case()
    q["k1_parts"]["partnership"]["name_address"] = address
    with pytest.raises(DiagnosticError, match="address"):
        approved(q)


def test_a_mailed_return_names_the_service_center():
    q = case()
    q["k1_parts"]["partnership"]["irs_center"] = "e-file"
    with pytest.raises(DiagnosticError, match="e-file"):
        approved(q)


@needs_templates
def test_approval_lapses_when_the_printed_pages_change(monkeypatch):
    from taxora import form1065_pdf

    q = case()
    approval = approved(q)
    monkeypatch.setattr(form1065_pdf, "page6_fields", lambda forms: {})
    with pytest.raises(DiagnosticError, match="changed since it was approved"):
        build_1065_pdf(q, TEMPLATES, approval=approval)


def adding(k, *, page1=None, ordinary=0, **other):
    """`case` with more Schedule K income (``k``: line to amount) and everything that ties to it moved along."""
    from taxora.individual_payroll import digest

    q = case()
    q["page1"].update(page1 or {})
    w = q["allocation"]["workpaper"]
    for line, amount in {"1": str(80000 + ordinary), **k}.items():
        w["schedule_k"][line]["amount"] = amount
    w["page1_line23"]["amount"] = str(80000 + ordinary)
    for name, amount in other.items():
        w["ordinary"][name]["amount"] = amount
    q["allocation"]["digest"] = digest(w)
    extra = ordinary + sum(-float(v) if line == "12" else float(v) for line, v in k.items())
    extra = int(extra)
    half = extra // 2
    q["net_income_analysis"]["limited"]["individual_passive"] = str(81000 + extra)
    q["schedule_m1"]["net_income_per_books"] = q["schedule_m2"]["net_income"] = str(81000 + extra)
    q["schedule_l"]["end"]["assets"]["1"] = str(51000 + extra)
    q["schedule_l"]["end"]["liabilities_capital"]["21"] = str(51000 + extra)
    q["header"]["F"] = f"{51000 + extra}.00"
    for row in q["item_l"].values():
        row.update(current_year_income_loss=str(40500 + half), ending=str(25500 + half))
    for partner in q["k1_parts"]["partners"]:
        partner["item_l_ending_capital"] = str(25500 + half)
    business = q["section_199a"]["workpaper"]
    business["businesses"][0]["qbi"] = f"{80000 + ordinary}.00"
    q["section_199a"]["digest"] = digest(business)
    return q


def rental():
    from taxora.individual_payroll import digest
    from test_form8825 import prop, q as rentals

    q = adding({"2": "10000"})
    x = rentals([prop("P1", rent="12000", **{"10": "2000"})])
    q["form8825"] = {"workpaper": x, "digest": digest(x)}
    return q


def gains(**change):
    from taxora.individual_payroll import digest
    from test_form1065_schedule_d import ZERO, q as entries

    q = adding({"8": "-300", "9a": "1000"})
    x = entries(line_1a={"proceeds": "700", "cost": "1000", "adjustments": "0"},
                line_8a={"proceeds": "2900", "cost": "2000", "adjustments": "0"},
                amounts=dict(ZERO, **{"14": "100"}), **change)
    q["schedule_d"] = {"workpaper": x, "digest": digest(x)}
    return q


def equipment():
    """A 20,000 press: 1,000 of section 179 on Schedule K line 12 and the rest as five-year property."""
    q = adding({"12": "1000"}, page1={"depreciation_16a": "3800.00"}, ordinary=-3800, tax_depreciation="3800")
    q["depreciation"] = {"form4562_required": True, "form4562": {
        "reviewed": True, "assets": [{"id": "press", "placed": "2025-07-01", "years": 5, "basis": "20000",
                                      "treatment": "ineligible"}],
        "section179": {"eligible": {"press": "1000"}, "active_income": "80000", "carryover": "0",
                       "confirmed": True}}}
    q["amt_depreciation"] = {"entered_by": "preparer", "partners": {p: {"17A": "0"} for p in "AB"}}
    return q


def sale():
    """A lathe sold for a 50,000 gain: 40,000 of recapture on page 1 and 10,000 on Schedule K line 10."""
    from test_form1120_sources import sources

    q = adding({"10": "10000"}, page1={"net_gain_4797": "40000.00"}, ordinary=40000,
               other_ordinary_income="40000")
    q["form_4797"] = dict(sources()["form_4797"], no_section_179=True)
    del q["form_4797"]["prior_1231_losses"]
    return q


@needs_templates
@pytest.mark.parametrize("make,form,boxes", [
    (rental, "8825", {(1, "2a"): 12000, (1, "10"): 2000, (1, "23"): 10000}),
    (gains, "1065sd", {(1, "w3"): 700, (1, "w6"): -300, (1, "7"): -300, (1, "w22"): 900, (1, "14"): 100,
                       (1, "15"): 1000}),
    (equipment, "4562", {(1, "12"): 1000, (2, "22"): 3800}),
    (sale, "4797", {(1, "7"): 10000, (1, "17"): 40000}),
])
def test_a_mailed_return_carries_each_supporting_form(make, form, boxes):
    from taxora.form1065_pdf import attached_values

    q = make()
    result, pdf, manifest = build_1065_pdf(q, TEMPLATES, approval=approved(q))
    assert form in [item["form"] for item in manifest["forms"]]
    values = attached_values(result, q)[form]
    assert {box: float(values[box]) for box in boxes} == boxes
    assert (values[(1, "w1")], values[(1, "w3" if form == "4562" else "w2")]) == ("Example Partners LLC", "00-0000001")
    assert not any("NOT FOR FILING" in page for page in pages(pdf))


def test_what_the_supporting_forms_call_for_is_still_refused():
    from taxora.form1065_return import build
    from taxora.individual_payroll import digest

    q = gains(qof_disposed=False)
    q["schedule_d"]["workpaper"].update(line_1a=None, form_8949_boxes=[
        {"box": "A", "proceeds": "700", "cost": "1000", "adjustments": "0"}])
    q["schedule_d"]["digest"] = digest(q["schedule_d"]["workpaper"])
    assert "Form 8949" in "; ".join(fa.not_printed(q, build(q)))

    q = rental()
    amounts = q["form8825"]["workpaper"]["properties"][0]["amounts"]
    amounts.update({"10": "0", "14": "2000"})
    q["form8825"]["digest"] = digest(q["form8825"]["workpaper"])
    assert "rental Form 4562" in "; ".join(fa.not_printed(q, build(q)))
    q["depreciation"] = {"form4562_required": False}
    assert fa.not_printed(q, build(q)) == []


def test_form_4797_totals_alone_cannot_be_mailed():
    from taxora.form1065_return import build

    q = sale()
    del q["form_4797"]
    q["page1"]["form4797_inputs"] = {"part1": [], "line5": "10000", "line10": "40000"}
    assert fa.not_printed(q, build(q)) == ["Form 4797"]


def test_property_sales_and_totals_are_not_both_entered():
    from taxora.form1065_return import build

    q = sale()
    q["page1"]["form4797_inputs"] = {"part1": [], "line5": "10000", "line10": "40000"}
    with pytest.raises((DiagnosticError, ValueError), match="too"):
        build(q)


@needs_templates
def test_amortization_part_vi_is_filled_on_form_4562():
    from test_form4562_part_vi import row
    from taxora.form1065_return import build

    q = adding({}, page1={"other_deductions": "30600.00"}, ordinary=-600, other_deductible_expenses="30600")
    q["form4562_amortization"] = {"part_vi": {"current_year": [row()]}}
    assert fa.not_printed(q, build(q)) == []
    _, _, manifest = build_1065_pdf(q, TEMPLATES, approval=approved(q))
    assert "4562" in [item["form"] for item in manifest["forms"]]


def sales_on_8949():
    from taxora.individual_payroll import digest
    from test_business_8949 import long_sale, sale as short_sale

    q = gains(form_8949_boxes=[{"box": "B", "proceeds": "100", "cost": "400", "adjustments": "0"},
                               {"box": "E", "proceeds": "1000", "cost": "100", "adjustments": "0"}])
    x = q["schedule_d"]["workpaper"]
    x.update(line_1a=None, line_8a=None)
    q["schedule_d"]["digest"] = digest(x)
    q["form_8949"] = [short_sale(cost="400"), long_sale(proceeds="1000", cost="100")]
    return q


@needs_templates
def test_a_mailed_return_carries_form_8949():
    q = sales_on_8949()
    _, pdf, manifest = build_1065_pdf(q, TEMPLATES, approval=approved(q))
    assert {"1065sd", "8949"} <= {item["form"] for item in manifest["forms"]}
    assert sum("10 sh. EXAMPLE" in page for page in pages(pdf)) == 2


def test_form_8949_rows_must_add_up_to_schedule_d():
    from taxora.form1065_return import build

    q = sales_on_8949()
    q["form_8949"][0]["cost"] = "401"
    with pytest.raises((DiagnosticError, ValueError), match="Form 8949"):
        build(q)
    del q["schedule_d"]
    with pytest.raises((DiagnosticError, ValueError), match="schedule_d"):
        build(q)


def test_an_opportunity_fund_sale_is_still_refused():
    from taxora.form1065_return import build
    from taxora.individual_payroll import digest

    q = sales_on_8949()
    q["schedule_d"]["workpaper"]["qof_disposed"] = True
    q["schedule_d"]["digest"] = digest(q["schedule_d"]["workpaper"])
    assert "opportunity fund" in "; ".join(fa.not_printed(q, build(q)))
