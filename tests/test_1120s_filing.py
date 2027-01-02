"""Form 1120-S filing copy: K-1 addresses and the Section 199A statement, otherwise refused."""
import copy

import pytest

from taxora import corporate_filing as cf
from taxora.diagnostics import DiagnosticError
from taxora.form1120s_pdf import build_1120s_pdf
from test_corporate_filing import TEMPLATES, needs_templates, pages, s_case
from test_form1120s_return import M2_SCOPE, balances, digest, period, workpaper

ADDRESS = {"street": "9 Oak Ave", "city": "Austin", "state": "TX", "zip": "78702"}


def case():
    """A service corporation with wages only: nothing that needs a form this set does not print."""
    q = s_case()
    for key in ("gain_form_4797", "other_income", "depreciation", "interest"):
        q["page1"][key] = "0"
    del q["page1"]["form4797_inputs"], q["page1"]["other_income_inputs"]
    del q["sources"]
    q["page1"].update(cost_of_goods_sold="0", compensation_officers="0", gross_receipts="200000", salaries="50000", rents="0", taxes_licenses="0", advertising="0",
                      other_deductions="0")
    q["page1"]["other_deductions_inputs"] = {"items": []}
    q["page1"]["excess_net_passive_inputs"]["gross_receipts"] = "200000"
    w = workpaper({"1": "150000"}, [period("2025-01-01", "2025-12-31", {"SH1": 50, "SH5": 50}, "stock-ledger")],
                  ["SH1", "SH5"], [], "150000")
    q["allocation"] = {"workpaper": w, "digest": digest(w)}
    q["schedule_l"] = {"beginning": balances({"1": "1000", "22": "1000"}),
                       "ending": balances({"1": "151000", "22": "1000", "24": "150000"})}
    q["schedule_m1"] = dict(dict.fromkeys(q["schedule_m1"], "0"), net_income_per_books="150000")
    q["schedule_m2"] = {"scope": dict.fromkeys(M2_SCOPE, True),
                        "beginning": {"a": "0", "b": "0", "c": "0", "d": "0"},
                        "tax_exempt_related_expenses": "0", "other_adjustments": []}
    q["mailing"]["irs_center"] = "Ogden, UT"
    q["shareholder_addresses"] = {pid: dict(ADDRESS) for pid in q["shareholders"]}
    q["section_199a"] = {"trade": "Pyrotechnics", "sstb": False, "qbi": "150000", "w2_wages": "50000", "ubia": "0"}
    return q


@needs_templates
def test_a_complete_s_corporation_return_can_be_approved_and_printed_clean():
    q = case()
    approval = cf.approve("1120s", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120s", q))
    text = pages(build_1120s_pdf(q, TEMPLATES, approval=approval)[1])
    assert all("NOT FOR FILING" not in page for page in text)


def refusal(q):
    with pytest.raises(DiagnosticError) as caught:
        cf.approve("1120s", q, reviewer="R. Reviewer", date="2026-12-30", digest=cf.digest("1120s", q))
    return str(caught.value)


@pytest.mark.parametrize("drop, word", [("shareholder_addresses", "address"), ("section_199a", "199A")])
def test_approval_needs_the_k1_details(drop, word):
    q = case()
    del q[drop]
    assert word in refusal(q)


def test_approval_needs_the_irs_center():
    q = case()
    del q["mailing"]["irs_center"]
    assert "irs_center" in refusal(q)


def test_print_only_parts_do_not_change_the_calculation():
    assert cf.core(case()).keys().isdisjoint({"shareholder_addresses", "section_199a", "mailing"})


def test_shares_of_199a_add_to_the_total():
    q = case()
    q["section_199a"]["qbi"] = "100.01"
    result = cf._build("1120s", q)
    shares = cf.section_199a_shares(q, result)
    assert sum(row["qbi"] for row in shares.values()) == __import__("decimal").Decimal("100.01")


@needs_templates
def test_k1_pages_carry_addresses_and_the_statement():
    q = case()
    text = "\n".join(pages(build_1120s_pdf(q, TEMPLATES)[1]))
    assert "9 Oak Ave" in text and "Austin, TX 78702" in text
    assert "Section 199A" in text and "75,000.00" in text and "STMT" in text
