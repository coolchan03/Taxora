"""Forms 1120-S and 1120: drafts are stamped; only an approved, complete return prints clean."""
import copy
import io

import pytest
from pypdf import PdfReader

from taxora import corporate_filing as cf
from taxora.diagnostics import DiagnosticError
from taxora.form1120_pdf import build_1120_pdf
from taxora.form1120s_pdf import build_1120s_pdf, default_template_dir
from taxora.print_set import PrintSetError
from test_form1120_return import tiny
from test_form1120_schedule_k import answers
from test_form1120s_return import ats5

TEMPLATES = default_template_dir()
needs_templates = pytest.mark.skipif(TEMPLATES is None, reason="pinned 2025 corporate PDFs not downloaded")

MAILING = {"street": "1 Main St", "city": "Austin", "state": "TX", "zip": "78701",
           "date_incorporated": "2020-01-15", "business_code": "541600"}


def s_case():
    """ATS 5 without the entries that call for forms this set does not print."""
    q = ats5()
    q["mailing"] = dict(MAILING, election_date="2020-02-01")
    return q


def c_case():
    """The small-corporation case with no cost of goods sold (no Form 1125-A) and its two statements."""
    q = tiny()
    q["schedule_k"] = answers()
    q["page1"].update(gross_receipts="150000", cost_of_goods_sold="0", payments="0")
    q["statements"] = {"p1:10": [{"description": "Miscellaneous income", "amount": "500"}],
                       "p1:26": [{"description": "Office expense", "amount": "31500"}]}
    q["mailing"] = {k: v for k, v in MAILING.items() if k != "business_code"}  # no such box on page 1
    return q


def pages(pdf):
    return [page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages]


def unstamped_pages(pdf):
    return [n for n, text in enumerate(pages(pdf)) if "NOT FOR FILING" not in text]


@needs_templates
def test_every_unapproved_c_corporation_page_is_stamped():
    _, pdf, manifest = build_1120_pdf(tiny(), TEMPLATES)
    assert unstamped_pages(pdf) == []
    assert "filing_copy" not in manifest


