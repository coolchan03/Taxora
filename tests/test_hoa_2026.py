"""A tax year 2026 Form 1120-H to mail.

Hand figures: interest 1,000 less repairs 100 is 900; less 100 is 800; 30% is 240; 200 paid leaves 40 owed.
"""
import io
import json
from pathlib import Path

import pytest
from pypdf import PdfReader

from taxora import filing_approval, hoa_2026 as h
from taxora.diagnostics import DiagnosticError

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "1120h-filing-2026-synthetic.json"
needs_form = pytest.mark.skipif(not h.template().is_file(), reason="official 2026 Form 1120-H not downloaded")


def case(**inputs):
    q = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    q["inputs"].update(inputs)
    return q


def pages(pdf):
    return [page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages]


def approval(q):
    return h.approve(q, reviewer="R. Reviewer", date="2027-01-02", digest=h.digest(q))


def managed():
    """Other income 50 and management fees 300, each with its statement."""
    q = case(other_income="50", other_deductions="300")
    q["items"][1]["amount"] = "1050"
    q["statements"] = {"7": [{"type": "Vending machines in the clubhouse, the pool house and both of the laundry rooms", "amount": "50"}], "15": [{"type": "Management", "amount": "300"}]}
    q["overpayment"] = {"credit": "0", "refund": "35"}   # 1,050 - 400 - 100 = 550; 30% is 165; 200 paid
    return q


def test_the_lines_match_the_hand_figures():
    values = h.figure(case())
    assert [values[1, n] for n in ("B", "C", "D", "E", "2", "8", "10", "16", "17", "19", "20", "22", "23b", "23g", "24", "25")] == [
        "9000.00", "900.00", "1000.00", "0.00", "1000.00", "1000.00", "100.00", "100.00", "900.00", "800.00", "240.00", "240.00",
        "200.00", "200.00", "40.00", "0.00"]
    assert values[1, "cb_residential"] == "X" and values[1, "w_name"] == "Synthetic HOA"


def test_a_timeshare_pays_32_percent():
    q = case(association_type="timeshare")
    q["eligibility"]["type_confirmed"] = "timeshare"
    q["items"][0]["category"] = "assessment_timeshare"
    values = h.figure(q)
    assert values[1, "20"] == "256.00" and values[1, "cb_timeshare"] == "X"


def test_an_overpayment_is_split_and_can_be_deposited():
    q = case(estimated_payments="400")
    with pytest.raises(DiagnosticError, match="26"):
        h.figure(q)
    q["overpayment"] = {"credit": "60", "refund": "100", "deposit": {
        "routing": "111000025", "account": "123456", "kind": "savings", "domestic_institution": True, "ein_received": True}}
    values = h.figure(q)
    assert [values[1, n] for n in ("25", "26a", "26b", "26c", "26e", "cb_savings")] == ["160.00", "60.00", "100.00", "111000025", "123456", "X"]


@needs_form
def test_a_draft_is_stamped_and_an_approved_copy_is_clean():
    q = managed()
    draft, final = pages(h.build_pdf(q)), pages(h.build_pdf(q, approval=approval(q)))
    assert len(draft) == len(final) >= 2 and all("NOT FOR FILING" in text for text in draft)
    assert not any("NOT FOR FILING" in text or "DRAFT" in text for text in final)
    assert "2026" in final[0] and any("Management" in text for text in final[1:]) and any("both of the laundry rooms" in " ".join(text.split()) for text in final[1:])


def test_approval_covers_one_exact_return():
    q = case()
    record = approval(q)
    q["identity"]["street"] = "2 Test St"
    with pytest.raises(DiagnosticError, match="changed"):
        h.check(record, q)
    with pytest.raises(DiagnosticError, match="changed"):
        h.approve(q, reviewer="R", date="2027-01-02", digest=record["digest"])


@pytest.mark.parametrize("change,why", [
    (lambda q: q["inputs"].update(capital_gain="5"), "Schedule D"),
    (lambda q: q["inputs"].update(depreciation="5"), "Form 4562"),
    (lambda q: q["inputs"].update(tax_credits="5"), "credit"),
    (lambda q: q["inputs"].update(fuel_credit="5"), "Form 4136"),
    (lambda q: q["inputs"].update(backup_withholding="5"), "ithholding"),
    (lambda q: q["inputs"].pop("interest"), "interest"),
    (lambda q: q["inputs"].update(other="1"), "other"),
    (lambda q: q.update(form_4562={}), "form_4562"),
    (lambda q: q.update(qualifying_expenditures="800"), "qualif"),
    (lambda q: q["inputs"].update(interest="999"), "line 8"),
    (lambda q: q["inputs"].update(other_deductions="5"), "line 15"),
    (lambda q: q["eligibility"].update(elect_528=False), "election"),
    (lambda q: q["identity"].update(ein=""), "ein"),
    (lambda q: q["identity"].update(zip="abc"), "zip"),
    (lambda q: q.update(tax_exempt_interest="-1"), "line E"),
    (lambda q: q.pop("expenditures"), "expenditures"),
    (lambda q: q.update(tax_year=2025), "2026"),
])
def test_what_it_cannot_finish_is_refused(change, why):
    q = case()
    change(q)
    with pytest.raises(DiagnosticError, match=why):
        h.figure(q)


@needs_form
def test_the_command_picks_the_year_and_says_what_is_unconfirmed(tmp_path, capsys):
    out = tmp_path / "out.pdf"
    args = ["--form", "1120h", str(EXAMPLE), str(out)]
    assert filing_approval.main(args) == 0
    said = capsys.readouterr().out
    assert "UNVERIFIED" in said and "instructions" in said
    assert filing_approval.main([*args, "--reviewer", "R", "--digest", said.split("Digest: ")[1].split()[0]]) == 0
    assert "UNVERIFIED" in capsys.readouterr().out and "NOT FOR FILING" not in "".join(pages(out.read_bytes()))


def test_the_2026_lines_match_the_irs_test_return():
    """IRS 2026 Form 1120-H test scenario 10 (irs.gov/pub/irs-efile/ty26-1120h-ats-scenario-10.pdf, read as a stored copy).

    The copy gives the amounts without their lines; the lines are those of the same scenario for 2025.
    """
    from taxora.business_2026 import form1120h
    given = {line: "0" for line in h.ENTRIES}
    given.update({"1": "1000100", "3": "9000000", "9": "1000000", "10": "1000000", "11": "1000000"})
    lines = form1120h(given, timeshare=False, qualifies=True, reviewed=True)["lines"]
    assert [int(lines[n]) for n in ("8", "16", "17", "19", "20", "22", "24")] == [
        10000100, 3000000, 7000100, 7000000, 2100000, 2100000, 2100000]


@needs_form
def test_the_app_makes_the_2026_copy_from_the_same_menu(tmp_path):
    from taxora import filing_copy
    draft = filing_copy.make("1120h", EXAMPLE, tmp_path / "d.pdf")
    made = filing_copy.make("1120h", EXAMPLE, tmp_path / "f.pdf", reviewer="R", digest=draft["digest"])
    assert "UNVERIFIED" in draft["message"] and "UNVERIFIED" in made["message"]
