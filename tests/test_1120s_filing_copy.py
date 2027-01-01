"""Form 1120-S copy to mail: what it prints, and everything it refuses."""
import copy
import io
import json
from decimal import Decimal

import pytest
from pypdf import PdfReader

from taxora import corporate_filing as cf
from taxora.diagnostics import DiagnosticError
from taxora.form1120s_pdf import build_1120s_pdf, default_template_dir
from taxora.individual_payroll import digest as workpaper_digest
from test_corporate_filing import MAILING, pages
from test_form1120s_return import ats5, payment, period, workpaper

TEMPLATES = default_template_dir()
needs_templates = pytest.mark.skipif(TEMPLATES is None, reason="pinned 2025 corporate PDFs not downloaded")
HOME = {"street": "5 Oak Ave", "city": "Austin", "state": "TX", "zip": "78702"}


def mail_case():
    """ATS 5 without depreciation, section 179, rental or property sales (synthetic addresses and wages)."""
    q = ats5()
    q["page1"].update(gain_form_4797="0", depreciation="0", estimated_payments="1000", returns_allowances="0")
    q["page1"].pop("form4797_inputs")
    w = workpaper({"1": "83760", "16a": "486", "16c": "486", "16d": "35987"},
                  [period("2025-01-01", "2025-12-31", {"SH1": 50, "SH5": 50}, "stock-ledger")],
                  ["SH1", "SH5"], [payment("1", "SH1", "17993"), payment("2", "SH5", "17994")], "83760")
    q["allocation"] = {"workpaper": w, "digest": workpaper_digest(w)}
    q["schedule_m1"].update(net_income_per_books="83760", income_k_not_books="0", deductions_k_not_books="0")
    q["schedule_m2"]["other_adjustments"] = []
    q["mailing"] = dict(MAILING, election_date="2020-02-01")
    row = lambda text, amount: [{"description": text, "amount": amount}]
    q["statements"] = {"p4:L9.b": row("Land held for sale", "1000"), "p4:L14.b": row("Deposits", "913"),
                       "p4:L18.b": row("Payroll tax payable", "9636"), "p4:L6.d": row("Costs over billings", "277976"),
                       "p4:L18.d": row("Customer deposits", "251816"), "p5:M1.5": row("Municipal bond interest", "486")}
    q["filing"] = {
        "electing": False, "item_h": [], "irs_center": "Kansas City, MO 64999", "credited_to_2026": "400",
        "shareholder_addresses": {"SH1": dict(HOME), "SH5": dict(HOME, street="9 Elm St", suite="Apt 2")},
        "gross_receipts_448c": "not required",
        "section_199a": {"reviewed": True, "qualified_reit_dividends": "0", "qualified_ptp_income": "0",
                         "businesses": [{"name": "Fireworks displays", "sstb": False, "qbi": "83760",
                                         "w2_wages": "135504.01", "ubia": "69395"}]},
    }
    return q