@needs_templates
def test_approved_c_corporation_prints_clean_with_its_address():
    q = c_case()
    approval = cf.approve("1120", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120", q))
    _, pdf, manifest = build_1120_pdf(q, TEMPLATES, approval=approval)
    text = pages(pdf)
    assert all("NOT FOR FILING" not in page for page in text)
    for value in ("1 Main St", "Austin", "TX", "78701", "2020-01-15"):
        assert value in text[0]
    assert manifest["filing_copy"] == {"reviewer": "R. Reviewer", "date": "2026-12-30"}


@needs_templates
def test_approval_lapses_when_the_address_changes():
    q = c_case()
    approval = cf.approve("1120", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120", q))
    changed = copy.deepcopy(q)
    changed["mailing"]["street"] = "2 Main St"
    with pytest.raises(DiagnosticError, match="changed since it was approved"):
        build_1120_pdf(changed, TEMPLATES, approval=approval)


@pytest.mark.parametrize("missing", ["street", "city", "state", "zip", "date_incorporated"])
def test_approval_needs_the_mailing_details(missing):
    q = c_case()
    del q["mailing"][missing]
    with pytest.raises(DiagnosticError, match=missing):
        cf.approve("1120", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120", q))


def test_a_line_that_says_attach_statement_needs_one_that_adds_up():
    values = {"1120": {(1, "26"): "100.00"}}
    assert any("line 26" in why for why in cf.unsupported("1120", values, {}))
    short = {"p1:26": [{"description": "Bank fees", "amount": "40.00"}]}
    assert any("add up" in why for why in cf.unsupported("1120", values, short))
    full = {"p1:26": [{"description": "Bank fees", "amount": "100.00"}]}
    assert cf.unsupported("1120", values, full) == []


def test_a_line_that_says_attach_a_form_needs_that_form_in_the_set():
    values = {"1120": {(1, "2"): "100.00"}}
    assert any("1125-A" in why for why in cf.unsupported("1120", values, {}))
    assert cf.unsupported("1120", dict(values, **{"1125a": {(1, "8"): "100.00"}}), {}) == []


@needs_templates
def test_a_filing_copy_takes_no_unapproved_attachments():
    q = c_case()
    approval = cf.approve("1120", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120", q))
    with pytest.raises(PrintSetError, match="filing copy"):
        build_1120_pdf(q, TEMPLATES, approval=approval, attachments={"4562": {(3, "44"): "1.00"}})


@needs_templates
def test_s_corporation_statement_pages_come_from_the_entered_items():
    q = s_case()
    lines = cf.statements("1120s", q)
    assert lines["p1:20"] == [{"description": "Other deductions per Attachment 2", "amount": "52938"}]
    assert lines["p1:5"] == [{"description": "Miscellaneous Income", "amount": "4860"}]
    _, pdf, _ = build_1120s_pdf(q, TEMPLATES, attachments={"4562": {(1, "17"): "11463.00"},
                                                          "4797": {(1, "17"): "5179.00"}})
    assert unstamped_pages(pdf) == []
    assert any("Other deductions per Attachment 2" in page for page in pages(pdf))


@pytest.mark.parametrize("form,case,part", [("1120", c_case, "schedule_k")])
def test_approval_needs_the_questions_answered(form, case, part):
    q = case()
    del q[part]
    with pytest.raises(DiagnosticError, match="questions are not answered"):
        cf.approve(form, q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest(form, q))


@needs_templates
def test_the_s_corporation_page_1_shows_the_number_of_shareholders():
    q = s_case()
    result = build_1120s_pdf(q, TEMPLATES, attachments={"4562": {(1, "17"): "11463.00"},
                                                        "4797": {(1, "17"): "5179.00"}})[0]
    assert cf.mailing_values("1120s", q, result)[(1, "w16")] == "2"


@needs_templates
def test_the_command_drafts_then_writes_a_corporate_filing_copy(tmp_path, capsys):
    import json

    from taxora import filing_approval

    source, out = tmp_path / "return.json", tmp_path / "return.pdf"
    source.write_text(json.dumps(c_case()), encoding="utf-8")
    assert filing_approval.main(["--form", "1120", str(source), str(out)]) == 0
    assert unstamped_pages(out.read_bytes()) == []
    digest = capsys.readouterr().out.split("Digest: ")[1].split()[0]
    assert filing_approval.main(["--form", "1120", str(source), str(out), "--reviewer", "R. Reviewer",
                                 "--digest", digest]) == 0
    assert all("NOT FOR FILING" not in page for page in pages(out.read_bytes()))


def approve_1120(q):
    return cf.approve("1120", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120", q))


def test_an_s_corporation_without_its_filing_entries_is_refused():
    q = s_case()
    with pytest.raises(DiagnosticError, match="filing"):
        cf.approve("1120s", q, reviewer="R", date="2026-12-30", digest=cf.digest("1120s", q))


EQUIPMENT = {"reviewed": True, "assets": [
    {"id": "truck", "placed": "2025-06-01", "years": 5, "basis": "1000", "treatment": "ineligible"}]}


@needs_templates
def test_a_1120_with_depreciation_prints_form_4562():
    q = c_case()
    q["page1"].pop("depreciation", None)
    q["page1"]["other_deductions"] = "31300"  # 200 of depreciation leaves income as it was
    q["statements"]["p1:26"][0]["amount"] = "31300"
    q["sources"] = {"form_4562": EQUIPMENT}
    _, pdf, manifest = build_1120_pdf(q, TEMPLATES)
    assert "4562" in [form["form"] for form in manifest["forms"]]
    values = cf._printed("1120", q, cf._build("1120", q))
    assert float(values["1120"][(1, "20")]) == 200
    assert float(values["4562"][(2, "22")]) == 200 and values["4562"][(1, "w1")] == q["header"]["name"]
    assert not any("sources" in why or "4562" in why for why in cf._problems_1120(q, cf._build("1120", q)))


@needs_templates
def test_a_1120_with_an_equipment_gain_prints_schedule_d():
    """A lathe held over a year sold for 1,000 over cost: section 1231 gain only, so Schedule D line 11."""
    q = c_case()
    full = ("gross_rents", "gross_royalties", "officer_compensation", "repairs", "bad_debts", "rents",
            "interest_expense", "depletion", "pension_plans", "employee_benefits", "energy_efficient_buildings",
            "charitable_contributions", "advertising", "nol_deduction", "special_deductions")
    q["page1"] = {**dict.fromkeys(full, "0"), **q["page1"]}
    for line in ("gain_4797", "capital_gain_net_income"):
        q["page1"].pop(line, None)
    q["page1"]["other_deductions"] = str(int(q["page1"]["other_deductions"]) + 1000)  # income stays as it was
    q["statements"]["p1:26"][0]["amount"] = str(int(q["statements"]["p1:26"][0]["amount"]) + 1000)
    q["sources"] = {"schedule_d": None, "form_4797": {"ordinary_only": True, "prior_1231_losses": "0", "sales": [
        {"description": "Lathe", "acquired": "2020-03-01", "sold": "2025-06-30", "price": "51000",
         "depreciation": "0", "cost": "50000", "selling_expense": "0", "reported": True}]}}
    result = cf._build("1120", q)
    values = cf._printed("1120", q, result)
    assert float(values["1120"][(1, "8")]) == 1000
    got = {line: float(values["1120sd"][(1, line)]) for line in ("11", "15", "17", "18")}
    assert got == {"11": 1000, "15": 1000, "17": 1000, "18": 1000}
    why = cf._problems_1120(q, result) + cf.unsupported("1120", values, cf.statements("1120", q))
    assert not any("chedule_d" in w or "Schedule D" in w or "4797" in w for w in why)
    del values["1120sd"]
    assert any("needs Schedule D (Form 1120)" in w
               for w in cf.unsupported("1120", values, cf.statements("1120", q)))
    _, _, manifest = build_1120_pdf(q, TEMPLATES, approval=cf.approve(
        "1120", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120", q)))
    assert {"4797", "1120sd"} <= {form["form"] for form in manifest["forms"]}
    from test_business_8949 import long_sale
    q["sources"]["schedule_d"] = {"form_8949": [long_sale(proceeds="60")]}  # no gain, so income stays
    _, _, manifest = build_1120_pdf(q, TEMPLATES, approval=cf.approve(
        "1120", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120", q)))
    assert "8949" in {form["form"] for form in manifest["forms"]}


def _set(path, value):
    def change(q):
        *parents, last = path.split(".")
        for key in parents:
            q = q.setdefault(key, {})
        q[last] = value
    return change


@pytest.mark.parametrize("change,why", [
    (_set("page1.payments", "4200"), "payments"),
    (_set("page1.dividends", "1000"), "dividends|line 28"),
    (_set("page1.nol_deduction", "1000"), "nol_deduction|29a"),
    (_set("page1.schedule_j_inputs", {"credit_lines": {"5b": "100"}}), "schedule_j_inputs"),
    (_set("page1.section1062_installment", "100"), "section1062_installment"),
    (_set("mailing.zip", "zz"), "zip"),
    (_set("mailing.state", "Texas!"), "state"),
    (_set("mailing.date_incorporated", "not a date"), "date_incorporated"),
    (_set("mailing.street", {"a": 1}), "street"),
    (_set("mailing.street", "1 Main St\nSuite"), "street"),
    (_set("mailing.city", "\u041c\u043e\u0441\u043a\u0432\u0430"), "city"),
    (_set("header.name", "N" * 90), "name"),
    (_set("statements", {"p1:26": [{"description": "", "amount": "31500"}]}), "statement"),
    (_set("statements", {"p1:26": [{"description": "Office", "amount": "sNaN"}]}), "statement"),
    (_set("statements", {"zz": [{"description": "Office", "amount": "1"}]}), "statement"),
    (_set("statements", {"p1:26": ["Office"]}), "statement"),
])
def test_a_1120_the_printer_cannot_finish_is_refused(change, why):
    q = c_case()
    change(q)
    with pytest.raises((DiagnosticError, ValueError), match=f"(?i){why}"):
        approve_1120(q)


@needs_templates
@pytest.mark.parametrize("form,case,build", [("1120", c_case, build_1120_pdf), ("1120s", s_case, build_1120s_pdf)])
def test_schedule_l_prints_in_the_open_columns(form, case, build):
    from taxora.form1120_pdf import schedule_l_values

    result = {"schedule_l": {"beginning": {"1": "20000", "10a": "30000", "10b": "-10000", "15": "40000"},
                             "ending": {"1": "5", "10a": "7", "10b": "-2", "15": "10"}}}
    values = schedule_l_values(result)
    page = min(page for page, _ in values)
    assert {key: int(float(value)) for (_, key), value in values.items()} == {
        "L1.b": 20000, "L10a.a": 30000, "L10b.a": 10000, "L10b.b": 20000, "L15.b": 40000,
        "L1.d": 5, "L10a.c": 7, "L10b.c": 2, "L10b.d": 5, "L15.d": 10}
    assert page == 6


@needs_templates
def test_the_s_corporation_k1_and_page_1_boxes():
    q = s_case()
    _, pdf, _ = build_1120s_pdf(q, TEMPLATES, attachments={"4562": {(1, "17"): "11463.00"},
                                                          "4797": {(1, "17"): "5179.00"}})
    k1 = next(text for text in pages(pdf) if "Schedule K-1" in text)
    assert "00-0000006" in k1 and "Mak A Desision" in k1  # boxes A and F1
