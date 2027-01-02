"""Simple 2025 Form 1040: drafts are stamped; only an approved, complete return prints clean.

Hand figures (2025 rates, Tax Table midpoint of the $50 bracket):
single, wages 60,000: 60,000 - 15,750 = 44,250; 1,192.50 + 12% x (44,275 - 11,925) = 5,074.50 -> 5,075.
joint, wages 100,000: 100,000 - 31,500 = 68,500; 2,385 + 12% x (68,525 - 23,850) = 7,746.
"""
import io
import json
from decimal import Decimal

import pytest
from pypdf import PdfReader

from taxora import filing_approval, filing_copy, individual_filing as f, individual_simple
from taxora.diagnostics import DiagnosticError
from taxora.form1040_pdf import default_template_dir

TEMPLATES = default_template_dir()
needs_templates = pytest.mark.skipif(TEMPLATES is None, reason="pinned 2025 Form 1040 not downloaded")

NONE_APPLY = {name: False for name in f.CONFIRM_NOT}


def single():
    return {"filing_status": "single",
            "taxpayer": {"first": "Sam", "last": "Sample", "ssn": "000-00-0001", "occupation": "Teacher"},
            "address": {"street": "1 Main St", "city": "Austin", "state": "TX", "zip": "78701"},
            "digital_assets": False, "confirm": dict(NONE_APPLY),
            "income": {"wages": "60000", "medicare_wages": "60000"}, "payments": {"w2_withholding": "6000"}}


def joint():
    q = single()
    q.update(filing_status="mfj", income={"wages": "100000", "medicare_wages": "100000"}, payments={"w2_withholding": "7000"},
             spouse={"first": "Pat", "last": "Sample", "ssn": "000-00-0002", "occupation": "Nurse"})
    return q


def approve(q):
    """Approve with the module the program would pick for this return file."""
    module = individual_simple if individual_simple.wants(q) else f
    return module.approve(q, reviewer="R. Reviewer", date="2026-03-01", digest=module.digest(q))


def pages(pdf):
    return [p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages]


@pytest.mark.parametrize("case,tax,refund,owed", [(single, 5075, 925, 0), (joint, 7746, 0, 746)])
def test_the_tax_matches_the_hand_figure(case, tax, refund, owed):
    lines = f.compute(case())
    assert [Decimal(lines[n]) for n in ("16", "34", "37")] == [tax, refund, owed]


@needs_templates
def test_draft_pages_are_stamped_and_the_filing_copy_is_not():
    q = single()
    assert all("NOT FOR FILING" in t for t in pages(f.build_pdf(q, TEMPLATES)))
    clean = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert len(clean) == 2 and all("NOT FOR FILING" not in t for t in clean)


@needs_templates
def test_the_filing_copy_names_the_taxpayer_and_shows_the_amounts():
    q = joint()
    pdf = f.build_pdf(q, TEMPLATES, approval=approve(q))
    shown = [str(a.get_object().get("/V", "")) for p in PdfReader(io.BytesIO(pdf)).pages
             for a in p.get("/Annots", [])] + pages(pdf)
    text = " ".join(shown)
    text += " " + "".join(text.split())  # SSNs print one digit per cell
    for value in ("Sam", "Sample", "000000001", "Pat", "000000002", "1 Main St", "Austin", "78701", "Teacher",
                  "Nurse", "100,000", "7,746"):
        assert value in text.replace(".00", "") or value.replace(",", "") in text, value


def test_approval_lapses_when_the_return_changes():
    q = single()
    approval = approve(q)
    q["address"]["street"] = "2 Main St"
    with pytest.raises(DiagnosticError, match="changed since it was approved"):
        f.check(approval, q)


def _set(path, value):
    def change(q):
        *parents, last = path.split(".")
        for key in parents:
            q = q.setdefault(key, {})
        q[last] = value
    return change


@pytest.mark.parametrize("change,why", [
    (_set("confirm.age_65_or_blind", True), "age_65_or_blind"),
    (_set("confirm.has_dependents", True), "has_dependents"),
    (_set("confirm.claims_earned_income_credit", True), "claims_earned_income_credit"),
    (lambda q: q["confirm"].pop("foreign_accounts"), "foreign_accounts"),
    (_set("income.interest", "1500.01"), "Schedule B"),
    (_set("income.dividends", "2000"), "Schedule B"),
    (_set("income.wages", "500001"), "500,000"),
    (_set("income.self_employment", "1"), "self_employment"),
    (_set("income.qualified_dividends", "10"), "qualified"),
    (_set("income.wages", "-5"), "wages"),
    (_set("income.wages", "NaN"), "wages"),
    (_set("taxpayer.ssn", "123"), "ssn"),
    (_set("taxpayer.first", ""), "first"),
    (_set("address.zip", "abc"), "zip"),
    (_set("digital_assets", "no"), "digital_assets"),
    (_set("filing_status", "mfs"), "separate|filing_status"),
])
def test_a_return_it_cannot_finish_is_refused(change, why):
    q = single()
    change(q)
    with pytest.raises((DiagnosticError, ValueError), match=why):
        approve(q)


def test_a_joint_return_needs_the_spouse():
    q = joint()
    del q["spouse"]
    with pytest.raises((DiagnosticError, ValueError), match="spouse"):
        approve(q)


@needs_templates
def test_the_command_drafts_then_writes_the_filing_copy(tmp_path, capsys):
    source, out = tmp_path / "in.json", tmp_path / "out.pdf"
    source.write_text(json.dumps(single()), encoding="utf-8")
    assert filing_approval.main(["--form", "1040", str(source), str(out)]) == 0
    digest = capsys.readouterr().out.split("Digest: ")[1].split()[0]
    assert filing_approval.main(["--form", "1040", str(source), str(out), "--reviewer", "R", "--digest", digest]) == 0
    assert all("NOT FOR FILING" not in t for t in pages(out.read_bytes()))


def child(first, born, **change):
    return {"first": first, "last": "Sample", "ssn": "000-00-00" + str(10 + len(first)), "relationship": "Child",
            "birth_date": born, "lived_with_you": True, "lived_in_us": True, "student": False, "disabled": False,
            "qualifying_child": True, "us_citizen_national_or_resident": True, "ssn_valid_for_work": True, **change}


CLAIMS = {"filer_ssns_valid_for_work": True, "no_form_8862": True, "form_8867": "not a paid preparer"}


def family():
    """Joint, 100,000 of wages, a child of 8 and a student of 18: tax 7,746 less 2,200 and 500."""
    q = joint()
    q["dependents"] = [child("Ann", "2017-05-01"), child("Benny", "2007-02-01", student=True)]
    q["confirm"]["has_dependents"] = True
    q["claims"] = dict(CLAIMS)
    return q


def household():
    """Head of household, 62,000 of wages, three children under 17.

    62,000 - 23,625 = 38,375; 1,700 + 12% x (38,375 - 17,000) = 4,265. Of the 6,600 credit 4,265 covers the tax;
    the smaller of 2,335 and 5,100 is refundable, within 15% x (62,000 - 2,500) = 8,925.
    """
    q = single()
    q.update(filing_status="hoh", income={"wages": "62000", "medicare_wages": "62000"}, payments={"w2_withholding": "3000"},
             dependents=[child("Ann", "2017-05-01"), child("Benny", "2015-05-01"), child("Carlos", "2009-01-01")])
    q["confirm"]["has_dependents"] = True
    q["claims"] = {**CLAIMS, "unmarried_on_dec_31": True, "paid_over_half_of_home_costs": True}
    return q


def saver():
    """Single, 60,000 of wages and 2,000 of interest: 46,250 taxed at 1,192.50 + 12% x (46,275 - 11,925)."""
    q = single()
    q["income"].update(interest="2000", dividends="100")
    q["income"]["wages"] = "59900"
    q["interest_payers"] = [{"name": "First Bank", "amount": "1500"}, {"name": "Second Bank", "amount": "500"}]
    q["dividend_payers"] = [{"name": "Index Fund", "amount": "100"}]
    q["foreign_trust"] = False
    return q


@pytest.mark.parametrize("case,expected", [
    (family, {"16": 7746, "19": 2700, "28": 0, "24": 5046, "34": 1954}),
    (household, {"12e": 23625, "16": 4265, "19": 4265, "28": 2335, "34": 5335}),
    (saver, {"2b": 2000, "16": 5315, "34": 685}),
])
def test_dependents_head_of_household_and_schedule_b_match_the_hand_figures(case, expected):
    lines = f.compute(case())
    assert {n: Decimal(lines[n]) for n in expected} == expected


def test_schedule_8812_shows_the_steps():
    form = f.figure(household())["1040s8"]
    got = {n: Decimal(form[(1, n)]) for n in ("1", "3", "4", "5", "8", "12", "13", "14")}
    assert got == {"1": 62000, "3": 62000, "4": 3, "5": 6600, "8": 6600, "12": 6600, "13": 4265, "14": 4265}
    got = {n: Decimal(form[(2, n)]) for n in ("16a", "w1", "16b", "17", "18a", "19", "20", "27")}
    assert got == {"16a": 2335, "w1": 3, "16b": 5100, "17": 2335, "18a": 62000, "19": 59500, "20": 8925, "27": 2335}
    assert form[(1, "cb2")] == form[(2, "cb2")] == form[(2, "cb4")] == "X" and (2, "21") not in form
    assert (2, "17") not in f.figure(family())["1040s8"]  # nothing is left over for the refundable credit


def test_the_dependent_boxes_follow_the_facts():
    page = f.figure(family())["1040"]
    assert (page[(1, "w31")], page[(1, "w40")], page[(1, "w44")]) == ("Ann", "000000015", "Child")
    assert all(page.get((1, box)) == "X" for box in ("cb16", "cb17", "cb21", "cb22", "cb27", "cb33", "cb36"))
    assert not any((1, box) in page for box in ("cb18", "cb25", "cb34", "cb35"))


@needs_templates
@pytest.mark.parametrize("case,count,word", [(family, 4, "Ann"), (household, 4, "Carlos"), (saver, 3, "Second Bank")])
def test_the_filing_copy_holds_its_schedules(case, count, word):
    q = case()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert len(text) == count and all("NOT FOR FILING" not in t for t in text)
    assert any(word in t for t in text)
    assert all("NOT FOR FILING" in t for t in pages(f.build_pdf(q, TEMPLATES)))


@pytest.mark.parametrize("case,change,why", [
    (family, lambda q: q["confirm"].update(has_dependents=False), "has_dependents"),
    (family, lambda q: q["dependents"][0].update(us_citizen_national_or_resident=False), "citizen"),
    (family, lambda q: q["dependents"][0].update(birth_date="2026-02-01"), "birth_date"),
    (family, lambda q: q["dependents"][0].update(ssn="000-00-0001"), "ssn"),
    (family, lambda q: q["dependents"].extend([child("Dd", "2010-01-01")] * 9), "ten"),
    (family, lambda q: q.pop("claims"), "claims"),
    (family, lambda q: q["claims"].update(form_8867="yes"), "8867"),
    (family, lambda q: q["claims"].update(no_form_8862=False), "8862"),
    (family, lambda q: q["income"].update(wages="60000"), "earned income credit"),
    (household, lambda q: q["claims"].pop("unmarried_on_dec_31"), "unmarried"),
    (household, lambda q: [d.update(lived_with_you=False, lived_in_us=False, form_8332=True) for d in q["dependents"]], "(?i)head of household"),
    (saver, lambda q: q["interest_payers"].pop(), "add up"),
    (saver, lambda q: q.pop("foreign_trust"), "foreign_trust"),
    (saver, lambda q: q.update(foreign_trust=True), "foreign_trust"),
    (saver, lambda q: q.update(interest_payers=[{"name": "B", "amount": "100"}] * 20), "14"),
])
def test_what_the_schedules_cannot_support_is_refused(case, change, why):
    q = case()
    change(q)
    with pytest.raises((DiagnosticError, ValueError), match=why):
        approve(q)


def test_an_unchanged_simple_return_keeps_its_digest():
    """Approvals given before schedules existed stay valid."""
    q = single()
    content = {"input": q, "lines": f.compute(q)}
    raw = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    assert f.digest(q) == __import__("hashlib").sha256(raw.encode()).hexdigest()


def test_the_family_sample_file_is_this_return():
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "examples" / "1040-family-filing-2025-synthetic.json"
    assert json.loads(path.read_text(encoding="utf-8")) == family()


def facts(older=True, blind=False, ssn=True):
    return {"born_before_1961_01_02": older, "blind": blind, "ssn_valid_for_work": ssn}


def older_couple():
    """Joint, 100,000 of wages, both 65 or over.

    100,000 - (31,500 + 2 x 1,600) - 2 x 6,000 = 53,300; 2,385 + 12% x (53,325 - 23,850) = 5,922.
    """
    q = joint()
    q["confirm"]["age_65_or_blind"] = True
    q["age_blind"] = {"taxpayer": facts(), "spouse": facts()}
    return q


def older_single():
    """Single, 80,000 of wages, 65 or over and blind.

    Senior deduction 6,000 - 6% x (80,000 - 75,000) = 5,700. 80,000 - (15,750 + 2 x 2,000) - 5,700 = 54,550;
    5,578.50 + 22% x (54,575 - 48,475) = 6,920.50 -> 6,921.
    """
    q = single()
    q["income"] = {"wages": "80000", "medicare_wages": "80000"}
    q["confirm"]["age_65_or_blind"] = True
    q["age_blind"] = {"taxpayer": facts(blind=True)}
    return q


@pytest.mark.parametrize("case,expected", [
    (older_couple, {"12e": 34700, "13b": 12000, "15": 53300, "16": 5922}),
    (older_single, {"12e": 19750, "13b": 5700, "15": 54550, "16": 6921}),
])
def test_filers_65_or_over_match_the_hand_figures(case, expected):
    lines = f.compute(case())
    assert {n: Decimal(lines[n]) for n in expected} == expected


def test_schedule_1_a_and_the_age_boxes():
    values = f.figure(older_single())
    form, page = values["1040s1a"], values["1040"]
    got = {n: Decimal(form[(2, n)]) for n in ("31", "32", "33", "34", "35", "36a", "37", "38")}
    assert got == {"31": 80000, "32": 75000, "33": 5000, "34": 300, "35": 5700, "36a": 5700, "37": 5700, "38": 5700}
    assert (2, "36b") not in form and (1, "13") not in form
    assert page[(2, "cb5")] == page[(2, "cb6")] == "X" and (2, "cb7") not in page
    assert (2, "34") not in f.figure(older_couple())["1040s1a"]  # line 33 is zero, so the form skips to line 35


def test_blind_or_no_valid_ssn_gives_no_senior_deduction():
    q = older_single()
    q["age_blind"]["taxpayer"] = facts(older=False, blind=True)
    assert Decimal(f.compute(q)["12e"]) == 17750 and "1040s1a" not in f.figure(q)
    q["age_blind"]["taxpayer"] = facts(ssn=False)
    assert Decimal(f.compute(q)["13b"]) == 0 and "1040s1a" not in f.figure(q)


@needs_templates
def test_an_older_couple_can_mail_schedule_1_a():
    q = older_couple()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert len(text) == 4 and any("Enhanced Deduction for Seniors" in t for t in text)


@pytest.mark.parametrize("change,why", [
    (lambda q: q.pop("age_blind"), "age_65_or_blind"),
    (lambda q: q["confirm"].update(age_65_or_blind=False), "age_65_or_blind"),
    (lambda q: q["age_blind"].pop("spouse"), "spouse"),
    (lambda q: q["age_blind"]["spouse"].update(blind="no"), "true or false"),
    (lambda q: q["age_blind"].update(taxpayer=facts(older=False), spouse=facts(older=False)), "age_65_or_blind"),
])
def test_age_and_blindness_must_be_answered_for_each_filer(change, why):
    q = older_couple()
    change(q)
    with pytest.raises((DiagnosticError, ValueError), match=why):
        approve(q)


RETIREMENT_FACTS = {"no_early_distribution_tax": True, "taxable_amounts_confirmed": True,
                    "no_rollover_qcd_or_pso": True, "no_lump_sum_election": True,
                    "no_disability_pension_before_retirement_age": True}


def retired_couple():
    """Joint, both 65 or over: pension, IRA, social security and 1,000 of interest, no wages.

    Benefits: 15,000 + 51,000 = 66,000, 34,000 over 32,000; 6,000 + 85% x 22,000 = 24,700 (under 25,500).
    75,700 - 34,700 - 12,000 = 29,000; 2,385 + 12% x (29,025 - 23,850) = 3,006.
    """
    q = older_couple()
    q["income"] = {"wages": "0", "medicare_wages": "0", "interest": "1000"}
    q["payments"] = {"form1099_withholding": "4000"}
    q["retirement"] = {"ira": {"gross": "10000", "taxable": "10000"}, "pension": {"gross": "42000", "taxable": "40000"},
                       "social_security": "30000", "facts": dict(RETIREMENT_FACTS)}
    return q


def test_a_retired_couple_matches_the_hand_figures():
    lines = f.compute(retired_couple())
    expected = {"4b": 10000, "5a": 42000, "5b": 40000, "6a": 30000, "6b": 24700, "11a": 75700, "13b": 12000,
                "15": 29000, "16": 3006, "34": 994}
    assert {n: Decimal(lines[n]) for n in expected} == expected
    assert "4a" not in lines  # a fully taxable distribution goes on line 4b only


def test_the_senior_deduction_counts_retirement_income():
    q = retired_couple()
    q["retirement"]["pension"] = {"gross": "150000", "taxable": "150000"}
    form = f.figure(q)["1040s1a"]  # 161,000 and 25,500 of benefits is 186,500, 36,500 over 150,000
    assert Decimal(form[(2, "31")]) == 186500 and Decimal(form[(2, "35")]) == 6000 - 2190


@needs_templates
def test_a_retired_couple_can_mail_the_return():
    q = retired_couple()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert len(text) == 4 and "24,700" in text[0].replace("24700", "24,700")


@pytest.mark.parametrize("change,why", [
    (lambda q: q["retirement"]["facts"].update(no_early_distribution_tax=False), "no_early_distribution_tax"),
    (lambda q: q["retirement"]["facts"].update(no_disability_pension_before_retirement_age=False), "disability"),
    (lambda q: q["retirement"]["facts"].pop("no_lump_sum_election"), "no_lump_sum_election"),
    (lambda q: q["retirement"]["ira"].update(taxable="10001"), "more than"),
    (lambda q: q["retirement"].update(social_security="-5"), "social_security"),
    (lambda q: q["retirement"].update(annuity="5"), "takes only"),
    (lambda q: q["retirement"].update(pension={"gross": "5"}), "pension"),
    (lambda q: q["retirement"]["pension"].update(gross="490000", taxable="490000"), "500,000"),
])
def test_retirement_income_it_cannot_finish_is_refused(change, why):
    q = retired_couple()
    change(q)
    with pytest.raises((DiagnosticError, ValueError), match=why):
        approve(q)


def test_low_income_is_accepted_only_when_the_earned_income_credit_is_impossible():
    q = retired_couple()
    q["retirement"].update(ira={"gross": "0", "taxable": "0"}, pension={"gross": "9000", "taxable": "9000"})
    assert Decimal(f.compute(q)["24"]) == 0  # both 65 or over with no dependents
    q["age_blind"]["spouse"] = facts(older=False)
    assert Decimal(f.compute(q)["24"]) == 0  # no wages, and a pension is not earned income
    q["income"].update(wages="3000", medicare_wages="3000")
    with pytest.raises(DiagnosticError, match="earned income credit"):
        f.compute(q)


SELLER = {"seller_interest": "10000", "seller_name": "Pat Example", "seller_id": "123-45-6780",
          "seller_address": "12 Elm St, Austin, TX 78701"}


def big_mortgage(balance="1000000", old="0", **more):
    """40,000 of interest. All the debt is newer: 750,000 / 1,000,000 = .750 of it counts, 30,000."""
    q = itemizer()
    q["itemized"].update(mortgage_interest_1098="40000", mortgage_average_balance=balance,
                         mortgage_before_december_16_2017=old, **more)
    return q


def seller_financed():
    """30,000 on a Form 1098 and 10,000 to the seller, with .750 of each counting."""
    q = big_mortgage(**SELLER)
    q["itemized"]["mortgage_interest_1098"] = "30000"
    return q


def itemizer():
    """Joint, 150,000 of wages, itemizing.

    Medical 12,000 - 11,250 = 750; taxes 14,000; mortgage 18,000; gifts 5,000: 37,750 in all.
    112,250 is taxed, over 100,000 so without the Tax Table: 11,157 + 22% x (112,250 - 96,950) = 14,523.
    """
    q = joint()
    q["income"] = {"wages": "150000", "medicare_wages": "150000"}
    q["payments"] = {"w2_withholding": "15000"}
    q["confirm"]["itemizes"] = True
    q["itemized"] = {"medical": "12000", "state_income_tax": "8000", "real_estate_tax": "6000",
                     "mortgage_interest_1098": "18000", "mortgage_average_balance": "400000", "cash_gifts": "5000",
                     "facts": {"net_of_reimbursements": True, "mortgage_used_only_for_home": True,
                               "gifts_to_public_charities_with_records": True, "no_gift_carryover": True}}
    return q


def test_itemized_deductions_match_the_hand_figures():
    q = itemizer()
    lines = f.compute(q)
    expected = {"12e": 37750, "15": 112250, "16": 14523, "34": 477}
    assert {n: Decimal(lines[n]) for n in expected} == expected
    form = f.figure(q)["1040sa"]
    got = {n: Decimal(form[(1, n)]) for n in ("1", "2", "3", "4", "5a", "5b", "5d", "5e", "7", "8a", "8e", "10", "11",
                                             "14", "17")}
    assert got == {"1": 12000, "2": 150000, "3": 11250, "4": 750, "5a": 8000, "5b": 6000, "5d": 14000, "5e": 14000,
                   "7": 14000, "8a": 18000, "8e": 18000, "10": 18000, "11": 5000, "14": 5000, "17": 37750}
    assert not any((1, box) in form for box in ("cb1", "cb2", "cb3", "5c"))


def test_sales_tax_checks_its_box_and_state_taxes_stop_at_the_limit():
    q = itemizer()
    given = q["itemized"]
    given["sales_tax"] = given.pop("state_income_tax")
    given["real_estate_tax"] = "39000"
    form = f.figure(q)["1040sa"]
    assert form[(1, "cb1")] == "X"
    assert (Decimal(form[(1, "5d")]), Decimal(form[(1, "5e")])) == (47000, 40000)


@pytest.mark.parametrize("balance,old,allowed", [
    ("750000", "0", 40000),             # at the limit
    ("1000000", "0", 30000),            # 750,000 / 1,000,000
    ("1000000", "600000", 30000),       # the older 600,000 leaves the limit at 750,000
    ("1000000", "900000", 36000),       # the older 900,000 is the limit
    ("900000", "900000", 40000),        # under the older 1,000,000 limit
    ("1200000", "1200000", 33320),      # 1,000,000 / 1,200,000 = .833
])
def test_mortgage_interest_over_the_debt_limit_follows_publication_936(balance, old, allowed):
    form = f.figure(big_mortgage(balance, old))["1040sa"]
    assert _amounts(form, *((1, n) for n in ("8a", "8e", "10"))) == [allowed] * 3


def test_a_separate_return_has_half_the_mortgage_limit():
    from taxora.individual_schedules import mortgage_interest
    have = {"mortgage_interest_1098": Decimal(20000), "seller_interest": Decimal(0), "mortgage_average_balance": Decimal(500000),
            "mortgage_before_december_16_2017": Decimal(0)}
    assert mortgage_interest(have, "mfs") == (15000, 0)
    assert mortgage_interest({**have, "mortgage_before_december_16_2017": Decimal(500000)}, "mfs") == (20000, 0)


def test_interest_paid_to_the_seller_prints_who_was_paid():
    form = f.figure(seller_financed())["1040sa"]
    assert _amounts(form, *((1, n) for n in ("8a", "8b", "8e", "10"))) == [22500, 7500, 30000, 30000]
    assert form[1, "w4"] == "Pat Example, 123-45-6780\n12 Elm St, Austin, TX 78701"


@needs_templates
def test_an_itemized_return_can_be_mailed():
    q = itemizer()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert len(text) == 3 and any("Itemized Deductions" in t and "NOT FOR FILING" not in t for t in text)


@pytest.mark.parametrize("change,why", [
    (lambda q: q["confirm"].update(itemizes=False), "itemizes"),
    (lambda q: q.pop("itemized"), "itemizes"),
    (lambda q: q["itemized"].update(sales_tax="5"), "one of"),
    (lambda q: q["itemized"].update(mortgage_average_balance="750001"), "December 16, 2017"),
    (lambda q: q["itemized"].update(mortgage_average_balance="800000", mortgage_before_december_16_2017="800001"), "more than"),
    (lambda q: q["itemized"].update(seller_interest="100"), "seller_name"),
    (lambda q: q["itemized"].update(seller_name="Pat Example"), "seller_interest"),
    (lambda q: q["itemized"].update(SELLER, seller_id="12345"), "seller_id"),
    (lambda q: q["itemized"].pop("mortgage_average_balance"), "mortgage_average_balance"),
    (lambda q: q["itemized"].update(cash_gifts="90001"), "60%"),
    (lambda q: q["itemized"].update(medical="0", real_estate_tax="0", cash_gifts="0"), "standard deduction"),
    (lambda q: q["itemized"]["facts"].update(mortgage_used_only_for_home=False), "mortgage_used_only_for_home"),
    (lambda q: q["itemized"].update(noncash_gifts="5"), "takes only"),
])
def test_itemized_deductions_it_cannot_finish_are_refused(change, why):
    q = itemizer()
    change(q)
    with pytest.raises((DiagnosticError, ValueError), match=why):
        approve(q)


def test_the_senior_deduction_is_added_back_for_the_alternative_minimum_tax(monkeypatch):
    seen = {}
    real = f.form1040_from_data
    monkeypatch.setattr(f, "form1040_from_data", lambda **kw: seen.update(result=real(**kw)) or seen["result"])
    f.compute(older_couple())
    # The standard and senior deductions don't reduce alternative minimum taxable income.
    assert seen["result"]["trace"]["form6251"]["line4"] == "100000.00"


EIC_FACTS = {"wages_are_all_earned_income": True, "no_combat_pay": True, "no_foreign_earned_income_exclusion": True,
             "no_disallowed_credit_before": True, "all_children_who_qualify_are_listed": True,
             "no_one_else_can_claim_the_children": True}


def _with_eic(q, *months, **change):
    people = [who for who in ("taxpayer", "spouse") if who in q]
    q["earned_income_credit"] = {"birth_dates": dict.fromkeys(people, "1985-06-01"), "months_lived_with_you": list(months),
                                 "filer_ssns_valid_for_work": True, "could_be_qualifying_child_of_another": False,
                                 "form_8867": "not a paid preparer", "facts": dict(EIC_FACTS), **change}
    q["confirm"]["claims_earned_income_credit"] = True
    return q


def _wages(q, wages, withheld="500"):
    q["income"] = {"wages": wages, "medicare_wages": wages}
    q["payments"] = {"w2_withholding": withheld}
    return q


def parent_eic():
    """Head of household, 25,000 of wages, a child of 10.

    1,375 is taxed: Tax Table 139, covered by 139 of the child tax credit; 1,700 is refundable.
    EIC Table 25,000-25,050, one child: 4,328 - 15.98% x (25,025 - 23,350) = 4,060. Refund 500 + 1,700 + 4,060.
    """
    q = _wages(household(), "25000")
    q["dependents"] = [child("Ann", "2015-05-01")]
    return _with_eic(q, 12)


def couple_eic():
    """Joint, 40,000 of wages, two children. 8,500 taxed: 853, covered by the child credits (2,700 in all).

    EIC Table 40,000-40,050: 7,152 - 21.06% x (40,025 - 30,470) = 5,140; the child of 18 gives no refundable part,
    so line 28 is 1,700. Refund 500 + 1,700 + 5,140.
    """
    return _with_eic(_wages(family(), "40000"), 12, 9)


def worker_eic():
    """Single, 40, 15,000 of wages, no children: 649 - 7.65% x (15,025 - 10,620) = 312. Refund 500 + 312."""
    return _with_eic(_wages(single(), "15000"))