def approve(q):
    return cf.approve("1120s", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120s", q))


def printed(q):
    return cf._printed("1120s", q, cf._build("1120s", q))


def test_page_1_shows_receipts_payments_refund_and_the_election_answer():
    page = printed(mail_case())["1120s"]
    assert Decimal(page[(1, "w17")]) == 1124560 and Decimal(page[(1, "24a")]) == 1000
    assert Decimal(page[(1, "27")]) == 1000
    assert Decimal(page[(1, "w19")]) == 400 and Decimal(page[(1, "28b")]) == 600
    assert page[(1, "cb3")] == "X" and (1, "cb2") not in page


def test_each_k1_shows_both_addresses_the_irs_center_and_the_section_199a_code():
    first, second = printed(mail_case())["1120ssk"]
    assert first[(1, "B")] == "Great Atomic Pyrotechnics & Design, Inc.\n1 Main St\nAustin, TX 78701"
    assert first[(1, "C")] == "Kansas City, MO 64999"
    assert first[(1, "F1")] == "Mak A Desision\n5 Oak Ave\nAustin, TX 78702"
    assert second[(1, "F1")] == "Issa Salesbury\n9 Elm St Apt 2\nAustin, TX 78702"
    assert first[(1, "F3")] == "Individual"
    assert (first[(1, "17.1.code")], first[(1, "17.1.amount")]) == ("V*", "STMT")


def test_section_199a_wages_follow_the_year_and_property_follows_the_last_day():
    q = mail_case()
    w = workpaper({"1": "83760", "16a": "486", "16c": "486", "16d": "35987"},
                  [period("2025-01-01", "2025-03-14", {"SH1": 100}, "a"),
                   period("2025-03-15", "2025-12-31", {"SH1": 25, "SH5": 75}, "b")],
                  ["SH1", "SH5"], [payment("1", "SH1", "17993"), payment("2", "SH5", "17994")], "83760")
    q["allocation"] = {"workpaper": w, "digest": workpaper_digest(w)}
    got = cf.section_199a(q)
    # SH1: 73/365 of the year at 100% and 292/365 at 25% = 40%
    assert got["SH1"]["businesses"][0]["qbi"] == "33504.00"
    assert got["SH1"]["businesses"][0]["w2_wages"] == "54201.60"
    assert got["SH1"]["businesses"][0]["ubia"] == "17348.75"
    assert got["SH5"]["businesses"][0]["ubia"] == "52046.25"


def test_a_shareholder_who_left_gets_a_final_k1():
    q = mail_case()
    w = workpaper({"1": "83760", "16a": "486", "16c": "486", "16d": "35987"},
                  [period("2025-01-01", "2025-06-30", {"SH1": 50, "SH5": 50}, "a"),
                   period("2025-07-01", "2025-12-31", {"SH5": 100}, "b")],
                  ["SH1", "SH5"], [payment("1", "SH1", "17993"), payment("2", "SH5", "17994")], "83760")
    q["allocation"] = {"workpaper": w, "digest": workpaper_digest(w)}
    first, second = printed(q)["1120ssk"]
    assert first[(1, "final")] == "X" and (1, "final") not in second


def test_reported_gross_receipts_are_shared_out_under_code_ac():
    q = mail_case()
    q["filing"]["gross_receipts_448c"] = "1129420"
    first, _ = printed(q)["1120ssk"]
    assert first[(1, "17.2.code")] == "AC" and Decimal(first[(1, "17.2.amount")]) == 564710


@needs_templates
def test_an_approved_s_corporation_prints_clean_with_its_statements():
    q = mail_case()
    _, pdf, manifest = build_1120s_pdf(q, TEMPLATES, approval=approve(q))
    text = pages(pdf)
    assert all("NOT FOR FILING" not in page for page in text)
    assert manifest["filing_copy"]["reviewer"] == "R. Reviewer"
    k1s = [page for page in text if "Schedule K-1" in page and "5 Oak Ave" in page or "9 Elm St" in page]
    assert len(k1s) >= 2
    found = [page for page in text if "Section 199A" in page and "Fireworks displays" in page]
    assert len(found) == 2
    assert "41,880.00" in found[0] and "67,752.01" in found[0] + found[1] and "34,697.50" in found[0]
    assert any("Schedule L, line 18, column (d)" in page and "251816" in page.replace(",", "") for page in text)
    assert sum("won't receive a Schedule K-3" in page for page in text) == 2


@needs_templates
def test_a_draft_of_the_same_return_is_stamped():
    _, pdf, manifest = build_1120s_pdf(mail_case(), TEMPLATES)
    assert all("NOT FOR FILING" in page for page in pages(pdf)) and "filing_copy" not in manifest


@needs_templates
def test_the_command_writes_an_s_corporation_filing_copy(tmp_path, capsys):
    from taxora import filing_approval

    source, out = tmp_path / "return.json", tmp_path / "return.pdf"
    source.write_text(json.dumps(mail_case()), encoding="utf-8")
    assert filing_approval.main(["--form", "1120s", str(source), str(out)]) == 0
    digest = capsys.readouterr().out.split("Digest: ")[1].split()[0]
    assert filing_approval.main(["--form", "1120s", str(source), str(out), "--reviewer", "R", "--digest", digest]) == 0
    assert all("NOT FOR FILING" not in page.extract_text() for page in PdfReader(io.BytesIO(out.read_bytes())).pages)


GONE = object()


def _set(path, value):
    def change(q):
        *parents, last = path.split("/")
        for key in parents:
            q = q[int(key)] if isinstance(q, list) else q.setdefault(key, {})
        if value is GONE:
            del q[last]
        else:
            q[last] = value
    return change


@pytest.mark.parametrize("change,why", [
    (_set("filing", GONE), "filing"),
    (_set("filing/surprise", 1), "surprise"),
    (_set("filing/electing", GONE), "electing"),
    (_set("filing/electing", "no"), "electing"),
    (_set("filing/electing", True), "Form 2553"),
    (_set("filing/item_h", GONE), "item_h"),
    (_set("filing/item_h", ["moved"]), "item_h"),
    (_set("filing/irs_center", ""), "irs_center"),
    (_set("filing/irs_center", "e-file"), "irs_center"),
    (_set("filing/credited_to_2026", GONE), "credited_to_2026"),
    (_set("filing/credited_to_2026", "1000.01"), "credited_to_2026"),
    (_set("filing/shareholder_addresses/SH5", GONE), "SH5"),
    (_set("filing/shareholder_addresses/SH5/zip", "zz"), "zip"),
    (_set("filing/shareholder_addresses/SH5/street", ""), "street"),
    (_set("filing/gross_receipts_448c", GONE), "gross_receipts_448c"),
    (_set("filing/gross_receipts_448c", "maybe"), "gross_receipts_448c"),
    (_set("filing/section_199a", GONE), "section_199a"),
    (_set("filing/section_199a/reviewed", False), "section_199a"),
    (_set("filing/section_199a/businesses", []), "section_199a"),
    (_set("filing/section_199a/businesses/0/w2_wages", ""), "w2_wages"),
    (_set("filing/section_199a/businesses/0/sstb", None), "sstb"),
    (_set("mailing/election_date", GONE), "election_date"),
    (_set("mailing/state", "Texas"), "state"),
    (_set("schedule_b", GONE), "open items"),
    (_set("page1/estimated_penalty", "10"), "line 25"),
    (_set("page1/elective_payment_3800", "10"), "24d"),
    (_set("page1/fuel_credit", "10"), "24c|4136"),
    (_set("statements/p4:L18.d", GONE), "L18.d"),
    (_set("statements/p5:M1.5", GONE), "Schedule M-1 line 5"),
])
def test_an_s_corporation_the_printer_cannot_finish_is_refused(change, why):
    q = copy.deepcopy(mail_case())
    change(q)
    with pytest.raises((DiagnosticError, ValueError), match=f"(?i){why}"):
        approve(q)


@pytest.mark.parametrize("change,why", [
    ({"schedule_k": {"12b": "600"}}, "line 12b"),
    ({"schedule_k": {"7": "5"}}, "line 7"),
    ({"schedule_b": {"9": True}}, "question 9"),
    ({"total": "10000000"}, "Schedule M-3"),
])
def test_results_that_call_for_other_forms_are_refused(change, why):
    q = mail_case()
    result = cf._build("1120s", q)
    result["schedule_k"].update({k: Decimal(v) for k, v in change.get("schedule_k", {}).items()})
    result["schedule_b"].update(change.get("schedule_b", {}))
    if "total" in change:
        result["header_items"]["F"] = Decimal(change["total"])
    assert any(why in problem for problem in cf._problems_1120s(q, result))


def depreciation_case(pressed=1):
    """mail_case with a 5-year truck depreciated and `pressed` presses expensed under section 179."""
    q = mail_case()
    asset = lambda name, basis: {"id": name, "placed": "2025-06-01", "years": 5, "basis": basis,
                                 "treatment": "ineligible"}
    presses = [f"press{n}" for n in range(pressed)]
    q["page1"].pop("depreciation")
    q["sources"]["form_4562"] = {
        "reviewed": True, "assets": [asset("truck", "10000"), *(asset(name, "1000") for name in presses)],
        "section179": {"eligible": dict.fromkeys(presses, "1000"), "active_income": "90000", "carryover": "0",
                       "confirmed": True}}
    expensed = str(1000 * pressed)
    w = workpaper({"1": "81760", "11": expensed, "16a": "486", "16c": "486", "16d": "35987"},
                  [period("2025-01-01", "2025-12-31", {"SH1": 50, "SH5": 50}, "stock-ledger")],
                  ["SH1", "SH5"], [payment("1", "SH1", "17993"), payment("2", "SH5", "17994")], "81760")
    q["allocation"] = {"workpaper": w, "digest": workpaper_digest(w)}
    q["schedule_m1"]["net_income_per_books"] = str(81760 - 1000 * pressed)
    return q


def test_page_1_prints_the_depreciation_figured_on_form_4562():
    assert Decimal(printed(depreciation_case())["1120s"][(1, "14")]) == 2000


def sale(name, acquired, price, depreciation, cost):
    return {"description": name, "acquired": acquired, "sold": "2025-06-30", "price": price, "cost": cost,
            "depreciation": depreciation, "selling_expense": "0", "reported": False}


def sale_case():
    """mail_case with a lathe sold at a gain (40,000 recapture, 10,000 section 1231), a press sold at a
    2,000 loss and a drill held four months sold for 500 more than it cost."""
    q = mail_case()
    q["page1"].pop("gain_form_4797")
    q["sources"]["form_4797"] = {"ordinary_only": True, "no_section_179": True, "sales": [
        sale("Lathe", "2020-03-01", "60000", "40000", "50000"), sale("Press", "2021-01-01", "1000", "2000", "5000"),
        sale("Drill", "2025-03-01", "1500", "0", "1000")]}
    w = workpaper({"1": "124260", "9": "8000", "16a": "486", "16c": "486", "16d": "35987"},
                  [period("2025-01-01", "2025-12-31", {"SH1": 50, "SH5": 50}, "stock-ledger")],
                  ["SH1", "SH5"], [payment("1", "SH1", "17993"), payment("2", "SH5", "17994")], "124260")
    q["allocation"] = {"workpaper": w, "digest": workpaper_digest(w)}
    q["schedule_m1"]["net_income_per_books"] = "132260"
    return q


def test_equipment_sales_fill_form_4797_the_way_an_s_corporation_reports_them():
    values = printed(sale_case())
    form = values["4797"]
    got = {line: Decimal(form[(1, line)]) for line in ("6", "7", "13", "17")}
    assert got == {"6": 10000, "7": 8000, "13": 40000, "17": 40500}
    assert not {(1, line) for line in ("8", "9", "11", "12")} & set(form)  # the form says to skip these
    assert Decimal(values["1120s"][(1, "4")]) == 40500 and Decimal(values["1120s"][(3, "9")]) == 8000
    assert Decimal(values["1120ssk"][0][(1, "9")]) == 4000


@pytest.mark.parametrize("change,why", [
    (("no_section_179", False), "section 179"),
    (("prior_1231_losses", "5"), "line 8"),
])
def test_sales_an_s_corporation_reports_elsewhere_are_refused(change, why):
    q = sale_case()
    q["sources"]["form_4797"][change[0]] = change[1]
    with pytest.raises((DiagnosticError, ValueError), match=why):
        cf._build("1120s", q)


def test_schedule_k_line_9_must_equal_form_4797_line_7():
    q = sale_case()
    w = q["allocation"]["workpaper"]
    w["schedule_k"]["9"]["amount"] = "7999"
    q["allocation"]["digest"] = workpaper_digest(w)
    with pytest.raises((DiagnosticError, ValueError), match="line 9 does not equal Form 4797|Schedule M-1"):
        cf._build("1120s", q)


@needs_templates
def test_a_return_with_equipment_sales_can_be_mailed():
    q = sale_case()
    _, _, manifest = build_1120s_pdf(q, TEMPLATES, approval=approve(q))
    assert "4797" in [form["form"] for form in manifest["forms"]]


def test_depreciation_and_section_179_fill_form_4562():
    form = printed(depreciation_case())["4562"]
    assert form[(1, "w1")] == "Great Atomic Pyrotechnics & Design, Inc." and form[(1, "w3")] == "00-0000006"
    assert (form[(1, "w4")], Decimal(form[(1, "w6")]), Decimal(form[(1, "12")])) == ("press0", 1000, 1000)
    assert Decimal(form[(1, "w17")]) == 10000 and Decimal(form[(1, "w21")]) == 2000  # 5-year row
    assert Decimal(form[(2, "22")]) == 2000  # i4562 line 22: an S corporation leaves out line 12


@needs_templates
def test_a_return_with_form_4562_can_be_mailed():
    q = depreciation_case(pressed=3)
    _, pdf, manifest = build_1120s_pdf(q, TEMPLATES, approval=approve(q))
    assert "4562" in [form["form"] for form in manifest["forms"]]
    text = pages(pdf)
    assert all("NOT FOR FILING" not in page for page in text)
    assert any("Form 4562, line 6" in page and "press2" in page for page in text)


def rental_case(**expenses):
    """mail_case with one rental house: 12,000 of rent less 2,000 of taxes."""
    from test_form8825 import prop, q as rentals

    q = mail_case()
    x = dict(rentals([prop("P1", **{"10": "2000", **expenses})]), filer="s_corporation")
    q["form8825"] = {"workpaper": x, "digest": workpaper_digest(x)}
    w = workpaper({"1": "83760", "2": "10000", "16a": "486", "16c": "486", "16d": "35987"},
                  [period("2025-01-01", "2025-12-31", {"SH1": 50, "SH5": 50}, "stock-ledger")],
                  ["SH1", "SH5"], [payment("1", "SH1", "17993"), payment("2", "SH5", "17994")], "83760")
    q["allocation"] = {"workpaper": w, "digest": workpaper_digest(w)}
    q["schedule_m1"]["net_income_per_books"] = "93760"
    return q


@needs_templates
def test_a_return_with_a_rental_can_be_mailed():
    q = rental_case()
    result, _, manifest = build_1120s_pdf(q, TEMPLATES, approval=approve(q))
    assert result["open_items"] == []
    assert "8825" in [form["form"] for form in manifest["forms"]]
    assert Decimal(printed(q)["8825"][(1, "23")]) == 10000


def test_rental_income_counts_in_total_receipts():
    assert cf._build("1120s", rental_case())["total_receipts"] == cf._build("1120s", mail_case())["total_receipts"] + 12000


def test_schedule_k_line_2_must_equal_form_8825():
    q = rental_case()
    q["form8825"]["workpaper"]["properties"][0]["amounts"]["10"] = "2001"
    q["form8825"]["digest"] = workpaper_digest(q["form8825"]["workpaper"])
    with pytest.raises((DiagnosticError, ValueError), match="Form 8825"):
        cf._build("1120s", q)


def test_rental_depreciation_needs_an_answer_about_form_4562():
    q = rental_case(**{"10": "0", "14": "2000"})
    with pytest.raises(DiagnosticError, match="rental_form_4562"):
        approve(q)
    q["filing"]["rental_form_4562"] = "not required"
    approve(q)


def gains_case():
    """mail_case with stock sold: a 300 short-term loss, a 900 long-term gain and 100 of fund distributions."""
    q = mail_case()
    q["sources"]["schedule_d"] = {"short_proceeds": "700", "short_basis": "1000", "long_proceeds": "2900",
                                  "long_basis": "2000", "distributions": "100", "direct_only": True}
    w = workpaper({"1": "83760", "7": "-300", "8a": "1000", "16a": "486", "16c": "486", "16d": "35987"},
                  [period("2025-01-01", "2025-12-31", {"SH1": 50, "SH5": 50}, "stock-ledger")],
                  ["SH1", "SH5"], [payment("1", "SH1", "17993"), payment("2", "SH5", "17994")], "83760")
    q["allocation"] = {"workpaper": w, "digest": workpaper_digest(w)}
    q["schedule_m1"]["net_income_per_books"] = "84460"
    return q


@needs_templates
def test_a_return_with_stock_sales_prints_schedule_d_and_can_be_mailed():
    q = gains_case()
    form = printed(q)["1120ssd"]
    got = {line: Decimal(form[(1, line)]) for line in ("1a.d", "1a.e", "1a.h", "7", "8a.h", "13", "15")}
    assert got == {"1a.d": 700, "1a.e": 1000, "1a.h": -300, "7": -300, "8a.h": 900, "13": 100, "15": 1000}
    assert form[(1, "cb2")] == "X" and form[(1, "w2")] == "00-0000006"
    _, _, manifest = build_1120s_pdf(q, TEMPLATES, approval=approve(q))
    assert "1120ssd" in [item["form"] for item in manifest["forms"]]


@needs_templates
def test_form_8949_sales_print_and_can_be_mailed():
    from test_business_8949 import long_sale, sale

    q = gains_case()
    q["sources"]["schedule_d"] = {"form_8949": [sale(cost="400"), long_sale(proceeds="1100", cost="100")]}
    _, _, manifest = build_1120s_pdf(q, TEMPLATES, approval=approve(q))
    assert {"1120ssd", "8949"} <= {item["form"] for item in manifest["forms"]}


@pytest.mark.parametrize("line,amount", [("7", "-299"), ("8a", "999")])
def test_schedule_k_gains_must_equal_schedule_d(line, amount):
    q = gains_case()
    q["allocation"]["workpaper"]["schedule_k"][line]["amount"] = amount
    q["allocation"]["digest"] = workpaper_digest(q["allocation"]["workpaper"])
    change = Decimal(amount) - {"7": -300, "8a": 1000}[line]
    q["schedule_m1"]["net_income_per_books"] = str(84460 + change)
    with pytest.raises((DiagnosticError, ValueError), match="Schedule D"):
        cf._build("1120s", q)


def test_the_example_file_is_this_return():
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "examples" / "1120s-filing-2025-synthetic.json"
    assert json.loads(path.read_text(encoding="utf-8")) == json.loads(json.dumps(mail_case()))