@pytest.mark.parametrize("case,expected", [
    (parent_eic, {"16": 139, "19": 139, "24": 0, "27a": 4060, "28": 1700, "32": 5760, "34": 6260, "35a": 6260}),
    (couple_eic, {"16": 853, "19": 853, "24": 0, "27a": 5140, "28": 1700, "34": 7340}),
    (worker_eic, {"16": 0, "27a": 312, "28": 0, "34": 812}),
])
def test_the_earned_income_credit_matches_the_hand_figures(case, expected):
    lines = f.compute(case())
    assert {n: Decimal(lines[n]) for n in expected} == expected


def test_schedule_eic_lists_each_child():
    form = f.figure(couple_eic())["1040sei"]
    assert form == {(1, "w1"): "Sam Sample & Pat Sample", (1, "w2"): "000-00-0001",
                    (1, "w3"): "Ann Sample", (1, "w4"): "Benny Sample", (1, "w6"): "000-00-0013", (1, "w7"): "000-00-0015",
                    (1, "w9"): "2", (1, "w10"): "0", (1, "w11"): "1", (1, "w12"): "7",
                    (1, "w13"): "2", (1, "w14"): "0", (1, "w15"): "0", (1, "w16"): "7",
                    (1, "w21"): "Child", (1, "w22"): "Child", (1, "w24"): "12", (1, "w25"): "9"}
    assert "1040sei" not in f.figure(worker_eic())


@pytest.mark.parametrize("born,facts,boxes", [
    ("2004-06-01", {"student": True}, {"cb1"}),
    ("2004-06-01", {"student": True, "disabled": True}, {"cb1"}),
    ("2004-06-01", {"disabled": True}, {"cb2", "cb7"}),
    ("2015-06-01", {"disabled": True}, set()),
])
def test_schedule_eic_age_boxes_follow_the_child(born, facts, boxes):
    q = parent_eic()
    q["dependents"] = [child("Ann", born, **facts)]
    form = f.figure(q)["1040sei"]
    assert {key for _, key in form if key.startswith("cb")} == boxes


@needs_templates
def test_a_return_with_the_earned_income_credit_can_be_mailed():
    q = couple_eic()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert any("Qualifying Child Information" in t for t in text) and not any("NOT FOR FILING" in t for t in text)


def test_a_filer_too_young_for_the_credit_says_so_and_can_file():
    q = worker_eic()
    q["earned_income_credit"]["birth_dates"]["taxpayer"] = "2003-01-01"
    with pytest.raises(DiagnosticError, match="age 25 to 64"):
        f.compute(q)
    q["confirm"]["claims_earned_income_credit"] = False
    assert Decimal(f.compute(q)["27a"]) == 0


def _eic(path, value):
    return _set("earned_income_credit." + path, value)


@pytest.mark.parametrize("case,change,why", [
    (parent_eic, _set("confirm.claims_earned_income_credit", False), "4,060"),
    (parent_eic, _eic("months_lived_with_you", []), "months"),
    (parent_eic, _eic("months_lived_with_you", [6]), "months"),
    (parent_eic, _eic("months_lived_with_you", [True]), "months"),
    (parent_eic, _eic("facts.no_one_else_can_claim_the_children", False), "no_one_else_can_claim_the_children"),
    (parent_eic, _eic("birth_dates.taxpayer", "1960-12-31"), "born_before_1961_01_02"),
    (parent_eic, _eic("birth_dates.taxpayer", "soon"), "birth"),
    (parent_eic, _eic("form_8867", "yes"), "form_8867"),
    (parent_eic, _eic("extra", 1), "exactly"),
    (parent_eic, lambda q: q["dependents"][0].update(relationship="Friend"), "relationship"),
    (parent_eic, lambda q: q["dependents"][0].update(ssn_valid_for_work=False), "SSN"),
    (parent_eic, _eic("filer_ssns_valid_for_work", False), "filer_ssns_valid_for_work"),
    (worker_eic, _eic("could_be_qualifying_child_of_another", None), "could_be_qualifying_child_of_another"),
])
def test_an_earned_income_credit_it_cannot_support_is_refused(case, change, why):
    q = case()
    change(q)
    with pytest.raises((DiagnosticError, ValueError), match=why):
        approve(q)


def banked(**change):
    """A refund of 925 sent to a bank account. 021000021 passes the bank routing check digit."""
    q = single()
    q["direct_deposit"] = {"routing_number": "021000021", "account_number": "12-345678", "account_type": "checking", **change}
    return q


@pytest.mark.parametrize("kind,box,other", [("checking", "cb16", "cb17"), ("savings", "cb17", "cb16")])
def test_a_refund_prints_the_direct_deposit_details(kind, box, other):
    form = f.figure(banked(account_type=kind))["1040"]
    assert (form[2, "w3"], form[2, "w4"], form[2, box]) == ("021000021", "12-345678", "X")
    assert (2, other) not in form


@needs_templates
def test_the_bank_details_are_on_the_printed_page():
    q = banked()
    fields = [str(a.get_object().get("/V", "")) for a in
              PdfReader(io.BytesIO(f.build_pdf(q, TEMPLATES, approval=approve(q)))).pages[1].get("/Annots", [])]
    assert "021000021" in fields or "021000021" in "".join(pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))[1].split())


def test_the_approval_covers_the_bank_details():
    q = banked()
    approval = approve(q)
    q["direct_deposit"]["account_number"] = "12345679"
    with pytest.raises(DiagnosticError, match="changed since it was approved"):
        f.check(approval, q)


@pytest.mark.parametrize("change,why", [
    ({"routing_number": "021000022"}, "routing"),
    ({"routing_number": "02100002"}, "routing"),
    ({"routing_number": "991000021"}, "routing"),
    ({"account_number": ""}, "account_number"),
    ({"account_number": "123456789012345678"}, "account_number"),
    ({"account_number": "12 34"}, "account_number"),
    ({"account_type": "Checking"}, "account_type"),
    ({"bank": "First"}, "exactly"),
])
def test_bank_details_that_could_misdirect_a_refund_are_refused(change, why):
    with pytest.raises(DiagnosticError, match=why):
        approve(banked(**change))


def test_bank_details_need_a_refund():
    q = joint()
    q["direct_deposit"] = banked()["direct_deposit"]
    with pytest.raises(DiagnosticError, match="no refund"):
        approve(q)


BUSINESS_FACTS = {"materially_participated": True, "no_inventory_or_cost_of_goods": True, "no_home_office": True,
                  "no_depreciation_or_form_4562": True, "not_a_statutory_employee": True,
                  "income_is_qualified_business_income": True, "no_qbi_loss_carried_forward": True,
                  "no_health_insurance_or_retirement_plan_deduction": True}


def trade(receipts="62000", **change):
    return {"owner": "taxpayer", "profession": "Graphic design", "code": "541400", "name": "", "ein": "",
            "address": "same as the return", "accounting_method": "cash", "started_in_2025": False,
            "made_1099_payments": False, "gross_receipts": receipts, "returns": "0",
            "expenses": {"8": "2000", "22": "6000"}, "other_expenses": [{"name": "Software", "amount": "4000"}],
            "social_security_wages": "0", "facts": dict(BUSINESS_FACTS), **change}


def designer():
    """Single, a business with 62,000 of receipts and 12,000 of expenses; 9,000 of estimated payments.

    Self-employment tax: 50,000 x .9235 = 46,175; 5,725.70 + 1,339.08 = 7,064.78; half is 3,532.39.
    Income 46,467.61, less 15,750 = 30,717.61. QBI deduction: the smaller of 9,293.52 and 6,143.52.
    24,574.09 taxed: 1,192.50 + 12% x (24,575 - 11,925) = 2,710.50 -> 2,711. With 7,064.78: 9,775.78.
    """
    q = single()
    q.update(income={"wages": "0", "medicare_wages": "0"}, payments={"estimated_payments": "9000"}, business=trade())
    return q


def test_a_sole_proprietor_matches_the_hand_figures():
    lines = f.compute(designer())
    expected = {"8": "50000.00", "10": "3532.39", "11a": "46467.61", "13a": "6143.52", "15": "24574.09", "16": "2711.00",
                "17": "0.00", "23": "7064.78", "24": "9775.78", "37": "775.78"}
    assert {n: f"{Decimal(lines[n]):.2f}" for n in expected} == expected


def _amounts(form, *keys):
    return [Decimal(form[key]) for key in keys]


def test_the_business_schedules_tie_to_the_return():
    forms = f.figure(designer())
    assert set(forms) == {"1040", "1040s1", "1040s2", "1040sc", "1040sse", "8995"}
    c, se, qbi = forms["1040sc"], forms["1040sse"], forms["8995"]
    assert _amounts(c, *((1, n) for n in ("1", "3", "5", "7", "8", "22", "27b", "28", "29", "31"))) == \
        [62000, 62000, 62000, 62000, 2000, 6000, 4000, 12000, 50000, 50000]
    assert (c[1, "w1"], c[1, "w2"], c[1, "w3"], c[1, "w4"]) == ("Sam Sample", "000-00-0001", "Graphic design", "541400")
    assert (c[2, "w7"], Decimal(c[2, "w25"]), Decimal(c[2, "48"])) == ("Software", 4000, 4000)
    assert {k for (p, k) in c if k.startswith("cb")} == {"cb1", "cb4", "cb8"}
    assert _amounts(se, *((1, n) for n in ("2", "3", "4a", "4c", "6", "9", "10", "11", "12", "13"))) == \
        [Decimal(v) for v in ("50000", "50000", "46175", "46175", "46175", "176100", "5725.70", "1339.08", "7064.78", "3532.39")]
    assert _amounts(forms["1040s1"], (1, "3"), (1, "10"), (2, "15"), (2, "26")) == \
        [50000, 50000, Decimal("3532.39"), Decimal("3532.39")]
    assert _amounts(forms["1040s2"], (1, "4"), (2, "21")) == [Decimal("7064.78")] * 2
    assert qbi[1, "w3"] == "Graphic design"
    assert _amounts(qbi, (1, "w5"), (1, "2"), (1, "11"), (1, "14"), (1, "15")) == \
        [Decimal(v) for v in ("46467.61", "46467.61", "30717.61", "6143.52", "6143.52")]


def test_social_security_wages_use_up_the_wage_base():
    """Joint, 170,000 of wages to the owner: only 6,100 of the 9,235 is subject to the 12.4% part."""
    q = joint()
    q.update(income={"wages": "170000", "medicare_wages": "170000"}, business=trade("22000", social_security_wages="170000"))
    se = f.figure(q)["1040sse"]
    assert _amounts(se, (1, "8a"), (1, "8d"), (1, "9"), (1, "10"), (1, "11")) == \
        [Decimal(v) for v in ("170000", "170000", "6100", "756.40", "267.82")]


def test_a_self_employed_parent_gets_the_earned_income_credit():
    """25,000 of profit: tax 3,532.39, half 1,766.20, so 23,233.80 earned. Credit 4,328 and 1,700 refundable."""
    q = parent_eic()
    q.update(income={"wages": "0", "medicare_wages": "0"}, payments={}, business=trade("37000"))
    lines = f.compute(q)
    expected = {"11a": "23233.80", "16": "0.00", "23": "3532.39", "27a": "4328.00", "28": "1700.00", "34": "2495.61"}
    assert {n: f"{Decimal(lines[n]):.2f}" for n in expected} == expected


def test_business_income_counts_toward_taxable_social_security():
    """10,000 + 20,000 - 1,412.96 - 25,000 = 3,587.04; half of it is taxable."""
    q = older_single()
    q.update(income={"wages": "0", "medicare_wages": "0"}, payments={}, business=trade("32000"),
             retirement={"social_security": "20000", "facts": dict(retired_couple()["retirement"]["facts"])})
    assert Decimal(f.compute(q)["6b"]) == Decimal("1793.52")


def test_low_business_income_still_asks_about_the_earned_income_credit():
    q = designer()
    q["business"] = trade("22000")
    with pytest.raises(DiagnosticError, match="earned income credit"):
        f.compute(q)


def test_car_expenses_print_part_iv():
    q = designer()
    q["business"]["expenses"]["9"] = "700"
    q["business"]["vehicle"] = {"placed_in_service": "2023-04-09", "business_miles": 1000, "commuting_miles": 0,
                                "other_miles": 5000, "available_off_duty": True, "another_vehicle": False,
                                "evidence_is_written": True}
    c = f.figure(q)["1040sc"]
    assert [c[2, k] for k in ("w1", "w2", "w3", "w4", "w5", "w6")] == ["04", "09", "2023", "1000", "0", "5000"]
    assert {k for (p, k) in c if p == 2 and k.startswith("cb")} == {"cb6", "cb9", "cb10", "cb12"}


HOME_FACTS = {"regular_and_exclusive_business_use": True, "main_place_of_business_or_meets_clients_there": True,
              "only_home_and_only_business_using_it": True, "not_daycare_or_rental": True,
              "same_area_every_month_used": True, "no_sale_of_business_assets": True}


def home_designer(**change):
    """The designer with a 200 square foot office used all year: 200 x $5 = 1,000, so 49,000 of profit."""
    q = designer()
    q["business"]["facts"]["no_home_office"] = False
    q["business"]["home_office"] = {"home_square_feet": 1600, "office_square_feet": 200, "months_used": 12,
                                    "gross_income_from_home": "62000", "facts": dict(HOME_FACTS), **change}
    return q


def test_a_home_office_lowers_the_profit_by_the_simplified_amount():
    """Self-employment tax on 49,000: 45,251.50 x 15.3% = 5,611.19 + 1,312.29 = 6,923.48."""
    q = home_designer()
    c = f.figure(q)["1040sc"]
    assert (c[1, "w10"], c[1, "w11"]) == ("1600", "200")
    assert _amounts(c, (1, "29"), (1, "30"), (1, "31")) == [50000, 1000, 49000]
    assert Decimal(f.compute(q)["23"]) == Decimal("6923.48")


@pytest.mark.parametrize("change,line30", [
    ({"office_square_feet": 420}, "1500"),                     # no more than 300 square feet
    ({"office_square_feet": 420, "months_used": 5}, "625"),    # Publication 587's example: an average of 125
    ({"gross_income_from_home": "12400"}, "400"),              # limited to income from the home less line 28
])
def test_the_home_office_limits(change, line30):
    assert Decimal(f.figure(home_designer(**change))["1040sc"][1, "30"]) == Decimal(line30)


def test_no_home_office_deduction_is_left_when_expenses_use_up_the_income():
    c = f.figure(home_designer(gross_income_from_home="12000"))["1040sc"]
    assert Decimal(c[1, "31"]) == 50000 and (1, "30") not in c


@pytest.mark.parametrize("change,why", [
    ({"office_square_feet": 1700}, "larger than the home"),
    ({"office_square_feet": 0}, "office_square_feet"),
    ({"months_used": 13}, "months_used"),
    ({"months_used": True}, "months_used"),
    ({"gross_income_from_home": "62001"}, "line 7"),
    ({"facts": {**HOME_FACTS, "not_daycare_or_rental": False}}, "not_daycare_or_rental"),
    ({"extra": 1}, "exactly"),
])
def test_a_home_office_it_cannot_figure_is_refused(change, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(home_designer(**change))


def test_the_home_office_and_its_fact_must_agree():
    q = home_designer()
    q["business"]["facts"]["no_home_office"] = True
    with pytest.raises(DiagnosticError, match="no_home_office"):
        f.figure(q)


ADJUSTMENT_FACTS = {"educators_worked_900_hours_in_a_school": True, "student_loans_were_the_filers_own_for_education": True}
IRA_FACTS = {"traditional_ira_paid_by_april_15_2026": True, "no_roth_ira_contribution": True}


def ira(contribution, covered=False, older=False):
    return {"contribution": contribution, "covered_by_plan_at_work": covered, "age_50_by_end_of_2025": older}


def graduate(wages="60000", **change):
    """Single, 60,000 of wages: 300 of 450 classroom costs, 40 penalty, 2,500 of 3,000 interest, 7,000 IRA.

    50,160 - 15,750 = 34,410: 1,192.50 + 12% x (34,425 - 11,925) = 3,892.50 -> 3,893.
    """
    q = single()
    q["income"] = {"wages": wages, "medicare_wages": wages}
    q["adjustments"] = {"student_loan_interest": "3000", "educator_taxpayer": "450", "early_withdrawal_penalty": "40",
                        "facts": dict(ADJUSTMENT_FACTS)}
    q["ira_deduction"] = {"taxpayer": ira("7000"), "facts": dict(IRA_FACTS)}
    q.update(change)
    return q


def test_personal_adjustments_match_the_hand_figures_and_print_on_schedule_1():
    q = graduate()
    lines, sheet = f.compute(q), f.figure(q)["1040s1"]
    expected = {"8": "0.00", "9": "60000.00", "10": "9840.00", "11a": "50160.00", "15": "34410.00", "16": "3893.00"}
    assert {n: f"{Decimal(lines[n]):.2f}" for n in expected} == expected
    assert _amounts(sheet, (2, "11"), (2, "18"), (2, "20"), (2, "21"), (2, "26")) == [300, 40, 7000, 2500, 9840]
    assert sheet[1, "w1"] == "Sam Sample"


def test_student_loan_interest_phases_out():
    """91,000 - 300 - 40 = 90,660; 5,660 / 15,000 = .377; 2,500 x .377 = 942.50, leaving 1,557.50."""
    q = graduate("91000")
    del q["ira_deduction"]
    assert Decimal(f.figure(q)["1040s1"][2, "21"]) == Decimal("1557.50")


def test_adjustments_join_the_business_ones_on_one_schedule_1():
    q = insured()
    q["adjustments"] = {"student_loan_interest": "1000", "facts": dict(ADJUSTMENT_FACTS)}
    sheet = f.figure(q)["1040s1"]
    assert _amounts(sheet, (1, "3"), (2, "16"), (2, "21"), (2, "26")) == [50000, 5000, 1000, Decimal("15532.39")]


def test_an_ira_deduction_lowers_taxable_social_security():
    q = older_single()
    q["income"] = {"wages": "20000", "medicare_wages": "20000"}
    q["retirement"] = {"social_security": "20000", "facts": dict(retired_couple()["retirement"]["facts"])}
    before = Decimal(f.compute(q)["6b"])
    q["ira_deduction"] = {"taxpayer": ira("2000", older=True), "facts": dict(IRA_FACTS)}
    assert before - Decimal(f.compute(q)["6b"]) == 1000
    q["ira_deduction"]["taxpayer"]["covered_by_plan_at_work"] = True
    with pytest.raises(DiagnosticError, match="590-A"):
        f.compute(q)


def test_a_sep_counts_as_a_plan_at_work():
    q = insured()
    q["ira_deduction"] = {"taxpayer": ira("1000"), "facts": dict(IRA_FACTS)}
    with pytest.raises(DiagnosticError, match="SEP"):
        f.figure(q)
    q["ira_deduction"]["taxpayer"]["covered_by_plan_at_work"] = True
    assert Decimal(f.figure(q)["1040s1"][2, "20"]) == 1000


@pytest.mark.parametrize("make,why", [
    (lambda: graduate(ira_deduction={"taxpayer": ira("7001"), "facts": IRA_FACTS}), "8606"),
    (lambda: graduate("85000", ira_deduction={"taxpayer": ira("7000", covered=True), "facts": IRA_FACTS}), "8606"),
    (lambda: graduate(ira_deduction={"taxpayer": ira("0"), "facts": IRA_FACTS}), "no contribution"),
    (lambda: graduate(ira_deduction={"taxpayer": ira("10"), "spouse": ira("10"), "facts": IRA_FACTS}), "exactly"),
    (lambda: graduate(ira_deduction={"taxpayer": ira("10"), "facts": {**IRA_FACTS, "no_roth_ira_contribution": False}}), "roth"),
    (lambda: graduate(adjustments={"facts": ADJUSTMENT_FACTS}), "at least one"),
    (lambda: graduate(adjustments={"educator_spouse": "5", "facts": ADJUSTMENT_FACTS}), "joint"),
    (lambda: graduate(adjustments={"alimony": "5", "facts": ADJUSTMENT_FACTS}), "at least one"),
])
def test_adjustments_it_cannot_take_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


@needs_templates
def test_schedule_1_mails_without_a_business():
    q = graduate()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert any("Additional Income and Adjustments" in t for t in text)


SEP_FACTS = {"plan_allows_twenty_five_percent": True, "no_employees_in_the_plan_and_no_other_plan": True,
             "paid_by_the_due_date": True}
HEALTH_FACTS = {"plan_set_up_under_this_business": True, "no_month_eligible_for_a_subsidized_employer_plan": True,
                "no_marketplace_coverage": True, "no_long_term_care_premiums": True, "not_also_on_schedule_a": True}


def insured(receipts="62000", sep="5000", premiums="6000", **change):
    """The designer with a 5,000 SEP contribution and 6,000 of health premiums.

    Adjustments: 3,532.39 + 5,000 + 6,000 = 14,532.39, so 35,467.61. QBI is the same 35,467.61: 20% is 7,093.52,
    and the limit is 20% x (35,467.61 - 15,750) = 3,943.52. 15,774.09 is taxed: 1,192.50 + 12% x 3,850 = 1,654.50 -> 1,655.
    """
    q = designer()
    q["business"] = trade(receipts, **change)
    q["business"]["facts"]["no_health_insurance_or_retirement_plan_deduction"] = False
    if sep:
        q["business"]["sep"] = {"contribution": sep, "facts": dict(SEP_FACTS)}
    if premiums:
        q["business"]["health_insurance"] = {"premiums": premiums, "facts": dict(HEALTH_FACTS)}
    return q


def test_sep_and_health_insurance_lower_income_and_the_qbi_deduction():
    q = insured()
    lines, forms = f.compute(q), f.figure(q)
    expected = {"10": "14532.39", "11a": "35467.61", "13a": "3943.52", "15": "15774.09", "16": "1655.00", "23": "7064.78"}
    assert {n: f"{Decimal(lines[n]):.2f}" for n in expected} == expected
    assert _amounts(forms["1040s1"], (2, "15"), (2, "16"), (2, "17"), (2, "26")) == \
        [Decimal(v) for v in ("3532.39", "5000", "6000", "14532.39")]
    assert Decimal(forms["8995"][1, "2"]) == Decimal("35467.61")


def test_health_insurance_stops_at_the_business_income_left():
    """10,000 of profit: half of the tax is 706.48 and the SEP takes 1,800, which leaves 7,493.52."""
    q = insured("22000", sep="1800", premiums="9000")
    q["income"] = {"wages": "40000", "medicare_wages": "40000"}
    assert Decimal(f.figure(q)["1040s1"][2, "17"]) == Decimal("7493.52")


def test_these_deductions_do_not_change_earned_income():
    q = parent_eic()
    q.update(income={"wages": "0", "medicare_wages": "0"}, payments={}, business=insured("37000", sep="4000")["business"])
    lines = f.compute(q)
    # 23,233.80 is still the earned income; at 13,233.80 of adjusted gross income the credit is the same 4,328.
    assert Decimal(lines["11a"]) == Decimal("13233.80") and Decimal(lines["27a"]) == 4328


def test_these_deductions_lower_taxable_social_security():
    """20,000 + 10,000 - 1,412.96 - 2,000 - 25,000 = 1,587.04; half of it is taxable."""
    q = older_single()
    q.update(income={"wages": "0", "medicare_wages": "0"}, payments={}, business=insured("32000", sep="2000", premiums="")["business"],
             retirement={"social_security": "20000", "facts": dict(retired_couple()["retirement"]["facts"])})
    assert Decimal(f.compute(q)["6b"]) == Decimal("793.52")


@pytest.mark.parametrize("make,why", [
    (lambda: insured(sep="9293.53"), "9,293.52"),
    (lambda: insured(sep="0"), "contribution"),
    (lambda: insured(premiums="0"), "premiums"),
    (lambda: _changed(insured(), "business.sep.facts.paid_by_the_due_date", False), "paid_by_the_due_date"),
    (lambda: _changed(insured(), "business.health_insurance.facts.no_marketplace_coverage", False), "no_marketplace_coverage"),
    (lambda: _changed(insured(), "business.facts.no_health_insurance_or_retirement_plan_deduction", True), "must be false"),
    (lambda: _changed(losing(), "business.health_insurance", insured()["business"]["health_insurance"]), "must be false"),
    (lambda: _changed(_changed(losing(), "business.health_insurance", insured()["business"]["health_insurance"]),
                      "business.facts.no_health_insurance_or_retirement_plan_deduction", False), "net profit"),
])
def test_deductions_for_the_self_employed_it_cannot_take_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def _changed(q, path, value):
    _set(path, value)(q)
    return q


def losing(wages="60000", receipts="4000", **change):
    """Wages of 60,000 and a business with 4,000 of receipts and 12,000 of expenses: a loss of 8,000.

    52,000 less 15,750 is 36,250: 1,192.50 + 12% x (36,275 - 11,925) = 4,114.50 -> 4,115.
    """
    q = single()
    q.update(income={"wages": wages, "medicare_wages": wages}, payments={"w2_withholding": "5000"},
             business=trade(receipts, loss_all_at_risk=True, **change))
    return q


def test_a_business_loss_lowers_the_other_income():
    lines = f.compute(losing())
    expected = {"8": "-8000.00", "9": "52000.00", "11a": "52000.00", "13a": "0.00", "15": "36250.00", "16": "4115.00",
                "23": "0.00", "34": "885.00"}
    assert {n: f"{Decimal(lines[n]):.2f}" for n in expected} == expected


def test_a_business_loss_prints_the_at_risk_box_and_carries_to_form_8995():
    forms = f.figure(losing())
    assert not {"1040sse", "1040s2"} & set(forms)
    assert Decimal(forms["1040sc"][1, "31"]) == -8000 and forms["1040sc"][1, "cb12"] == "X"
    assert Decimal(forms["1040s1"][1, "3"]) == -8000
    assert _amounts(forms["8995"], (1, "w5"), (1, "2"), (1, "4"), (1, "5"), (1, "15"), (1, "16")) == [-8000, -8000, 0, 0, 0, 8000]  # line 16 has printed parentheses


def test_a_business_that_breaks_even_has_no_loss_box():
    q = losing(receipts="12000")
    del q["business"]["loss_all_at_risk"]
    forms = f.figure(q)
    assert Decimal(forms["1040sc"][1, "31"]) == 0 and not {(1, "cb12"), (1, "cb13")} & set(forms["1040sc"])


def test_a_business_loss_lowers_earned_income_for_the_credit():
    q = parent_eic()
    wages = Decimal(q["income"]["wages"])
    q["business"] = trade("11000", loss_all_at_risk=True)
    again = parent_eic()
    again["income"] = {**again["income"], "wages": str(wages - 1000), "medicare_wages": str(wages - 1000)}
    assert f.compute(q)["27a"] == f.compute(again)["27a"]


def test_section_179_with_a_loss_year_stops_at_wages_and_business_income():
    """Income for line 11: 50,000 of profit before it and 20,000 of wages, so 70,000 of the 75,000; 5,000 carries."""
    q = equipped(item("75000", "75000"))
    q["income"] = {"wages": "20000", "medicare_wages": "20000"}
    q["business"]["loss_all_at_risk"] = True
    with pytest.raises(DiagnosticError, match="earned income credit"):
        f.figure(q)
    q["income"]["interest"] = "30000"
    q.update(interest_payers=[{"name": "Bank", "amount": "30000"}], foreign_trust=False)
    sheet = f.figure(q)["4562"]
    assert _amounts(sheet, (1, "9"), (1, "11"), (1, "12"), (1, "13")) == [75000, 70000, 70000, 5000]


@pytest.mark.parametrize("make,why", [
    (lambda: _without(losing(), "loss_all_at_risk"), "loss_all_at_risk"),
    (lambda: losing(receipts="62000"), "loss_all_at_risk"),
    (lambda: losing(wages="5000"), "net operating loss"),
])
def test_a_business_loss_it_cannot_figure_is_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def _without(q, name):
    del q["business"][name]
    return q


ACTUAL_FACTS = {"regular_and_exclusive_business_use": True, "main_place_of_business_or_meets_clients_there": True,
                "only_home_and_only_business_using_it": True, "not_daycare_or_rental": True,
                "no_sale_of_business_assets": True, "used_through_the_end_of_2025": True,
                "no_casualty_loss_or_home_improvement": True, "mortgage_only_to_buy_build_or_improve": True}


def home_owner(**change):
    """A 160 of 1,600 square foot office, 10%. Indirect 12,000 + 4,000 + 1,500 + 3,000 = 20,500 -> 2,050, direct 300.

    Building 240,000: 10% is 24,000, x 2.564% = 615. Line 36: 2,350 + 615 = 2,965, so 47,035 of profit.
    """
    q = designer()
    q["business"]["facts"]["no_home_office"] = False
    q["business"]["home_expenses"] = {
        "home_square_feet": 1600, "office_square_feet": 160, "first_used": "2021-04-01", "owns_home": True,
        "gross_income_from_home": "62000", "indirect": {"16": "12000", "17": "4000", "18": "1500", "21": "3000"},
        "direct": {"20": "300"}, "carryover_operating": "0", "carryover_depreciation": "0", "home_basis": "300000",
        "land_value": "60000", "facts": dict(ACTUAL_FACTS), **change}
    return q


def renter(**change):
    return home_owner(**{"owns_home": False, "home_basis": "0", "land_value": "0", "first_used": "2025-02-01",
                         "indirect": {"19": "18000", "21": "2000"}, "direct": {}, **change})


def test_actual_home_expenses_print_form_8829():
    forms = f.figure(home_owner())
    c, sheet = forms["1040sc"], forms["8829"]
    assert _amounts(c, (1, "30"), (1, "31")) == [2965, 47035] and (1, "w10") not in c
    assert (sheet[1, "w1"], sheet[1, "w2"]) == ("Sam Sample", "000-00-0001")
    assert _amounts(sheet, *((1, n) for n in ("1", "2", "3", "7", "8", "w8", "w9", "w10", "w13", "20", "w15", "23", "24", "26",
                                             "27", "30", "33", "36", "37", "38", "39", "40", "41", "42"))) == \
        [Decimal(v) for v in ("160 1600 10 10 50000 12000 4000 1500 3000 300 20500 300 2050 2350 2350 615 615 2965 "
                              "300000 60000 240000 24000 2.564 615").split()]
    assert not {(1, "10"), (1, "w5"), (1, "4"), (1, "9")} & set(sheet)


def test_a_renter_has_no_home_depreciation():
    sheet = f.figure(renter())["8829"]
    assert _amounts(sheet, (1, "w11"), (1, "36")) == [18000, 2000] and (1, "37") not in sheet


def test_home_expenses_over_the_income_carry_to_2026():
    """12,900 of home income less 12,000 leaves 900: operating costs use it, and the rest carries over."""
    sheet = f.figure(home_owner(gross_income_from_home="12900"))["8829"]
    assert _amounts(sheet, (1, "8"), (1, "27"), (1, "28"), (1, "36"), (1, "43"), (1, "44")) == [900, 900, 0, 900, 1450, 615]


@pytest.mark.parametrize("change,why", [
    (lambda q: q["business"].update(home_office=home_designer()["business"]["home_office"]), "both"),
    (_set("business.home_expenses.office_square_feet", 1700), "larger than the home"),
    (_set("business.home_expenses.first_used", "2025-02-01"), "first used"),
    (_set("business.home_expenses.first_used", "1993-05-12"), "first used"),
    (_set("business.home_expenses.home_basis", "0"), "home_basis"),
    (_set("business.home_expenses.land_value", "300001"), "land"),
    (_set("business.home_expenses.indirect", {"10": "5"}), "indirect"),
    (_set("business.home_expenses.direct", {"16": "5"}), "direct"),
    (_set("business.home_expenses.facts.not_daycare_or_rental", False), "not_daycare_or_rental"),
    (_set("business.home_expenses.extra", "1"), "exactly"),
    (_set("business.home_expenses.owns_home", False), "renter"),
])
def test_home_expenses_it_cannot_figure_are_refused(change, why):
    q = home_owner()
    change(q)
    with pytest.raises(DiagnosticError, match=why):
        f.figure(q)


def test_actual_home_expenses_with_itemized_deductions_are_refused():
    q = itemizer()
    q["business"] = home_owner()["business"]
    with pytest.raises(DiagnosticError, match="itemized"):
        f.figure(q)


@needs_templates
def test_form_8829_mails_with_the_return():
    q = home_owner()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert any("Expenses for Business Use of Your Home" in t for t in text)


EQUIPMENT_FACTS = {"every_depreciated_item_is_listed": True, "no_vehicle_or_listed_property": True,
                   "no_building_improvement_or_amortization": True, "nothing_sold_or_retired_in_2025": True,
                   "general_system_without_elections_out": True, "bought_from_unrelated_sellers_for_this_business": True}


def item(cost="8000", section_179="0", **change):
    return {"description": "Camera and lenses", "acquired": "2025-03-01", "placed_in_service": "2025-03-05",
            "recovery_years": "5", "cost": cost, "section_179": section_179, **change}


OLDER = {"description": "Desk", "placed_in_service": "2023-06-01", "recovery_years": "7", "basis": "1000", "convention": "HY"}


def equipped(*new, older=(), carryover="0", **change):
    q = designer()
    q["business"]["facts"]["no_depreciation_or_form_4562"] = False
    q["depreciation"] = {"equipment_2025": list(new), "older_equipment": list(older), "section_179_carryover": carryover,
                         "facts": dict(EQUIPMENT_FACTS), **change}
    return q


def test_new_equipment_gets_the_full_special_allowance():
    forms = f.figure(equipped(item()))
    assert _amounts(forms["1040sc"], (1, "13"), (1, "28"), (1, "31")) == [8000, 20000, 42000]
    sheet = forms["4562"]
    assert (sheet[1, "w1"], sheet[1, "w2"], sheet[1, "w3"]) == ("Sam Sample", "Graphic design", "000-00-0001")
    assert _amounts(sheet, (1, "14"), (2, "22")) == [8000, 8000]


def test_equipment_under_contract_before_january_20_gets_forty_percent():
    """10,000: 4,000 allowance, then 20% of 6,000."""
    forms = f.figure(equipped(item("10000", acquired="2025-01-10")))
    assert _amounts(forms["4562"], (1, "14"), (1, "w17"), (1, "w21"), (2, "22")) == [4000, 6000, 1200, 5200]
    assert (forms["4562"][1, "w19"], forms["4562"][1, "w20"]) == ("HY", "200 DB")
    assert Decimal(forms["1040sc"][1, "13"]) == 5200


def test_a_section_179_election_prints_part_one():
    """Line 11 is the 50,000 of profit before it plus 3,000 of wages."""
    q = equipped(item("30000", "30000"), carryover="1000")
    q["income"] = {"wages": "3000", "medicare_wages": "3000"}
    sheet = f.figure(q)["4562"]
    assert sheet[1, "w4"] == "Camera and lenses"
    assert _amounts(sheet, (1, "2"), (1, "8"), (1, "10"), (1, "11"), (1, "12"), (1, "13"), (2, "22")) == \
        [30000, 30000, 1000, 53000, 31000, 0, 31000]


def test_older_equipment_alone_needs_no_form_4562():
    """Third year of 7-year property: 17.49% of 1,000."""
    forms = f.figure(equipped(older=[OLDER]))
    assert "4562" not in forms and Decimal(forms["1040sc"][1, "13"]) == Decimal("174.90")
    both = f.figure(equipped(item(), older=[OLDER]))
    assert _amounts(both["4562"], (1, "17"), (2, "22")) == [Decimal("174.90"), Decimal("8174.90")]


def _with_car(q):
    q["business"]["expenses"]["9"] = "700"
    q["business"]["vehicle"] = {"placed_in_service": "2023-04-09", "business_miles": 1000, "commuting_miles": 0,
                                "other_miles": 5000, "available_off_duty": True, "another_vehicle": False,
                                "evidence_is_written": True}
    return q


def test_standard_mileage_questions_move_to_form_4562_part_v():
    """Form 4562 note: with the standard mileage rate, only lines 24a and 24b, columns (a) to (c) and Section B."""
    assert "4562" not in f.figure(_with_car(equipped(older=[OLDER])))
    forms = f.figure(_with_car(equipped(item())))
    sheet = forms["4562"]
    assert not any(page == 2 and key in ("w1", "w4", "cb10") for page, key in forms["1040sc"])
    assert [sheet[2, k] for k in ("w30", "w31", "w32", "w54", "w60", "w66", "w72")] == \
        ["Vehicle", "04/09/2023", "16.67", "1000", "0", "5000", "6000"]
    assert {k for page, k in sheet if page == 2 and k.startswith("cb")} == {"cb1", "cb3", "cb8", "cb20", "cb33"}
    assert not {(2, "w33"), (2, "21"), (2, "28")} & set(sheet)


def driver(cost="50000", acquired="2025-03-01", passenger=True, business=8000, placed="2025-03-05", new=(), **change):
    """A car first used in 2025: 8,000 of 10,000 miles for the business, so 80%."""
    q = _with_car(equipped(*new, **change))
    q["business"]["vehicle"].update(placed_in_service=placed, business_miles=business, other_miles=10000 - business)
    q["depreciation"]["vehicle"] = {"description": "Automobile", "acquired": acquired, "cost": cost,
                                    "passenger_automobile": passenger, "uses_actual_expenses": True}
    return q


def test_a_new_car_stops_at_the_first_year_limit():
    """20,200 x 80% = 16,160, all of it special allowance. Column (e): 40,000 - 16,160."""
    forms = f.figure(driver())
    sheet = forms["4562"]
    assert _amounts(sheet, (2, "25"), (2, "w6"), (2, "w7"), (2, "w10"), (2, "28"), (2, "21"), (2, "22")) == \
        [16160, 50000, 23840, 0, 16160, 16160, 16160]
    assert [sheet[2, k] for k in ("w3", "w4", "w5", "w8", "w9")] == ["Automobile", "03/05/2025", "80.00", "5 yrs", "200 DB-HY"]
    assert Decimal(forms["1040sc"][1, "13"]) == 16160


def test_a_heavy_truck_has_no_limit():
    sheet = f.figure(driver("50000", passenger=False, acquired="2025-01-10"))["4562"]
    # 40% of 40,000, then 20% of 24,000
    assert _amounts(sheet, (2, "25"), (2, "w10"), (2, "22")) == [16000, 4800, 20800]


def test_half_business_use_is_straight_line_without_the_allowance():
    """10,000 x 50% = 5,000 over 5 years, half a year."""
    sheet = f.figure(driver("10000", business=5000))["4562"]
    assert _amounts(sheet, (2, "w34"), (2, "w37"), (2, "28"), (2, "22")) == [5000, 500, 500, 500]
    assert sheet[2, "w36"] == "HY" and (2, "25") not in sheet


def test_a_car_first_used_late_in_the_year_uses_the_mid_quarter_convention():
    """All the basis is in the last quarter: 5,000 / 5 x 12.5%."""
    sheet = f.figure(driver("10000", business=5000, placed="2025-11-05"))["4562"]
    assert sheet[2, "w36"] == "MQ" and Decimal(sheet[2, "w37"]) == 125


def test_a_car_and_equipment_add_up():
    sheet = f.figure(driver(new=[item()]))["4562"]
    assert _amounts(sheet, (1, "14"), (2, "21"), (2, "22")) == [8000, 16160, 24160]


@pytest.mark.parametrize("make,why", [
    (lambda: driver(placed="2024-03-05", acquired="2024-03-01"), "before 2025"),
    (lambda: driver(acquired="2025-03-06"), "acquired"),
    (lambda: driver("0"), "cost"),
    # the truck alone moves the total over 40% in the last quarter, which changes the equipment's own convention
    (lambda: driver("50000", passenger=False, placed="2025-11-05", new=[item(acquired="2025-01-10")]), "convention"),
])
def test_a_car_it_cannot_figure_is_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def old_driver(placed="2023-06-10", business=10000, **change):
    """A work car first used in 2023 and always used only for the business: 60,000 less a 20,200 first-year deduction."""
    q = driver(business=business, placed=placed)
    q["depreciation"]["vehicle"] = {"description": "Automobile", "cost": "60000", "depreciable_basis": "39800",
                                    "earlier_depreciation": "32936", "first_year_business_percent": "100", "method": "MACRS",
                                    "convention": "HY", "passenger_automobile": True, "uses_actual_expenses": True, **change}
    return q


def test_an_older_car_stops_at_its_limit_for_2025():
    """39,800 x 19.2% = 7,641.60, under the 11,700 limit for a car in its third year."""
    forms = f.figure(old_driver())
    sheet = forms["4562"]
    assert _amounts(sheet, (2, "w6"), (2, "w7"), (2, "w10"), (2, "28"), (2, "22")) == [60000, 39800, *[Decimal("7641.60")] * 3]
    assert [sheet[2, k] for k in ("w4", "w5", "w8", "w9")] == ["06/10/2023", "100.00", "5 yrs", "200 DB-HY"]
    assert (2, "25") not in sheet and Decimal(forms["1040sc"][1, "13"]) == Decimal("7641.60")
    # a 90,000 basis would give 17,280
    sheet = f.figure(old_driver(cost="90000", depreciable_basis="90000", earlier_depreciation="40000"))["4562"]
    assert Decimal(sheet[2, "28"]) == 11700


def changed_driver(business=4500, **change):
    """A 30,000 car first used in 2023 at 40%, so on the straight line, without a special allowance: 12,000 of basis."""
    return old_driver(business=business, **{"cost": "30000", "depreciable_basis": "12000", "earlier_depreciation": "3600",
                                            "first_year_business_percent": "40", "method": "ADS", **change})


@pytest.mark.parametrize("make,basis,deduction", [
    (changed_driver, "13500", "2700"),  # 45% in 2025: 30,000 x 45% x 20%
    (lambda: changed_driver(6000), "18000", "3600"),  # over 50% it stays on the straight line
    # always over 50%, elected out of the allowance: 30,000 x 80% x 19.2%
    (lambda: changed_driver(8000, depreciable_basis="30000", first_year_business_percent="100", method="MACRS"), "24000", "4608"),
    # 90,000 x 80% x 19.2% = 13,824, over 80% of the 11,700 limit
    (lambda: changed_driver(8000, cost="90000", depreciable_basis="90000", first_year_business_percent="100", method="MACRS"), "72000", "9360"),
])
def test_a_car_whose_business_use_changed_uses_this_years_percentage(make, basis, deduction):
    q = make()
    sheet = f.figure(q)["4562"]
    row = ("w31", "w34", "w37") if q["business"]["vehicle"]["business_miles"] <= 5000 else ("w4", "w7", "w10")
    assert sheet[2, "28"] and [Decimal(sheet[2, row[1]]), Decimal(sheet[2, "28"])] == [Decimal(basis), Decimal(deduction)]


def test_an_older_truck_has_no_limit_and_keeps_its_quarter():
    """Bought in November 2023, mid-quarter: 90,000 x 22.80%."""
    sheet = f.figure(old_driver("2023-11-10", cost="90000", depreciable_basis="90000", earlier_depreciation="38700",
                                passenger_automobile=False, convention="MQ"))["4562"]
    assert sheet[2, "w9"] == "200 DB-MQ" and Decimal(sheet[2, "28"]) == 20520


def _placed(q, placed):
    q["business"]["vehicle"]["placed_in_service"] = placed
    return q


@pytest.mark.parametrize("make,why", [
    (lambda: old_driver(business=8000), "special allowance"),  # a 20,200 first-year deduction was taken
    (lambda: changed_driver(4500, depreciable_basis="30000", first_year_business_percent="100", method="MACRS"), "Form 4797"),
    (lambda: _placed(changed_driver(), "2019-06-10"), "recovery period"),
    (lambda: old_driver("2017-06-10"), "2018"),
    (lambda: old_driver(method="SL"), "method"),
    (lambda: old_driver(convention="XX"), "convention"),
    (lambda: old_driver(first_year_business_percent="101"), "first_year_business_percent"),
    (lambda: old_driver(depreciable_basis="60001"), "asis"),
    (lambda: old_driver(acquired="2023-06-01"), "exactly"),
])
def test_an_older_car_it_cannot_figure_is_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def test_a_depreciated_car_needs_its_miles_and_actual_expenses():
    q = driver()
    q["depreciation"]["vehicle"]["uses_actual_expenses"] = False
    with pytest.raises(DiagnosticError, match="standard mileage"):
        f.figure(q)
    q = driver()
    del q["business"]["vehicle"], q["business"]["expenses"]["9"]
    with pytest.raises(DiagnosticError, match="line 9"):
        f.figure(q)


def test_a_first_year_business_with_yearly_depreciation_is_refused():
    q = equipped(item(acquired="2025-01-10"))
    q["business"]["started_in_2025"] = True
    with pytest.raises(DiagnosticError, match="short tax year"):
        f.figure(q)
    q = equipped(item())
    q["business"]["started_in_2025"] = True
    assert "4562" in f.figure(q)


@pytest.mark.parametrize("q,why", [
    (lambda: equipped(), "at least one"),
    (lambda: equipped(item(placed_in_service="2024-03-05")), "2025"),
    (lambda: equipped(item(acquired="2025-04-01")), "acquired"),
    (lambda: equipped(item(recovery_years="6")), "recovery_years"),
    (lambda: equipped(item(section_179="9000")), "section_179"),
    (lambda: equipped(item(cost="0")), "cost"),
    (lambda: equipped(item(description="x" * 80)), "description"),
    (lambda: equipped(item(extra="1")), "exactly"),
    (lambda: equipped(*[item("900", "900")] * 3), "two items"),
    (lambda: equipped(older=[{**OLDER, "placed_in_service": "2025-06-01"}]), "before 2025"),
    (lambda: equipped(older=[{**OLDER, "convention": "MM"}]), "convention"),
    (lambda: equipped(item(), facts={**EQUIPMENT_FACTS, "no_vehicle_or_listed_property": False}), "no_vehicle"),
])
def test_equipment_it_cannot_figure_is_refused(q, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(q())


def test_depreciation_and_its_fact_must_agree():
    q = equipped(item())
    q["business"]["facts"]["no_depreciation_or_form_4562"] = True
    with pytest.raises(DiagnosticError, match="no_depreciation_or_form_4562"):
        f.figure(q)
    q = single()
    q["depreciation"] = equipped(item())["depreciation"]
    with pytest.raises(DiagnosticError, match="business"):
        f.figure(q)


@needs_templates
def test_form_4562_mails_after_schedule_c():
    q = equipped(item())
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    c = next(i for i, t in enumerate(text) if "Profit or Loss From Business" in t)
    assert any("Depreciation and Amortization" in t for t in text[c:])


@needs_templates
def test_a_sole_proprietor_return_can_be_mailed_in_order():
    q = designer()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert not any("NOT FOR FILING" in t for t in text)
    first = [next(i for i, t in enumerate(text) if title in t) for title in
             ("Additional Income and Adjustments", "Additional Taxes", "Profit or Loss From Business",
              "Self-Employment Tax", "Simplified Computation")]
    assert first == sorted(first)


def _business(path, value):
    return _set("business." + path, value)


@pytest.mark.parametrize("change,why", [
    (_business("gross_receipts", "11000"), "loss"),
    (_business("expenses.13", "100"), "line 13"),
    (_business("expenses.9", "100"), "vehicle"),
    (_business("code", "54140"), "code"),
    (_business("owner", "spouse"), "owner"),
    (_business("ein", "12"), "ein"),
    (_business("made_1099_payments", True), "will_file_1099s"),
    (_business("facts.no_home_office", False), "no_home_office"),
    (_business("other_expenses", [{"name": "A", "amount": "1"}] * 10), "nine"),
    (_business("social_security_wages", "5"), "social_security_wages"),
    (_business("extra", 1), "extra"),
    (_business("gross_receipts", "250000"), "high_income"),
    (_business("profession", "x" * 120), "profession"),
])
def test_a_business_it_cannot_finish_is_refused(change, why):
    q = designer()
    change(q)
    with pytest.raises((DiagnosticError, ValueError), match=why):
        approve(q)


def test_a_profit_too_small_for_self_employment_tax_has_no_schedule_se():
    q = designer()
    q.update(income={"wages": "40000", "medicare_wages": "40000"}, business=trade("12300", social_security_wages="40000"))
    forms = f.figure(q)
    assert {"1040sc", "1040s1", "8995"} <= set(forms) and not {"1040sse", "1040s2"} & set(forms)
    assert Decimal(f.compute(q)["23"]) == 0


SALE_FACTS = {"no_opportunity_fund": True, "no_collectibles_small_business_stock_or_real_estate": True,
              "no_other_schedule_d_items": True, "carryover_confirmed": True}


def sale(box, proceeds, cost, acquired, sold="06/02/2025", **change):
    return {"box": box, "description": "100 sh. Index Fund", "acquired": acquired, "sold": sold, "proceeds": proceeds,
            "cost": cost, "adjustment": "0", "code": "", "reviewed": True, **change}


def investor():
    """Single, 60,000 of wages, a 5,000 long-term gain, a 1,000 short-term loss and 500 of fund distributions.

    64,500 - 15,750 = 48,750 taxed, 4,500 of it at capital gain rates. 44,250: 5,075. Of the 4,500, 48,350 - 44,250 =
    4,100 is at 0% and 400 at 15% = 60. Tax 5,135.
    """
    q = single()
    q["capital_gains"] = {"sales": [sale("D", "12000", "7000", "01/05/2020"), sale("A", "3000", "4000", "03/01/2025")],
                          "capital_gain_distributions": "500", "carryover": {"short_term": "0", "long_term": "0"},
                          "facts": dict(SALE_FACTS)}
    return q


def test_stock_sales_match_the_hand_figures():
    lines = f.compute(investor())
    assert [Decimal(lines[n]) for n in ("7a", "11a", "15", "16", "34")] == [4500, 64500, 48750, 5135, 865]


def test_schedule_d_and_form_8949_tie_to_the_return():
    forms = f.figure(investor())
    d, (sheet,) = forms["1040sd"], forms["8949"]
    assert _amounts(d, *((1, f"w{n}") for n in (7, 8, 10, 23, 24, 26))) == [3000, 4000, -1000, 12000, 7000, 5000]
    assert _amounts(d, (1, "7"), (1, "13"), (1, "15"), (2, "16")) == [-1000, 500, 5500, 4500]
    assert {k for (p, k) in d if k.startswith("cb")} == {"cb2", "cb1", "cb3"} and (1, "cb2") in d and (2, "cb1") in d
    assert sheet[1, "box.A"] == sheet[2, "box.D"] == "X"
    assert (1, "cb52") not in forms["1040"]


def test_a_large_loss_is_limited_to_3000():
    """57,000 - 15,750 = 41,250: 1,192.50 + 12% x (41,275 - 11,925) = 4,714.50 -> 4,715."""
    q = investor()
    q["capital_gains"].update(sales=[sale("A", "1000", "8000", "03/01/2025")], capital_gain_distributions="0",
                              carryover={"short_term": "0", "long_term": "1000"})
    lines, d = f.compute(q), f.figure(q)["1040sd"]
    assert [Decimal(lines[n]) for n in ("7a", "11a", "16")] == [-3000, 57000, 4715]
    assert _amounts(d, (1, "14"), (2, "16"), (2, "21")) == [1000, -8000, 3000]
    assert (2, "cb6") in d and not {(2, "cb1"), (2, "cb2")} & set(d)


def test_fund_distributions_alone_need_no_schedule_d():
    q = investor()
    q["capital_gains"]["sales"] = []
    forms = f.figure(q)
    assert forms["1040"][1, "cb52"] == "X" and not {"1040sd", "8949"} & set(forms)
    assert Decimal(f.compute(q)["7a"]) == 500


def test_many_sales_fill_more_than_one_form_8949():
    q = investor()
    q["capital_gains"]["sales"] = [sale("D", "100", "50", "01/05/2020")] * 15
    assert len(f.figure(q)["8949"]) == 2
    assert approve(q)


def test_a_capital_gain_counts_as_investment_income_for_the_earned_income_credit():
    q = parent_eic()
    q["capital_gains"] = {**investor()["capital_gains"], "sales": [sale("D", "13000", "1000", "01/05/2020")],
                          "capital_gain_distributions": "0"}
    with pytest.raises(DiagnosticError, match="Investment income"):
        f.compute(q)


@needs_templates
def test_a_return_with_sales_can_be_mailed():
    q = investor()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert any("Capital Gains and Losses" in t for t in text) and any("Sales and Other Dispositions" in t for t in text)
    assert not any("NOT FOR FILING" in t for t in text)


def _gains(path, value):
    return _set("capital_gains." + path, value)


@pytest.mark.parametrize("change,why", [
    (_gains("facts.no_opportunity_fund", False), "no_opportunity_fund"),
    (_gains("carryover", {"short_term": "0"}), "carryover"),
    (_gains("capital_gain_distributions", "-1"), "capital_gain_distributions"),
    (_gains("extra", 1), "extra"),
    (_gains("sales", "x"), "sales"),
    (lambda q: q["capital_gains"]["sales"][0].update(box="A"), "does not fit the dates"),
    (lambda q: q["capital_gains"]["sales"][0].update(box="J"), "digital_assets"),
    (lambda q: q["capital_gains"].update(sales=[], capital_gain_distributions="0"), "nothing"),
])
def test_sales_it_cannot_finish_are_refused(change, why):
    q = investor()
    change(q)
    with pytest.raises((DiagnosticError, ValueError), match=why):
        approve(q)


RENTAL_FACTS = {name: True for name in (
    "actively_managed_every_property",
    "rentals_are_the_only_passive_activities_and_there_are_no_passive_credits",
    "all_amounts_at_risk", "no_personal_use", "no_hotel_style_services_or_average_stays_of_seven_days_or_less",
    "no_car_expenses", "nothing_else_first_depreciated_in_2025_and_no_section_179_or_amortization",
    "not_a_trade_or_business_for_the_qualified_business_deduction", "not_rented_to_the_filers_own_business",
    "no_rental_property_sold_in_2025")}


def house(**change):
    return {"address": "12 Elm St, Austin, TX 78701", "type": "1", "fair_rental_days": 365, "rents": "18000", "9": "1200",
            "12": "4000", "14": "800", "16": "3000", "18": "5000", **change}


def landlord(wages="60000", *properties, **change):
    """Single, 60,000 of wages and a house: 18,000 - 14,000 = 4,000.

    64,000 - 15,750 = 48,250: 1,192.50 + 12% x (48,275 - 11,925) = 5,554.50 -> 5,555.
    """
    q = single()
    q["income"] = {"wages": wages, "medicare_wages": wages}
    q["rentals"] = {"properties": list(properties) or [house()], "made_1099_payments": False, "facts": dict(RENTAL_FACTS)}
    q.update(change)
    return q


def limited_landlord():
    return landlord("140000", house(prior_unallowed_loss="500"), house(rents="1000"))


def new_house(**change):
    row = house(fair_rental_days=170, rents="9000", building_first_rented="2025-07-15", building_basis="220000", **change)
    del row["18"]
    return row


def new_landlord():
    return landlord("60000", new_house())


def test_a_building_first_rented_in_2025_is_depreciated_from_the_middle_of_the_month():
    """220,000 / 27.5 x 5.5 / 12 = 3,666.67; 9,000 - 9,000 - 3,666.67."""
    sheets = f.figure(new_landlord())
    assert _amounts(sheets["1040se"], (1, "18"), (1, "20"), (1, "21"), (1, "23d")) \
        == [Decimal("3666.67"), Decimal("12666.67"), Decimal("-3666.67"), Decimal("3666.67")]
    form, = sheets["4562"]
    assert (form[1, "w2"], form[1, "w58"]) == ("Rental property A", "07/2025")
    assert _amounts(form, (1, "w59"), (1, "w63"), (2, "22")) == [220000, Decimal("3666.67"), Decimal("3666.67")]


def test_each_activity_has_its_own_form_4562():
    """A shop building: 390,000 / 39 x 11.5 / 12 = 9,583.33. The business keeps the first Form 4562."""
    q = driver()
    q["income"] = {"wages": "40000", "medicare_wages": "40000"}
    alone = f.figure(q)["4562"]
    shop = {**new_house(type="4"), "building_first_rented": "2025-01-31", "building_basis": "390000"}
    q["rentals"] = landlord("0", new_house(), shop)["rentals"]
    business, first, second = f.figure(q)["4562"]
    assert business == alone
    assert first[1, "w2"] == "Rental property A" and second[1, "w2"] == "Rental property B"
    assert _amounts(second, (1, "w71"), (1, "w75")) == [390000, Decimal("9583.33")]


@pytest.mark.parametrize("change,why", [
    ({"18": "100"}, "line 18"),
    ({"building_first_rented": "2024-07-15"}, "in 2025"),
    ({"building_basis": "0"}, "basis"),
    ({"building_basis": "x"}, "basis"),
])
def test_a_new_building_it_cannot_depreciate_is_refused(change, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(landlord("60000", {**new_house(), **change}))


def test_a_new_building_needs_its_date_and_basis():
    row = new_house()
    del row["building_basis"]
    with pytest.raises(DiagnosticError, match="both"):
        f.figure(landlord("60000", row))


def furnished_landlord():
    return landlord("60000", house(new_appliances="1500"))


def test_appliances_bought_for_a_rental_get_the_full_special_allowance():
    """5,000 on the building's schedule goes to line 17 and the 1,500 refrigerator to line 14."""
    sheets = f.figure(furnished_landlord())
    assert _amounts(sheets["1040se"], (1, "18"), (1, "21"), (1, "23d")) == [6500, 2500, 6500]
    form, = sheets["4562"]
    assert _amounts(form, (1, "14"), (1, "17"), (2, "22")) == [1500, 5000, 6500]
    form, = f.figure(landlord("60000", new_house(new_appliances="1500")))["4562"]
    assert _amounts(form, (1, "14"), (1, "w63"), (2, "22")) == [1500, Decimal("3666.67"), Decimal("5166.67")]
    assert (1, "17") not in form


def test_new_appliances_and_new_business_equipment_are_refused_together():
    """The mid-quarter test counts everything the filers first used in 2025."""
    q = equipped(item())
    q["rentals"] = furnished_landlord()["rentals"]
    with pytest.raises(DiagnosticError, match="mid-quarter"):
        f.figure(q)


@needs_templates
def test_form_4562_for_a_rental_mails():
    q = new_landlord()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert any("Rental property A" in t and "3666.67" in t for t in text)


def test_rental_income_matches_the_hand_figures_and_prints_on_schedule_e():
    q = landlord()
    lines, sheets = f.compute(q), f.figure(q)
    expected = {"8": "4000.00", "9": "64000.00", "11a": "64000.00", "15": "48250.00", "16": "5555.00"}
    assert {n: f"{Decimal(lines[n]):.2f}" for n in expected} == expected
    assert _amounts(sheets["1040s1"], (1, "5"), (1, "10")) == [4000, 4000]
    page = sheets["1040se"]
    assert _amounts(page, *((1, n) for n in ("3", "9", "12", "18", "20", "21", "23a", "23c", "23d", "23e", "24", "26"))) \
        == [18000, 1200, 4000, 5000, 14000, 4000, 18000, 4000, 5000, 14000, 4000, 4000]
    assert (1, "22") not in page and (1, "25") not in page
    assert page[1, "w3"] == "12 Elm St, Austin, TX 78701" and page[1, "w7"] == "365" and page[1, "cb2"] == "X"
    assert "8995" not in sheets


def test_a_rental_loss_lowers_other_income_and_nets_with_a_profit():
    """House A makes 4,000, B loses 9,000 and C loses 100.50: a net loss of 5,100.50."""
    q = landlord("60000", house(), house(type="2", rents="5000"), house(type="4", rents="13899.50"))
    sheets = f.figure(q)
    page = sheets["1040se"]
    assert Decimal(f.compute(q)["11a"]) == Decimal("54899.50")
    assert _amounts(page, (1, "24"), (1, "25"), (1, "w55"), (1, "w56"), (1, "23a")) \
        == [4000, Decimal("9100.50"), 9000, Decimal("100.50"), Decimal("36899.50")]
    assert _amounts(page, (1, "26"), (1, "w53")) == [Decimal("-5100.50"), -9000]
    assert Decimal(sheets["1040s1"][1, "5"]) == Decimal("-5100.50")


def test_rental_income_joins_a_business_on_one_schedule_1():
    q = designer()
    q["rentals"] = landlord()["rentals"]
    sheet = f.figure(q)["1040s1"]
    assert Decimal(sheet[1, "10"]) == Decimal(sheet[1, "3"]) + 4000


def test_form_8582_is_attached_only_when_it_is_needed():
    """Modified income leaves out the rentals and adds back the IRA deduction, so 100,001 of wages is over the limit."""
    assert "8582" not in f.figure(landlord("100000", house(rents="10000")))
    q = landlord("100001", house(rents="10000"))
    q["ira_deduction"] = {"taxpayer": ira("7000"), "facts": dict(IRA_FACTS)}
    assert "8582" in f.figure(q)
    assert "8582" not in f.figure(landlord("150000"))  # a profit has no limit


def test_a_limited_loss_matches_the_hand_figures():
    """Losses of 6,000 and 4,000 with 140,000 of wages: (150,000 - 140,000) / 2 = 5,000 is allowed, 3,000 and 2,000."""
    q = landlord("140000", house(rents="8000"), house(rents="10000"))
    sheets = f.figure(q)
    page, form = sheets["1040se"], sheets["8582"]
    assert Decimal(f.compute(q)["11a"]) == 135000
    assert _amounts(page, (1, "22"), (1, "w55"), (1, "25"), (1, "26")) == [3000, 2000, 5000, -5000]
    assert _amounts(form, *((1, n) for n in ("1a", "1b", "1d", "3", "4", "5", "6", "7", "8", "9", "10", "11"))) \
        == [0, 10000, -10000, -10000, 10000, 150000, 140000, 10000, 5000, 5000, 0, 5000]
    assert _amounts(form, (2, "w38"), (2, "w39"), (2, "w40"), (2, "w41"), (2, "w44"), (2, "w46")) \
        == [6000, Decimal("0.6"), 3000, 3000, 4000, 2000]
    assert _amounts(form, (2, "w72"), (2, "w74"), (2, "w79"), (2, "w97")) == [3000, 3000, 2000, 5000]
    assert _amounts(form, (2, "w100"), (2, "w101"), (2, "w102"), (2, "w107"), (2, "w124")) == [6000, 3000, 3000, 2000, 5000]


def test_no_loss_is_allowed_at_150000_of_modified_income():
    q = landlord("150000", house(rents="8000"))
    sheets = f.figure(q)
    assert Decimal(f.compute(q)["11a"]) == 150000
    form = sheets["8582"]
    assert Decimal(form[1, "9"]) == 0 and not {(1, "7"), (1, "8"), (2, "w38")} & set(form)
    assert _amounts(form, (2, "w74"), (2, "w101"), (2, "w102")) == [6000, 6000, 0]
    assert Decimal(sheets["1040se"][1, "22"]) == 0


def test_a_loss_over_25000_is_cut_to_25000():
    sheets = f.figure(landlord("60000", house(rents="0", **{"12": "20000"})))
    assert _amounts(sheets["8582"], (1, "1b"), (1, "8"), (1, "9"), (2, "w101")) == [30000, 25000, 25000, 5000]
    assert Decimal(sheets["1040se"][1, "26"]) == -25000


def test_a_loss_carried_over_is_used_against_a_profit():
    """4,000 of profit less 3,000 carried over: everything is allowed, and only Parts I and IV are filled."""
    q = landlord("60000", house(prior_unallowed_loss="3000"))
    sheets = f.figure(q)
    assert _amounts(sheets["1040se"], (1, "21"), (1, "22"), (1, "24"), (1, "25"), (1, "26")) == [4000, 3000, 4000, 3000, 1000]
    form = sheets["8582"]
    assert _amounts(form, (1, "1a"), (1, "w3"), (1, "1d"), (1, "3"), (1, "w7"), (1, "w8")) == [4000, 3000, 1000, 1000, 3000, 1000]
    assert (1, "11") not in form and not any(page == 2 for page, _ in form)


def test_rental_profit_counts_as_investment_income_for_the_earned_income_credit():
    from taxora import individual_eic
    q = worker_eic()
    q["rentals"] = landlord()["rentals"]
    rent = {"net": Decimal(4000)}
    income = {"wages": Decimal(1), "interest": Decimal(5), "dividends": Decimal(0)}
    assert individual_eic.inputs(q, income, rent=rent)["investment_income"] == "4005.00"
    assert individual_eic.inputs(q, income, rent={"net": Decimal(-9)})["investment_income"] == "5.00"


def _rent(**change):
    q = landlord()
    q["rentals"].update(change)
    return q


@pytest.mark.parametrize("make,why", [
    (lambda: landlord("60000", *[house()] * 4), "three"),
    (lambda: landlord("60000", house(prior_unallowed_loss="-5")), "prior_unallowed_loss"),
    (lambda: landlord("60000", house(type="3")), "type"),
    (lambda: landlord("60000", house(fair_rental_days=366)), "fair_rental_days"),
    (lambda: landlord("60000", house(address="")), "address"),
    (lambda: landlord("60000", house(address="x" * 200)), "address"),
    (lambda: landlord("60000", house(**{"4": "5"})), "takes only"),
    (lambda: landlord("60000", house(**{"19": "5"})), "other_expense"),
    (lambda: _rent(other_expense="Gardening"), "other_expense"),
    (lambda: _rent(made_1099_payments=True), "will_file_1099s"),
    (lambda: _rent(facts={**RENTAL_FACTS, "no_personal_use": False}), "no_personal_use"),
    (lambda: _rent(properties=[]), "one to three"),
    (lambda: landlord("60000", house(rents="18000", **{"6": "50"})), None),
    (lambda: _rent(royalties="5"), "exactly"),
    (lambda: landlord("1000", house(rents="0")), "net operating loss"),
])
def test_rentals_it_cannot_take_are_refused(make, why):
    if why is None:
        f.figure(make())  # travel that isn't by car is fine on line 6
        return
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def test_other_rental_expenses_are_named():
    q = landlord("60000", house(**{"19": "250"}))
    q["rentals"].update(other_expense="HOA dues", made_1099_payments=True, will_file_1099s=True)
    page = f.figure(q)["1040se"]
    assert page[1, "w48"] == "HOA dues" and Decimal(page[1, "19"]) == 250
    assert page[1, "cb1"] == page[1, "cb3"] == "X"


@needs_templates
def test_schedule_e_mails_and_prints_no_double_sign():
    q = landlord("60000", house(), house(rents="5000"))
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    found = next(t for t in text if "Supplemental Income and Loss" in t)
    assert "12 Elm St" in found and "-9000.00" in found


@needs_templates
def test_form_8582_mails_after_schedule_e():
    q = landlord("140000", house(rents="8000"), house(rents="10000"))
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert any("Passive Activity Loss Limitations" in t and "10000.00" in t for t in text)


def test_form_8582_line_1c_prints_without_a_second_minus_sign():
    from taxora.form1040_pdf import _convert
    assert _convert("8582", {(1, "w3"): "-5.00"}, 2025) == {(1, "w3"): "5.00"}


CARE_FACTS = {name: True for name in (
    "care_was_so_the_filers_could_work", "care_was_before_age_13_or_for_a_disabled_dependent",
    "providers_were_not_the_spouse_a_parent_a_dependent_or_the_filers_child_under_19",
    "no_dependent_care_benefits_from_an_employer", "no_2024_expenses_paid_in_2025", "no_household_employee")}
STUDENT_FACTS = {name: True for name in (
    "expenses_reduced_by_scholarships_and_refunds", "not_deducted_or_used_for_another_benefit",
    "student_not_claimed_by_anyone_else", "no_education_credit_denied_before", "filers_and_students_had_tins_by_the_due_date",
    "form_1098t_received_or_not_required")}


def minded(q=None, expenses="4000", earned=("60000", "40000"), **change):
    """The family pays 4,000 of day care for Ann, 8: 3,000 x 20% = 600."""
    q = q or family()
    q["child_care"] = {"providers": [{"name": "Sunny Day Care", "address": "9 Pine St, Austin, TX 78701", "tin": "12-3456789",
                                      "amount": "4000"}],
                       "children": [{"dependent": "1", "expenses": expenses}], "facts": dict(CARE_FACTS), **change}
    if earned:
        q["child_care"]["earned_income"] = dict(zip(("taxpayer", "spouse"), earned))
    return q


BENEFIT_FACTS = {name: True for name in (
    "box_10_leaves_out_amounts_already_in_box_1_wages", "no_2024_benefits_used_in_2025",
    "no_benefits_from_the_filers_own_business", "employer_did_not_provide_the_care_itself")}


def with_care_benefits(box_10="2000", incurred="4000", expenses="2000", forfeited="0", plan="5000", **change):
    """2,000 of benefits leave 1,000 of the 3,000 limit: 1,000 x 20% = 200."""
    q = minded(expenses=expenses, benefits={
        "w2_box_10": box_10, "forfeited_or_carried_to_2026": forfeited, "plan_maximum": plan, "expenses_incurred": incurred,
        "facts": dict(BENEFIT_FACTS), **change})
    q["child_care"]["facts"]["no_dependent_care_benefits_from_an_employer"] = False
    return q


def pupil(student, credit="aoc", expenses="4000", **change):
    return {"student": student, "credit": credit, "expenses": expenses, "school": "State College", "school_ein": "74-1234567",
            "school_address": "1 College Ave, Austin, TX 78701", "form_1098t_2025": True, "form_1098t_2024_box_7": False,
            "claimed_four_years_before": False, "half_time_in_a_degree_program": True, "finished_four_years_before_2025": False,
            "drug_felony": False, **change}


def student_family(*pupils, q=None):
    """Benny, 18, has 4,000 of college costs: 2,000 + 25% x 2,000 = 2,500, of which 40% is refundable."""
    q = q or family()
    q["education"] = {"students": list(pupils) or [pupil("2")], "refundable_part_not_allowed": False,
                      "form_8867": "not a paid preparer", "facts": dict(STUDENT_FACTS)}
    return q


def minded_student_family():
    return student_family(pupil("2"), pupil("spouse", "llc", "1000"), q=minded())


def test_child_care_and_education_credits_match_the_hand_figures():
    """Tax 7,746 less 2,700 for the dependents, 600 and 1,500 is 2,946; 1,000 more is refundable."""
    q = student_family(q=minded())
    lines, sheets = f.compute(q), f.figure(q)
    expected = {"16": "7746.00", "19": "2700.00", "20": "2100.00", "22": "2946.00", "29": "1000.00"}
    assert {n: f"{Decimal(lines[n]):.2f}" for n in expected} == expected
    assert _amounts(sheets["1040s3"], (1, "2"), (1, "3"), (1, "8")) == [600, 1500, 2100]
    care = sheets["2441"]
    assert _amounts(care, *((1, n) for n in ("w6", "w18", "3", "4", "5", "6", "7", "8", "9a", "9b", "9c", "10", "11"))) \
        == [4000, 4000, 3000, 60000, 40000, 3000, 100000, 20, 600, 0, 600, 7746, 600]
    assert care[1, "w15"] == "Ann" and care[1, "w5"] == "12-3456789" and care[1, "cb5"] == "X" and (1, "cb11") not in care
    form, = sheets["8863"]
    assert _amounts(form, *((1, n) for n in ("1", "2", "3", "4", "5", "7", "8", "9", "10", "18", "19"))) \
        == [2500, 180000, 100000, 80000, 20000, 2500, 1000, 1500, 0, 0, 1500]
    assert (form[1, "w5"], form[1, "w6"]) == ("1", "000")
    assert _amounts(form, *((2, n) for n in ("27", "28", "29", "30"))) == [4000, 2000, 500, 2500]
    assert [form[2, k] for k in ("w13", "w14", "w21")] == ["7", "4", "7"]
    assert all(form[2, k] == "X" for k in ("cb1", "cb6", "cb10", "cb11", "cb14", "cb16")) and (2, "31") not in form


def test_dependent_care_benefits_fill_part_iii_and_lower_the_credit():
    sheets = f.figure(with_care_benefits())
    care = sheets["2441"]
    assert _amounts(care, *((2, str(n)) for n in range(12, 32))) == [
        2000, 0, 0, 2000, 4000, 2000, 60000, 40000, 2000, 5000, 0, 2000, 0, 2000, 0, 3000, 2000, 1000, 2000, 1000]
    assert _amounts(care, (1, "w18"), (1, "3"), (1, "9a"), (1, "11")) == [2000, 1000, 200, 200]
    assert care[2, "cb1"] == "X" and (2, "cb2") not in care
    assert _amounts(sheets["1040s3"], (1, "2")) == [200]


def test_benefits_over_the_credit_limit_leave_only_part_iii():
    """5,500 less 500 forfeited is 5,000, more than the 3,000 limit for one child, so the form stops at line 29."""
    q = with_care_benefits("5500", "9000", "4000", forfeited="500")
    sheets = f.figure(q)
    care = sheets["2441"]
    assert _amounts(care, *((2, n) for n in ("12", "14", "15", "25", "26", "29"))) == [5500, 500, 5000, 5000, 0, -2000]
    assert care[1, "w3"] == "Sunny Day Care"
    assert not {(1, "w15"), (1, "3"), (1, "11"), (2, "30"), (2, "31")} & set(care) and "1040s3" not in sheets
    assert Decimal(f.compute(q)["1z"]) == Decimal(f.compute(minded())["1z"])


def test_each_student_has_a_part_iii():
    """1,000 of the spouse's course costs give 200 of lifetime learning credit."""
    sheets = f.figure(minded_student_family())
    first, second = sheets["8863"]
    assert _amounts(first, (1, "10"), (1, "11"), (1, "12"), (1, "18"), (1, "19")) == [1000, 1000, 200, 200, 1700]
    assert second[2, "w5"] == "Pat Sample" and Decimal(second[2, "31"]) == 1000
    assert not any(page == 1 and key not in ("w1", "w2", "w3", "w4") for page, key in second)


def test_the_education_credit_phases_out():
    """(90,000 - 85,000) / 10,000 = .500: 1,250, of which 500 is refundable."""
    q = student_family(pupil("taxpayer"), q=single())
    q["income"] = {"wages": "85000", "medicare_wages": "85000"}
    form, = f.figure(q)["8863"]
    assert _amounts(form, (1, "7"), (1, "8"), (1, "9")) == [1250, 500, 750] and (form[1, "w5"], form[1, "w6"]) == ("0", "500")
    q["education"]["refundable_part_not_allowed"] = True
    form, = f.figure(q)["8863"]
    assert (1, "8") not in form and form[1, "cb1"] == "X" and Decimal(form[1, "9"]) == 1250


def test_a_single_parents_earned_income_includes_the_business():
    q = minded(designer(), earned=None)
    q.update(filing_status="hoh", dependents=[child("Ann", "2017-05-01")],
             claims={**CLAIMS, "unmarried_on_dec_31": True, "paid_over_half_of_home_costs": True})
    q["confirm"]["has_dependents"] = True
    q["income"] = {"wages": "20000", "medicare_wages": "20000"}  # 20,000 + 50,000 - 3,532.39
    sheet = f.figure(q)["2441"]
    assert sheet[1, "4"] == sheet[1, "5"] == "66467.61"


def test_a_disabled_dependent_over_12_has_the_box_checked():
    q = minded()
    q["dependents"][0].update(birth_date="2012-06-01")
    assert (1, "cb11") not in f.figure(q)["2441"]  # turned 13 in 2025
    q["dependents"][0].update(birth_date="2012-01-01")
    with pytest.raises(DiagnosticError, match="under 13"):
        f.figure(q)
    q["dependents"][0].update(disabled=True)
    assert f.figure(q)["2441"][1, "cb11"] == "X"


@pytest.mark.parametrize("make,why", [
    (lambda: minded(earned=None), "earned_income"),
    (lambda: with_care_benefits("5500", "9000"), "line 1e"),
    (lambda: with_care_benefits("2000", "1500", "0"), "line 1e"),
    (lambda: with_care_benefits("2000", "4000", "2001"), "leave out"),
    (lambda: with_care_benefits("0"), "box 10"),
    (lambda: with_care_benefits("2000", forfeited="2001"), "forfeited"),
    (lambda: with_care_benefits(facts={**BENEFIT_FACTS, "no_2024_benefits_used_in_2025": False}), "no_2024_benefits"),
    (lambda: minded(benefits={"w2_box_10": "1"}), "no_dependent_care_benefits"),
    (lambda: minded(earned=("60000", "1")), "add up"),
    (lambda: minded(earned=("100000", "0")), "No credit"),
    (lambda: minded(expenses="4001"), "providers"),
    (lambda: minded(children=[{"dependent": "2", "expenses": "5"}]), "under 13"),
    (lambda: minded(children=[{"dependent": "3", "expenses": "5"}]), "dependent"),
    (lambda: minded(children=[{"dependent": "1", "expenses": "5"}] * 2), "twice"),
    (lambda: minded(providers=[]), "one to three"),
    (lambda: minded(providers=[{"name": "A", "address": "B", "tin": "1", "amount": "4000"}]), "tin"),
    (lambda: minded(facts={**CARE_FACTS, "no_household_employee": False}), "no_household_employee"),
    (lambda: minded(single(), earned=None), "dependent"),
    (lambda: student_family(pupil("2", finished_four_years_before_2025=True)), "American opportunity"),
    (lambda: student_family(pupil("2", school_ein="")), "school_ein"),
    (lambda: student_family(pupil("2", "llc", school_ein="")), "school_ein"),  # a 2025 Form 1098-T came
    (lambda: student_family(pupil("3")), "student"),
    (lambda: student_family(pupil("2"), pupil("2")), "twice"),
    (lambda: student_family(pupil("2", credit="x")), "credit"),
    (lambda: student_family(pupil("taxpayer"), q={**single(), "income": {"wages": "95000", "medicare_wages": "95000"}}), "No education credit"),
    (lambda: {**student_family(), "education": {"students": []}}, "exactly"),
])
def test_credits_it_cannot_take_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


@needs_templates
def test_a_second_student_adds_only_page_2_of_form_8863():
    q = minded_student_family()
    text = pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert sum("Refundable American Opportunity Credit" in t for t in text) == 1
    assert sum("Student and Educational Institution Information" in t for t in text) == 2
    assert any("Sunny Day Care" in t for t in text)


TIP_FACTS = {name: True for name in (
    "ssn_valid_for_work", "listed_occupation_and_voluntary_cash_or_charged_tips", "one_employer_and_one_occupation",
    "in_w2_box_7_with_box_5_of_176100_or_less", "no_form_4137")}
OVERTIME_FACTS = {name: True for name in (
    "ssn_valid_for_work", "only_the_premium_the_fair_labor_standards_act_requires", "included_in_w2_box_1")}
CAR_FACTS = {name: True for name in (
    "loan_after_2024_secured_by_a_first_lien", "bought_new_for_personal_use_not_leased", "final_assembly_in_the_united_states",
    "passenger_vehicle_under_14000_pounds", "lender_not_related", "interest_not_deducted_elsewhere")}
VIN = "1M8GDM9AXKP042788"  # the usual example of a valid check digit


def waiter(q=None, wages="60000"):
    """Single, 8,000 of tips, 3,000 of overtime premium and 1,200 of car loan interest."""
    q = q or single()
    q["income"] = {"wages": wages, "medicare_wages": wages}
    q["confirm"]["tips_overtime_or_car_loan_deduction"] = True
    q.update(tips={"amount": "8000", "facts": dict(TIP_FACTS)}, overtime={"amount": "3000", "facts": dict(OVERTIME_FACTS)},
             car_loans={"vehicles": [{"vin": VIN, "interest": "1200"}], "facts": dict(CAR_FACTS)})
    return q


def test_tips_overtime_and_car_loan_interest_match_the_hand_figures():
    """60,000 - 15,750 - 12,200 = 32,050; 1,192.50 + 12% x (32,075 - 11,925) = 3,610.50 -> 3,611."""
    q = waiter()
    lines, sheet = f.compute(q), f.figure(q)["1040s1a"]
    assert [Decimal(lines[n]) for n in ("13b", "15", "16")] == [12200, 32050, 3611]
    assert _amounts(sheet, *((1, n) for n in ("4a", "4b", "4c", "6", "7", "8", "9", "10", "13", "14a", "14c", "15", "17", "18", "21"))) \
        == [8000, 0, 8000, 8000, 8000, 60000, 150000, 0, 8000, 3000, 3000, 3000, 150000, 0, 3000]
    assert sheet[2, "22a.vin"] == VIN
    assert _amounts(sheet, *((2, n) for n in ("22a.iii", "23", "24", "25", "26", "27", "30", "38"))) \
        == [1200, 1200, 1200, 60000, 100000, 0, 1200, 12200]
    assert not {(1, "11"), (1, "19"), (2, "28"), (2, "31"), (2, "37")} & set(sheet)


def test_the_tips_and_overtime_deductions_phase_out():
    """10,500 over 150,000 takes 10 x 100 from each; 20,500 over 100,000 takes 21 x 200 from the interest."""
    q = waiter(wages="160500")
    q["car_loans"]["vehicles"] = [{"vin": VIN, "interest": "9000"}, {"vin": "1" * 17, "interest": "4000"}]
    with pytest.raises(DiagnosticError, match="No deduction"):  # 10,000 less 12,200
        f.figure(q)
    q = waiter(wages="120500")
    q["car_loans"]["vehicles"] = [{"vin": VIN, "interest": "9000"}, {"vin": "1" * 17, "interest": "4000"}]
    assert _amounts(f.figure(q)["1040s1a"], *((2, n) for n in ("23", "24", "28", "29", "30"))) == [13000, 10000, 21, 4200, 5800]
    q = waiter(wages="160500")
    del q["car_loans"]
    sheet = f.figure(q)["1040s1a"]
    assert _amounts(sheet, (1, "11"), (1, "12"), (1, "13"), (1, "19"), (1, "21"), (2, "38")) \
        == [10, 1000, 7000, 10, 2000, 9000]


def test_a_senior_can_also_deduct_overtime():
    q = older_single()
    before = Decimal(f.figure(q)["1040s1a"][2, "38"])
    q["confirm"]["tips_overtime_or_car_loan_deduction"] = True
    q["overtime"] = {"amount": "500", "facts": dict(OVERTIME_FACTS)}
    sheet = f.figure(q)["1040s1a"]
    assert Decimal(sheet[2, "37"]) == before and Decimal(sheet[2, "38"]) == before + 500
    assert (1, "4a") not in sheet and (2, "23") not in sheet


def two_job_waiter():
    """The waiter with 5,000 of tips from one job and 3,000 from another: the same 8,000."""
    q = waiter()
    facts = {name: True for name in TIP_FACTS if name != "one_employer_and_one_occupation"}
    del q["tips"]
    q["tips_by_employer"] = {"employers": [{"employer": "Blue Cafe", "amount": "5000"}, {"employer": "Red Grill", "amount": "3000"}],
                             "facts": {**facts, "one_tipped_occupation_for_each_person": True}}
    return q


def test_tips_from_two_jobs_go_on_line_4c_with_zero_on_4a_and_4b():
    one, two = f.figure(waiter())["1040s1a"], f.figure(two_job_waiter())["1040s1a"]
    assert _amounts(two, (1, "4a"), (1, "4b"), (1, "4c"), (1, "6"), (1, "13"), (2, "38")) == [0, 0, 8000, 8000, 8000, 12200]
    assert {k: v for k, v in one.items() if k != (1, "4a")} == {k: v for k, v in two.items() if k != (1, "4a")}


def test_line_4c_for_several_jobs_is_labelled_unverified():
    assert "UNVERIFIED" in f.before_mailing(two_job_waiter()) and "UNVERIFIED" not in f.before_mailing(waiter())


@pytest.mark.parametrize("change,why", [
    (lambda q: q["tips_by_employer"]["employers"].pop(), "two to ten"),
    (lambda q: q["tips_by_employer"]["employers"][1].update(employer="blue  cafe"), "twice"),
    (lambda q: q["tips_by_employer"]["employers"][1].update(employer=" "), "name"),
    (lambda q: q["tips_by_employer"]["employers"][1].update(amount="0"), "more than zero"),
    (lambda q: q["tips_by_employer"]["employers"][1].update(amount="53000"), "more than the wages"),
    (lambda q: q["tips_by_employer"]["facts"].update(no_form_4137=False), "no_form_4137"),
    (lambda q: q.update(tips=waiter()["tips"]), "not both"),
])
def test_tips_from_several_jobs_it_cannot_take_are_refused(change, why):
    q = two_job_waiter()
    change(q)
    with pytest.raises(DiagnosticError, match=why):
        f.figure(q)


def _without_entries(q):
    for name in ("tips", "overtime", "car_loans"):
        del q[name]


@pytest.mark.parametrize("change,why", [
    (_without_entries, "tips_overtime_or_car_loan_deduction"),
    (lambda q: q["confirm"].update(tips_overtime_or_car_loan_deduction=False), "tips_overtime_or_car_loan_deduction"),
    (lambda q: q["tips"]["facts"].update(no_form_4137=False), "no_form_4137"),
    (lambda q: q["overtime"]["facts"].pop("ssn_valid_for_work"), "ssn_valid_for_work"),
    (lambda q: q["tips"].update(amount="58000"), "more than the wages"),
    (lambda q: q["tips"].update(amount="0"), "more than zero"),
    (lambda q: q["tips"].update(other="1"), "exactly"),
    (lambda q: q["car_loans"]["vehicles"][0].update(vin="1M8GDM9AXKP042789"), "vin"),
    (lambda q: q["car_loans"]["vehicles"][0].update(vin="1M8GDM9AOKP04278"), "vin"),
    (lambda q: q["car_loans"].update(vehicles=q["car_loans"]["vehicles"] * 2), "twice"),
    (lambda q: q["car_loans"].update(vehicles=[]), "one or two"),
])
def test_schedule_1a_entries_it_cannot_take_are_refused(change, why):
    q = waiter()
    change(q)
    with pytest.raises(DiagnosticError, match=why):
        f.figure(q)


def test_a_car_loan_deduction_that_phases_out_entirely_is_refused():
    q = waiter(wages="160500")
    del q["tips"], q["overtime"]
    with pytest.raises(DiagnosticError, match="No deduction"):
        f.figure(q)


SAVER_FACTS = {name: True for name in (
    "no_contributor_was_a_student_or_born_after_january_1_2008", "rollovers_and_employer_contributions_left_out",
    "all_distributions_since_2023_entered", "distributions_on_a_joint_return_came_in_years_filed_jointly")}
HSA_FACTS = {name: True for name in (
    "high_deductible_health_plan", "no_other_disqualifying_coverage_or_medicare",
    "contributions_made_by_april_15_2026", "only_one_filer_has_an_hsa", "no_archer_msa_or_ira_funding_distribution",
    "no_rollover_or_excess_withdrawn", "no_testing_period_failed_in_2025")}


def retirement_saver(q=None, wages="25000", spouse=None, distributions="0", **mine):
    """Single, 25,000 of wages, 1,000 to an IRA and 1,500 to a 401(k): 2,000 x .2 = 400."""
    q = q or single()
    q["income"] = {"wages": wages, "medicare_wages": wages}
    q["savers_credit"] = {"taxpayer": {"ira": "1000", "deferrals": "1500", **mine}, "distributions": distributions, "facts": dict(SAVER_FACTS)}
    if "spouse" in q:
        q["savers_credit"]["spouse"] = spouse or {"ira": "0", "deferrals": "0"}
    return q


def health_saver(q=None, **change):
    """Single, 55 or older, self-only: 4,000 of their own and 1,000 from the employer, within 5,300."""
    q = q or single()
    q["income"] = {"wages": "60000", "medicare_wages": "60000"}
    q["hsa"] = {"owner": "taxpayer", "same_coverage_all_year": True, "coverage": "self", "age_55_by_end_of_2025": True, "contributions": "4000", "employer": "1000",
                "distributions": "700", "medical_expenses": "900", "facts": dict(HSA_FACTS), **change}
    return q


def two_savers(first="family", second="family", share="4275", **change):
    """Each spouse has an HSA. Family coverage: 8,550 between them, and 1,000 more for the one who is 55."""
    q = health_saver(joint(), coverage=first, age_55_by_end_of_2025=False, contributions="3000", distributions="0", medical_expenses="0")
    q["hsa"]["facts"]["only_one_filer_has_an_hsa"] = False
    q["second_hsa"] = {"coverage": second, "age_55_by_end_of_2025": True, "contributions": "5000", "employer": "0",
                       "distributions": "300", "medical_expenses": "300", **({"family_limit_share": share} if share else {}), **change}
    return q


GOODS_FACTS = {name: True for name in (
    "clothing_and_household_items_in_good_used_condition_or_better", "nothing_worth_more_than_it_cost",
    "no_vehicle_boat_aircraft_securities_or_business_inventory", "given_outright_to_public_charities",
    "written_acknowledgment_for_each_gift_of_250_or_more")}


def goods_row(value, **change):
    return {"charity": "Sample Thrift", "charity_address": "9 Pine St, Austin, TX 78701", "description": "Clothing, good used condition",
            "given": "06/15/2025", "value": value, "method": "Thrift shop prices", **change}


def small_giver(total="450", *items):
    q = itemizer()
    q["donated_goods"] = {"total": total, "items": list(items), "facts": dict(GOODS_FACTS)}
    return q


def goods_giver():
    """800 of furniture and 200 of clothes."""
    return small_giver("1000", goods_row("800", description="Sofa and table, good used condition", acquired="05/2019",
                                         how_acquired="Purchase", cost="2400"), goods_row("200"))


def losing_gambler():
    q = itemizer()
    q["other_income"] = {"gambling_winnings": "3000", "facts": dict(OTHER_FACTS)}
    q["itemized"]["gambling_losses"] = "2500"
    return q


def saving_student_family():
    q = retirement_saver(student_family(pupil("taxpayer"), q=minded(earned=("40000", "30000"))), wages="70000")
    return q


def test_the_savers_credit_matches_the_hand_figures():
    """Tax on 9,250 is 928; less 400 is 528."""
    q = retirement_saver()
    lines, sheets = f.compute(q), f.figure(q)
    assert [Decimal(lines[n]) for n in ("16", "20", "22")] == [928, 400, 528]
    assert _amounts(sheets["1040s3"], (1, "4"), (1, "8")) == [400, 400]
    sheet = sheets["8880"]
    assert _amounts(sheet, *((1, n) for n in ("1", "2", "3", "4", "5", "6", "7", "8", "10", "11", "12"))) \
        == [1000, 1500, 2500, 0, 2500, 2000, 2000, 25000, 400, 928, 400]
    assert sheet[1, "w9"] == "2" and not {(1, f"w{n}") for n in range(3, 9)} & set(sheet)


def test_the_savers_credit_comes_after_care_and_education():
    """70,000 - 31,500 = 38,500, tax 4,146; less 600 and 1,500 leaves 2,046. 2,000 x .1 = 200."""
    sheets = f.figure(saving_student_family())
    assert _amounts(sheets["1040s3"], (1, "2"), (1, "3"), (1, "4"), (1, "8")) == [600, 1500, 200, 2300]
    assert _amounts(sheets["8880"], (1, "11"), (1, "12"), (1, "w5"), (1, "w8")) == [2046, 200, 0, 0]


def test_distributions_count_against_both_spouses():
    q = retirement_saver(joint(), wages="45000", spouse={"ira": "3000", "deferrals": "0"}, distributions="1000")
    sheet = f.figure(q)["8880"]
    assert _amounts(sheet, (1, "4"), (1, "w6"), (1, "6"), (1, "w8"), (1, "7")) == [1000, 1000, 1500, 2000, 3500]


def test_the_hsa_deduction_matches_the_hand_figures():
    """56,000 - 15,750 = 40,250; 1,192.50 + 12% x (40,275 - 11,925) = 4,594.50 -> 4,595."""
    q = health_saver()
    lines, sheets = f.compute(q), f.figure(q)
    assert [Decimal(lines[n]) for n in ("10", "11a", "16")] == [4000, 56000, 4595]
    assert _amounts(sheets["1040s1"], (2, "13"), (2, "26")) == [4000, 4000]
    sheet = sheets["8889"]
    assert sheet[1, "cb1"] == "X" and (1, "cb2") not in sheet and (1, "17b") not in sheet
    assert _amounts(sheet, *((1, n) for n in ("2", "3", "5", "6", "7", "8", "9", "11", "12", "13", "14a", "14c", "15", "16"))) \
        == [4000, 5300, 5300, 5300, 0, 5300, 1000, 1000, 4300, 4000, 700, 700, 900, 0]


def hsa_spender(free="0"):
    """3,000 taken out with 900 of medical costs leaves 2,100 taxable."""
    return health_saver(distributions="3000", free_of_the_20_percent_tax=free)


def test_hsa_money_spent_on_other_things_is_taxed():
    """62,100 - 4,000 - 15,750 = 42,350: 1,192.50 + 12% x (42,375 - 11,925) = 4,846.50 -> 4,847. 20% of 2,100 is 420."""
    lines, sheets = f.compute(hsa_spender()), f.figure(hsa_spender())
    assert [Decimal(lines[n]) for n in ("8", "11a", "16", "23", "24")] == [2100, 58100, 4847, 420, 5267]
    assert _amounts(sheets["8889"], (1, "16"), (1, "17b")) == [2100, 420] and (1, "cb3") not in sheets["8889"]
    assert _amounts(sheets["1040s1"], (1, "8f"), (1, "9"), (1, "10")) == [2100, 2100, 2100]
    assert _amounts(sheets["1040s2"], (2, "17c"), (2, "18"), (2, "21")) == [420, 420, 420]


def test_hsa_money_taken_after_65_owes_only_income_tax():
    lines, sheets = f.compute(hsa_spender("2100")), f.figure(hsa_spender("2100"))
    assert sheets["8889"][1, "cb3"] == "X" and _amounts(sheets["8889"], (1, "17b")) == [0] and "1040s2" not in sheets
    assert [Decimal(lines[n]) for n in ("8", "23")] == [2100, 0]


def test_a_married_owner_of_55_has_the_extra_1000_on_line_7():
    q = health_saver(joint(), owner="spouse", coverage="family", contributions="8550", distributions="0", medical_expenses="0")
    sheet = f.figure(q)["8889"]
    assert _amounts(sheet, (1, "3"), (1, "7"), (1, "8"), (1, "13")) == [8550, 1000, 9550, 8550]
    assert sheet[1, "w2"] == "000-00-0002" and sheet[1, "cb2"] == "X" and (1, "14a") not in sheet


def test_two_spouses_with_hsas_share_the_family_limit():
    """The first may put in 8,550 - 3,000 = 5,550; the second 3,000 + 1,000 = 4,000. 3,000 + 4,000 is deducted."""
    sheets = f.figure(two_savers(share="3000", contributions="4000"))
    one, two = sheets["8889"]
    assert _amounts(one, *((1, n) for n in ("3", "5", "6", "7", "8", "9", "13"))) == [8550, 8550, 5550, 0, 5550, 1000, 3000]
    assert _amounts(two, *((1, n) for n in ("3", "5", "6", "7", "8", "13", "14a"))) == [8550, 8550, 3000, 1000, 4000, 4000, 300]
    assert [one[1, "w2"], two[1, "w2"]] == ["000-00-0001", "000-00-0002"] and one[1, "cb2"] == two[1, "cb2"] == "X"
    assert _amounts(sheets["1040s1"], (2, "13")) == [7000]


def test_two_spouses_with_self_only_plans_have_their_own_limits():
    one, two = f.figure(two_savers("self", "self", None, contributions="5300"))["8889"]
    assert _amounts(one, (1, "6"), (1, "8")) == [4300, 4300] and _amounts(two, (1, "6"), (1, "7"), (1, "8")) == [5300, 0, 5300]


def test_both_spouses_hsa_money_spent_on_other_things_is_added_up():
    q = two_savers(distributions="1000", medical_expenses="300", free_of_the_20_percent_tax="0")
    q["hsa"].update(distributions="500", medical_expenses="0", free_of_the_20_percent_tax="0")
    sheets = f.figure(q)
    assert _amounts(sheets["1040s1"], (1, "8f")) == [1200] and _amounts(sheets["1040s2"], (2, "17c")) == [240]


@pytest.mark.parametrize("make,why", [
    (lambda: two_savers(second="self"), "choose family for both"),
    (lambda: two_savers(share=None), "family_limit_share"),
    (lambda: two_savers(share="8551"), "8,550"),
    (lambda: two_savers("self", "self", "100", contributions="100"), "family_limit_share"),
    (lambda: two_savers(contributions="5276"), "over the 2025 limit"),
    (lambda: {k: v for k, v in two_savers().items() if k != "hsa"}, "first HSA"),
    (lambda: {**health_saver(), "second_hsa": two_savers()["second_hsa"]}, "joint return"),
    (lambda: {**two_savers(), "hsa": health_saver()["hsa"]}, "only_one_filer_has_an_hsa"),
    (lambda: {**two_savers(), "hsa": {**part_year_saver(q=joint())["hsa"], "facts": two_savers()["hsa"]["facts"]}}, "same coverage"),
])
def test_two_hsas_that_cannot_be_figured_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def overfunded_hsa(q=None, value="9000", contributions="4800"):
    """A limit of 5,300 less the employer's 1,000 is 4,300, so 500 of the 4,800 is over: 6% is 30."""
    return health_saver(q, contributions=contributions, excess_left_in_the_account={
        "account_value": value, "facts": {"none_over_the_limit_from_2024": True}})


def test_hsa_money_over_the_limit_owes_6_percent_on_form_5329():
    lines, sheets = f.compute(overfunded_hsa()), f.figure(overfunded_hsa())
    sheet, = sheets["5329"]
    assert _amounts(sheet, *((2, n) for n in ("42", "47", "48", "49"))) == [0, 500, 500, 30]
    assert sheet[1, "w1"] == "Sam Sample" and not {(1, "1"), (2, "43")} & set(sheet)
    assert _amounts(sheets["8889"], (1, "2"), (1, "13")) == [4800, 4300]
    assert _amounts(sheets["1040s2"], (1, "8"), (2, "21")) == [30, 30] and (1, "cb12") not in sheets["1040s2"]
    assert Decimal(lines["23"]) == 30
    assert _amounts(f.figure(overfunded_hsa(value="200"))["5329"][0], (2, "49")) == [12]   # 6% of the smaller value


def test_an_early_withdrawal_and_an_hsa_excess_share_form_5329():
    q = overfunded_hsa(early_withdrawer())
    sheet, = f.figure(q)["5329"]
    assert _amounts(sheet, (1, "4"), (2, "49")) == [1000, 30]
    assert _amounts(f.figure(q)["1040s2"], (1, "8")) == [1030] and (1, "cb12") not in f.figure(q)["1040s2"]


def test_each_spouse_with_an_hsa_excess_has_a_form_5329():
    q = two_savers(contributions="5375", excess_left_in_the_account=overfunded_hsa()["hsa"]["excess_left_in_the_account"])
    sheet, = f.figure(q)["5329"]
    assert sheet[1, "w2"] == "000-00-0002" and _amounts(sheet, (2, "47"), (2, "49")) == [100, 6]


@pytest.mark.parametrize("make,why", [
    (lambda: overfunded_hsa(contributions="4300"), "aren't over"),
    (lambda: health_saver(contributions="0", employer="5301"), "employer"),
    (lambda: health_saver(contributions="4800", excess_left_in_the_account={"account_value": "1", "facts": {}}), "none_over_the_limit_from_2024"),
])
def test_hsa_excesses_that_cannot_be_figured_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def test_donated_goods_go_on_schedule_a_line_12():
    sheets = f.figure(small_giver())
    assert _amounts(sheets["1040sa"], (1, "11"), (1, "12"), (1, "14"), (1, "17")) == [5000, 450, 5450, 38200]
    assert "8283" not in sheets


def test_donated_goods_over_500_dollars_print_form_8283():
    sheets = f.figure(goods_giver())
    sheet = sheets["8283"]
    assert Decimal(sheets["1040sa"][1, "12"]) == 1000
    assert sheet[1, "w1"] == "Sam Sample & Pat Sample" and sheet[1, "w5"] == "Sample Thrift\n9 Pine St, Austin, TX 78701"
    assert sheet[1, "w6"] == "Sofa and table, good used condition" and (1, "w7") not in sheet   # w7 is the vehicle number
    assert [sheet[1, f"w{n}"] for n in range(17, 23)] == ["06/15/2025", "05/2019", "Purchase", "2400.00", "800.00", "Thrift shop prices"]
    assert sheet[1, "w23"] == "06/15/2025" and sheet[1, "w27"] == "200.00" and not {(1, "w24"), (1, "w25"), (1, "w26")} & set(sheet)


def test_gambling_losses_go_on_schedule_a_up_to_the_winnings():
    """Medical is 12,000 less 7.5% of 153,000, 11,475, or 525: 37,525 + 2,500."""
    sheet = f.figure(losing_gambler())["1040sa"]
    assert _amounts(sheet, (1, "16"), (1, "17")) == [2500, 40025] and sheet[1, "w5"] == "Gambling losses"


@pytest.mark.parametrize("make,why", [
    (lambda: small_giver("501"), "Form 8283"),
    (lambda: small_giver("1000", goods_row("800", acquired="05/2019", how_acquired="Purchase", cost="2400")), "add up"),
    (lambda: small_giver("800", goods_row("800")), "acquired, cost, how_acquired"),
    (lambda: small_giver("800", goods_row("800", acquired="05/2019", how_acquired="Purchase", cost="700")), "worth more than it cost"),
    (lambda: small_giver("600", goods_row("300", given="06/15/2024"), goods_row("300")), "2025"),
    (lambda: small_giver("5001", goods_row("5001", acquired="05/2019", how_acquired="Purchase", cost="9000")), "5,000"),
    (lambda: {**small_giver(), "itemized": {**small_giver()["itemized"], "cash_gifts": "45000"}}, "30%"),
    (lambda: {**single(), "donated_goods": small_giver()["donated_goods"]}, "itemized"),
    (lambda: {**losing_gambler(), "itemized": {**losing_gambler()["itemized"], "gambling_losses": "3001"}}, "winnings"),
])
def test_gifts_and_losses_that_cannot_be_deducted_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


MARKET_FACTS = {name: True for name in (
    "every_form_1095a_is_entered", "covers_only_people_on_this_return", "no_one_eligible_for_other_coverage_in_these_months",
    "premiums_paid_by_april_15_2026", "benchmark_premiums_are_right", "no_dependent_must_file_a_return", "everyone_lawfully_present")}


def insured_at_market(q=None, premiums="6000", benchmark="7200", advance="1500", **change):
    """Single, 60,000: 398% of 15,060, so 8.45% is 5,070. 7,200 - 5,070 = 2,130 of credit, 1,500 of it paid ahead."""
    q = q or single()
    q["confirm"]["marketplace_insurance"] = True
    q["marketplace"] = {"region": "48", "same_every_month": True,
                        "annual": {"premiums": premiums, "benchmark": benchmark, "advance": advance}, "facts": dict(MARKET_FACTS), **change}
    return q


def repaying():
    return insured_at_market(advance="4000")


def insured_late_in_the_year():
    """Three months: 5,070 / 12 = 423; 600 - 423 = 177 a month."""
    q = insured_at_market(same_every_month=False, months=[
        {"month": n, "premiums": "500", "benchmark": "600", "advance": "100"} for n in ("10", "11", "12")])
    del q["marketplace"]["annual"]
    return q


def test_the_premium_tax_credit_is_a_payment():
    lines, sheets = f.compute(insured_at_market()), f.figure(insured_at_market())
    sheet = sheets["8962"]
    assert _amounts(sheet, *((1, n) for n in ("1", "2a", "3", "4", "5", "7", "w3", "8b"))) == \
        [1, 60000, 60000, 15060, 398, Decimal("0.0845"), 5070, 423]
    assert _amounts(sheet, *((1, f"w{n}") for n in range(4, 10))) == [6000, 7200, 5070, 2130, 2130, 1500]
    assert _amounts(sheet, (1, "24"), (1, "25"), (1, "26")) == [2130, 1500, 630] and not {(1, "27"), (1, "28"), (1, "29")} & set(sheet)
    assert {k[1] for k in sheet if k[1].startswith("cb")} == {"cb4", "cb6", "cb7"}
    assert _amounts(sheets["1040s3"], (1, "9"), (1, "15")) == [630, 630] and (1, "8") not in sheets["1040s3"]
    assert Decimal(lines["31"]) == 630 and Decimal(lines["33"]) == 6630


def test_too_much_paid_ahead_is_repaid_up_to_the_limit():
    """1,870 too much, limited to 1,625 for a single filer from 300% to 400%."""
    lines, sheets = f.compute(repaying()), f.figure(repaying())
    assert _amounts(sheets["8962"], (1, "27"), (1, "28"), (1, "29")) == [1870, 1625, 1625] and (1, "26") not in sheets["8962"]
    assert _amounts(sheets["1040s2"], (1, "1a"), (1, "1z"), (1, "w4")) == [1625, 1625, 1625] and (2, "21") not in sheets["1040s2"]
    assert [Decimal(lines[n]) for n in ("16", "17", "18", "24")] == [5075, 1625, 6700, 6700]


def test_part_year_marketplace_coverage_goes_month_by_month():
    sheet = f.figure(insured_late_in_the_year())["8962"]
    assert _amounts(sheet, *((1, f"w{n}") for n in range(64, 70))) == [500, 600, 423, 177, 177, 100]  # October
    assert _amounts(sheet, (1, "24"), (1, "25"), (1, "26")) == [531, 300, 231]
    assert (1, "cb8") in sheet and not {(1, "w4"), (1, "w10"), (1, "cb7")} & set(sheet)


def test_household_income_counts_untaxed_social_security():
    sheet = f.figure(insured_at_market(retired_couple()))["8962"]
    assert _amounts(sheet, (1, "1"), (1, "2a")) == [2, 81000]  # 75,700 + 30,000 - 24,700


@pytest.mark.parametrize("make,why", [
    (lambda: {k: v for k, v in insured_at_market().items() if k != "marketplace"}, "marketplace_insurance"),
    (lambda: {**insured_at_market(), "confirm": dict(NONE_APPLY)}, "confirm marketplace_insurance"),
    (lambda: insured_at_market(region="TX"), "region"),
    (lambda: insured_at_market(facts={}), "every_form_1095a"),
    (lambda: insured_at_market(months=[]), "exactly"),
    (lambda: insured_at_market(premiums="0"), "premiums"),
    (lambda: insured_at_market(same_every_month="yes"), "true or false"),
    (lambda: {**insured_late_in_the_year(), "marketplace": {**insured_late_in_the_year()["marketplace"], "months": [
        {"month": "3", "premiums": "1", "benchmark": "1", "advance": "0"}] * 2}}, "twice"),
    (lambda: {**insured_late_in_the_year(), "marketplace": {**insured_late_in_the_year()["marketplace"], "months": []}}, "at least one"),
    (lambda: insured_at_market({**single(), "income": {"wages": "15000", "medicare_wages": "15000"}, "age_blind": {
        "taxpayer": {"born_before_1961_01_02": True, "blind": False, "ssn_valid_for_work": True}},
        "confirm": {**NONE_APPLY, "age_65_or_blind": True}}), "poverty line"),
    (lambda: insured_at_market(insured()), "health_insurance"),
])
def test_marketplace_insurance_it_cannot_figure_is_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


ENERGY_FACTS = {name: True for name in (
    "main_home_at_the_address_on_this_return", "installed_in_2025_and_first_used_by_the_filers", "should_last_five_years",
    "rebates_subsidies_and_business_use_left_out", "no_one_outside_this_return_shared_the_cost", "not_part_of_building_the_home",
    "products_qualify_with_proof_kept", "installation_labor_left_out_of_insulation_doors_and_windows",
    "battery_holds_at_least_3_kilowatt_hours", "audit_had_an_inspection_and_report_by_a_certified_auditor")}


def greener_home(q=None, products=(), **amounts):
    q = q or single()
    q["home_energy"] = {**dict.fromkeys(("solar_electric", "solar_water", "small_wind", "geothermal", "battery", "carryforward_2024",
                                         "insulation", "audit"), "0"), **amounts, "facts": dict(ENERGY_FACTS)}
    if products:
        q["home_energy"]["products"] = [dict(zip(("kind", "qmid", "cost"), row)) for row in products]
    return q


def improved_home():
    """Insulation 300; doors 250 + 30% x 500 = 400; windows 600 (limited): 1,300, so 1,200. The heat pump adds 2,000 (limited)."""
    return greener_home(insulation="1000", products=[
        ("door", "B2C3", "500"), ("door", "A1B2", "1000"), ("window", "W1N1", "900"), ("window", "W1N2", "1500"), ("heat_pump", "H3P4", "9000")])


def solar_home():
    """30% x 20,000 = 6,000, more than the tax of 5,075; 925 carries to 2026."""
    return greener_home(solar_electric="15000", battery="5000")


def solar_family():
    """Joint, tax 7,746. Worksheet B: 2,700 less 1,700 leaves 1,000, so solar can use 6,746 and the child credit takes the last 1,000."""
    return greener_home(family(), solar_electric="40000")


def test_home_improvements_are_limited_line_by_line():
    lines, sheets = f.compute(improved_home()), f.figure(improved_home())
    sheet = sheets["5695"]
    assert _amounts(sheet, *((2, n) for n in ("18a", "18b", "19a", "19c", "19d", "19e", "19f", "19g", "19h", "20a", "20b", "20c", "20d"))) == \
        [1000, 300, 1000, 250, 500, 0, 500, 150, 400, 2400, 0, 2400, 600]
    assert [sheet[2, k] for k in ("w8", "w11", "w17", "w20")] == ["A1B2", "B2C3", "W1N2", "W1N1"]
    assert _amounts(sheet, (2, "w10"), (2, "w16"), (2, "w19")) == [500, 1500, 900]
    assert _amounts(sheet, *((4, n) for n in ("27", "28", "29a", "29b", "29g", "29h", "30", "31", "32"))) == \
        [1300, 1200, 9000, 0, 9000, 2000, 3200, 5075, 3200]
    assert {k for k in sheet if k[1].startswith("cb")} == {(2, "cb1"), (2, "cb3"), (2, "cb5"), (2, "cb8"), (3, "cb1"), (3, "cb3"), (3, "cb6"), (4, "cb2")}
    assert (1, "6a") not in sheet and sheet[1, "w2"] == "000000001"
    assert _amounts(sheets["1040s3"], (1, "5b"), (1, "8")) == [3200, 3200] and (1, "5a") not in sheets["1040s3"]
    assert [Decimal(lines[n]) for n in ("18", "20", "22")] == [5075, 3200, 1875]


def test_solar_credit_over_the_tax_carries_to_2026():
    lines, sheets = f.compute(solar_home()), f.figure(solar_home())
    sheet = sheets["5695"]
    assert _amounts(sheet, *((1, n) for n in ("1", "5b", "6a", "6b", "13", "14", "15", "16"))) == [15000, 5000, 20000, 6000, 6000, 5075, 5075, 925]
    assert {k for k in sheet if k[1].startswith("cb")} == {(1, "cb1"), (1, "cb4")} and (4, "32") not in sheet
    assert _amounts(sheets["1040s3"], (1, "5a"), (1, "8")) == [5075, 5075] and Decimal(lines["22"]) == 0


def test_solar_credit_goes_before_the_part_of_the_child_credit_that_is_refundable():
    lines, sheets = f.compute(solar_family()), f.figure(solar_family())
    assert _amounts(sheets["5695"], (1, "13"), (1, "14"), (1, "15"), (1, "16")) == [12000, 6746, 6746, 5254]
    assert [Decimal(lines[n]) for n in ("18", "19", "20", "22", "28")] == [7746, 1000, 6746, 0, 1700]


def test_a_2024_solar_carryforward_needs_no_2025_costs():
    sheet = f.figure(greener_home(carryforward_2024="800"))["5695"]
    assert _amounts(sheet, (1, "12"), (1, "13"), (1, "15"), (1, "16")) == [800, 800, 800, 0] and not {(1, "6a"), (1, "cb2"), (1, "w3")} & set(sheet)


def test_an_improvement_credit_comes_after_the_savers_and_education_credits():
    plain = f.figure(saving_student_family())["1040s3"]
    sheets = f.figure(greener_home(saving_student_family(), insulation="9000"))
    left = Decimal(f.compute(saving_student_family())["18"]) - sum(Decimal(plain.get((1, n), "0")) for n in ("2", "3", "4"))
    assert _amounts(sheets["5695"], (4, "31"), (4, "32")) == [left, min(left, 1200)]


@pytest.mark.parametrize("make,why", [
    (lambda: greener_home(), "costs"),
    (lambda: greener_home(products=[("door", "A1B2", "5")] * 4), "statement"),
    (lambda: greener_home(products=[("heat_pump", "A1B", "5")]), "four letters"),
    (lambda: greener_home(products=[("stove", "A1B2", "5")]), "kind"),
    (lambda: greener_home(products=[("door", "A1B2", "0")]), "more than zero"),
    (lambda: greener_home(solar_electric="x"), "solar_electric"),
    (lambda: {**greener_home(audit="100"), "home_energy": {**greener_home(audit="100")["home_energy"], "facts": {}}}, "main_home"),
    (lambda: {**single(), "home_energy": {"audit": "100"}}, "exactly"),
    (lambda: greener_home({**single(), "address": {**single()["address"], "city": "Truth or Consequences"}}, audit="100"), "city is too long"),
    (lambda: greener_home({**household(), "income": {"wages": "35000", "medicare_wages": "35000"}}, audit="100"), "No credit|earned income"),
])
def test_home_energy_credits_it_cannot_figure_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


FOREIGN_TAX_FACTS = {name: True for name in (
    "all_on_forms_1099_int_and_1099_div", "no_other_foreign_income", "shares_held_at_least_16_days", "owed_to_a_country_the_credit_allows",
    "not_deducted_on_schedule_a")}


def world_investor(q=None, tax="250"):
    """`saver` has 2,100 of interest and dividends, which hold the foreign income."""
    q = q or saver()
    q["foreign_tax"] = {"tax_paid": tax, "facts": dict(FOREIGN_TAX_FACTS)}
    return q


def test_a_small_foreign_tax_is_credited_without_form_1116():
    plain, lines, sheets = f.compute(saver()), f.compute(world_investor()), f.figure(world_investor())
    assert _amounts(sheets["1040s3"], (1, "1"), (1, "8")) == [250, 250] and "1116" not in sheets
    assert Decimal(lines["20"]) == 250 and Decimal(plain["22"]) - Decimal(lines["22"]) == 250


def test_the_foreign_tax_credit_stops_at_the_regular_tax():
    """16,700 - 15,750 = 950, taxed 96 in the table. The rest of the 250 is lost."""
    q = _with_eic(_wages(single(), "16600"))
    q["income"]["interest"] = "100"
    lines = f.compute(world_investor(q))
    assert Decimal(lines["16"]) == Decimal(lines["20"]) == 96


def test_other_credits_come_after_the_foreign_tax_credit():
    """The improvement credit's limit, Form 5695 line 31, is the tax less Schedule 3 line 1."""
    sheets = f.figure(greener_home(world_investor(), insulation="1000"))
    tax = Decimal(f.compute(saver())["18"])
    assert _amounts(sheets["5695"], (4, "31")) == [tax - 250] and _amounts(sheets["1040s3"], (1, "1"), (1, "5b"), (1, "8")) == [250, 300, 550]


@pytest.mark.parametrize("make,why", [
    (lambda: world_investor(tax="301"), "over \\$300"),
    (lambda: world_investor(tax="0"), "more than zero"),
    (lambda: {**world_investor(), "foreign_tax": {"tax_paid": "5"}}, "exactly"),
    (lambda: {**world_investor(), "foreign_tax": {"tax_paid": "5", "facts": {}}}, "no_other_foreign_income"),
    (lambda: world_investor(single(), "50"), "interest or dividends"),
])
def test_foreign_tax_it_cannot_credit_is_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


BASIS_FACTS = {name: True for name in (
    "figures_cover_every_traditional_sep_and_simple_ira", "earlier_basis_agrees_with_the_last_form_8606", "no_rollover_was_open_at_year_end",
    "no_returned_or_recharacterized_contribution", "no_disaster_distribution_or_repayment", "contributions_within_the_yearly_limit")}


def _basis(**change):
    return {**dict.fromkeys(("nondeductible", "paid_in_2026", "earlier_basis", "year_end_value", "distributions", "converted",
                             "roth_distributions", "roth_contributions"), "0"), **change}


def with_basis(gross="0", taxable="0", q=None, spouse=None, **change):
    q = q or single()
    q["ira_basis"] = {"taxpayer": _basis(**change), **({"spouse": spouse} if spouse else {}), "facts": dict(BASIS_FACTS)}
    if gross != "0":
        q["retirement"] = {"ira": {"gross": gross, "taxable": taxable}, "facts": dict(RETIREMENT_FACTS)}
    return q


def backdoor_roth():
    """7,000 put in without a deduction and all of it converted: nothing is taxed."""
    return with_basis("7000", nondeductible="7000", converted="7000")


def basis_user():
    """12,000 of basis over 50,000 + 10,000 is 0.2, so 2,000 of the 10,000 isn't taxed."""
    return with_basis("10000", "8000", earlier_basis="12000", year_end_value="50000", distributions="10000")


def basis_couple():
    """The spouse takes 5,000 of Roth contributions back; the taxpayer's late 7,000 isn't in the 2025 ratio.

    6,000 over 24,000 + 2,000 + 4,000 is 0.2: 800 of the conversion and 400 of the withdrawal aren't taxed. 13,000 - 1,200 = 11,800.
    """
    return with_basis("11000", "4800", joint(), _basis(roth_distributions="5000", roth_contributions="20000"), nondeductible="7000",
                      paid_in_2026="7000", earlier_basis="6000", year_end_value="24000", distributions="2000", converted="4000")


def test_a_converted_nondeductible_contribution_is_not_taxed():
    lines, sheet = f.compute(backdoor_roth()), f.figure(backdoor_roth())["8606"][0]
    assert _amounts(sheet, *((1, n) for n in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "11", "12", "13", "14"))) == \
        [7000, 0, 7000, 0, 7000, 0, 0, 7000, 7000, 7000, 0, 7000, 0]
    assert (sheet[1, "w9"], sheet[1, "w10"]) == ("1", "000") and _amounts(sheet, (2, "16"), (2, "17"), (2, "18")) == [7000, 7000, 0]
    assert [Decimal(lines[n]) for n in ("4a", "4b", "16")] == [7000, 0, 5075] and (2, "19") not in sheet


def test_part_of_a_withdrawal_returns_basis():
    """68,000 - 15,750 = 52,250: 5,578.50 + 22% x (52,275 - 48,475) = 6,414.50 -> 6,415."""
    lines, sheet = f.compute(basis_user()), f.figure(basis_user())["8606"][0]
    assert _amounts(sheet, *((1, n) for n in ("3", "5", "9", "12", "13", "14")), (2, "15a"), (2, "15c")) == \
        [12000, 12000, 60000, 2000, 2000, 10000, 8000, 8000]
    assert (sheet[1, "w9"], sheet[1, "w10"]) == ("0", "2000") and (2, "16") not in sheet
    assert [Decimal(lines[n]) for n in ("4a", "4b", "16")] == [10000, 8000, 6415]


def test_each_filer_with_basis_gets_a_form_8606():
    lines, (mine, theirs) = f.compute(basis_couple()), f.figure(basis_couple())["8606"]
    assert _amounts(mine, *((1, n) for n in ("3", "4", "5", "9", "11", "12", "14")), (2, "15c"), (2, "18")) == \
        [13000, 7000, 6000, 30000, 800, 400, 11800, 1600, 3200]
    assert _amounts(theirs, *((2, n) for n in ("19", "20", "21", "22", "23"))) == [5000, 0, 5000, 20000, 0] and (1, "1") not in theirs
    assert theirs[1, "w1"] == "Pat Sample" and [Decimal(lines[n]) for n in ("4a", "4b")] == [11000, 4800]


def test_a_contribution_alone_only_adds_basis():
    sheet = f.figure(with_basis(nondeductible="3000", earlier_basis="2000", year_end_value="9000"))["8606"][0]
    assert _amounts(sheet, (1, "1"), (1, "2"), (1, "3"), (1, "14")) == [3000, 2000, 5000, 5000] and (1, "6") not in sheet


def test_an_early_withdrawal_with_basis_needs_form_5329():
    q = basis_user()
    early = early_withdrawer()
    q["retirement"]["facts"]["no_early_distribution_tax"] = False
    q["early_withdrawals"] = {**early["early_withdrawals"], "taxpayer": _early(amount="8000")}
    assert _amounts(f.figure(q)["5329"][0], (1, "1"), (1, "4")) == [8000, 800]


@pytest.mark.parametrize("make,why", [
    (lambda: with_basis(), "nothing"),
    (lambda: with_basis("10000", "10000", earlier_basis="12000", year_end_value="50000", distributions="10000"), "8,000"),
    (lambda: with_basis("5000", "0", nondeductible="7000", converted="7000"), "gross"),
    (lambda: with_basis(nondeductible="8001"), "8,000"),
    (lambda: with_basis(nondeductible="100", paid_in_2026="200"), "paid_in_2026"),
    (lambda: with_basis("500", roth_distributions="500", roth_contributions="400"), "Roth"),
    (lambda: with_basis("7000", "0", earlier_basis="9000", converted="7000"), "basis"),
    (lambda: {**backdoor_roth(), "ira_basis": {"taxpayer": _basis(), "facts": {}}}, "no_rollover"),
    (lambda: {**backdoor_roth(), "ira_basis": {"facts": {}}}, "exactly"),
    (lambda: with_basis(q=_with_worker(single()), nondeductible="7000"), "earned income"),
])
def test_ira_basis_it_cannot_figure_is_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def _with_worker(q):
    return _with_eic(_wages(q, "5000"))


HOUSEHOLD_FACTS = {name: True for name in ("only_cash_wages_that_count_are_entered", "no_employee_was_paid_over_176100", "wages_are_on_forms_w2")}
STATE_FACTS = {name: True for name in ("paid_to_one_state_only", "paid_by_april_15_2026", "all_federal_unemployment_wages_were_taxed_by_the_state")}


def nanny_employer(state="TX", contributions="189", **change):
    """20,000 x 12.4% = 2,480 and x 2.9% = 580; with 500 withheld, 3,560. 7,000 x 0.6% = 42."""
    q = single()
    q["confirm"]["household_employment"] = True
    q["household"] = {"employer": "taxpayer", "ein": "12-3456789", "paid_one_employee_2800": True, "paid_1000_in_a_quarter": True,
                      "wages": "20000", "income_tax_withheld": "500", "facts": dict(HOUSEHOLD_FACTS),
                      "unemployment": {"state": state, "contributions": contributions, "federal_unemployment_wages": "7000",
                                       "facts": dict(STATE_FACTS)}, **change}
    return q


def _staff_without(q, *names):
    for name in names:
        del q["household"][name]
    return q


def small_employer():
    """No quarter of 1,000: only Part I."""
    return _staff_without(nanny_employer(paid_1000_in_a_quarter=False, wages="2900", income_tax_withheld="0"), "unemployment")


def summer_employer():
    """No one was paid 2,800, but one quarter reached 1,000: only the unemployment tax, 15."""
    q = _staff_without(nanny_employer(paid_one_employee_2800=False, income_tax_withheld="0"), "wages")
    q["household"]["unemployment"]["federal_unemployment_wages"] = "2500"
    return q


def test_household_employment_taxes_match_the_hand_figures():
    lines, sheets = f.compute(nanny_employer()), f.figure(nanny_employer())
    sheet = sheets["1040sh"]
    assert _amounts(sheet, *((1, str(n)) for n in range(1, 9))) == [20000, 2480, 20000, 580, 0, 0, 500, 3560]
    assert _amounts(sheet, *((2, n) for n in ("14", "15", "16", "25", "26"))) == [189, 7000, 42, 3560, 3602]
    assert {k for k in sheet if k[1].startswith("cb")} == {(1, "cb1"), (1, "cb8"), (2, "cb1"), (2, "cb3"), (2, "cb5"), (2, "cb8")}
    assert sheet[1, "w3"] == "123456789" and sheet[2, "w1"] == "TX"
    assert _amounts(sheets["1040s2"], (1, "9"), (2, "21")) == [3602, 3602] and [Decimal(lines[n]) for n in ("23", "24")] == [3602, 8677]


def test_schedule_h_stops_after_part_i_without_a_quarter_of_1000():
    sheets = f.figure(small_employer())
    assert _amounts(sheets["1040sh"], (1, "2"), (1, "4"), (1, "8")) == [Decimal("359.60"), Decimal("84.10"), Decimal("443.70")]
    assert (1, "cb7") in sheets["1040sh"] and not any(page == 2 for page, _ in sheets["1040sh"])
    assert _amounts(sheets["1040s2"], (1, "9")) == [Decimal("443.70")]


def test_schedule_h_can_hold_only_unemployment_tax():
    sheet = f.figure(summer_employer())["1040sh"]
    assert {k for k in sheet if k[0] == 1 and k[1].startswith("cb")} == {(1, "cb2"), (1, "cb4"), (1, "cb6")} and (1, "8") not in sheet
    assert _amounts(sheet, (2, "16"), (2, "25"), (2, "26")) == [15, 0, 15]


def test_a_zero_state_rate_is_written_out():
    assert f.figure(nanny_employer(contributions="0"))["1040sh"][2, "14"] == "0% rate"


@pytest.mark.parametrize("make,why", [
    (lambda: {**nanny_employer(), "confirm": dict(NONE_APPLY)}, "confirm household_employment"),
    (lambda: nanny_employer(state="CA"), "credit reduction"),
    (lambda: nanny_employer(state="Texas"), "two capital"),
    (lambda: nanny_employer(ein="123-45-6789"), "ein"),
    (lambda: nanny_employer(wages="2799"), "2,800"),
    (lambda: nanny_employer(employer="spouse"), "employer"),
    (lambda: nanny_employer(facts={}), "only_cash_wages"),
    (lambda: nanny_employer(unemployment={}), "exactly"),
    (lambda: _staff_without(nanny_employer(), "wages"), "exactly"),
    (lambda: _staff_without(nanny_employer(paid_one_employee_2800=False, paid_1000_in_a_quarter=False, income_tax_withheld="0"),
                      "wages", "unemployment"), "isn't needed"),
])
def test_household_entries_it_cannot_figure_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


K1_FACTS = {name: True for name in (
    "only_the_boxes_asked_about_have_amounts", "interest_and_dividends_are_entered_on_their_own_screens",
    "any_self_employment_earnings_are_not_from_farming", "no_publicly_traded_foreign_or_securities_trading_entity",
    "no_losses_carried_over_and_no_unreimbursed_expenses", "no_loans_to_the_corporation_and_one_block_of_stock_kept_all_year")}


def k1(kind="partnership", **change):
    partner = {"guaranteed_payments": "0", "self_employment_earnings": "0"} if kind == "partnership" else {}
    return {"kind": kind, "owner": "taxpayer", "name": "Sample Partners LP", "ein": "12-3456789", "business_income": "0", "rental_income": "0",
            "other_rental_income": "0", "takes_part": False, "qualified_business_income": "0", "amt_adjustment": "0", **partner, **change}


def s_corporation(**change):
    return k1("s_corporation", **{"name": "Sample Design Inc", "business_income": "20000", "takes_part": True, "qualified_business_income": "20000",
              "distributions": "5000", "beginning_basis": "10000", "contributions": "0", "interest": "0", "dividends": "0",
              "capital_gains": "0", "nondeductible_expenses": "300", "stock_acquired": "original", **change})


def k1_owner(*schedules, q=None):
    q = q or single()
    q["k1_income"] = {"schedules": list(schedules), "facts": dict(K1_FACTS)}
    return q


def shareholder():
    """Single, 60,000 of wages and 20,000 from an S corporation they work in.

    80,000 - 15,750 = 64,250, less 20% of 20,000 is 60,250: 5,578.50 + 22% x (60,275 - 48,475) = 8,174.50 -> 8,175.
    """
    return k1_owner(s_corporation())


def k1_investor():
    """3,000 and 1,000 from a partnership and 500 from a trust, all passive; 2,000 of it is qualified business income."""
    return k1_owner(k1(business_income="3000", rental_income="1000", qualified_business_income="2000"),
                    k1("trust", name="Sample Family Trust", ein="98-7654321", rental_income="500"))


def shareholding_landlord():
    return k1_owner(s_corporation(), q=landlord())


def shareholding_designer():
    """A sole proprietor's business and an S corporation's share Form 8995."""
    return k1_owner(s_corporation(), q=designer())


def test_s_corporation_income_matches_the_hand_figures():
    lines, sheets = f.compute(shareholder()), f.figure(shareholder())
    assert [Decimal(lines[n]) for n in ("8", "11a", "13a", "15", "16", "23")] == [20000, 80000, 4000, 60250, 8175, 0]
    page = sheets["1040se"]
    assert [page[2, k] for k in ("w3", "w4", "w5")] == ["Sample Design Inc", "S", "12-3456789"]
    assert {k for k in page if k[1].startswith("cb")} == {(2, "cb2"), (2, "cb4")}
    assert _amounts(page, *((2, n) for n in ("w19", "w36", "w39", "30", "32", "41"))) == [20000, 0, 20000, 20000, 20000, 20000]
    assert (2, "w16") not in page and (2, "35") not in page and (1, "26") not in page
    assert _amounts(sheets["1040s1"], (1, "5"), (1, "10")) == [20000, 20000]
    basis = sheets["7203"][0]
    assert _amounts(basis, *((1, n) for n in ("1", "3a", "4", "5", "6", "7", "8a", "9", "10", "14", "15"))) == \
        [10000, 20000, 20000, 30000, 5000, 25000, 300, 300, 24700, 0, 24700]
    assert (1, "cb1") in basis and (1, "3b") not in basis
    assert [sheets["8995"][1, k] for k in ("w3", "w4")] == ["Sample Design Inc", "12-3456789"]
    assert _amounts(sheets["8995"], (1, "w5"), (1, "2"), (1, "4"), (1, "5"), (1, "15")) == [20000, 20000, 20000, 4000, 4000]


def test_passive_partnership_and_trust_income():
    lines, sheets = f.compute(k1_investor()), f.figure(k1_investor())
    page = sheets["1040se"]
    assert _amounts(page, *((2, n) for n in ("w16", "w36", "w39", "30", "32", "w50", "w58", "35", "37", "41"))) == \
        [4000, 4000, 0, 4000, 4000, 500, 500, 500, 500, 4500]
    assert page[2, "w4"] == "P" and page[2, "w45"] == "Sample Family Trust" and "7203" not in sheets
    assert Decimal(lines["8"]) == 4500 and Decimal(lines["13a"]) == 400


def test_schedule_e_adds_rentals_and_schedule_k1_income():
    lines, page = f.compute(shareholding_landlord()), f.figure(shareholding_landlord())["1040se"]
    assert _amounts(page, (1, "26"), (2, "32"), (2, "41")) == [4000, 20000, 24000] and Decimal(lines["8"]) == 24000


def test_form_8995_lists_each_business():
    sheet = f.figure(shareholding_designer())["8995"]
    assert sheet[1, "w6"] == "Sample Design Inc"
    assert _amounts(sheet, (1, "w5"), (1, "w8"), (1, "2")) == [Decimal("46467.61"), 20000, Decimal("66467.61")]


def test_only_passive_schedule_k1_income_is_investment_income():
    """Form 8960 line 4a holds all of Schedule E, and line 4b takes the active part back out."""
    q = high_earner()
    q = k1_owner(s_corporation(qualified_business_income="0"), k1(name="Other LP", ein="98-7654321", rental_income="1000"), q=q)
    sheet = f.figure(q)["8960"]
    assert _amounts(sheet, (1, "4a"), (1, "4b"), (1, "4c")) == [21000, -20000, 1000]


@pytest.mark.parametrize("make,why", [
    (lambda: k1_owner(), "at least one"),
    (lambda: k1_owner(k1()), "no income"),
    (lambda: k1_owner(k1("llc", business_income="5")), "kind"),
    (lambda: k1_owner(k1(business_income="-5")), "business_income"),
    (lambda: k1_owner(k1(business_income="5", qualified_business_income="6")), "qualified_business_income"),
    (lambda: k1_owner(k1("trust", business_income="5", takes_part=True)), "trust"),
    (lambda: k1_owner(k1("trust", rental_income="5", amt_adjustment="1")), "line 2j"),
    (lambda: k1_owner(k1("s_corporation", business_income="5")), "distributions"),
    (lambda: k1_owner(k1("s_corporation", business_income="5", distributions="5")), "Form 7203"),
    (lambda: k1_owner(s_corporation(distributions="30001")), "capital gain"),
    (lambda: k1_owner(s_corporation(interest="50")), "interest"),
    (lambda: k1_owner(*[k1(business_income="5")] * 5), "room for four"),
    (lambda: k1_owner(k1(business_income="5"), q=landlord()), "Form 8582"),
    (lambda: k1_owner(s_corporation(business_income="200000", qualified_business_income="200000")), "8995-A|high_income"),
    (lambda: {**shareholder(), "k1_income": {"schedules": [k1()], "facts": {}}}, "only_the_boxes"),
])
def test_schedule_k1_income_it_cannot_figure_is_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def partner(**change):
    """Single, with 50,000 from a partnership they work in: the same tax as `designer`, whose business made 50,000."""
    q = single()
    q.update(income={"wages": "0", "medicare_wages": "0"}, payments={"estimated_payments": "9000"})
    k1_owner(k1(**{"business_income": "50000", "takes_part": True, "self_employment_earnings": "50000",
                   "qualified_business_income": "50000", **change}), q=q)
    q["k1_income"]["social_security_wages"] = "0"
    return q


def paid_partner():
    """A partner with only guaranteed payments, and two partnerships in all."""
    q = partner(business_income="0", guaranteed_payments="30000", self_employment_earnings="30000", qualified_business_income="0")
    q["k1_income"]["schedules"].append(k1(name="Other LLP", ein="98-7654321", business_income="20000", takes_part=True,
                                          self_employment_earnings="20000", qualified_business_income="20000"))
    return q


def test_a_partner_owes_the_same_tax_as_a_sole_proprietor():
    lines, sheets = f.compute(partner()), f.figure(partner())
    own = f.compute(designer())
    assert {n: Decimal(lines[n]) for n in own} == {n: Decimal(own[n]) for n in own}
    assert _amounts(sheets["1040sse"], (1, "2"), (1, "12"), (1, "13")) == [50000, Decimal("7064.78"), Decimal("3532.39")]
    assert _amounts(sheets["1040s2"], (1, "4"), (2, "21")) == [Decimal("7064.78")] * 2
    assert _amounts(sheets["1040s1"], (1, "5"), (1, "10"), (2, "15"), (2, "26")) == [50000, 50000, Decimal("3532.39"), Decimal("3532.39")]
    assert _amounts(sheets["8995"], (1, "w5"), (1, "2")) == [Decimal("46467.61")] * 2


def test_guaranteed_payments_are_nonpassive_income_without_the_business_deduction():
    """The 20,000 partnership bears two fifths of half the self-employment tax: 20,000 - 1,412.96 = 18,587.04."""
    sheets = f.figure(paid_partner())
    assert _amounts(sheets["1040se"], (2, "w19"), (2, "w24"), (2, "41")) == [30000, 20000, 50000]
    assert sheets["8995"][1, "w3"] == "Other LLP" and _amounts(sheets["8995"], (1, "w5"), (1, "2")) == [Decimal("18587.04")] * 2


def test_partnership_earnings_under_434_owe_no_self_employment_tax():
    q = shareholder()
    q["k1_income"] = {**partner(business_income="400", self_employment_earnings="400", qualified_business_income="400")["k1_income"]}
    sheets = f.figure(q)
    assert "1040sse" not in sheets and "1040s2" not in sheets and _amounts(sheets["8995"], (1, "w5")) == [400]


def test_a_partners_earnings_count_for_the_family_and_ira_rules_like_a_sole_proprietors():
    """The earned income credit, the additional child tax credit and the IRA deduction."""
    def parent(**work):
        q = parent_eic()
        q.update(income={"wages": "0", "medicare_wages": "0"}, ira_deduction={"taxpayer": ira("7000"), "facts": dict(IRA_FACTS)}, **work)
        return f.compute(q)
    own, shared = parent(business=trade()), parent(k1_income=partner()["k1_income"])
    assert Decimal(shared["27a"]) > 0 and Decimal(shared["28"]) > 0
    assert {n: Decimal(shared[n]) for n in own} == {n: Decimal(own[n]) for n in own}


def test_a_partners_earnings_owe_additional_medicare_tax_but_not_investment_tax():
    q = partner(qualified_business_income="0")["k1_income"]
    q["social_security_wages"] = "176100"
    sheets = f.figure({**high_earner(), "k1_income": q})
    assert _amounts(sheets["8959"], (1, "8")) == [46175]
    assert _amounts(sheets["8960"], (1, "4a"), (1, "4b"), (1, "4c")) == [50000, -50000, 0]


@pytest.mark.parametrize("make,why", [
    (lambda: partner(guaranteed_payments="5000", self_employment_earnings="55000"), "guaranteed payments"),
    (lambda: partner(self_employment_earnings="50001"), "self_employment_earnings"),
    (lambda: {**partner(), "business": trade()}, "business"),
    (lambda: k1_owner(k1(business_income="5000", takes_part=True, self_employment_earnings="5000")), "social_security_wages"),
    (lambda: k1_owner(k1("trust", rental_income="5", guaranteed_payments="5")), "partnership"),
])
def test_partner_earnings_it_cannot_figure_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def second_trade(receipts="20000", **change):
    return trade(receipts, **{"profession": "Photography", "code": "541920", "expenses": {}, "other_expenses": [], **change})


def two_trades():
    """The 50,000 of `designer`, earned in two businesses: 30,000 and 20,000."""
    return {**designer(), "business": trade("42000"), "second_business": second_trade()}


def working_couple():
    """A business of 50,000 for one spouse and 20,000 for the other.

    Self-employment tax 7,064.78 + 18,470 x 15.3% = 2,825.91; halves 3,532.39 + 1,412.96 = 4,945.35. Income 65,054.65, less
    31,500 = 33,554.65, less 20% of it, 6,710.93 = 26,843.72 taxed: 2,385 + 12% x (26,825 - 23,850) = 2,742.
    """
    q = joint()
    q.update(income={"wages": "0", "medicare_wages": "0"}, payments={}, business=trade(),
             second_business=second_trade(owner="spouse", name="Pat's Photos", ein="12-3456789"))
    return q


def test_one_owners_two_businesses_owe_the_same_tax_as_one():
    lines, own, sheets = f.compute(two_trades()), f.compute(designer()), f.figure(two_trades())
    assert {n: Decimal(lines[n]) for n in own} == {n: Decimal(own[n]) for n in own}
    first, second = sheets["1040sc"]
    assert _amounts(first, (1, "31")) == [30000] and _amounts(second, (1, "31")) == [20000] and second[1, "w3"] == "Photography"
    assert _amounts(sheets["1040sse"], (1, "2"), (1, "13")) == [50000, Decimal("3532.39")]
    assert _amounts(sheets["8995"], (1, "w5"), (1, "w8"), (1, "2")) == [Decimal("27880.57"), Decimal("18587.04"), Decimal("46467.61")]


def test_each_spouse_with_a_business_gets_a_schedule_se():
    lines, sheets = f.compute(working_couple()), f.figure(working_couple())
    expected = {"8": 70000, "10": "4945.35", "11a": "65054.65", "13a": "6710.93", "15": "26843.72", "16": 2742, "23": "9890.69", "24": "12632.69"}
    assert {n: Decimal(lines[n]) for n in expected} == {n: Decimal(v) for n, v in expected.items()}
    first, second = sheets["1040sse"]
    assert first[1, "w2"] == "Sam Sample" and second[1, "w2"] == "Pat Sample" and second[1, "w1"] == "000-00-0002"
    assert _amounts(second, (1, "2"), (1, "12")) == [20000, Decimal("2825.91")]
    assert _amounts(sheets["1040s1"], (1, "3"), (1, "10"), (2, "15"), (2, "26")) == [70000, 70000, Decimal("4945.35"), Decimal("4945.35")]
    assert _amounts(sheets["1040s2"], (1, "4"), (2, "21")) == [Decimal("9890.69")] * 2
    assert sheets["8995"][1, "w6"] == "Pat's Photos" and _amounts(sheets["8995"], (1, "w8")) == [Decimal("18587.04")]


def test_a_small_second_business_owes_no_self_employment_tax_for_that_spouse():
    sheets = f.figure({**working_couple(), "second_business": second_trade("400", owner="spouse")})
    assert sheets["1040sse"][1, "w2"] == "Sam Sample" and _amounts(sheets["1040s2"], (1, "4")) == [Decimal("7064.78")]


def test_a_second_business_loss_lowers_the_owners_self_employment_tax():
    """30,000 - 8,000 = 22,000 of net earnings."""
    loss = second_trade("2000", expenses={"8": "10000"}, loss_all_at_risk=True)
    sheets = f.figure({**two_trades(), "income": {"wages": "40000", "medicare_wages": "40000"}, "second_business": loss})
    assert _amounts(sheets["1040sse"], (1, "2")) == [22000] and (1, "cb12") in sheets["1040sc"][1]
    assert _amounts(sheets["8995"], (1, "w8")) == [-8000]


@pytest.mark.parametrize("change,why", [
    ({"business": None}, "second_business"),
    ({"second_business": second_trade(owner="spouse")}, "second business.*owner"),
    ({"second_business": second_trade(home_office={})}, "second business.*home_office"),
    ({"second_business": second_trade(social_security_wages="5")}, "W-2"),
    ({"business": trade("42000", sep={"contribution": "100", "facts": dict(SEP_FACTS)}, facts={
        **BUSINESS_FACTS, "no_health_insurance_or_retirement_plan_deduction": False})}, "SEP"),
])
def test_a_second_business_it_cannot_figure_is_refused(change, why):
    q = {**two_trades(), **change}
    if q["business"] is None:
        del q["business"]
    with pytest.raises(DiagnosticError, match=why):
        f.figure(q)


def test_two_businesses_that_need_form_8995_a_are_refused():
    q = {**two_trades(), "business": trade("300000")}
    q["high_income"] = {"medicare_tax_withheld": "0", "state_tax_on_investment_income": "0", "facts": dict(HIGH_FACTS)}
    with pytest.raises(DiagnosticError, match="two businesses need Form 8995-A"):
        f.figure(q)


def test_a_second_businesss_profit_raises_the_section_179_limit():
    """50,000 before the 60,000 deduction, so 10,000 of it is used only because of the second business's 40,000."""
    q = equipped(item(cost="60000", section_179="60000"))
    q["business"]["loss_all_at_risk"] = True
    q["second_business"] = second_trade("40000")
    first = f.figure(q)["1040sc"][0]
    assert _amounts(first, (1, "13"), (1, "31")) == [60000, -10000]


STOCK_FACTS = {"beginning_inventory_agrees_with_last_years_closing": True, "no_change_in_how_inventory_is_counted_or_valued": True}


def stock(**change):
    return {"method": "cost", "beginning": "5000", "purchases": "20000", "labor": "0", "materials": "1000", "other_costs": "500",
            "ending": "6500", "facts": dict(STOCK_FACTS), **change}


def shopkeeper(**change):
    """82,000 of sales less 20,000 of goods sold: the same 50,000 profit as `designer`."""
    q = designer()
    q["business"] = trade("82000", inventory=stock(**change), facts={**BUSINESS_FACTS, "no_inventory_or_cost_of_goods": False})
    return q


def two_shops():
    return {**shopkeeper(), "second_business": second_trade(
        "40000", inventory=stock(method="lower"), facts={**BUSINESS_FACTS, "no_inventory_or_cost_of_goods": False})}


def test_goods_sold_lower_the_profit_and_print_in_part_three():
    lines, own, sheet = f.compute(shopkeeper()), f.compute(designer()), f.figure(shopkeeper())["1040sc"]
    assert {n: Decimal(lines[n]) for n in own} == {n: Decimal(own[n]) for n in own}
    assert _amounts(sheet, *((1, n) for n in ("1", "3", "4", "5", "7", "31"))) == [82000, 82000, 20000, 62000, 62000, 50000]
    assert _amounts(sheet, *((2, n) for n in ("35", "36", "38", "39", "40", "41", "42"))) == [5000, 20000, 1000, 500, 26500, 6500, 20000]
    assert {k for p, k in sheet if p == 2 and k.startswith("cb")} == {"cb1", "cb5"} and (2, "37") not in sheet


def test_a_second_business_can_have_inventory():
    first, second = f.figure(two_shops())["1040sc"]
    assert _amounts(second, (1, "4"), (1, "31"), (2, "42")) == [20000, 20000, 20000] and (2, "cb2") in second and (2, "cb1") in first


@pytest.mark.parametrize("change,why", [
    ({"method": "retail"}, "method"), ({"ending": "26501"}, "ending"), ({"purchases": "-1"}, "purchases"), ({"facts": {}}, "facts"),
    ({"beginning": "0", "purchases": "0", "materials": "0", "other_costs": "0", "ending": "0"}, "nothing"), ({"extra": "1"}, "exactly")])
def test_inventory_it_cannot_figure_is_refused(change, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(shopkeeper(**change))


def test_inventory_and_its_answer_must_agree():
    q = shopkeeper()
    q["business"]["facts"]["no_inventory_or_cost_of_goods"] = True
    with pytest.raises(DiagnosticError, match="no_inventory"):
        f.figure(q)


ROLLOVER_FACTS = {name: True for name in ("moved_directly_or_within_60_days", "no_more_than_one_ira_to_ira_rollover_by_hand_in_12_months",
                                          "nothing_moved_to_a_roth_account_from_another_kind")}
GIFT_FACTS = {name: True for name in (
    "each_giver_was_70_and_a_half_on_the_day_of_each_gift", "paid_by_the_ira_directly_to_public_charities_with_receipts",
    "no_ira_deduction_ever_taken_for_a_year_the_giver_was_70_and_a_half", "not_also_deducted_on_schedule_a",
    "not_from_an_active_sep_or_simple_ira")}
OFFICER_FACTS = {name: True for name in (
    "retired_public_safety_officer_because_of_age_or_disability", "premiums_for_the_officer_spouse_or_dependents",
    "plan_is_from_the_officers_former_agency", "premiums_not_also_deducted")}


def movers(**change):
    """The retired couple, who also moved 12,000 of IRA and 20,000 of pension money, gave 8,000 and paid 3,000 of premiums."""
    q = retired_couple()
    q["retirement"].update(ira={"gross": "30000", "taxable": "10000"}, pension={"gross": "65000", "taxable": "40000"})
    q["retirement"]["facts"]["no_rollover_qcd_or_pso"] = False
    q.update(rollovers={"ira": "12000", "pension": "20000", "facts": dict(ROLLOVER_FACTS)},
             charitable_ira_gifts={"taxpayer": "5000", "spouse": "3000", "facts": dict(GIFT_FACTS)},
             public_safety_premiums={"amount": "3000", "facts": dict(OFFICER_FACTS)})
    q.update(change)
    return q


def test_money_moved_or_given_is_not_taxed_and_checks_its_boxes():
    lines, own, page = f.compute(movers()), f.compute(retired_couple()), f.figure(movers())["1040"]
    assert {n: Decimal(lines[n]) for n in own if n not in ("4a", "5a")} == {n: Decimal(own[n]) for n in own if n not in ("4a", "5a")}
    assert [Decimal(lines[n]) for n in ("4a", "4b", "5a", "5b")] == [30000, 10000, 65000, 40000]
    assert {(1, "cb44"), (1, "cb45"), (1, "cb47"), (1, "cb48")} <= set(page) and not {(1, "cb46"), (1, "cb49")} & set(page)


def rolled_over():
    """An IRA moved in full: 4a is the total and 4b is zero."""
    q = single()
    q["retirement"] = {"ira": {"gross": "9000", "taxable": "0"}, "facts": {**RETIREMENT_FACTS, "no_rollover_qcd_or_pso": False}}
    q["rollovers"] = {"ira": "9000", "pension": "0", "facts": dict(ROLLOVER_FACTS)}
    return q


def test_a_full_rollover_leaves_the_tax_alone():
    lines, page = f.compute(rolled_over()), f.figure(rolled_over())["1040"]
    assert [Decimal(lines[n]) for n in ("4a", "4b", "24")] == [9000, 0, Decimal(f.compute(single())["24"])]
    assert (1, "cb44") in page and (1, "cb47") not in page


def test_form_8606_leaves_out_a_rollover():
    q = backdoor_roth()
    gross = Decimal(q["retirement"]["ira"]["gross"])
    before = f.compute(q)["4b"]
    q["retirement"]["ira"]["gross"] = str(gross + 4000)
    q["retirement"]["facts"]["no_rollover_qcd_or_pso"] = False
    q["rollovers"] = {"ira": "4000", "pension": "0", "facts": dict(ROLLOVER_FACTS)}
    assert f.compute(q)["4b"] == before


@pytest.mark.parametrize("make,why", [
    (lambda: movers(rollovers={"ira": "12001", "pension": "0", "facts": dict(ROLLOVER_FACTS)}), "IRA total"),
    (lambda: movers(rollovers={"ira": "0", "pension": "0", "facts": dict(ROLLOVER_FACTS)}), "no amount"),
    (lambda: movers(rollovers={"ira": "1", "pension": "0", "facts": {}}), "moved_directly"),
    (lambda: movers(public_safety_premiums={"amount": "3001", "facts": dict(OFFICER_FACTS)}), "3,000"),
    (lambda: movers(charitable_ira_gifts={"taxpayer": "108001", "spouse": "0", "facts": dict(GIFT_FACTS)}), "108,000"),
    (lambda: {**rolled_over(), "charitable_ira_gifts": {"taxpayer": "1", "facts": dict(GIFT_FACTS)}}, "70 1/2"),
    (lambda: {**retired_couple(), "rollovers": {"ira": "1", "pension": "0", "facts": dict(ROLLOVER_FACTS)}}, "no_rollover_qcd_or_pso"),
    (lambda: {**single(), "rollovers": {"ira": "1", "pension": "0", "facts": dict(ROLLOVER_FACTS)}}, "retirement entry"),
])
def test_money_moved_it_cannot_check_is_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def released_child(**change):
    """Single, 60,000 of wages, and a child of 8 who lives with the other parent: 2,200 less tax than `single`."""
    q = single()
    q["dependents"] = [child("Ann", "2017-05-01", **{"lived_with_you": False, "lived_in_us": False, "form_8332": True, **change})]
    q["confirm"]["has_dependents"] = True
    q["claims"] = dict(CLAIMS)
    return q


def test_a_child_released_by_the_other_parent_gets_the_child_tax_credit():
    lines, page = f.compute(released_child()), f.figure(released_child())["1040"]
    assert Decimal(lines["19"]) == 2200 and Decimal(lines["24"]) == Decimal(f.compute(single())["24"]) - 2200
    assert (1, "cb33") in page and not {(1, "cb16"), (1, "cb21")} & set(page)


def test_a_released_child_does_not_count_for_the_earned_income_credit():
    q = _with_eic(_wages(released_child(), "15000"), 2)
    assert Decimal(f.compute(q)["27a"]) == Decimal(f.compute(worker_eic())["27a"])


@pytest.mark.parametrize("change,why", [
    ({"form_8332": False}, "Form 8332"), ({"form_8332": "yes"}, "form_8332"), ({"lived_with_you": True, "lived_in_us": True}, "form_8332"),
    ({"qualifying_child": False}, "form_8332")])
def test_form_8332_answers_that_do_not_fit_are_refused(change, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(released_child(**change))


@needs_templates
def test_the_copy_to_mail_says_what_to_attach(tmp_path):
    source = tmp_path / "in.json"
    source.write_text(json.dumps(released_child()), encoding="utf-8")
    draft = filing_copy.make("1040", source, tmp_path / "out.pdf")
    message = filing_copy.make("1040", source, tmp_path / "out.pdf", reviewer="R", digest=draft["digest"])["message"]
    assert "Forms W-2" in message and "signed Form 8332 for Ann Sample" in message and "Sign" in message


RELEASED = {"first": "Ann", "last": "Sample", "ssn": "000-00-0013", "relationship": "Daughter", "birth_date": "2017-05-01",
            "student": False, "disabled": False, "ssn_valid_for_work": True, "unmarried": True,
            "lived_with_you_in_us_over_half_of_2025": True, "form_8332_signed_for_2025": True, "months_lived_with_you": 12}


def custodial(**change):
    """Head of household, 62,000 of wages, through a child the other parent claims.

    62,000 - 23,625 = 38,375; 1,700 + 12% x (38,375 - 17,000) = 4,265, with no child tax credit.
    """
    q = single()
    q.update(filing_status="hoh", income={"wages": "62000", "medicare_wages": "62000"}, payments={"w2_withholding": "3000"},
             released_children=[{**RELEASED, **change}])
    q["claims"] = {**CLAIMS, "unmarried_on_dec_31": True, "paid_over_half_of_home_costs": True}
    return q


PARENT_FACTS = {"filers_own_parent": True, "paid_over_half_of_the_parents_main_home_all_year": True, "not_claimed_under_a_multiple_support_agreement": True}
RELATIVE_FACTS = {"related_by_blood_marriage_or_adoption_closely_enough": True, "not_claimed_under_a_multiple_support_agreement": True}


def through_parent(**change):
    """Head of household through a parent in their own home: 4,265 of tax less the 500 credit for other dependents."""
    q = custodial()
    del q["released_children"]
    q["dependents"] = [child("Maria", "1950-05-01", **{"relationship": "Mother", "qualifying_child": False, "lived_with_you": False,
                                                      "lived_in_us": False, **change})]
    q["confirm"]["has_dependents"] = True
    q["home_person"] = {"kind": "parent", "dependent": "1", "facts": dict(PARENT_FACTS)}
    return q


def through_relative(**change):
    """The same through a brother who lived with the filer."""
    q = through_parent(**{"relationship": "Brother", "birth_date": "1990-05-01", "lived_with_you": True, "lived_in_us": True, **change})
    q["home_person"] = {"kind": "relative", "dependent": "1", "facts": dict(RELATIVE_FACTS)}
    return q


def custodial_eic():
    return _with_eic(_wages(custodial(), "25000"))


def test_head_of_household_through_a_child_the_other_parent_claims():
    lines, page = f.compute(custodial()), f.figure(custodial())["1040"]
    assert Decimal(lines["16"]) == 4265 and Decimal(lines["24"]) == 4265
    assert page[1, "w29"] == "Ann Sample" and (1, "cb9") in page and (1, "cb16") not in page


def test_the_name_line_stays_blank_when_a_listed_child_lives_there():
    q = household()
    q["released_children"] = [{**RELEASED, "first": "Dora", "ssn": "000-00-0077"}]
    assert (1, "w29") not in f.figure(q)["1040"]


def test_a_child_the_other_parent_claims_still_counts_for_the_earned_income_credit():
    listed = _wages(household(), "25000")
    listed["dependents"] = listed["dependents"][:1]
    listed = _with_eic(listed, 12)
    sheets = f.figure(custodial_eic())
    assert Decimal(f.compute(custodial_eic())["27a"]) == Decimal(f.compute(listed)["27a"]) > 4000
    assert sheets["1040sei"][1, "w3"] == "Ann Sample" and sheets["1040sei"][1, "w24"] == "12"


def test_low_income_with_a_child_the_other_parent_claims_asks_for_the_credit():
    with pytest.raises(DiagnosticError, match="earned income credit"):
        f.figure(_wages(custodial(), "45000"))


@pytest.mark.parametrize("make", [through_parent, through_relative])
def test_head_of_household_through_a_parent_or_relative(make):
    lines = f.compute(make())
    assert Decimal(lines["16"]) == 4265 and Decimal(lines["19"]) == 500
    assert (1, "w29") not in f.figure(make())["1040"]


def _lacking(make, *path):
    q = make()
    inner = q
    for key in path[:-1]:
        inner = inner[key]
    del inner[path[-1]]
    return q


@pytest.mark.parametrize("make,why", [
    (lambda: custodial(unmarried=False), "unmarried"), (lambda: custodial(form_8332_signed_for_2025=False), "form_8332"),
    (lambda: custodial(lived_with_you_in_us_over_half_of_2025=False), "lived_with_you"),
    (lambda: custodial(birth_date="2005-05-01"), "under 19"), (lambda: custodial(months_lived_with_you=6), "months"),
    (lambda: custodial(relationship="Friend"), "relationship"), (lambda: custodial(ssn="000-00-0001"), "SSN|ssn"),
    (lambda: custodial(first=" "), "first"), (lambda: custodial(extra=1), "exactly"),
    (lambda: {**custodial(), "released_children": []}, "released_children"),
    (lambda: _lacking(custodial, "released_children"), "Head of household"),
    (lambda: _lacking(through_parent, "home_person"), "Head of household"),
    (lambda: through_parent(relationship="Aunt"), "mother or father"),
    (lambda: through_parent(qualifying_child=True, lived_with_you=True, lived_in_us=True), "qualifying child"),
    (lambda: through_relative(lived_with_you=False, lived_in_us=False), "lived with"),
    (lambda: {**through_parent(), "home_person": {"kind": "friend", "dependent": "1", "facts": {}}}, "kind"),
    (lambda: {**through_parent(), "home_person": {"kind": "parent", "dependent": "2", "facts": dict(PARENT_FACTS)}}, "number of a dependent"),
    (lambda: {**through_relative(), "home_person": {"kind": "relative", "dependent": "1",
                                                    "facts": {**RELATIVE_FACTS, "not_claimed_under_a_multiple_support_agreement": False}}}, "multiple_support"),
    (lambda: {**released_child(), "home_person": {"kind": "parent", "dependent": "1", "facts": dict(PARENT_FACTS)}}, "head of household"),
])
def test_head_of_household_cases_that_do_not_fit_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def test_solar_costs_with_three_children_use_the_payroll_taxes_withheld():
    """40,000 of wages: 853 of tax is less than the child credit Worksheet B leaves, so the whole solar credit carries over."""
    q = greener_home(_wages(three_children(), "40000"), solar_electric="15000", battery="5000")
    q["payroll_taxes_withheld"].update(social_security="2480", medicare="580")
    assert Decimal(f.compute(q)["20"]) == 0 and "5695" in f.figure(q)
    del q["payroll_taxes_withheld"]
    with pytest.raises(DiagnosticError, match="payroll_taxes_withheld"):
        f.figure(q)


def big_family():
    """Joint, 150,000 of wages, five children under 17 and a student of 18.

    118,500 taxed: 2,385 + 8,772 + 22% x 21,550 = 15,898, less 5 x 2,200 and 500 = 4,398.
    """
    q = _wages(joint(), "150000", "9000")
    q["dependents"] = [child("Ann", "2017-05-01"), child("Benny", "2015-05-01"), child("Carlos", "2012-01-01"), child("Deborah", "2013-01-01"),
                       child("Ezra", "2018-01-01", ssn="000-00-0091"), child("Fay", "2007-02-01", ssn="000-00-0092", student=True)]
    q["confirm"]["has_dependents"] = True
    q["claims"] = dict(CLAIMS)
    return q


def test_dependents_past_the_fourth_count_and_check_the_box():
    lines, sheets = f.compute(big_family()), f.figure(big_family())
    assert [Decimal(lines[n]) for n in ("16", "19", "24")] == [15898, 11500, 4398]
    assert (1, "cb20") in sheets["1040"] and sheets["1040"][1, "w34"] == "Deborah" and sheets["1040s8"][1, "4"] == "5"
    assert (1, "cb20") not in f.figure(family())["1040"]


@needs_templates
def test_dependents_past_the_fourth_are_on_a_statement():
    q = big_family()
    draft, clean = pages(f.build_pdf(q, TEMPLATES)), pages(f.build_pdf(q, TEMPLATES, approval=approve(q)))
    assert "NOT FOR FILING" in draft[-1] and "NOT FOR FILING" not in clean[-1]
    for text in ("Sam Sample & Pat Sample", "000-00-0001", "Dependent 5", "Ezra", "000-00-0091", "Child tax credit", "Dependent 6", "Fay",
                 "Credit for other dependents"):
        assert text in clean[-1]
    assert "Deborah" not in clean[-1]
    assert not any("Dependent 5" in text for text in pages(f.build_pdf(family(), TEMPLATES)))


def test_a_fifth_dependent_can_be_used_for_child_care():
    q = minded(big_family(), "3000", ("90000", "60000"))
    q["child_care"]["children"][0]["dependent"] = "5"
    assert f.figure(q)["2441"][1, "w15"] == "Ezra"


WITHHELD_FACTS = {"no_additional_medicare_tax_withheld_or_owed": True, "no_railroad_retirement_tax": True,
                  "no_social_security_withheld_over_the_yearly_limit": True}


def three_children(**change):
    """Joint, 20,000 of wages, three children under 17, no tax: 15% x 17,500 = 2,625 of child credit is refundable.

    Part II-B compares it with 1,240 + 290 of payroll tax less the 8,046 earned income credit, which leaves nothing.
    """
    q = _wages(joint(), "20000")
    q["dependents"] = [child("Ann", "2017-05-01"), child("Benny", "2015-05-01"), child("Carlos", "2012-01-01")]
    q["confirm"]["has_dependents"] = True
    q["claims"] = dict(CLAIMS)
    q["payroll_taxes_withheld"] = {"social_security": "1240", "medicare": "290", "facts": dict(WITHHELD_FACTS), **change}
    return _with_eic(q, 12, 12, 12)


def test_schedule_8812_part_ii_b_prints_for_three_children():
    lines, sheet = f.compute(three_children()), f.figure(three_children())["1040s8"]
    assert [Decimal(lines[n]) for n in ("27a", "28", "34")] == [8046, 2625, 11171]
    got = {line: Decimal(sheet[2, line]) for line in ("17", "20", "21", "22", "23", "24", "25", "26", "27")}
    assert got == {"17": 5100, "20": 2625, "21": 1530, "22": 0, "23": 1530, "24": 8046, "25": 0, "26": 2625, "27": 2625}
    assert (2, "cb4") in sheet


def test_part_ii_b_lines_stay_blank_when_it_is_skipped():
    q = _wages(three_children(), "50000")
    q["payroll_taxes_withheld"].update(social_security="3100", medicare="725")
    sheet = f.figure(q)["1040s8"]
    assert Decimal(sheet[2, "27"]) == 6600 - 1853 and not {(2, str(n)) for n in range(21, 27)} & set(sheet)


@pytest.mark.parametrize("make,why", [
    (lambda: {k: v for k, v in three_children().items() if k != "payroll_taxes_withheld"}, "payroll_taxes_withheld"),
    (lambda: three_children(medicare="200"), "1.45%"), (lambda: three_children(medicare="400"), "1.45%"),
    (lambda: three_children(social_security="1300"), "6.2%"), (lambda: three_children(extra="1"), "exactly"),
    (lambda: three_children(facts={**WITHHELD_FACTS, "no_railroad_retirement_tax": False}), "railroad"),
])
def test_payroll_taxes_that_do_not_fit_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def k1_gains(**gains):
    """Single, 60,000 of wages, and 1,000 short-term and 2,000 long-term from an investment partnership.

    63,000 - 15,750 = 47,250, 2,000 of it at 0%. 45,250: 1,192.50 + 12% x (45,275 - 11,925) = 5,194.50 -> 5,195.
    """
    q = single()
    q["capital_gains"] = {"sales": [], "capital_gain_distributions": "0", "carryover": {"short_term": "0", "long_term": "0"},
                          "schedule_k1": gains or {"short_term": "1000", "long_term": "2000"}, "facts": dict(SALE_FACTS)}
    return q


def test_schedule_k1_gains_go_on_schedule_d():
    lines, d = f.compute(k1_gains()), f.figure(k1_gains())["1040sd"]
    assert [Decimal(lines[n]) for n in ("7a", "15", "16")] == [3000, 47250, 5195]
    assert _amounts(d, *((1, n) for n in ("5", "7", "12", "15")), (2, "16")) == [1000, 1000, 2000, 2000, 3000]


def test_an_s_corporations_gains_add_to_its_stock_basis():
    q = k1_owner(s_corporation(capital_gains="2000"), q=k1_gains(long_term="2000"))
    assert _amounts(f.figure(q)["7203"][0], (1, "3g"), (1, "4"), (1, "15")) == [2000, 22000, 26700]
    with pytest.raises(DiagnosticError, match="capital_gains"):
        f.figure(k1_owner(s_corporation(capital_gains="2001"), q=k1_gains(long_term="2000")))


@pytest.mark.parametrize("gains,why", [({"long_term": "-5"}, "long_term"), ({"long_term": "0"}, "schedule_k1"), ({"other": "5"}, "schedule_k1")])
def test_schedule_k1_gains_it_cannot_take_are_refused(gains, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(k1_gains(**gains))


ACCOUNT_FACTS = {name: True for name in ("no_foreign_trust_distribution_or_transfer", "under_the_form_8938_limits", "all_foreign_income_is_entered")}


def account_holder(q=None, fbar=True, countries="Canada, France"):
    """A foreign account, with or without interest over $1,500."""
    q = q or single()
    q["confirm"]["foreign_accounts"] = True
    q["foreign_accounts"] = {"fbar_required": fbar, **({"countries": countries} if countries else {}), "facts": dict(ACCOUNT_FACTS)}
    return q


def saving_account_holder():
    return account_holder(saver(), False, "")


def test_a_foreign_account_needs_only_part_iii_of_schedule_b():
    sheet = f.figure(account_holder())["1040sb"]
    assert {k: v for k, v in sheet.items() if k[1] not in ("w1", "w2")} == \
        {(1, "cb1"): "X", (1, "cb3"): "X", (1, "w61"): "Canada, France", (1, "cb6"): "X"}


def test_a_foreign_account_under_the_fbar_limit_names_no_country():
    sheet = f.figure(saving_account_holder())["1040sb"]
    assert {(1, "cb1"), (1, "cb4"), (1, "cb6")} <= set(sheet) and not {(1, "cb2"), (1, "cb3"), (1, "w61")} & set(sheet)
    assert Decimal(sheet[1, "4"]) == 2000


def test_many_countries_run_on_to_the_second_line():
    names = ["United Kingdom", "Switzerland", "Liechtenstein", "Luxembourg", "New Zealand", "South Africa"]
    sheet = f.figure(account_holder(countries=", ".join(names)))["1040sb"]
    assert f"{sheet[1, 'w61']} {sheet[1, 'w62']}" == ", ".join(names) and sheet[1, "w61"].endswith(",")


@pytest.mark.parametrize("make,why", [
    (lambda: {k: v for k, v in account_holder().items() if k != "foreign_accounts"}, "foreign_accounts"),
    (lambda: {**account_holder(), "confirm": dict(NONE_APPLY)}, "confirm foreign_accounts"),
    (lambda: account_holder(countries=""), "countries"),
    (lambda: account_holder(fbar=False), "countries"),
    (lambda: account_holder(fbar="yes"), "true or false"),
    (lambda: account_holder(countries=", ".join(["Liechtenstein"] * 20)), "statement"),
    (lambda: {**account_holder(), "foreign_accounts": {"fbar_required": False, "countries": "", "facts": {}}}, "under_the_form_8938_limits"),
])
def test_foreign_accounts_it_cannot_print_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


EARLY_FACTS = {name: True for name in (
    "no_simple_ira_in_its_first_two_years", "no_roth_or_modified_endowment_distribution", "no_disaster_distribution_or_repayment")}


def _early(amount="10000", excepted="0", exception="none"):
    return {"amount": amount, "excepted": excepted, "exception": exception}


def early_withdrawer(q=None, code=True, pension="0", **people):
    """Single, 60,000 of wages and 10,000 taken from an IRA at 40, with code 1 on Form 1099-R.

    70,000 - 15,750 = 54,250: 5,578.50 + 22% x (54,275 - 48,475) = 6,854.50 -> 6,855. 10% of 10,000 is 1,000.
    """
    q = q or single()
    q["retirement"] = {"ira": {"gross": "10000", "taxable": "10000"}, "pension": {"gross": pension, "taxable": pension},
                       "facts": {**RETIREMENT_FACTS, "no_early_distribution_tax": False}}
    q["early_withdrawals"] = {"taxpayer": _early(), **people, "code_1_on_every_1099r": code, "facts": dict(EARLY_FACTS)}
    return q


def early_home_buyer():
    return early_withdrawer(taxpayer=_early(excepted="8000", exception="09"))


def early_couple():
    return early_withdrawer(joint(), False, "6000", taxpayer=_early(excepted="2500", exception="08"), spouse=_early("6000"))


def test_the_early_withdrawal_tax_goes_straight_on_schedule_2():
    q = early_withdrawer()
    lines, sheets = f.compute(q), f.figure(q)
    assert [Decimal(lines[n]) for n in ("4b", "15", "16", "23", "24")] == [10000, 54250, 6855, 1000, 7855]
    assert _amounts(sheets["1040s2"], (1, "8"), (2, "21")) == [1000, 1000] and sheets["1040s2"][1, "cb12"] == "X"
    assert "5329" not in sheets


def test_an_exception_to_the_early_withdrawal_tax_prints_form_5329():
    sheets = f.figure(early_home_buyer())
    sheet = sheets["5329"][0]
    assert _amounts(sheet, *((1, n) for n in "1234")) == [10000, 8000, 2000, 200] and sheet[1, "w9"] == "09"
    assert sheet[1, "w1"] == "Sam Sample" and (1, "w3") not in sheet
    assert Decimal(sheets["1040s2"][1, "8"]) == 200 and (1, "cb12") not in sheets["1040s2"]
    nothing_due = f.figure(early_withdrawer(taxpayer=_early(excepted="10000", exception="03")))
    assert Decimal(nothing_due["5329"][0][1, "4"]) == 0 and "1040s2" not in nothing_due


def test_each_spouse_gets_a_form_5329():
    sheets = f.figure(early_couple())
    mine, theirs = sheets["5329"]
    assert (mine[1, "w2"], theirs[1, "w2"]) == ("000-00-0001", "000-00-0002") and theirs[1, "w1"] == "Pat Sample"
    assert [Decimal(s[1, "4"]) for s in (mine, theirs)] == [750, 600] and (1, "w9") not in theirs
    assert Decimal(sheets["1040s2"][1, "8"]) == 1350


@pytest.mark.parametrize("make,why", [
    (lambda: {k: v for k, v in early_withdrawer().items() if k != "early_withdrawals"}, "no_early_distribution_tax"),
    (lambda: {k: v for k, v in early_withdrawer().items() if k != "retirement"}, "retirement"),
    (lambda: early_withdrawer(taxpayer=_early("10001")), "more than the taxable"),
    (lambda: early_withdrawer(taxpayer=_early("0")), "nothing"),
    (lambda: early_withdrawer(taxpayer=_early(excepted="10001", exception="03")), "excepted can't be more"),
    (lambda: early_withdrawer(taxpayer=_early(excepted="100")), "exception"),
    (lambda: early_withdrawer(taxpayer=_early(exception="03")), "exception"),
    (lambda: early_withdrawer(taxpayer=_early(excepted="100", exception="19")), "exception"),
    (lambda: early_withdrawer(taxpayer=_early(excepted="100", exception="01")), "pension"),  # not for an IRA
    (lambda: early_withdrawer(taxpayer=_early("16000", "11000", "08"), pension="6000"), "IRA"),  # only for an IRA
    (lambda: early_withdrawer(spouse=_early()), "exactly"),
    (lambda: early_withdrawer(code="yes"), "true or false"),
])
def test_an_early_withdrawal_it_cannot_take_is_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def test_the_first_home_exception_stops_at_10000():
    q = early_withdrawer(taxpayer=_early("12000", "12000", "09"))
    q["retirement"]["ira"] = {"gross": "12000", "taxable": "12000"}
    with pytest.raises(DiagnosticError, match="10,000"):
        f.figure(q)


def part_year_saver(own="2", family="4", december="none", q=None, older=False, **change):
    """Two months of self-only and four of family coverage: (2 x 4,300 + 4 x 8,550) / 12 = 3,566.67."""
    q = health_saver(q, **{"age_55_by_end_of_2025": older, "contributions": "3000", "employer": "500", **change})
    q["hsa"].update(same_coverage_all_year=False, part_year={"self_only_months": int(own), "family_months": int(family), "december": december})
    del q["hsa"]["coverage"]
    return q


@pytest.mark.parametrize("make,limit,box", [
    (part_year_saver, "3566.67", "cb2"),
    (lambda: part_year_saver("5", "0", contributions="1000"), "1791.67", "cb1"),  # 5 x 4,300 / 12
    (lambda: part_year_saver("5", "0", older=True, contributions="1000"), "2208.33", "cb1"),  # 5 x 5,300 / 12
    (lambda: part_year_saver("3", "0", "self"), "4300", "cb1"),  # covered on December 1: the whole year's limit
    (lambda: part_year_saver("8", "4", "self"), "5716.67", "cb1"),  # (8 x 4,300 + 4 x 8,550) / 12, over 4,300
    (lambda: part_year_saver("8", "4", "family"), "8550", "cb2"),
])
def test_part_year_hsa_coverage_sets_its_own_limit(make, limit, box):
    sheet = f.figure(make())["8889"]
    assert Decimal(sheet[1, "3"]) == Decimal(limit) and sheet[1, box] == "X"


@pytest.mark.parametrize("make,why", [
    (lambda: part_year_saver(contributions="3100"), "over the 2025 limit"),  # 3,600 in all
    (lambda: part_year_saver("12", "0", "self"), "same_coverage_all_year"),
    (lambda: part_year_saver("9", "4"), "12 months"),
    (lambda: part_year_saver("0", "0"), "at least one"),
    (lambda: part_year_saver("0", "4", "self"), "December"),
    (lambda: part_year_saver("8", "4", "none"), "December"),
    (lambda: part_year_saver("3", "3", q=joint(), older=True), "by hand"),
    (lambda: {**part_year_saver(), "hsa": {**part_year_saver()["hsa"], "coverage": "self"}}, "exactly"),
    (lambda: health_saver(same_coverage_all_year="yes"), "true or false"),
    (lambda: retirement_saver(wages="40000"), "No credit"),
    (lambda: retirement_saver(distributions="2500"), "No credit"),
    (lambda: retirement_saver(joint(), wages="45000", spouse={"ira": "0"}), "exactly"),
    (lambda: {**retirement_saver(), "savers_credit": {"taxpayer": {}}}, "exactly"),
    (lambda: retirement_saver(ira="8001"), "8,000"),
    (lambda: health_saver(contributions="4301"), "limit"),
    (lambda: health_saver(contributions="0", employer="5301"), "limit"),
    (lambda: health_saver(distributions="901"), "free_of_the_20_percent_tax"),
    (lambda: hsa_spender("2101"), "taxable"),
    (lambda: health_saver(coverage="both"), "coverage"),
    (lambda: health_saver(owner="spouse"), "owner"),
    (lambda: health_saver(contributions="0", employer="0", distributions="0"), "nothing"),
    (lambda: health_saver(facts={**HSA_FACTS, "only_one_filer_has_an_hsa": False}), "only_one_filer_has_an_hsa"),
    (lambda: health_saver(age_55_by_end_of_2025="yes"), "age_55"),
])
def test_savings_entries_it_cannot_take_are_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def test_an_ira_deduction_is_part_of_the_savers_credit():
    q = retirement_saver(graduate(), wages="36000", ira="0")
    with pytest.raises(DiagnosticError, match="ira must include"):
        f.figure(q)


HIGH_FACTS = {name: True for name in (
    "no_railroad_pay_form_4137_or_form_8919", "no_annuity_outside_a_retirement_plan", "no_foreign_company_or_special_nii_adjustment")}


def high_earner(q=None, wages="230000", withheld="3605", state_tax="0"):
    """Single: 230,000 of wages, 5,000 of interest and 3,000 of dividends."""
    q = q or single()
    q["income"] = {"wages": wages, "medicare_wages": wages, "interest": "5000", "dividends": "3000"}
    q.update(interest_payers=[{"name": "Bank", "amount": "5000"}], dividend_payers=[{"name": "Fund", "amount": "3000"}], foreign_trust=False)
    q["high_income"] = {"medicare_tax_withheld": withheld, "state_tax_on_investment_income": state_tax, "facts": dict(HIGH_FACTS)}
    return q


def high_earning_couple():
    """220,000 of wages and a 50,000 business: Medicare pay of 266,175 is 16,175 over 250,000."""
    q = high_earner(joint(), "220000", "3190")
    q["business"] = trade()
    return q


def test_income_over_200000_matches_the_hand_figures():
    """Tax 40,199 + 32% x (222,250 - 197,300) = 48,183; .9% x 30,000 = 270; 3.8% x 8,000 = 304."""
    q = high_earner()
    lines, sheets = f.compute(q), f.figure(q)
    assert [Decimal(lines[n]) for n in ("15", "16", "23", "24", "25c")] == [222250, 48183, 574, 48757, 270]
    assert Decimal(lines["25d"]) == Decimal(lines["25a"]) + Decimal(lines["25b"]) + 270
    assert _amounts(sheets["1040s2"], (1, "11"), (1, "12"), (2, "21")) == [270, 304, 574]
    assert _amounts(sheets["8959"], *((1, n) for n in ("1", "4", "5", "6", "7", "18", "19", "20", "21", "22", "24"))) \
        == [230000, 230000, 200000, 30000, 270, 270, 3605, 230000, 3335, 270, 270]
    assert not {(1, "2"), (1, "8"), (1, "14"), (1, "23")} & set(sheets["8959"])
    assert _amounts(sheets["8960"], *((1, n) for n in ("1", "2", "8", "11", "12", "13", "14", "15", "16", "17"))) \
        == [5000, 3000, 8000, 0, 8000, 238000, 200000, 38000, 8000, 304]
    assert (1, "18a") not in sheets["8960"] and (1, "4a") not in sheets["8960"]


def test_a_business_over_the_medicare_threshold():
    """.9% x 16,175 = 145.58. The business itself is not investment income."""
    sheets = f.figure(high_earning_couple())
    assert [Decimal(sheets["8959"][1, n]) for n in ("8", "11", "12", "13", "18", "24")] \
        == [46175, 30000, 16175, Decimal("145.58"), Decimal("145.58"), 0]
    form = sheets["8960"]
    assert _amounts(form, (1, "4a"), (1, "4b"), (1, "4c"), (1, "8"), (1, "16"), (1, "17")) == [50000, -50000, 0, 8000, 8000, 304]
    two = sheets["1040s2"]
    assert Decimal(two[2, "21"]) == Decimal(two[1, "4"]) + Decimal("145.58") + 304


def test_rent_and_state_tax_change_net_investment_income():
    q = high_earner(landlord("230000", house()), state_tax="0")
    with_rent = f.figure(q)["8960"]
    assert _amounts(with_rent, (1, "4a"), (1, "4c"), (1, "8"), (1, "17")) == [4000, 4000, 12000, 456]
    q = high_earner(state_tax="600")
    q["confirm"]["itemizes"] = True
    q["itemized"] = {**itemizer()["itemized"], "state_income_tax": "20000"}
    form = f.figure(q)["8960"]
    assert [Decimal(form[1, n]) for n in ("9b", "9d", "11", "12", "17")] == [600, 600, 600, 7400, Decimal("281.20")]


LIMIT_FACTS = {name: True for name in (
    "wages_reported_to_social_security_on_time", "no_aggregation_with_another_business", "not_a_cooperative_patron",
    "no_publicly_traded_partnership_income")}


def high_earning_owner(service=False, wages="200000", withheld="2900", **change):
    """Single: wages and a 50,000 business that paid 10,000 to an employee and owns 20,000 of equipment.

    Self-employment tax is only Medicare tax: 50,000 x .9235 x 2.9% = 1,339.08; half is 669.54. Business income for the
    deduction is 49,330.46. Income 257,330.46 less 15,750 = 241,580.46, which is 44,280.46 over 197,300: 88.56092% of 50,000.
    """
    q = high_earner(wages=wages, withheld=withheld)
    q["business"] = trade("72000", social_security_wages="176100", expenses={"8": "2000", "22": "6000", "26": "10000"})
    q["business_deduction"] = {"specified_service": service, "w2_wages": "10000", "property_basis": "20000",
                               "facts": dict(LIMIT_FACTS), **change}
    return q


def high_earning_consultant():
    return high_earning_owner(service=True)


PART_II = ("2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "13", "15", "16")


def _dollars(sheet, page, lines):
    return [float(sheet[page, n]) for n in lines]


def test_form_8995a_phases_in_the_wage_limit():
    """Wage limit: the larger of 5,000 and 2,500 + 500. 9,866.09 - 88.56092% x 4,866.09 = 5,556.64."""
    q = high_earning_owner()
    sheets = f.figure(q)
    sheet = sheets["8995a"]
    assert "8995" not in sheets and "8995aa" not in sheets
    assert _dollars(sheet, 1, PART_II) == [49330.46, 9866.09, 10000, 5000, 2500, 20000, 500, 3000, 5000, 5000, 5556.64, 5556.64, 5556.64]
    assert sheet[1, "12"] == "5556.64" and (1, "14") not in sheet and (1, "cb1") not in sheet
    assert sheet[1, "w3"] == "Graphic design" and sheet[1, "w4"] == sheet[1, "w2"]
    assert _dollars(sheet, 2, ("17", "18", "19", "20", "21", "22", "23", "25", "26")) == \
        [9866.09, 5000, 4866.09, 241580.46, 197300, 44280.46, 50000, 4309.45, 5556.64]
    assert sheet[2, "24"] == "88.5609"
    assert _dollars(sheet, 2, ("27", "32", "33", "34", "35", "36", "37", "39")) == \
        [5556.64, 5556.64, 241580.46, 0, 241580.46, 48316.09, 5556.64, 5556.64]
    assert Decimal(f.compute(q)["13a"]) == Decimal("5556.64")


def test_a_service_business_in_the_phase_in_range_adds_schedule_a():
    """Only 11.43908% of the income, wages and property counts."""
    q = high_earning_consultant()
    sheets = f.figure(q)
    part, sheet = sheets["8995aa"], sheets["8995a"]
    assert _dollars(part, 1, ("2.A", "3.A", "4.A", "5", "6", "7", "8", "11.A", "12.A", "13.A")) == \
        [49330.46, 10000, 20000, 241580.46, 197300, 44280.46, 50000, 5642.95, 1143.91, 2287.82]
    assert (part[1, "9"], part[1, "10"]) == ("0.885609", "11.4391")
    assert sheet[1, "cb1"] == "X"
    assert _dollars(sheet, 1, ("2", "3", "4", "7", "10", "12")) == [5642.95, 1128.59, 1143.91, 2287.82, 571.96, 635.63]
    assert Decimal(f.compute(q)["13a"]) == Decimal("635.63")
    assert list(sheets).index("8995a") < list(sheets).index("8995aa")


def test_over_the_range_the_wage_limit_is_whole_and_a_service_business_gets_nothing():
    q = high_earning_owner(wages="230000", withheld="3335")
    sheet = f.figure(q)["8995a"]
    assert Decimal(f.compute(q)["13a"]) == 5000 and not {(1, "12"), (2, "17"), (2, "24")} & set(sheet)
    q = high_earning_owner(True, "230000", "3335")
    assert Decimal(f.compute(q)["13a"]) == 0 and not {"8995", "8995a", "8995aa"} & set(f.figure(q))


def _owner(change):
    q = high_earning_owner()
    change(q)
    return q


@pytest.mark.parametrize("make,why", [
    (lambda: {**designer(), "business_deduction": {**high_earning_owner()["business_deduction"], "w2_wages": "0"}}, "only"),
    (lambda: {**single(), "business_deduction": high_earning_owner()["business_deduction"]}, "business"),
    (lambda: high_earning_owner(service="no"), "true or false"),
    (lambda: high_earning_owner(other="1"), "exactly"),
    (lambda: high_earning_owner(facts={}), "no_aggregation"),
    (lambda: _owner(lambda q: q["business"]["expenses"].pop("26")), "line 26"),
    (lambda: _owner(lambda q: q.pop("business_deduction")), "Add the business_deduction entry"),
    (lambda: _owner(lambda q: (q["business"].update(gross_receipts="21000", loss_all_at_risk=True),
                               q["income"].update(wages="230000", medicare_wages="230000"),
                               q["high_income"].update(medicare_tax_withheld="3335"))), "loss"),
])
def test_a_business_deduction_it_cannot_print_is_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


def _fund(q, dividends="1000", special="1000"):
    q["income"].update(dividends=dividends, section_199a_dividends=special)
    return q


def fund_holder():
    return _fund(single())


def fund_holding_designer():
    return _fund(designer())


def fund_holding_consultant():
    return _fund(high_earning_consultant(), "3000", "2000")


def test_section_199a_dividends_earn_the_deduction_without_a_business():
    q = fund_holder()
    sheets = f.figure(q)
    assert _dollars(sheets["8995"], 1, ("6", "8", "9", "10", "15")) == [1000, 1000, 200, 200, 200]
    assert not {(1, "w3"), (1, "w5"), (1, "2"), (1, "4"), (1, "5")} & set(sheets["8995"])
    assert Decimal(f.compute(q)["13a"]) == 200 and "1040sc" not in sheets


def test_section_199a_dividends_add_to_the_business_deduction():
    """Taxable income 46,467.61 + 1,000 - 15,750 = 31,717.61; 20% of it, 6,343.52, is under 9,293.52 + 200."""
    q = fund_holding_designer()
    sheet = f.figure(q)["8995"]
    assert _dollars(sheet, 1, ("5", "6", "8", "9", "10", "14", "15")) == [9293.52, 1000, 1000, 200, 9493.52, 6343.52, 6343.52]


def test_section_199a_dividends_go_on_form_8995a_at_higher_income():
    sheets = f.figure(fund_holding_consultant())
    assert _dollars(sheets["8995a"], 2, ("27", "28", "30", "31", "32", "39")) == [635.63, 2000, 2000, 400, 1035.63, 1035.63]
    q = _fund(high_earner(), "3000", "2000")  # no business
    sheet = f.figure(q)["8995a"]
    assert _dollars(sheet, 2, ("27", "28", "31", "39")) == [0, 2000, 400, 400] and not {(1, "w3"), (1, "2"), (1, "16")} & set(sheet)
    q = _fund(high_earning_owner(True, "230000", "3335"), "3000", "2000")  # a service business over the range
    sheets = f.figure(q)
    assert _dollars(sheets["8995a"], 2, ("27", "39")) == [0, 400] and (1, "w3") not in sheets["8995a"] and "8995aa" not in sheets


def test_section_199a_dividends_are_never_qualified_dividends():
    q = _fund(single(), "1000", "600")
    q["income"]["qualified_dividends"] = "500"
    with pytest.raises(DiagnosticError, match="section_199a_dividends"):
        f.figure(q)


@pytest.mark.parametrize("make,why", [
    (lambda: {k: v for k, v in high_earner().items() if k != "high_income"}, "high_income"),
    (lambda: high_earner(wages="60000"), "only"),
    (lambda: high_earner(withheld="100"), "box 6"),
    (lambda: high_earner(state_tax="600"), "itemized"),
    (lambda: {**high_earner(), "high_income": {"facts": {}}}, "exactly"),
    (lambda: {**high_earner(), "high_income": {**high_earner()["high_income"], "facts": {}}}, "no_railroad_pay"),
    (lambda: {**high_earner(), "business": trade()}, "Add the business_deduction entry"),
])
def test_high_income_it_cannot_print_is_refused(make, why):
    with pytest.raises(DiagnosticError, match=why):
        f.figure(make())


OTHER_FACTS = {name: True for name in ("taxable_state_refund_figured_with_the_worksheet", "no_unemployment_repaid", "jury_pay_kept")}


def laid_off():
    """Single, 40,000 of wages and 6,550 of other income, with tax-exempt interest and an IRS PIN."""
    q = _wages(single(), "40000")
    q["other_income"] = {"unemployment": "6000", "taxable_state_refund": "300", "jury_duty_pay": "50", "prizes": "200",
                         "facts": dict(OTHER_FACTS)}
    q["tax_exempt"] = {"interest": "500", "facts": {"none_from_private_activity_bonds": True}}
    q["identity_pins"] = {"taxpayer": "012345"}
    q["confirm"].update(tax_exempt_interest=True, identity_protection_pin=True)
    return q


def test_other_income_matches_the_hand_figures():
    """46,550 - 15,750 = 30,800; 1,192.50 + 12% x (30,825 - 11,925) = 3,460.50 -> 3,461."""
    q = laid_off()
    lines, sheets = f.compute(q), f.figure(q)
    assert [Decimal(lines[n]) for n in ("2a", "8", "11a", "16")] == [500, 6550, 46550, 3461]
    sheet = sheets["1040s1"]
    assert _amounts(sheet, *((1, n) for n in ("1", "7", "8h", "8i", "9", "10"))) == [300, 6000, 50, 200, 250, 6550]
    assert sheets["1040"][2, "w9"] == "012345" and (2, "w11") not in sheets["1040"]


def test_tax_exempt_interest_makes_more_social_security_taxable():
    """15,000 + 53,000 = 68,000; 6,000 + 85% x 24,000 = 26,400, held to 85% of 30,000."""
    q = retired_couple()
    q["tax_exempt"] = {"interest": "2000", "facts": {"none_from_private_activity_bonds": True}}
    q["confirm"]["tax_exempt_interest"] = True
    assert Decimal(f.compute(q)["6b"]) == 25500


def test_tax_exempt_interest_counts_against_the_earned_income_credit():
    q = worker_eic()
    q["tax_exempt"] = {"interest": "12000", "facts": {"none_from_private_activity_bonds": True}}
    q["confirm"]["tax_exempt_interest"] = True
    with pytest.raises(DiagnosticError, match="No earned income credit"):
        f.compute(q)


def test_other_income_sits_beside_a_rental():
    q = laid_off()
    q["rentals"] = landlord()["rentals"]
    sheet = f.figure(q)["1040s1"]
    assert _amounts(sheet, (1, "5"), (1, "7"), (1, "10")) == [4000, 6000, 10550]


@pytest.mark.parametrize("change,why", [
    (lambda q: q["other_income"].update(lottery="5"), "takes only"),
    (lambda q: q.update(other_income={"facts": dict(OTHER_FACTS)}), "takes only|at least one"),
    (lambda q: q["other_income"]["facts"].update(jury_pay_kept=False), "jury_pay_kept"),
    (lambda q: q["tax_exempt"].update(facts={}), "private_activity"),
    (lambda q: q["tax_exempt"].update(interest="0"), "more than zero"),
    (lambda q: q["confirm"].update(tax_exempt_interest=False), "tax_exempt_interest"),
    (lambda q: q.pop("tax_exempt"), "tax_exempt_interest"),
    (lambda q: q["identity_pins"].update(taxpayer="12345"), "six digits"),
    (lambda q: q["identity_pins"].update(spouse="123456"), "identity_pins"),
    (lambda q: q["confirm"].update(identity_protection_pin=False), "identity_protection_pin"),
])
def test_other_income_it_cannot_take_is_refused(change, why):
    q = laid_off()
    change(q)
    with pytest.raises(DiagnosticError, match=why):
        f.figure(q)


SEPARATE_FACTS = {name: True for name in ("no_community_property_state_in_2025", "spouse_has_an_ssn")}
SURVIVOR_FACTS = {name: True for name in (
    "spouse_died_in_2023_or_2024", "not_remarried_by_december_31_2025", "could_have_filed_jointly_in_the_year_of_death",
    "child_or_stepchild_not_foster_lived_with_the_filer_all_year", "paid_over_half_of_home_costs")}


def separated(wages="60000", **change):
    """Married filing separately in Ohio, 60,000 of wages: 1,192.50 + 12% x (44,275 - 11,925) = 5,074.50 -> 5,075."""
    q = _wages(single(), wages)
    q["address"].update(city="Columbus", state="OH", zip="43004")
    q["filing_status"] = "mfs"
    q["separate"] = {"first": "Pat", "last": "Sample", "ssn": "000-00-0002", "spouse_itemizes": False,
                     "lived_apart_all_year": False, "lived_apart_last_six_months": False, "facts": dict(SEPARATE_FACTS), **change}
    return q


def survivor():
    """Surviving spouse, 100,000 of wages and a child of 8: taxed like a joint return, 7,746 less 2,200."""
    q = family()
    del q["spouse"], q["dependents"][1]
    q["filing_status"] = "qss"
    q["surviving_spouse"] = dict(SURVIVOR_FACTS)
    return q


def test_a_separate_return_matches_the_hand_figures():
    q = separated()
    lines, page = f.compute(q), f.figure(q)["1040"]
    assert [Decimal(lines[n]) for n in ("12e", "15", "16")] == [15750, 44250, 5075]
    assert page[1, "cb12"] == "X" and (1, "cb8") not in page and (1, "cb41") not in page
    assert page[1, "w28"] == "Pat Sample" and page[1, "w19"] == "000000002" and (1, "w17") not in page


def test_a_separate_filer_deducts_half_the_capital_loss():
    q = separated()
    q["capital_gains"] = {"sales": [sale("D", "1000", "9000", "01/05/2020")], "capital_gain_distributions": "0",
                          "carryover": {"short_term": "0", "long_term": "0"}, "facts": dict(SALE_FACTS)}
    assert Decimal(f.compute(q)["7a"]) == -1500


def test_a_separate_filer_itemizes_with_the_spouse():
    """A 6,000 deduction is less than 15,750, but the spouse itemizes."""
    q = separated(spouse_itemizes=True)
    with pytest.raises(DiagnosticError, match="itemize"):
        f.compute(q)
    q["confirm"]["itemizes"] = True
    q["itemized"] = {"state_income_tax": "6000", "facts": itemizer()["itemized"]["facts"]}
    lines = f.compute(q)
    assert Decimal(lines["12e"]) == 6000
    assert f.figure(q)["1040"][2, "cb3"] == "X"
    q["itemized"]["state_income_tax"] = "30000"
    assert Decimal(f.compute(q)["12e"]) == 20000


def test_social_security_on_a_separate_return():
    benefits = {"social_security": "10000", "facts": dict(RETIREMENT_FACTS)}
    q = separated()
    q["retirement"] = benefits
    with pytest.raises(DiagnosticError, match="lived_apart_all_year"):
        f.compute(q)
    q = separated(lived_apart_all_year=True, lived_apart_last_six_months=True)
    q["retirement"] = benefits
    assert Decimal(f.compute(q)["6b"]) == 8500 and f.figure(q)["1040"][1, "cb41"] == "X"


def test_a_surviving_spouse_uses_the_joint_amounts():
    q = survivor()
    lines, page = f.compute(q), f.figure(q)["1040"]
    assert [Decimal(lines[n]) for n in ("12e", "16", "19")] == [31500, 7746, 2200]
    assert page[1, "cb11"] == "X" and (1, "w17") not in page


def _survivor_without_child(q):
    q["dependents"][0].update(qualifying_child=False)


@pytest.mark.parametrize("make,change,why", [
    (separated, lambda q: q.pop("separate"), "separate"),
    (separated, lambda q: q["separate"]["facts"].update(no_community_property_state_in_2025=False), "community"),
    (separated, lambda q: q["address"].update(state="TX"), "community"),
    (separated, lambda q: q["separate"].update(lived_apart_all_year=True), "last_six_months"),
    (separated, lambda q: q["separate"].update(ssn="1"), "SSN|ssn"),
    (separated, lambda q: q.update(rentals=landlord()["rentals"]), "separate return"),
    (separated, lambda q: student_family(pupil("taxpayer"), q=q), "separate return"),
    (separated, lambda q: q.update(adjustments={"student_loan_interest": "100", "facts": dict(ADJUSTMENT_FACTS)}), "[Mm]arried filing separately"),
    (survivor, lambda q: q.pop("surviving_spouse"), "surviving_spouse"),
    (survivor, lambda q: q["surviving_spouse"].update(paid_over_half_of_home_costs=False), "paid_over_half"),
    (survivor, _survivor_without_child, "child"),
    (single, lambda q: q.update(surviving_spouse=dict(SURVIVOR_FACTS)), "surviving_spouse"),
    (single, lambda q: q.update(separate=separated()["separate"]), "separate"),
])
def test_statuses_it_cannot_support_are_refused(make, change, why):
    q = make()
    change(q)
    with pytest.raises(DiagnosticError, match=why):
        f.figure(q)


def test_a_separate_parent_living_apart_may_be_owed_the_earned_income_credit():
    q = separated("30000", lived_apart_last_six_months=True)
    q.update(dependents=[child("Ann", "2017-05-01")], claims=dict(CLAIMS))
    q["confirm"]["has_dependents"] = True
    with pytest.raises(DiagnosticError, match="earned income credit"):
        f.compute(q)
    q["separate"]["lived_apart_last_six_months"] = False
    assert Decimal(f.compute(q)["19"]) > 0


def test_separate_filers_owe_additional_medicare_tax_over_125000():
    """.9% x (150,000 - 125,000) = 225, with nothing extra withheld."""
    q = separated("150000")
    with pytest.raises(DiagnosticError, match="high_income"):
        f.compute(q)
    q["high_income"] = {"medicare_tax_withheld": "2175", "state_tax_on_investment_income": "0", "facts": dict(HIGH_FACTS)}
    assert Decimal(f.figure(q)["8959"][1, "18"]) == 225


def test_income_that_leaves_no_child_credit_prints_no_schedule_8812():
    """5% x 68,000 = 3,400, more than the 2,200 credit."""
    sheets = f.figure(high_earner(survivor(), "260000", "4310"))
    assert "1040s8" not in sheets and sheets["1040"][1, "w31"] == "Ann"


def test_social_security_after_a_year_apart_checks_line_6d():
    from taxora.individual_status import header_values
    q = separated()
    q["separate"].update(lived_apart_all_year=True, lived_apart_last_six_months=True)
    assert (1, "cb51") not in header_values({**q, "retirement": {}})
    assert header_values({**q, "retirement": {"social_security": "9000"}})[1, "cb51"] == "X"
