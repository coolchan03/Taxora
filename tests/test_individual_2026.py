"""Tax year 2026 Form 1040 filing copy (first scope).

Hand figures (Publication 1040 (2026) tax table): single, wages 50,000: deduction 16,100, taxable 33,900,
tax 3,823, withheld 5,000, refund 1,177. Head of household, one child of 8, wages 60,000 and interest 2,000:
deduction 24,150, taxable 37,850, tax 4,191 less 2,200 child credit = 1,991.
"""
from decimal import Decimal

import pytest

from taxora import individual_simple as f
from taxora.diagnostics import DiagnosticError
from test_individual_dependents import child, with_dependents
from test_individual_filing import approve, joint, pages, single  # noqa: F401


def wage(amount="50000", withheld="5000"):
    q = to_2026(single())
    q["income"] = {"wages": amount, "medicare_wages": amount}
    q["payments"] = {"w2_withholding": withheld}
    return q


def to_2026(q):
    q["tax_year"] = 2026
    q["citizen_or_work_authorized"] = {who: True for who in ("taxpayer", "spouse") if who in q}
    return q


def family():
    q = with_dependents(single(), child(1), wages="60000", withheld="5000")
    q.update(filing_status="hoh", paid_over_half_cost_of_home=True)
    q["dependents"][0]["birth_date"] = "2018-05-01"
    q["income"]["interest"] = "2000"
    q["interest_payers"] = [["Bank", "2000"]]
    return to_2026(q)


def templates():
    return f.template_dir(2026)


needs_2026 = pytest.mark.skipif(templates() is None, reason="official 2026 PDFs not downloaded")


def amounts(q, *lines):
    got = f.compute(q)
    return [Decimal(got[n]) for n in lines]


def test_a_2026_wage_return_uses_2026_figures():
    assert amounts(wage(), "12e", "15", "16", "34") == [16100, 33900, 3823, 1177]


def test_the_child_credit_is_2026():
    assert amounts(family(), "12e", "19", "24") == [24150, 2200, 1991]


@pytest.mark.parametrize("change, word", [
    (lambda q: q.update(itemized={}), "Schedule A"),
    (lambda q: q.pop("citizen_or_work_authorized"), "citizen_or_work_authorized"),
    (lambda q: q["income"].update(wages="15000", medicare_wages="15000"), "earned income credit"),
])
def test_what_2026_cannot_print_yet_is_refused(change, word):
    q = wage()
    change(q)
    with pytest.raises(DiagnosticError, match=word):
        f.compute(q)


def test_a_refundable_child_credit_needs_schedule_3a():
    q = family()
    q["income"] = {"wages": "25000", "medicare_wages": "25000"}
    q.pop("interest_payers")
    q["decline_earned_income_credit"] = True
    with pytest.raises(DiagnosticError, match="3-A"):
        f.compute(q)


def test_the_earned_income_credit_can_be_declined():
    q = wage("15000")
    q["decline_earned_income_credit"] = True
    assert amounts(q, "27a") == [0]


@needs_2026
def test_the_2026_filing_copy_carries_identity_and_schedules():
    q = family()
    draft = pages(f.build_pdf(q, templates()))
    assert all("NOT FOR FILING" in t for t in draft)
    text = pages(f.build_pdf(q, templates(), approval=f.approve(
        q, reviewer="R", date="2027-01-01", digest=f.digest(q))))
    assert not any("NOT FOR FILING" in t or "REVIEW COPY" in t.upper() for t in text)
    assert "Sam" in text[0] and "000000001" in text[0].replace("-", "").replace(" ", "")
    for title in ("Individual Income Tax Return", "Interest and Ordinary Dividends",
                  "Credits for Qualifying Children"):
        assert any(title in t and "2026" in t for t in text), title


@needs_2026
def test_2026_schedules_d_and_8812_are_complete():
    q = family()
    q["income"].update(long_term_proceeds="5000", long_term_cost="4000")
    text = pages(f.build_pdf(q, templates()))
    sales = next(t for t in text if "Capital Gains and Losses" in t)
    assert "5000.00" in sales and "4000.00" in sales
    credits = next(t for t in text if "Additional Child Tax Credit for All Filers" in t)
    assert "1700.00" not in credits          # line 16a is zero, so the form says stop there


def test_the_fill_in_form_writes_a_2026_return():
    from taxora import individual_entry

    typed = {"tax_year": "2026", "filing_status": "single", "taxpayer.first": "Sam", "taxpayer.last": "Sample",
             "taxpayer.ssn": "000-00-0001", "taxpayer.occupation": "Teacher", "taxpayer_citizen": "yes", "address.street": "1 Main St",
             "address.city": "Austin", "address.state": "TX", "address.zip": "78701", "income.wages": "50000",
             "income.medicare_wages": "50000", "payments.w2_withholding": "5000", "digital_assets": "no",
             "none_apply": "1"}
    q = individual_entry.build(typed)
    assert amounts(q, "16", "34") == [3823, 1177]


@needs_2026
def test_the_command_line_writes_a_2026_copy(tmp_path):
    import json

    from taxora import filing_approval

    source, target = tmp_path / "q.json", tmp_path / "draft.pdf"
    source.write_text(json.dumps(wage()), encoding="utf-8")
    assert filing_approval.main(["--form", "1040", str(source), str(target)]) == 0
    assert "2026" in pages(target.read_bytes())[0]


@pytest.mark.parametrize("year", [[], {}, "2026", 2027])
def test_a_bad_tax_year_is_a_refusal(year):
    q = wage()
    q["tax_year"] = year
    with pytest.raises(DiagnosticError, match="tax_year"):
        f.compute(q)


def senior(wages="50000"):
    q = wage(wages)
    q["taxpayer"]["born_before_1962"] = True
    q["confirm"]["age_65_or_blind"] = True
    return q


def test_the_2026_senior_deduction():
    # deduction 16,100 + 2,050; Schedule 1-A 6,000; taxable 25,850; tax 2,857
    assert amounts(senior(), "12e", "13b", "15", "16") == [18150, 6000, 25850, 2857]


def test_the_2026_senior_deduction_phases_out():
    assert amounts(senior("100000"), "13b") == [4500]      # 6,000 less 6% of 25,000


@needs_2026
def test_the_2026_copy_prints_schedule_1a():
    text = pages(f.build_pdf(senior(), templates()))
    assert "6000.00" in text[1]                            # Form 1040 line 13a is on page 2
    seniors = next(t for t in text if "Enhanced Deduction for Seniors" in t)
    assert "6000.00" in seniors and "75000.00" in seniors


def test_the_age_box_on_line_12d_is_ticked():
    from taxora import individual_2026

    assert individual_2026.header(senior(), [])[(2, "cb5")] == "X"


def test_2026_adjustments_use_2026_limits():
    # Rev. Proc. 2025-32 .12 ($350 educator) and .29 (phase-out 175,000-205,000 joint)
    q = wage()
    q["adjustments"] = {"educator_expenses": "400", "student_loan_interest": "1000"}
    assert amounts(q, "10", "11a") == [1350, 48650]
    q = to_2026(joint())
    q["income"] = {"wages": "190000", "medicare_wages": "190000"}
    q["adjustments"] = {"student_loan_interest": "2500"}
    assert amounts(q, "10") == [1250]


@needs_2026
def test_the_2026_copy_prints_adjustments_on_schedule_1():
    q = wage()
    q["adjustments"] = {"educator_expenses": "400"}
    page = next(t for t in pages(f.build_pdf(q, templates())) if "Deductible part of self-employment tax" in t)
    assert "350.00" in page


def owner(receipts="40000", wages=None):
    q = wage(wages or "0")
    if not wages:
        q["income"], q["payments"] = {}, {}
    q["business"] = {"who": "taxpayer", "description": "Consulting", "code": "541600", "gross_receipts": receipts,
                     "expenses": {"18": "1000"}, "materially_participated": True, "made_1099_payments": False,
                     "qbi_loss_from_2025": "0"}
    return q


def losing(receipts="4000", wages="60000", carried="0"):
    """60,000 of wages and a loss of 8,000: 52,000 less 16,100 is 35,900."""
    q = owner(receipts, wages=wages)
    q["business"].update(expenses={"18": "12000"}, loss_all_at_risk=True, qbi_loss_from_2025=carried)
    return q


def test_a_2026_business_loss_lowers_the_other_income():
    got = f.compute(losing())
    assert [Decimal(got[n]) for n in ("8", "11a", "15", "23")] == [-8000, 52000, 35900, 0]
    assert Decimal(got.get("13a") or "0") == 0


def test_a_2026_loss_and_last_years_loss_carry_on_form_8995():
    from taxora import individual_2026 as year
    q = losing(carried="1500")
    _lines, _credits, _senior, extra = f._compute(q)
    page = year._form8995(q, extra["qbi"], "Sam Sample", income=extra["income"])
    assert [Decimal(page[1, n]) for n in ("w5", "2", "3", "18")] == [-8000, -8000, 1500, 9500]   # 3 and 18 have printed parentheses
    assert page[1, "4"] == page[1, "17"] == "0.00"


def test_last_years_business_loss_lowers_the_deduction():
    """Self-employment tax on 19,000 is 2,175.77 + 508.85 = 2,684.62, half 1,342.31: (19,000 - 1,342.31 - 9,000) x 20%."""
    q = owner("20000", wages="50000")
    q["business"]["qbi_loss_from_2025"] = "9000"
    assert amounts(q, "13a") == [Decimal("1731.53")]


@pytest.mark.parametrize("change,why", [
    (lambda b: b.pop("loss_all_at_risk"), "loss_all_at_risk"),
    (lambda b: b.pop("qbi_loss_from_2025"), "qbi_loss_from_2025"),
    (lambda b: b.update(gross_receipts="20000"), "loss_all_at_risk"),
    (lambda b: b.update(expenses={"18": "70000"}), "net operating loss"),
    (lambda b: b.update(expenses={"18": "204001"}), "200,000"),
])
def test_a_2026_loss_it_cannot_figure_is_refused(change, why):
    q = losing()
    change(q["business"])
    with pytest.raises(DiagnosticError, match=why):
        f.compute(q)


@needs_2026
def test_a_2026_loss_prints_its_at_risk_box():
    text = pages(f.build_pdf(losing(), templates()))
    for words in ("Profit or Loss From Business", "Simplified Computation", "Additional Income and Adjustments"):
        assert any(words in t and "8000.00" in t for t in text), words
    assert not any("Self-Employment Tax" in t[:300] for t in text)


def test_2026_self_employment():
    # profit 39,000; SE tax 5,510.53; half 2,755.27; QBI limited to 20% of 20,144.73; income tax 1,687
    got = amounts(owner(), "8", "10", "11a", "13a", "16", "23", "24")
    assert got == [39000, Decimal("2755.27"), Decimal("36244.73"), Decimal("4028.94"), 1687, Decimal("5510.53"),
                   Decimal("7197.53")]


def test_the_2026_minimum_business_deduction():
    # 26 USC 199A(i) and Form 8995 (2026) line 16: $400 when active business income is at least $1,000
    assert amounts(owner("2500", wages="30000"), "13a") == [400]


def test_2026_wage_base_covers_wages_plus_profit():
    assert amounts(owner("5000", wages="180000"), "23")          # under the 2026 base of 184,500
    with pytest.raises(DiagnosticError, match="184,500"):
        f.compute(owner("6000", wages="180000"))


@needs_2026
def test_the_2026_copy_prints_the_business_schedules():
    text = pages(f.build_pdf(owner(), templates()))
    for words, value in (("Profit or Loss From Business", "39000.00"), ("Self-Employment Tax", "5510.53"),
                         ("Simplified Computation", "4028.94"), ("Additional Taxes", "5510.53")):
        assert any(words in t and value in t and "2026" in t for t in text), words


def big_family(count=6):
    """A joint return with ``count`` children of 8: 2,200 each."""
    q = with_dependents(joint(), *(child(n + 1, "2018-05-01") for n in range(count)), wages="190000", withheld="20000")
    q["income"]["ss_medicare_withheld"] = "14535"
    return to_2026(q)


def test_more_than_four_dependents_count_for_the_child_credit():
    """190,000 - 32,200 = 157,800 of taxable income leaves more tax than 6 x 2,200 = 13,200."""
    assert amounts(big_family(), "19", "28") == [13200, 0]
    with pytest.raises(DiagnosticError, match="ten dependents"):
        f.compute(big_family(11))


def test_five_dependents_on_a_simple_2025_return_are_still_refused():
    q = big_family(5)
    del q["tax_year"], q["citizen_or_work_authorized"]
    with pytest.raises(DiagnosticError, match="four dependents"):
        f.compute(q)


@needs_2026
def test_the_fifth_dependent_goes_on_a_statement():
    q = big_family()
    text = pages(f.build_pdf(q, templates(), approval=approve(q)))
    assert "Kid4" in text[0] and "Kid5" not in text[0]
    assert "2026 Form 1040 statement" in text[-1] and "000-00-0106" in text[-1]
    assert "Dependent 5: Kid5 Sample" in text[-1] and "more than half of 2026" in text[-1]


def test_the_2026_header_ticks_more_than_four_dependents():
    from taxora import individual_2026 as year
    kids = [(d, True) for d in big_family()["dependents"]]
    assert year.header(big_family(), kids)[1, "cb20"] == "X"
    assert (1, "cb20") not in year.header(big_family(4), kids[:4])


def test_the_fill_in_form_takes_eight_dependents():
    from taxora import individual_entry
    names = {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    assert "dependents.7.first" in names


def apart(**more):
    from test_individual_mfs import separate
    q = separate(2026)
    q["income"]["social_security"] = "12000"
    q.update(more)
    return q


def test_the_2026_header_says_the_spouses_lived_apart():
    from taxora import individual_2026 as year
    boxes = year.header(apart(), [])
    assert boxes[1, "cb45"] == boxes[1, "cb55"] == "X"          # the last six months, and line 6d
    q = apart()
    q["mfs"]["lived_apart_all_year"] = False
    assert not {(1, "cb45"), (1, "cb55")} & set(year.header(q, []))
    q["lived_apart_last_six_months"] = True
    assert year.header(q, [])[1, "cb45"] == "X" and (1, "cb55") not in year.header(q, [])
    home = family()
    home["lived_apart_last_six_months"] = True
    f.compute(home)
    assert year.header(home, [])[1, "cb45"] == "X"


def test_living_apart_is_asked_only_where_the_form_asks():
    q = wage()
    q["lived_apart_last_six_months"] = True
    with pytest.raises(DiagnosticError, match="separate return or a head of household"):
        f.compute(q)


def test_a_simple_2025_separate_return_ticks_its_boxes():
    from test_individual_mfs import separate
    q = separate()
    q["income"]["social_security"] = "12000"
    boxes = f._header_values(q)
    assert boxes[1, "cb41"] == boxes[1, "cb51"] == "X"


STOCK = {"method": "cost", "beginning": "5000", "purchases": "20000", "labor": "0", "materials": "1000", "other_costs": "500",
         "ending": "6500", "facts": {"beginning_inventory_agrees_with_last_years_closing": True,
                                     "no_change_in_how_inventory_is_counted_or_valued": True}}
CAR = {"placed_in_service": "2026-02-09", "business_miles": 1000, "commuting_miles": 200, "other_miles": 5000,
       "available_off_duty": True, "another_vehicle": False, "evidence_is_written": True}


def shop():
    """82,000 of sales less 20,000 of goods, 725 of car costs, 1,000 of supplies and 275 of other costs: 60,000."""
    q = owner("82000")
    q["business"].update(expenses={"9": "725", "18": "1000"}, inventory=STOCK, vehicle=CAR, made_1099_payments=True,
                         will_file_1099s=True, other_expenses=[["Bank charges", "175"], ["Web hosting", "100"]])
    return q


def test_a_2026_business_with_stock_a_car_and_other_expenses():
    _lines, _credits, _senior, extra = f._compute(shop())
    from taxora import individual_2026 as year
    c = extra["income"]["schedule_c"]
    assert [Decimal(c[n]) for n in ("line4", "line7", "line27b", "line28", "line31")] == [20000, 62000, 275, 2000, 60000]
    page = year._schedule_c(shop(), c)
    assert [Decimal(page[2, n]) for n in ("35", "36", "38", "39", "40", "41", "42", "48", "48.2.amount")] \
        == [5000, 20000, 1000, 500, 26500, 6500, 20000, 275, 100]
    assert [page[2, n] for n in ("43.month", "43.day", "43.year", "44a", "44b", "44c")] == ["02", "09", "2026", "1000", "200", "5000"]
    assert {k for p, k in page if p == 2 and page[p, k] == "X"} == {"33a", "34.no", "45.yes", "46.no", "47a.yes", "47b.yes"}
    assert {"I.yes", "J.yes"} <= {k for _p, k in page} and (1, "cb8") not in page
    assert Decimal(page[1, "4"]) == 20000 and Decimal(page[1, "27b"]) == 275


@pytest.mark.parametrize("change,why", [
    (lambda b: b.pop("vehicle"), "vehicle"),
    (lambda b: b["expenses"].pop("9"), "vehicle"),
    (lambda b: b.update(vehicle={**CAR, "placed_in_service": "2027-01-01"}), "after 2026"),
    (lambda b: b.pop("will_file_1099s"), "will_file_1099s"),
    (lambda b: b.update(made_1099_payments=False), "will_file_1099s"),
    (lambda b: b.update(other_expenses=[["Bank"]]), "other_expenses"),
    (lambda b: b.update(other_expenses=[["Bank", "1"]] * 10), "other_expenses"),
    (lambda b: b.update(inventory={**STOCK, "method": "other"}), "method"),
])
def test_a_2026_schedule_c_it_cannot_finish_is_refused(change, why):
    q = shop()
    change(q["business"])
    with pytest.raises(DiagnosticError, match=why):
        f.compute(q)


def test_the_fill_in_form_takes_stock_a_car_and_other_expenses():
    from taxora import individual_entry
    b = "business."
    typed = {"tax_year": "2026", "filing_status": "single", "has_business": "1", b + "gross_receipts": "82000",
             b + "expenses.9": "725", b + "expenses.18": "1000", b + "materially_participated": "1", b + "will_file_1099s": "1",
             b + "qbi_loss_from_2025": "0", b + "inventory.method": "cost", b + "inventory.facts_true": "1",
             **{f"{b}inventory.{k}": v for k, v in STOCK.items() if k not in ("method", "facts")},
             b + "vehicle.placed_in_service": "2026-02-09", b + "vehicle.business_miles": "1000",
             b + "vehicle.commuting_miles": "200", b + "vehicle.other_miles": "5000", b + "vehicle.available_off_duty": "1",
             b + "vehicle.evidence_is_written": "1", b + "other_expenses.0.name": "Bank charges",
             b + "other_expenses.0.amount": "175", b + "other_expenses.1.name": "Web hosting", b + "other_expenses.1.amount": "100"}
    names = {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    assert set(typed) <= names
    built = individual_entry.build(typed)["business"]
    wanted = shop()["business"]
    assert {k: built.get(k) for k in wanted if k not in ("description", "code")} \
        == {k: v for k, v in wanted.items() if k not in ("description", "code")}


@needs_2026
def test_the_2026_schedule_c_prints_its_second_page():
    text = next(t for t in pages(f.build_pdf(shop(), templates())) if "Cost of Goods Sold" in t and "Web hosting" in t)
    assert "26500.00" in text and "Bank charges" in text


CARE_2026 = {"care_was_so_the_filers_could_work": True, "care_was_before_age_13_or_for_a_disabled_dependent": True,
             "providers_were_not_the_spouse_a_parent_a_dependent_or_the_filers_child_under_19": True,
             "no_dependent_care_benefits_from_an_employer": True, "no_2025_expenses_paid_in_2026": True, "no_household_employee": True}


def minded(amounts=("4000", "3500"), **change):
    """A joint return with two children of 8 and 95,000 of wages, 60,000 and 35,000."""
    q = with_dependents(joint(), child(1, "2018-05-01"), child(2, "2018-05-01"), wages="95000", withheld="5000")
    q["child_care"] = {"providers": [{"name": "Sunny Days Early Learning Center", "street": "9 Oak St", "city": "Austin", "state": "TX", "zip": "78701",
                                      "tin": "12-3456789", "amount": "7500"}],
                       "children": [{"dependent": str(n), "expenses": v} for n, v in enumerate(amounts, 1)],
                       "earned_income": {"taxpayer": "60000", "spouse": "35000"}, "facts": dict(CARE_2026), **change}
    return to_2026(q)


def test_the_2026_child_care_credit_matches_the_hand_figures():
    """7,500 stops at 6,000; at 95,000 of joint income the 2026 rate is 35%: 2,100. The child tax credit of 4,400 comes after.

    95,000 - 32,200 = 62,800: tax 2,480 + 12% x (62,800 - 24,800) = 7,040 (7,043 in the Tax Table), so 543 is left."""
    lines, _credits, _senior, extra = f._compute(minded(amounts=("4000", "3500")))
    assert Decimal(extra["care"]["lines"]["line11"]) == 2100
    assert [Decimal(lines[n]) for n in ("16", "19", "20", "22")] == [7043, 4400, 2100, 543]


def test_the_2026_form_2441_page():
    from taxora import individual_care_2026 as care
    _lines, _credits, _senior, extra = f._compute(minded())
    page = care.print_values(minded(), extra["care"])
    assert page[1, "1a.1"] == "Sunny Days Early\nLearning Center" and page[1, "1b.1"] == "9 Oak St\n\n\nAustin\nTX\n78701"
    assert page[1, "1d.1.no"] == "X" and page[1, "8"] == "35"
    assert [Decimal(page[1, n]) for n in ("2.1.amount", "3", "4", "5", "6", "7", "9a", "9c", "11")] \
        == [4000, 6000, 60000, 35000, 6000, 95000, 2100, 2100, 2100]


@pytest.mark.parametrize("change,why", [
    (lambda q: q["child_care"]["facts"].update(no_household_employee=False), "no_household_employee"),
    (lambda q: q["child_care"]["children"][0].update(dependent="3"), "dependent"),
    (lambda q: q["child_care"]["children"][1].update(dependent="1"), "twice"),
    (lambda q: q["dependents"][0].update(birth_date="2013-01-01"), "under 13"),
    (lambda q: q["child_care"]["earned_income"].update(spouse="1"), "add up"),
    (lambda q: q["child_care"]["children"][0].update(expenses="5000"), "more than the providers"),
    (lambda q: q["child_care"]["providers"][0].update(tin="1"), "tin"),
    (lambda q: q["child_care"].pop("earned_income"), "earned_income"),
])
def test_2026_child_care_it_cannot_figure_is_refused(change, why):
    q = minded()
    change(q)
    with pytest.raises(DiagnosticError, match=why):
        f.compute(q)


def test_child_care_on_a_simple_2025_file_is_refused():
    q = minded()
    del q["tax_year"], q["citizen_or_work_authorized"]
    with pytest.raises(DiagnosticError, match="full 2025 screen"):
        f.compute(q)


@needs_2026
def test_the_2026_copy_prints_form_2441():
    text = pages(f.build_pdf(minded(), templates()))
    assert any("Child and Dependent Care Expenses" in t and "12-3456789" in t for t in text)
    assert any("Nonrefundable Credits" in t and t.count("2100.00") == 2 for t in text)


def test_the_fill_in_form_takes_child_care():
    from taxora import individual_entry
    c = "child_care."
    given = minded()["child_care"]
    typed = {"tax_year": "2026", "filing_status": "mfj", c + "facts_true": "1", c + "earned_income.taxpayer": "60000",
             c + "earned_income.spouse": "35000", **{f"{c}providers.0.{k}": v for k, v in given["providers"][0].items()},
             **{f"{c}children.{n}.{k}": v for n, row in enumerate(given["children"]) for k, v in row.items()}}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    assert individual_entry.build(typed)["child_care"] == given


SAVER_2026 = {"no_contributor_was_a_student_or_born_after_january_1_2009": True, "rollovers_and_employer_contributions_left_out": True,
              "all_distributions_after_2023_entered": True, "distributions_on_a_joint_return_came_in_years_filed_jointly": True}


def saving(wages="38000", **change):
    """Single, 1,000 to an IRA and 1,500 to a 401(k): 2,500 stops at 2,000, and 10% at 38,000 of income is 200."""
    q = wage(wages)
    q["savers_credit"] = {"taxpayer": {"ira": "1000", "deferrals": "1500"}, "distributions": "0", "facts": dict(SAVER_2026), **change}
    return q


def test_the_2026_savers_credit_matches_the_hand_figures():
    """38,000 - 16,100 = 21,900: 1,240 + 12% x (21,925 - 12,400) = 2,383, less 200."""
    assert amounts(saving(), "16", "20", "22") == [2383, 200, 2183]


def test_the_2026_form_8880_page():
    _lines, _credits, _senior, extra = f._compute(saving())
    from taxora import individual_2026 as year
    page = year._form8880(saving(), extra["saver"])
    assert [Decimal(page[1, n]) for n in ("1", "2", "3", "4", "5", "6", "7", "8", "10", "11", "12")] \
        == [1000, 1500, 2500, 0, 2500, 2000, 2000, 38000, 200, 2383, 200]
    assert page[1, "9"] == "1" and not {(1, "w3"), (1, "w9"), (1, "w1")} & set(page)


def test_the_2026_savers_credit_comes_after_child_care():
    q = minded(amounts=("4000", "3500"))
    q["income"] = {"wages": "80000", "medicare_wages": "80000"}
    q["child_care"]["earned_income"] = {"taxpayer": "50000", "spouse": "30000"}
    q["dependents"] = q["dependents"][:1]
    q["child_care"]["children"] = q["child_care"]["children"][:1]
    q["savers_credit"] = {**{who: {"ira": "0", "deferrals": "2000"} for who in ("taxpayer", "spouse")}, "distributions": "0",
                          "facts": dict(SAVER_2026)}
    _lines, _credits, _senior, extra = f._compute(q)
    # 47,800 of taxable income: 2,480 + 12% x (47,825 - 24,800) = 5,243; less 3,000 x 35% of child care.
    assert Decimal(extra["saver"]["line11"]) == 5243 - 1050
    assert Decimal(extra["saver"]["credit"]) == 400 and Decimal(_lines["20"]) == 1450


@pytest.mark.parametrize("change,why", [
    (lambda q: q["savers_credit"]["facts"].update(all_distributions_after_2023_entered=False), "after_2023"),
    (lambda q: q["income"].update(wages="41000", medicare_wages="41000"), "No credit is due"),
    (lambda q: q["savers_credit"].pop("distributions"), "distributions"),
    (lambda q: [q.pop("tax_year"), q.pop("citizen_or_work_authorized"), q["taxpayer"].update(blind=False)], "full 2025 screen"),
])
def test_a_2026_savers_credit_it_cannot_figure_is_refused(change, why):
    q = saving()
    change(q)
    with pytest.raises(DiagnosticError, match=why):
        f.compute(q)


@needs_2026
def test_the_2026_copy_prints_form_8880():
    text = pages(f.build_pdf(saving(), templates()))
    assert any("Retirement Savings Contributions" in t and "2383.00" in t for t in text)
    assert any("Nonrefundable Credits" in t and t.count("200.00") == 2 for t in text)


def test_the_fill_in_form_takes_the_savers_credit():
    from taxora import individual_entry
    s = "savers_credit."
    typed = {"tax_year": "2026", "filing_status": "single", s + "facts_true": "1", s + "taxpayer.ira": "1000",
             s + "taxpayer.deferrals": "1500", s + "distributions": "0"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    assert individual_entry.build(typed)["savers_credit"] == saving()["savers_credit"]


TIPS_2026 = {"ssn_valid_for_work": True, "listed_occupation_and_voluntary_cash_or_charged_tips": True, "amounts_are_in_w2_box_12_code_tp": True,
             "no_form_4137": True}
OVERTIME_2026 = {"ssn_valid_for_work": True, "only_the_premium_the_fair_labor_standards_act_requires": True,
                 "amounts_are_in_w2_box_12_code_tt": True}
VIN = "1HGCM82633A004352"


def extra_deductions(wages="60000", tips="5000", overtime="3000", interest="2000"):
    """Single with tips from two jobs, overtime and a car loan."""
    from taxora.individual_filing_1a import CAR_FACTS
    q = wage(wages)
    if tips:
        q["tips"] = {"employers": [{"name": "Blue Door Cafe", "ein": "12-3456789", "amount": str(int(tips) - 1000)},
                                   {"name": "Harbor Grill", "ein": "98-7654321", "amount": "1000"}], "facts": dict(TIPS_2026)}
    if overtime:
        q["overtime"] = {"employers": [{"name": "Blue Door Cafe", "ein": "12-3456789", "amount": overtime}], "facts": dict(OVERTIME_2026)}
    if interest:
        q["car_loans"] = {"vehicles": [{"vin": VIN, "interest": interest}], "facts": dict.fromkeys(CAR_FACTS, True)}
    q["confirm"]["tips_overtime_or_car_loan_deduction"] = True
    return q


def test_the_2026_tips_overtime_and_car_loan_deductions():
    """60,000 - 16,100 - 10,000 = 33,900, the taxable income of a 50,000 wage."""
    assert amounts(extra_deductions(), "11a", "12e", "13b", "15", "16") == [60000, 16100, 10000, 33900, 3823]


@pytest.mark.parametrize("given, deduction", [
    # 10,500 over 150,000: ten whole thousands take 1,000 from each.
    (dict(wages="160500", interest=None), 6000),
    # 4,300 over 100,000: five thousands, rounded up, take 1,000.
    (dict(wages="104300", tips=None, overtime=None), 1000),
    # The caps: 25,000 of tips, 12,500 of overtime, 10,000 of interest.
    (dict(wages="90000", tips="26000", overtime="13000", interest="11000"), 47500),
])
def test_the_2026_limits_on_the_extra_deductions(given, deduction):
    assert amounts(extra_deductions(**given), "13b") == [deduction]


def test_the_2026_extra_deductions_add_to_the_senior_deduction():
    q = extra_deductions()
    q["taxpayer"]["born_before_1962"] = True
    q["confirm"]["age_65_or_blind"] = True
    assert amounts(q, "13b") == [16000]


def test_the_2026_schedule_1a_pages():
    from taxora import individual_additional_2026 as more
    _lines, _credits, done, _extra = f._compute(extra_deductions(wages="104300"))
    page = more.print_values(done)
    assert [Decimal(page[1, k]) for k in ("1", "3", "4a.iii", "4a.iv", "4a.v", "4b.v", "5", "8", "9", "10", "11", "12", "15")] \
        == [104300, 104300, 4000, 0, 4000, 1000, 5000, 5000, 5000, 104300, 150000, 0, 5000]
    assert (page[1, "4a.name"], page[1, "4b.ein"]) == ("Blue Door Cafe", "98-7654321")
    assert not {(1, "7"), (1, "13"), (1, "14"), (2, "19"), (2, "25")} & set(page)
    assert [Decimal(page[2, k]) for k in ("16a.iii", "17", "20", "21", "24", "27")] == [3000, 3000, 3000, 3000, 0, 3000]
    assert page[3, "28a.vin"] == VIN and page[3, "28a.1.yes"] == page[3, "28a.2.yes"] == "X"
    # 4,300 over 100,000: five times 200 comes off the 2,000 paid.
    assert [Decimal(page[3, k]) for k in ("28a.iii", "29", "30", "33", "34", "35", "36", "44")] == [2000, 2000, 2000, 4300, 5, 1000, 1000, 9000]
    assert not any(key in page for key in ((3, "37"), (3, "43"), (3, "28b.vin")))


@pytest.mark.parametrize("change, why", [
    (lambda q: q["tips"]["facts"].update(no_form_4137=False), "no_form_4137"),
    (lambda q: q["tips"]["employers"][1].update(name="blue door  cafe"), "twice"),
    (lambda q: q["tips"]["employers"][0].update(ein="123"), "ein"),
    (lambda q: q["tips"]["employers"][0].update(amount="0"), "more than zero"),
    (lambda q: q["tips"].update(employers=[]), "one to five"),
    (lambda q: q["overtime"]["employers"][0].update(amount="70000"), "more than the wages"),
    (lambda q: q["car_loans"]["vehicles"][0].update(vin="1HGCM82633A004353"), "vin"),
    (lambda q: q["confirm"].update(tips_overtime_or_car_loan_deduction=False), "tips_overtime"),
])
def test_2026_extra_deductions_it_cannot_take_are_refused(change, why):
    q = extra_deductions()
    change(q)
    with pytest.raises(ValueError, match=why):
        f.compute(q)


def test_a_2026_deduction_that_comes_to_nothing_is_refused():
    with pytest.raises(ValueError, match="No deduction is due for car_loans"):
        f.compute(extra_deductions(wages="140000", tips=None, overtime=None))


def test_a_separate_2026_return_takes_the_car_loan_but_not_tips():
    from taxora import individual_additional_2026 as more
    q = extra_deductions(tips=None, overtime=None)
    q["filing_status"] = "mfs"
    assert Decimal(more.figure(q, Decimal(60000), Decimal(60000), {})["44"]) == 2000
    with pytest.raises(ValueError, match="joint return"):
        more.figure({**extra_deductions(), "filing_status": "mfs"}, Decimal(60000), Decimal(60000), {})


def test_the_2026_extra_deductions_reach_the_copy(tmp_path):
    from io import BytesIO
    from pypdf import PdfReader
    q = extra_deductions()
    text = "\n".join(p.extract_text() for p in PdfReader(BytesIO(f.build_pdf(q, templates(), approval=approve(q)))).pages)
    assert "Harbor Grill" in text and "98-7654321" in text


def test_the_entry_form_takes_the_2026_extra_deductions():
    from taxora import individual_entry
    typed = {"tax_year": "2026", "filing_status": "single", "none_apply": "1", "tips.facts_true": "1", "overtime.facts_true": "1", "car_loans.facts_true": "1",
             "tips.employers.0.name": "Blue Door Cafe", "tips.employers.0.ein": "12-3456789", "tips.employers.0.amount": "4000",
             "tips.employers.1.name": "Harbor Grill", "tips.employers.1.ein": "98-7654321", "tips.employers.1.amount": "1000",
             "overtime.employers.0.name": "Blue Door Cafe", "overtime.employers.0.ein": "12-3456789", "overtime.employers.0.amount": "3000",
             "car_loans.vehicles.0.vin": VIN, "car_loans.vehicles.0.interest": "2000"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    got, want = individual_entry.build(typed), extra_deductions()
    assert [got[k] for k in ("tips", "overtime", "car_loans")] == [want[k] for k in ("tips", "overtime", "car_loans")]
    assert got["confirm"]["tips_overtime_or_car_loan_deduction"] is True


HSA_2026 = {name: True for name in (
    "high_deductible_health_plan", "no_other_disqualifying_coverage_or_medicare", "contributions_made_by_april_15_2027",
    "only_one_filer_has_an_hsa", "no_archer_msa_or_ira_funding_distribution", "no_rollover_or_excess_withdrawn",
    "no_testing_period_failed_in_2026")}


def health(q=None, **change):
    """Single, 55 or older, self-only: 4,000 of their own and 1,000 from the employer, within 4,400 + 1,000."""
    q = to_2026(q or single())
    q["income"] = {"wages": "60000", "medicare_wages": "60000"}
    q["hsa"] = {"owner": "taxpayer", "same_coverage_all_year": True, "coverage": "self", "age_55_by_end_of_2026": True,
                "contributions": "4000", "employer": "1000", "distributions": "700", "medical_expenses": "900", "facts": dict(HSA_2026), **change}
    return q


def both_health(share="3000"):
    q = health(joint(), coverage="family", age_55_by_end_of_2026=False, contributions="3000", distributions="0", medical_expenses="0")
    q["hsa"]["facts"]["only_one_filer_has_an_hsa"] = False
    q["second_hsa"] = {"coverage": "family", "age_55_by_end_of_2026": True, "contributions": "4000", "employer": "0",
                       "distributions": "300", "medical_expenses": "300", "family_limit_share": share}
    return q


def health_pages(q):
    from taxora import individual_2026 as year
    from taxora.individual_filing_savings import hsas
    return [{key: text for (_page, key), text in year._form8889(q, who, done).items()} for who, done in hsas(q)]


def test_the_2026_hsa_deduction_matches_the_hand_figures():
    """56,000 - 16,100 = 39,900: 1,240 + 12% x (39,925 - 12,400) = 4,543."""
    assert amounts(health(), "10", "11a", "15", "16", "23") == [4000, 56000, 39900, 4543, 0]
    [page] = health_pages(health())
    assert [Decimal(page[n]) for n in ("2", "3", "5", "6", "8", "9", "11", "12", "13", "14a", "14c", "15", "16")] \
        == [4000, 5400, 5400, 5400, 5400, 1000, 1000, 4400, 4000, 700, 700, 900, 0]
    assert page["1.self"] == "X" and not {"1.family", "17a", "17b"} & set(page)


def test_2026_hsa_money_spent_on_other_things_is_taxed():
    """62,100 - 4,000 - 16,100 = 42,000: 1,240 + 12% x (42,025 - 12,400) = 4,795. 20% of 2,100 is 420."""
    q = health(distributions="3000", free_of_the_20_percent_tax="0")
    assert amounts(q, "8", "11a", "16", "23", "24") == [2100, 58100, 4795, 420, 5215]
    assert Decimal(health_pages(q)[0]["17b"]) == 420
    q["hsa"]["free_of_the_20_percent_tax"] = "2100"
    assert amounts(q, "8", "23") == [2100, 0] and health_pages(q)[0]["17a"] == "X"


def test_two_spouses_with_hsas_share_the_2026_family_limit():
    """The first may put in 8,750 - 3,000 = 5,750; the second 3,000 + 1,000 = 4,000."""
    one, two = health_pages(both_health())
    assert [Decimal(one[n]) for n in ("3", "6", "8", "13")] == [8750, 5750, 5750, 3000]
    assert [Decimal(two[n]) for n in ("3", "6", "7", "8", "13")] == [8750, 3000, 1000, 4000, 4000]
    assert [one["w_ssn"], two["w_ssn"]] == ["000-00-0001", "000-00-0002"]
    assert amounts(both_health(), "10") == [7000]


@pytest.mark.parametrize("change, why", [
    (lambda q: q["hsa"].update(contributions="4401"), "over the 2026 limit"),
    (lambda q: q["hsa"].update(contributions="4401", excess_left_in_the_account={}), "excess"),
    (lambda q: q["hsa"]["facts"].update(no_testing_period_failed_in_2026=False), "no_testing_period_failed_in_2026"),
    (lambda q: q["hsa"].update(distributions="3000"), "20_percent"),
    (lambda q: [q["hsa"].update(age_55_by_end_of_2026=False, contributions="1"), q["taxpayer"].update(born_before_1962=True),
                q["confirm"].update(age_65_or_blind=True)], "age 65"),
    (lambda q: [q.pop("tax_year"), q.pop("citizen_or_work_authorized")], "full 2025 screen"),
])
def test_a_2026_hsa_it_cannot_figure_is_refused(change, why):
    q = health()
    change(q)
    with pytest.raises(ValueError, match=why):
        f.compute(q)


def test_the_2026_hsa_copy_has_a_form_for_each_spouse_in_order():
    from io import BytesIO
    from pypdf import PdfReader
    text = [p.extract_text() for p in PdfReader(BytesIO(f.build_pdf(both_health(), templates(), approval=approve(both_health())))).pages]
    assert sum("Health Savings Accounts (HSAs)" in t for t in text) == 2


def test_the_entry_form_takes_2026_hsas():
    from taxora import individual_entry
    typed = {"tax_year": "2026", "filing_status": "mfj", "has_hsa": "1", "hsa.owner": "taxpayer", "hsa.coverage": "family",
             "hsa.contributions": "3000", "hsa.employer": "1000", "hsa.distributions": "0", "hsa.medical_expenses": "0", "hsa.facts_true": "1",
             "has_second_hsa": "1", "second_hsa.age_55": "1", "second_hsa.contributions": "4000", "second_hsa.employer": "0",
             "second_hsa.distributions": "300", "second_hsa.medical_expenses": "300", "second_hsa.family_limit_share": "3000"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    got = individual_entry.build(typed)
    assert (got["hsa"], got["second_hsa"]) == (both_health()["hsa"], both_health()["second_hsa"])
    typed = {k: v for k, v in typed.items() if "second" not in k}
    typed |= {"filing_status": "single", "hsa.coverage": "self", "hsa.self_only_months": "5", "hsa.december": "none"}
    got = individual_entry.build(typed)["hsa"]
    assert got["part_year"] == {"self_only_months": 5, "family_months": 0, "december": "none"}
    assert "coverage" not in got and got["same_coverage_all_year"] is False and "hsa" not in individual_entry.build({"hsa.owner": "taxpayer"})


def home_worker(receipts="40000", **change):
    """40,000 less 1,000 of costs and 200 square feet at 5: 38,000."""
    from taxora.individual_home import SIMPLE_FACTS
    q = owner(receipts)
    q["business"]["home_office"] = {"home_square_feet": 1500, "office_square_feet": 200, "months_used": 12,
                                    "gross_income_from_home": receipts, "facts": dict.fromkeys(SIMPLE_FACTS, True), **change}
    return q


def test_a_2026_home_office_by_the_simplified_method():
    from taxora import individual_2026 as year
    _lines, _credits, _senior, extra = f._compute(home_worker())
    c = extra["income"]["schedule_c"]
    assert [Decimal(c[n]) for n in ("line28", "line29", "line31")] == [1000, 39000, 38000]
    page = year._schedule_c(home_worker(), c)
    assert (Decimal(page[1, "30"]), page[1, "30.home_sqft"], page[1, "30.business_sqft"]) == (1000, "1500", "200")


@pytest.mark.parametrize("change, deduction", [
    (dict(office_square_feet=450), 1500),                                 # 300 square feet at most
    (dict(office_square_feet=240, months_used=6), 600),                   # the average of the monthly areas
    (dict(gross_income_from_home="1400"), 400),                           # no more than the income from the home less the costs
])
def test_the_2026_home_office_limits(change, deduction):
    assert Decimal(f._compute(home_worker(**change))[3]["income"]["schedule_c"]["line31"]) == 39000 - deduction


@pytest.mark.parametrize("change, why", [
    (dict(office_square_feet=1501), "larger than the home"),
    (dict(facts={}), "needs these facts true"),
])
def test_a_2026_home_office_it_cannot_figure_is_refused(change, why):
    with pytest.raises(ValueError, match=why):
        f.compute(home_worker(**change))


def test_the_entry_form_takes_a_2026_home_office():
    from taxora import individual_entry
    h = "business.home_office."
    typed = {"tax_year": "2026", "filing_status": "single", "has_business": "1", h + "home_square_feet": "1500", h + "office_square_feet": "200",
             h + "months_used": "12", h + "gross_income_from_home": "40000", h + "facts_true": "1"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    assert individual_entry.build(typed)["business"]["home_office"] == home_worker()["business"]["home_office"]
    assert "home_office" not in individual_entry.build({"has_business": "1"})["business"]


def well_paid(wages="240000", medicare="260000", withheld="4040"):
    """A couple with 260,000 in box 5, one W-2 of it 230,000: 3,770 of Medicare tax and 270 of additional tax were withheld."""
    q = to_2026(joint())
    q["income"] = {"wages": wages, "medicare_wages": medicare}
    q["payments"] = {"w2_withholding": "30000"}
    q["high_income"] = {"medicare_tax_withheld": withheld, "facts": {"no_railroad_pay_form_4137_or_form_8919": True}}
    return q


def test_2026_medicare_wages_over_the_limit_owe_the_additional_tax():
    """207,800 of taxable income: 2,480 + 9,120 + 22% x 107,000 = 35,140. .9% x 10,000 = 90."""
    assert amounts(well_paid(), "15", "16", "23", "24", "25c", "25d") == [207800, 35140, 90, 35230, 270, 30270]


def test_the_2026_form_8959_page():
    from taxora import individual_2026 as year
    extra = f._compute(well_paid())[3]
    page = year._form8959(extra["high"])
    assert [Decimal(page[1, n]) for n in ("1", "4", "5", "6", "7", "12", "19", "20", "21", "22", "24")] \
        == [260000, 260000, 250000, 10000, 90, 90, 4040, 260000, 3770, 270, 270]
    assert not {(1, "2"), (1, "8"), (1, "13"), (1, "23")} & set(page)


def test_a_2026_couple_under_the_limit_needs_no_form_8959():
    q = well_paid("220000", "220000", "3190")
    assert amounts(q, "23", "25c") == [0, 0] and f._compute(q)[3]["high"] is None


def test_the_2026_form_8959_is_in_the_copy():
    from io import BytesIO
    from pypdf import PdfReader
    text = [p.extract_text() for p in PdfReader(BytesIO(f.build_pdf(well_paid(), templates(), approval=approve(well_paid())))).pages]
    assert sum("Additional Medicare Tax" in t and "4040.00" in t for t in text) == 1


@pytest.mark.parametrize("change, why", [
    (lambda q: q.pop("high_income"), "high_income"),
    (lambda q: q["high_income"].update(medicare_tax_withheld="3000"), "1.45%"),
    (lambda q: q["high_income"]["facts"].update(no_railroad_pay_form_4137_or_form_8919=False), "railroad"),
    (lambda q: q["income"].update(wages="250001"), "Form 8960"),
    (lambda q: q["income"].update(wages="90000", medicare_wages="90000"), "Remove"),
])
def test_2026_high_pay_it_cannot_figure_is_refused(change, why):
    q = well_paid()
    change(q)
    with pytest.raises(ValueError, match=why):
        f.compute(q)


def test_the_entry_form_takes_2026_high_pay():
    from taxora import individual_entry
    typed = {"tax_year": "2026", "filing_status": "mfj", "high_income.medicare_tax_withheld": "4040", "high_income.facts_true": "1"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    assert individual_entry.build(typed)["high_income"] == well_paid()["high_income"]


HELP_2026 = {"box_10_leaves_out_amounts_already_in_box_1_wages": True, "no_2025_benefits_used_in_2026": True,
             "no_benefits_from_the_filers_own_business": True, "employer_did_not_provide_the_care_itself": True}


def helped(box_10="5000", incurred="11000", forfeited="0", amounts=("2500", "3500"), **change):
    """11,000 of care, 5,000 of it paid through the employer: 1,000 is left of the 6,000 limit, and 35% of it is 350."""
    q = minded(amounts=amounts, benefits={"w2_box_10": box_10, "forfeited_or_carried_to_2027": forfeited, "plan_maximum": "7500",
                                          "expenses_incurred": incurred, "facts": dict(HELP_2026), **change})
    q["child_care"]["providers"][0]["amount"] = "11000"
    q["child_care"]["facts"]["no_dependent_care_benefits_from_an_employer"] = False
    return q


def test_2026_care_benefits_fill_part_iii_and_lower_the_credit():
    from taxora import individual_care_2026 as care
    done = f._compute(helped())[3]["care"]
    page = care.print_values(helped(), done)
    assert [Decimal(page[2, str(n)]) for n in range(12, 32)] == [
        5000, 0, 0, 5000, 11000, 5000, 60000, 35000, 5000, 7500, 0, 5000, 0, 5000, 0, 6000, 5000, 1000, 6000, 1000]
    assert [Decimal(page[1, n]) for n in ("3", "9a", "11")] == [1000, 350, 350] and page[2, "22.no"] == "X"
    assert amounts(helped(), "20") == [350]


def test_2026_care_benefits_over_the_credit_limit_leave_only_part_iii():
    from taxora import individual_care_2026 as care
    q = helped("7500", "13500")
    page = care.print_values(q, f._compute(q)[3]["care"])
    assert [Decimal(page[2, n]) for n in ("25", "26", "29")] == [7500, 0, -1500]
    assert not {(1, "2.1.first"), (1, "3"), (1, "11"), (2, "30")} & set(page) and page[1, "1c.1"] == "12-3456789"
    assert amounts(q, "1z", "20") == [95000, 0]


@pytest.mark.parametrize("make, why", [
    (lambda: helped("8000", "14000"), "line 1e"),
    (lambda: helped(amounts=("4000", "3500")), "leave out"),
    (lambda: helped("0"), "box 10"),
    (lambda: helped(facts={**HELP_2026, "no_2025_benefits_used_in_2026": False}), "no_2025_benefits_used_in_2026"),
    (lambda: minded(benefits={"w2_box_10": "1"}), "no_dependent_care_benefits"),
])
def test_2026_care_benefits_it_cannot_figure_are_refused(make, why):
    with pytest.raises(ValueError, match=why):
        f.compute(make())


def test_2026_care_benefits_reach_the_copy():
    from io import BytesIO
    from pypdf import PdfReader
    text = [p.extract_text() for p in PdfReader(BytesIO(f.build_pdf(helped(), templates(), approval=approve(helped())))).pages]
    assert sum("Dependent Care Benefits" in t and "11000.00" in t for t in text) == 1


def test_the_entry_form_takes_2026_care_benefits():
    from taxora import individual_entry
    b = "child_care.benefits."
    typed = {"tax_year": "2026", "filing_status": "mfj", "child_care.facts_true": "1", b + "w2_box_10": "5000", b + "forfeited_or_carried_to_2027": "0",
             b + "plan_maximum": "7500", b + "expenses_incurred": "11000", b + "facts_true": "1"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    got = individual_entry.build(typed)["child_care"]
    assert got["benefits"] == helped()["child_care"]["benefits"] and got["facts"] == helped()["child_care"]["facts"]
    assert "benefits" not in individual_entry.build({"tax_year": "2026", "child_care.facts_true": "1"})["child_care"]


def windfall(**more):
    """50,000 of wages, a 1,000 prize, 50 of jury pay, and a 100 penalty on a savings certificate."""
    q = wage()
    q["other_income"] = {"prizes": "1000", "jury_duty_pay": "50", "facts": dict.fromkeys(
        ("taxable_state_refund_figured_with_the_worksheet", "no_unemployment_repaid", "jury_pay_kept"), True), **more}
    q["adjustments"] = {"early_withdrawal_penalty": "100"}
    return q


def test_2026_other_income_and_the_penalty_on_early_withdrawal_of_savings():
    """51,050 - 100 - 16,100 = 34,850: 1,240 + 12% x (34,875 - 12,400) = 3,937."""
    assert amounts(windfall(), "8", "10", "11a", "15", "16") == [1050, 100, 50950, 34850, 3937]


def test_2026_tax_exempt_interest_makes_more_social_security_taxable():
    """Half of 20,000 and a 20,000 pension is 5,000 over 25,000, so 2,500 is taxable; 2,000 more makes it 3,500."""
    q = wage()
    q["income"] = {"pensions": "20000", "pensions_taxable": "20000", "social_security": "20000"}
    q["no_early_withdrawals"] = True
    assert amounts(q, "2a", "6b") == [0, 2500]
    q["tax_exempt"] = {"interest": "2000", "facts": {"none_from_private_activity_bonds": True}}
    q["confirm"]["tax_exempt_interest"] = True
    assert amounts(q, "2a", "6b", "11a") == [2000, 3500, 23500]


def banked(**change):
    q = wage()
    q["direct_deposit"] = {"routing_number": "021000021", "account_number": "12-345678", "account_type": "savings", **change}
    q["identity_pins"] = {"taxpayer": "012345"}
    q["confirm"]["identity_protection_pin"] = True
    return q


def test_a_2026_refund_goes_to_the_bank_and_the_pin_is_printed():
    from taxora import individual_2026 as year
    page = year.header(banked(), [])
    assert (page[2, "w3"], page[2, "w4"], page[2, "w9"]) == ("021000021", "12-345678", "012345")
    assert page[2, "cb16"] == "X" and (2, "cb15") not in page
    assert (2, "cb15") in year.header(banked(account_type="checking"), [])


@pytest.mark.parametrize("make, why", [
    (lambda: windfall(unemployment="5"), "income"),
    (lambda: banked(routing_number="021000022"), "wrong digit"),
    (lambda: {**banked(), "payments": {"w2_withholding": "0"}}, "no refund"),
    (lambda: {**banked(), "identity_pins": {"taxpayer": "12345"}}, "six digits"),
    (lambda: {**wage(), "identity_pins": {"taxpayer": "123456"}}, "identity_protection_pin"),
])
def test_2026_details_it_cannot_take_are_refused(make, why):
    with pytest.raises(ValueError, match=why):
        f.compute(make())


def test_the_entry_form_takes_the_2026_details():
    from taxora import individual_entry
    typed = {"tax_year": "2026", "filing_status": "single", "none_apply": "1", "other_income.prizes": "1000", "other_income.jury_duty_pay": "50",
             "other_income.facts_true": "1", "adjustments.early_withdrawal_penalty": "100", "tax_exempt.interest": "2000", "tax_exempt.facts_true": "1",
             "direct_deposit.routing_number": "021000021", "direct_deposit.account_number": "12-345678", "direct_deposit.account_type": "savings",
             "identity_pins.taxpayer": "012345"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    got = individual_entry.build(typed)
    assert got["other_income"] == windfall()["other_income"] and got["adjustments"] == windfall()["adjustments"]
    assert got["tax_exempt"] == {"interest": "2000", "facts": {"none_from_private_activity_bonds": True}}
    assert (got["direct_deposit"], got["identity_pins"]) == (banked()["direct_deposit"], banked()["identity_pins"])
    assert got["confirm"]["tax_exempt_interest"] is got["confirm"]["identity_protection_pin"] is True
    assert "direct_deposit" not in individual_entry.build({"tax_year": "2026", "direct_deposit.account_type": "checking"})


RENTAL_FACTS = dict.fromkeys((
    "actively_managed_every_property", "rentals_are_the_only_passive_activities_and_there_are_no_passive_credits", "all_amounts_at_risk",
    "no_personal_use", "no_hotel_style_services_or_average_stays_of_seven_days_or_less", "no_car_expenses",
    "nothing_first_depreciated_in_2026_and_no_section_179_or_amortization", "not_a_trade_or_business_for_the_qualified_business_deduction",
    "not_rented_to_the_filers_own_business", "no_rental_property_sold_in_2026"), True)


def house(**change):
    return {"street": "12 Elm St", "city": "Austin", "state": "TX", "zip": "78701", "type": "1", "fair_rental_days": 365, "rents": "18000",
            "9": "1200", "12": "4000", "14": "800", "16": "3000", "18": "5000", **change}


def landlord(wages="60000", *properties, **change):
    """60,000 of wages and a house: 18,000 - 14,000 = 4,000."""
    q = wage(wages, "9000")
    q["rentals"] = {"properties": list(properties) or [house()], "made_1099_payments": False, "facts": dict(RENTAL_FACTS), **change}
    return q


def rental_pages(q):
    from taxora import individual_rental_2026
    return individual_rental_2026.print_values(q, f._compute(q)[3]["rent"])


def test_2026_rent_is_taxed():
    """64,000 - 16,100 = 47,900: 1,240 + 12% x (47,925 - 12,400) = 5,503."""
    assert amounts(landlord(), "8", "11a", "15", "16") == [4000, 64000, 47900, 5503]


def test_the_2026_schedule_e_pages():
    shop = house(type="4", apt="2", rents="9000", **{"13b": "700", "19": "100"})
    form = rental_pages(landlord("60000", house(), shop, other_expense="Pest control", made_1099_payments=True, will_file_1099s=True))
    page = form["1040se"]
    assert set(form) == {"1040se"}
    assert (page[1, "1a.A.street"], page[1, "1a.B.apt"], page[1, "1a.B.city"], page[1, "1a.A.state"], page[1, "1a.A.zip"]) == (
        "12 Elm St", "2", "Austin", "TX", "78701")
    assert (page[1, "1b.A"], page[1, "1b.B"], page[1, "2.B.rental_days"], page[1, "2.B.personal_days"]) == ("1", "4", "365", "0")
    assert (1, "A.yes") in page and (1, "B.yes") in page and page[1, "19.text"] == "Pest control"
    line = lambda *keys: [Decimal(page[1, k]) for k in keys]
    assert line("3", "18", "20", "21") == [18000, 5000, 14000, 4000] and (1, "22") not in page
    assert line("3.B", "13b.B", "19.B", "20.B", "21.B", "22.B") == [9000, 700, 100, 14800, -5800, 5800]
    assert line("23a", "23c", "23d", "23e") == [27000, 8000, 10000, 28800]
    assert [Decimal(page[2, k]) for k in ("24", "25", "26")] == [4000, 5800, -1800]


def limited_landlord():
    """A 26,000 loss and 500 from 2025; 120,000 of other income allows half of 30,000: 105,000 is left."""
    return landlord("120000", house(**{"18": "35000"}, prior_unallowed_loss="500"))


def test_a_2026_rental_loss_is_limited_on_form_8582():
    """105,000 - 16,100 = 88,900: 5,800 + 22% x (88,925 - 50,400) = 14,275.50."""
    assert amounts(limited_landlord(), "8", "11a", "16") == [-15000, 105000, 14276]
    form = rental_pages(limited_landlord())
    got = [Decimal(form["8582"][1, k]) for k in ("1a", "1b", "w3", "1d", "3", "4", "5", "6", "7", "8", "9", "10", "11")]
    assert got == [0, 26000, 500, -26500, -26500, 26500, 150000, 120000, 30000, 15000, 15000, 0, 15000]
    assert Decimal(form["1040se"][1, "22"]) == 15000


def test_2026_income_for_form_8582_leaves_out_social_security_and_half_the_self_employment_tax():
    q = home_worker()
    q["rentals"] = landlord("0", house(**{"18": "10000"}, prior_unallowed_loss="100"))["rentals"]
    q["income"]["social_security"] = "20000"
    done = f._compute(q)[3]
    profit = Decimal(done["income"]["schedule_c"]["line31"])
    assert Decimal(done["rent"]["form8582"]["6"]) == Decimal(q["income"].get("wages", "0")) + profit


@pytest.mark.parametrize("make, why", [
    (lambda: landlord("60000", house(**{"13a": "100"})), "car"),
    (lambda: landlord("60000", house(building_first_rented="2026-07-15")), "2026 Form 4562"),
    (lambda: landlord("60000", house(new_appliances="500")), "2026 Form 4562"),
    (lambda: landlord("60000", house(type="3")), "type"),
    (lambda: landlord("60000", house(city="")), "city"),
    (lambda: landlord("60000", house(state="Texas")), "state"),
    (lambda: landlord("60000", house(**{"19": "5"})), "other_expense"),
    (lambda: landlord("60000", facts={**RENTAL_FACTS, "no_personal_use": False}), "no_personal_use"),
    (lambda: landlord("60000", *[house()] * 4), "three"),
    (lambda: landlord("10000", house(**{"18": "40000"})), "net operating loss"),
    (lambda: landlord("120000", house(rents="150000", **{"18": "120000"})), "alternative minimum tax.*depreciation"),
])
def test_2026_rentals_it_cannot_figure_are_refused(make, why):
    with pytest.raises(ValueError, match=why):
        f.compute(make())


def test_2026_rentals_on_a_separate_return_are_refused():
    q = landlord()
    q["filing_status"] = "mfs"
    q["mfs"] = {"spouse_name": "Pat Sample", "spouse_ssn": "000-00-0002", "spouse_itemizes": False, "lived_apart_all_year": True}
    with pytest.raises(ValueError, match="separate"):
        f.compute(q)


def test_2026_rentals_reach_the_copy_in_order():
    from io import BytesIO
    from pypdf import PdfReader
    q = limited_landlord()
    text = [p.extract_text() for p in PdfReader(BytesIO(f.build_pdf(q, templates(), approval=approve(q)))).pages]
    at = lambda words: next(n for n, t in enumerate(text) if words in t)
    assert at("Additional Income and Adjustments") < at("Supplemental Income and Loss") < at("Passive Activity Loss")
    assert "12 Elm St" in text[at("Supplemental Income and Loss")] and "15000.00" in text[at("Supplemental Income and Loss")]


def test_the_entry_form_takes_2026_rentals():
    from taxora import individual_entry
    p = "rentals.properties.0."
    typed = {"tax_year": "2026", "filing_status": "single", "rentals.facts_true": "1", "rentals.other_expense": "Pest control",
             p + "street": "12 Elm St", p + "city": "Austin", p + "state": "TX", p + "zip": "78701", p + "type": "1", p + "fair_rental_days": "365",
             p + "rents": "18000", p + "9": "1200", p + "12": "4000", p + "14": "800", p + "16": "3000", p + "18": "5000", p + "19": "50"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    got = individual_entry.build(typed)["rentals"]
    assert got == landlord("60000", house(**{"19": "50"}), other_expense="Pest control")["rentals"]
    paid = individual_entry.build({**typed, "rentals.made_1099_payments": "1"})["rentals"]
    assert paid["made_1099_payments"] is True and paid["will_file_1099s"] is False
    assert "rentals" not in individual_entry.build({"tax_year": "2026"})


IRA_FACTS = {"traditional_ira_paid_by_april_15_2027": True, "no_roth_ira_contribution": True}


def ira(amount, covered=False, older=False):
    return {"contribution": amount, "covered_by_plan_at_work": covered, "age_50_by_end_of_2026": older}


def investor(wages="60000", *people, **change):
    """60,000 of wages and the whole 7,500 in an IRA."""
    people = people or (ira("7500"),)
    q = wage(wages)
    if len(people) == 2:
        q = to_2026(joint())
        q["income"] = {"wages": wages, "medicare_wages": wages}
    q["ira_deduction"] = {**dict(zip(("taxpayer", "spouse"), people)), "facts": dict(IRA_FACTS), **change}
    return q


def test_the_2026_ira_deduction():
    """52,500 - 16,100 = 36,400: 1,240 + 12% x (36,425 - 12,400) = 4,123."""
    assert amounts(investor(), "10", "11a", "15", "16") == [7500, 52500, 36400, 4123]
    assert amounts(investor("60000", ira("8600", older=True)), "10") == [8600]


@pytest.mark.parametrize("wages, people, most", [
    ("81000", [ira("7500", True)], 7500),
    ("86000", [ira("3750", True)], 3750),            # half way from 81,000 to 91,000
    ("86010", [ira("3750", True)], 3750),            # 3,757.50 of reduction rounds down to 3,750
    ("86020", [ira("3740", True)], 3740),
    ("90900", [ira("200", True)], 200),              # never less than 200 until it is zero
    ("139000", [ira("3750", True), ira("7500")], 3750),
    ("139000", [ira("4300", True, True), ira("7500")], 4300),
    ("247000", [ira("0", True), ira("3750")], 3750),
])
def test_the_2026_ira_deduction_shrinks_with_a_plan_at_work(wages, people, most):
    q = investor(str(min(int(wages), 150000)), *people)
    more = str(int(wages) - int(q["income"]["wages"]))
    q["income"].update(pensions=more, pensions_taxable=more)
    q["no_early_withdrawals"] = True
    assert f._compute(q)[3]["income"]["ira_deduction"] == -sum(Decimal(p["contribution"]) for p in people)
    who = min((w for w in ("taxpayer", "spouse") if w in q["ira_deduction"]), key=lambda w: Decimal(q["ira_deduction"][w]["contribution"]) != most)
    q["ira_deduction"][who]["contribution"] = str(most + 10)
    with pytest.raises(ValueError, match="8606"):
        f.compute(q)


@pytest.mark.parametrize("make, why", [
    (lambda: investor("60000", ira("7501")), "7,500.00"),
    (lambda: investor("91000", ira("1", True)), "0.00"),
    (lambda: investor("60000", ira("0")), "no contribution"),
    (lambda: investor("60000", ira("100"), ira("100"), taxpayer=ira("x")), "contribution"),
    (lambda: investor("15000", ira("7500"), ira("7500", older=True)), "590-A"),
    (lambda: investor("60000", facts={**IRA_FACTS, "no_roth_ira_contribution": False}), "no_roth_ira_contribution"),
    (lambda: {**investor("5000"), "decline_earned_income_credit": True}, "earned income"),
])
def test_a_2026_ira_deduction_it_cannot_figure_is_refused(make, why):
    with pytest.raises(ValueError, match=why):
        f.compute(make())


def test_a_2026_ira_deduction_counts_rent_and_lowers_taxable_social_security():
    q = investor("80000", ira("7500", True))
    q["rentals"] = landlord()["rentals"]                 # 4,000 more brings it to 84,000
    with pytest.raises(ValueError, match="5,250.00"):
        f.compute(q)
    q = wage("10000", "0")
    q.update(decline_earned_income_credit=True)
    q["income"].update(pensions="10000", pensions_taxable="10000", social_security="20000")
    q["no_early_withdrawals"] = True
    before = amounts(q, "6b")[0]                         # half of 20,000 and 20,000 is 5,000 over 25,000
    q["ira_deduction"] = {"taxpayer": ira("2000"), "facts": dict(IRA_FACTS)}
    assert (before, amounts(q, "6b")[0]) == (2500, 1500)
    q["ira_deduction"]["taxpayer"]["covered_by_plan_at_work"] = True
    with pytest.raises(ValueError, match="590-A"):
        f.compute(q)


def test_the_2026_age_answers_must_agree():
    q = investor()
    q["taxpayer"]["born_before_1962"] = q["confirm"]["age_65_or_blind"] = True
    with pytest.raises(ValueError, match="age_50_by_end_of_2026"):
        f.compute(q)


def test_the_entry_form_takes_a_2026_ira_deduction():
    from taxora import individual_entry
    typed = {"tax_year": "2026", "filing_status": "mfj", "ira_deduction.taxpayer.contribution": "3750", "ira_deduction.taxpayer.covered_by_plan_at_work": "1",
             "ira_deduction.spouse.age_50_by_end_of_2026": "1", "ira_deduction.facts_true": "1"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    got = individual_entry.build(typed)["ira_deduction"]
    assert got == investor("139000", ira("3750", True), ira("0", older=True))["ira_deduction"]
    assert "ira_deduction" not in individual_entry.build({"tax_year": "2026"})


BASIS_FACTS = dict.fromkeys(("figures_cover_every_traditional_sep_and_simple_ira", "earlier_basis_agrees_with_the_last_form_8606",
                             "no_rollover_was_open_at_year_end", "no_returned_or_recharacterized_contribution",
                             "no_disaster_distribution_or_repayment", "contributions_within_the_yearly_limit"), True)
NO_BASIS = dict.fromkeys(("nondeductible", "paid_in_2027", "earlier_basis", "year_end_value", "distributions", "converted",
                          "roth_distributions", "roth_contributions"), "0")


def with_basis(gross="0", taxable="0", q=None, **change):
    q = q or wage("60000", "9000")
    q["income"].update(ira_distributions=gross, ira_taxable=taxable)
    if Decimal(taxable):
        q["no_early_withdrawals"] = True
    q["ira_basis"] = {"taxpayer": {**NO_BASIS, **change}, "facts": dict(BASIS_FACTS)}
    return q


def drawn(taxable="6400"):
    """A fifth of 30,000 is basis, so 1,000 of 5,000 withdrawn and 600 of 3,000 converted is not taxed."""
    return with_basis("8000", taxable, earlier_basis="6000", year_end_value="22000", distributions="5000", converted="3000")


def basis_page(q):
    return f._compute(q)[3]["basis"][0]


def test_the_2026_form_8606_taxes_only_part_of_a_withdrawal():
    page = basis_page(drawn())
    assert [Decimal(page[1, n]) for n in ("2", "3", "5", "9", "11", "12", "13", "14")] == [6000, 6000, 6000, 30000, 600, 1000, 1600, 4400]
    assert (page[1, "10w"], page[1, "10d"]) == ("0", "2000")
    assert [Decimal(page[2, n]) for n in ("15a", "15c", "16", "17", "18")] == [4000, 4000, 3000, 600, 2400]
    assert amounts(drawn(), "4a", "4b", "11a") == [8000, 6400, 66400]


def test_a_2026_contribution_converted_to_a_roth_is_not_taxed_twice():
    q = with_basis("8600", nondeductible="8600", converted="8600")
    page = basis_page(q)
    assert (page[1, "10w"], page[1, "10d"]) == ("1", "000") and Decimal(page[2, "18"]) == 0
    assert amounts(q, "4a", "4b") == [8600, 0]


def test_the_rest_of_a_partly_deductible_2026_contribution_goes_on_form_8606():
    q = with_basis(q=investor("86000", ira("3750", True)), nondeductible="3750")
    assert Decimal(basis_page(q)[1, "14"]) == 3750 and amounts(q, "10", "4a") == [3750, 0]


@pytest.mark.parametrize("make, why", [
    (lambda: drawn("5000"), "6,400.00"),
    (lambda: with_basis(nondeductible="8601"), "8,600"),
    (lambda: with_basis(q=investor("86000", ira("3750", True)), nondeductible="5000"), "8,600"),
    (lambda: with_basis(nondeductible="100", paid_in_2027="200"), "paid_in_2027"),
    (lambda: with_basis(), "nothing"),
    (lambda: with_basis("100", roth_distributions="200", roth_contributions="200"), "gross"),
    (lambda: with_basis("200", roth_distributions="200", roth_contributions="100"), "Part III"),
    (lambda: {**with_basis(nondeductible="100"), "ira_basis": {"taxpayer": NO_BASIS, "facts": {}}}, "no_rollover"),
])
def test_2026_ira_basis_it_cannot_figure_is_refused(make, why):
    with pytest.raises(ValueError, match=why):
        f.compute(make())


def test_the_2026_form_8606_reaches_the_copy_once_for_each_spouse():
    from io import BytesIO
    from pypdf import PdfReader
    q = investor("139000", ira("3750", True), ira("7500"))
    q["ira_basis"] = {"taxpayer": {**NO_BASIS, "nondeductible": "3750"}, "spouse": {**NO_BASIS, "earlier_basis": "0", "nondeductible": "500"},
                      "facts": dict(BASIS_FACTS)}
    text = [p.extract_text() for p in PdfReader(BytesIO(f.build_pdf(q, templates(), approval=approve(q)))).pages]
    forms = [t for t in text if "Nondeductible Contributions to Traditional IRAs and Distributions" in t and "Attach to 2026" in t]
    assert len(forms) == 2 and "Sam Sample" in forms[0] and "Pat Sample" in forms[1]


def test_the_entry_form_takes_2026_ira_basis():
    from taxora import individual_entry
    p = "ira_basis.taxpayer."
    typed = {"tax_year": "2026", "filing_status": "single", "ira_basis.facts_true": "1", p + "earlier_basis": "6000", p + "year_end_value": "22000",
             p + "distributions": "5000", p + "converted": "3000"}
    left = {p + name: "0" for name in ("nondeductible", "paid_in_2027", "roth_distributions", "roth_contributions")}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    assert individual_entry.build({**typed, **left})["ira_basis"] == drawn()["ira_basis"]
    assert individual_entry.build(typed)["ira_basis"]["taxpayer"]["nondeductible"] == ""          # a blank is never taken as zero
    both = individual_entry.build({**typed, "filing_status": "mfj"})["ira_basis"]
    assert both["spouse"] == NO_BASIS
    assert "ira_basis" not in individual_entry.build({"tax_year": "2026"})


EARLY_FACTS = dict.fromkeys(("no_simple_ira_in_its_first_two_years", "no_roth_or_modified_endowment_distribution",
                             "no_disaster_distribution_or_repayment"), True)


def cashed(amount="10000", excepted="0", exception="none", code_1=True, q=None):
    """50,000 of wages and 10,000 of pension money taken out early: 1,000 of additional tax."""
    if q is None:
        q = wage("50000", "9000")
        q["income"].update(pensions="10000", pensions_taxable="10000")
    q.pop("no_early_withdrawals", None)
    q["early_withdrawals"] = {"taxpayer": {"amount": amount, "excepted": excepted, "exception": exception},
                              "code_1_on_every_1099r": code_1, "facts": dict(EARLY_FACTS)}
    return q


def copy_of(q):
    from io import BytesIO
    from pypdf import PdfReader
    return PdfReader(BytesIO(f.build_pdf(q, templates(), approval=approve(q))))


def test_2026_early_withdrawals_owe_the_additional_tax():
    """60,000 - 16,100 = 43,900: 1,240 + 12% x (43,925 - 12,400) = 5,023."""
    assert amounts(cashed(), "16", "23", "24") == [5023, 1000, 6023]
    assert amounts(cashed(excepted="4000", exception="05", code_1=False), "23") == [600]


def test_a_2026_early_withdrawal_with_code_1_needs_no_form_5329():
    text = [p.extract_text() for p in copy_of(cashed()).pages]
    assert not any("Additional Taxes on Qualified Plans" in t for t in text)
    from taxora import individual_early
    assert individual_early.values_2026(f._compute(cashed())[3]["early"]) == []


def test_the_2026_form_5329_page():
    from taxora import individual_early
    done = f._compute(cashed(excepted="4000", exception="05", code_1=False))[3]["early"]
    page, = individual_early.values_2026(done)
    assert {k: page[1, k] for k in ("1", "2", "2.exception", "3", "4")} == {
        "1": "10000.00", "2": "4000.00", "2.exception": "05", "3": "6000.00", "4": "600.00"}
    text = [p.extract_text() for p in copy_of(cashed(excepted="4000", exception="05", code_1=False)).pages]
    assert sum("Additional Taxes on Qualified Plans" in t for t in text) == 1


def test_a_2026_conversion_owes_no_additional_tax():
    assert amounts(cashed("4000", q=drawn()), "23") == [400]
    with pytest.raises(ValueError, match="more than the taxable"):
        f.compute(cashed("4001", q=drawn()))


@pytest.mark.parametrize("make, why", [
    (lambda: {k: v for k, v in drawn().items() if k != "no_early_withdrawals"}, "59"),
    (lambda: {**cashed(), "no_early_withdrawals": True}, "both"),
    (lambda: {**wage(), "no_early_withdrawals": False}, "no_early_withdrawals"),
    (lambda: cashed("10001"), "more than the taxable"),
    (lambda: cashed(excepted="1", exception="07"), "IRA"),
    (lambda: cashed(excepted="1", exception="24"), "exception"),
])
def test_2026_early_withdrawals_it_cannot_figure_are_refused(make, why):
    with pytest.raises(ValueError, match=why):
        f.compute(make())


def test_filers_over_65_are_not_asked_about_early_withdrawals():
    q = wage()
    q["income"].update(pensions="10000", pensions_taxable="10000")
    q["taxpayer"]["born_before_1962"] = q["confirm"]["age_65_or_blind"] = True
    assert amounts(q, "5b") == [10000]


def test_the_entry_form_takes_2026_early_withdrawals():
    from taxora import individual_entry
    typed = {"tax_year": "2026", "filing_status": "single", "early_withdrawals.facts_true": "1", "early_withdrawals.code_1_on_every_1099r": "1",
             "early_withdrawals.taxpayer.amount": "10000"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    assert individual_entry.build(typed)["early_withdrawals"] == cashed()["early_withdrawals"]
    row = lambda **more: individual_entry.build({**typed, **{"early_withdrawals.taxpayer." + k: v for k, v in more.items()}})["early_withdrawals"]["taxpayer"]
    assert row(excepted="0")["exception"] == "none" and row(excepted="5")["exception"] == "" and row(exception="05")["exception"] == "05"
    assert individual_entry.build({"tax_year": "2026", "no_early_withdrawals": "1"})["no_early_withdrawals"] is True


def home_owner(**change):
    """50,000 of profit before a tenth of the home: 300 + 2,050 + 615 of depreciation is 2,965."""
    from taxora.individual_home import FACTS_2026
    q = owner("51000")
    q["business"]["home_expenses"] = {
        "home_square_feet": 1600, "office_square_feet": 160, "first_used": "2025-04-01", "owns_home": True, "gross_income_from_home": "51000",
        "indirect": {"16": "12000", "17": "4000", "18": "1500", "21": "3000"}, "direct": {"20": "300"}, "carryover_operating": "0",
        "carryover_depreciation": "0", "home_basis": "300000", "land_value": "60000", "facts": dict.fromkeys(FACTS_2026, True), **change}
    return q


def test_2026_actual_home_costs_fill_form_8829():
    from taxora import individual_home, individual_2026 as year
    extra = f._compute(home_owner())[3]
    c, sheet = extra["income"]["schedule_c"], individual_home.form_8829_2026(extra["income"]["home"])
    assert [Decimal(c[n]) for n in ("line29", "line31")] == [50000, 47035]
    page = year._schedule_c(home_owner(), c)
    assert Decimal(page[1, "30"]) == 2965 and (1, "30.home_sqft") not in page
    assert [Decimal(sheet[1, n]) for n in ("1", "2", "3", "7", "8", "16.b", "17.b", "18.b", "21.b", "20", "23.b", "23", "24", "26", "27", "30",
                                           "33", "36", "37", "38", "39", "40", "41", "42")] == [
        Decimal(v) for v in "160 1600 10 10 50000 12000 4000 1500 3000 300 20500 300 2050 2350 2350 615 615 2965 300000 60000 240000 24000 2.564 615".split()]


def test_2026_home_costs_over_the_income_carry_to_2027():
    """1,900 of home income less 1,000 leaves 900: operating costs use it, and the rest carries over."""
    from taxora import individual_home
    sheet = individual_home.form_8829_2026(f._compute(home_owner(gross_income_from_home="1900"))[3]["income"]["home"])
    assert [Decimal(sheet[1, n]) for n in ("8", "27", "28", "36", "43", "44")] == [900, 900, 0, 900, 1450, 615]


@pytest.mark.parametrize("change, why", [
    (dict(first_used="2026-02-01"), "first used"),
    (dict(owns_home=False), "renter"),
    (dict(facts={}), "used_through_the_end_of_2026"),
])
def test_2026_home_costs_it_cannot_figure_are_refused(change, why):
    with pytest.raises(ValueError, match=why):
        f.compute(home_owner(**change))


def test_2026_takes_one_home_office_method():
    q = home_owner()
    q["business"]["home_office"] = home_worker()["business"]["home_office"]
    with pytest.raises(ValueError, match="both"):
        f.compute(q)


def test_the_2026_form_8829_reaches_the_copy():
    text = [p.extract_text() for p in copy_of(home_owner()).pages]
    form, = [t for t in text if "Expenses for Business Use of Your Home" in t]
    assert "Sam Sample" in form and "2965" in form


def test_the_entry_form_takes_2026_actual_home_costs():
    from taxora import individual_entry
    h = "business.home_expenses."
    given = home_owner()["business"]["home_expenses"]
    typed = {"tax_year": "2026", "filing_status": "single", "has_business": "1", h + "facts_true": "1", h + "owns_home": "1",
             **{h + k: str(v) for k, v in given.items() if k not in ("facts", "owns_home", "indirect", "direct")},
             **{f"{h}{column}.{line}": v for column in ("indirect", "direct") for line, v in given[column].items()}}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    assert individual_entry.build(typed)["business"]["home_expenses"] == given
    assert "home_expenses" not in individual_entry.build({"has_business": "1"})["business"]


def insured(sep="5000", premiums="6000", receipts="61000"):
    """60,000 of profit, 8,478 of self-employment tax and half of it, 4,239, before a SEP and health insurance."""
    from taxora.individual_business import HEALTH_FACTS, SEP_FACTS
    q = owner(receipts)
    for name, amount, value, facts in (("sep", "contribution", sep, SEP_FACTS), ("health_insurance", "premiums", premiums, HEALTH_FACTS)):
        if value:
            q["business"][name] = {amount: value, "facts": dict.fromkeys(facts, True)}
    return q


def test_a_2026_sep_and_health_insurance_lower_income_and_the_business_deduction():
    from taxora import form1040_print_2026 as review
    lines, _, _, extra = f._compute(insured())
    part2 = review._schedule1(extra["result"], lines)
    assert [Decimal(part2[n]) for n in ("15", "16", "17", "26")] == [Decimal("4238.87"), 5000, 6000, Decimal("15238.87")]
    assert Decimal(lines["11a"]) == 60000 - Decimal("15238.87")
    assert Decimal(extra["qbi"]["line_candidates"]["2"]) == 60000 - Decimal("15238.87")


def test_2026_health_insurance_stops_at_the_business_income_left():
    """9,000 of profit less 635.83 and 1,600 leaves 6,764.17."""
    q = insured("1600", "9000", "10000")
    q["income"] = {"wages": "40000", "medicare_wages": "40000"}
    assert -f._compute(q)[3]["income"]["health"] == Decimal("6764.17")


@pytest.mark.parametrize("make, why", [
    (lambda: insured("11153"), "2026, .11,152.23"),
    (lambda: {**insured(), "ira_deduction": {"taxpayer": ira("100"), "facts": dict(IRA_FACTS)}}, "SEP"),
    (lambda: {**insured("", "6000", "1000"), "decline_earned_income_credit": True}, "net profit"),
])
def test_a_2026_sep_or_health_insurance_it_cannot_figure_is_refused(make, why):
    with pytest.raises(ValueError, match=why):
        f.compute(make())


def test_the_entry_form_takes_a_2026_sep_and_health_insurance():
    from taxora import individual_entry
    b = "business."
    typed = {"tax_year": "2026", "filing_status": "single", "has_business": "1", b + "sep.contribution": "5000", b + "sep.facts_true": "1",
             b + "health_insurance.premiums": "6000", b + "health_insurance.facts_true": "1"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    got = individual_entry.build(typed)["business"]
    assert (got["sep"], got["health_insurance"]) == (insured()["business"]["sep"], insured()["business"]["health_insurance"])
    assert not {"sep", "health_insurance"} & set(individual_entry.build({"has_business": "1"})["business"])


def share(kind="partnership", **change):
    from test_individual_filing import k1
    row = k1(kind, **change)
    return {"distributions": "0", **row} if kind == "s_corporation" else row


def sharing(*rows, q=None, carried="0", **change):
    from test_individual_filing import K1_FACTS
    q = q or wage("60000", "9000")
    q["k1_income"] = {"schedules": list(rows), "facts": dict(K1_FACTS), **({} if "business" in q else {"qbi_loss_from_2025": carried}), **change}
    return q


def shareholder(**change):
    """60,000 of wages and 20,000 from an S corporation the filer works in."""
    return sharing(share("s_corporation", **{"name": "Sample Design Inc", "business_income": "20000", "takes_part": True,
                                             "qualified_business_income": "20000", **change}))


def partner(income="50000", **change):
    """A partner who works in the partnership, and no wages."""
    q = owner()
    del q["business"]
    return sharing(share(business_income=income, takes_part=True, self_employment_earnings=income, qualified_business_income=income, **change),
                   q=q, social_security_wages="0")


def passive_owner():
    return sharing(share(business_income="3000", rental_income="1000", qualified_business_income="2000"),
                   share("trust", name="Sample Family Trust", ein="98-7654321", rental_income="500"))


def paid_shareholder(**change):
    """5,000 paid out of 10,000 of stock basis and 20,000 of income, with 300 of nondeductible expenses."""
    from test_individual_filing import s_corporation
    return sharing(s_corporation(**change))


def test_a_2026_s_corporation_distribution_prints_form_7203():
    from taxora import individual_k1
    assert amounts(paid_shareholder(), "8", "16") == amounts(shareholder(), "8", "16")
    assert share_pages(paid_shareholder())[2, "28.A.basis"] == "X"
    sheet = individual_k1.form_7203(paid_shareholder(), f._compute(paid_shareholder())[3]["income"]["k1_share"])[0]
    assert [Decimal(sheet[1, n]) for n in ("1", "3a", "5", "6", "7", "8a", "10", "15")] == [10000, 20000, 30000, 5000, 25000, 300, 24700, 24700]
    assert any("Debt Basis Limitations" in p.extract_text() for p in copy_of(paid_shareholder()).pages)


def share_pages(q):
    from taxora import individual_k1_2026
    extra = f._compute(q)[3]
    return individual_k1_2026.schedule_e(extra["income"]["k1_share"], extra["income"]["rental"])


def test_2026_s_corporation_income_is_taxed():
    """80,000 - 16,100 - 20% of 20,000 is 59,900: 5,800 + 22% x (59,925 - 50,400) = 7,895.50."""
    assert amounts(shareholder(), "8", "11a", "13a", "15", "16", "23") == [20000, 80000, 4000, 59900, 7896, 0]
    page = share_pages(shareholder())
    assert [page[2, f"28.A.{n}"] for n in ("name", "kind", "ein")] == ["Sample Design Inc", "S", "12-3456789"]
    assert [Decimal(page[box]) for box in ((2, "28.A.k"), (2, "29a.h"), (2, "29a.k"), (2, "30"), (2, "32"), (3, "41"))] == [20000, 0, 20000, 20000, 20000, 20000]
    assert page[2, "27.no"] == "X" and (2, "28.A.h") not in page and (2, "35") not in page and (2, "28.A.basis") not in page


def test_2026_passive_partnership_and_trust_income():
    assert amounts(passive_owner(), "8", "13a") == [4500, 400]
    page = share_pages(passive_owner())
    assert [Decimal(page[box]) for box in ((2, "28.A.h"), (2, "29a.h"), (2, "32"), (2, "33.A.d"), (2, "34a.d"), (2, "35"), (2, "37"), (3, "41"))] == \
        [4000, 4000, 4000, 500, 500, 500, 500, 4500]


def test_a_2026_partner_owes_the_same_tax_as_a_sole_proprietor():
    shared, own = f.compute(partner()), f.compute(owner("51000"))
    assert {n: Decimal(shared[n]) for n in own} == {n: Decimal(own[n]) for n in own}
    assert Decimal(shared["23"]) > 7000


def test_2026_partnership_earnings_count_as_earned_income():
    """The IRA deduction, the child care credit and the earned income credit question."""
    def parent(q):
        q["ira_deduction"] = {"taxpayer": ira("7500"), "facts": dict(IRA_FACTS)}
        return amounts(q, "10", "16")
    assert parent(partner()) == parent(owner("51000"))
    with pytest.raises(DiagnosticError, match="earned income credit"):
        f.compute(partner("9000"))


def test_the_2026_minimum_deduction_needs_income_from_a_business_the_owner_works_in():
    """20% of 1,000 is 200, and the minimum is 400 for an owner who takes part."""
    small = lambda **change: sharing(share(**{"business_income": "1000", "qualified_business_income": "1000", **change}))
    assert amounts(small(), "13a") == [200]
    assert amounts(small(takes_part=True), "13a") == [400]
    assert amounts(sharing(share(business_income="5000", takes_part=True, qualified_business_income="5000"), carried="2000"), "13a") == [600]


def test_2026_schedule_k1_income_sits_beside_rentals_and_a_business():
    q = sharing(share(business_income="20000", takes_part=True, qualified_business_income="20000"), q=landlord())
    assert amounts(q, "8") == [24000] and Decimal(share_pages(q)[3, "41"]) == 24000
    q = sharing(share(business_income="20000", takes_part=True, qualified_business_income="20000"), q=owner("51000"))
    from taxora import individual_2026 as year
    extra = f._compute(q)[3]
    page = year._form8995(q, extra["qbi"], "Sam Sample", extra["income"]["k1_share"], income=extra["income"])
    assert [Decimal(page[1, n]) for n in ("w5", "w8", "2")] == [Decimal("46467.61"), 20000, Decimal("66467.61")]
    assert page[1, "w6"] == "Sample Partners LP"


@pytest.mark.parametrize("make, word", [
    (lambda: shareholder(distributions="5000"), "Form 7203"),
    (lambda: paid_shareholder(distributions="30001"), "capital gain"),
    (lambda: paid_shareholder(capital_gains="50"), "capital_gains"),
    (lambda: shareholder(business_income="-5"), "business_income"),
    (lambda: sharing(share(business_income="5"), q=landlord()), "Form 8582"),
    (lambda: sharing(share(business_income="900", rental_income="500", takes_part=True, qualified_business_income="1400")), "minimum"),
    (lambda: sharing(share(business_income="5"), carried="5"), "Form 8995"),
    (lambda: sharing(share(business_income="5"), carried=""), "qbi_loss_from_2025"),
    (lambda: {**shareholder(), "k1_income": {**shareholder()["k1_income"], "qbi_loss_from_2025": None}}, "qbi_loss_from_2025"),
    (lambda: sharing(share(business_income="5"), q=owner("51000"), qbi_loss_from_2025="0"), "qbi_loss_from_2025"),
    (lambda: shareholder(amt_adjustment="900000"), "alternative minimum tax"),
])
def test_2026_schedule_k1_income_it_cannot_take(make, word):
    with pytest.raises(DiagnosticError, match=word):
        f.compute(make())


def test_the_2026_copy_prints_schedule_k1_income():
    text = "\n".join(p.extract_text() for p in copy_of(passive_owner()).pages)
    assert "Sample Partners LP" in text and "Sample Family Trust" in text
    text = "\n".join(p.extract_text() for p in copy_of(partner()).pages)
    assert "Self-Employment Tax" in text and "46,467.61" in text.replace("46467.61", "46,467.61")


def test_the_entry_form_takes_2026_schedule_k1_income():
    from taxora import individual_entry
    want = sharing(share(business_income="3000", takes_part=True, self_employment_earnings="3000"),
                   share("s_corporation", name="Sample Design Inc", owner="taxpayer", business_income="20000"), carried="100",
                   social_security_wages="60000")["k1_income"]
    typed = {"tax_year": "2026", "filing_status": "single", "k1_income.facts_true": "1", "k1_income.qbi_loss_from_2025": "100",
             "k1_income.social_security_wages": "60000"}
    for n, row in enumerate(want["schedules"]):
        typed.update({f"k1_income.schedules.{n}.{key}": ("1" if value is True else value) for key, value in row.items() if value is not False})
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    assert individual_entry.build(typed)["k1_income"] == want
    del typed["k1_income.schedules.1.distributions"], typed["k1_income.qbi_loss_from_2025"]
    blank = individual_entry.build(typed)["k1_income"]
    assert blank["schedules"][1]["distributions"] == "" and "qbi_loss_from_2025" not in blank
    assert "k1_income" not in individual_entry.build({"tax_year": "2026"})
    row = paid_shareholder()["k1_income"]["schedules"][0]
    typed = {f"k1_income.schedules.0.{key}": ("1" if value is True else value) for key, value in row.items()}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    assert individual_entry.build(typed)["k1_income"]["schedules"] == [row]
    del typed["k1_income.schedules.0.beginning_basis"]
    assert individual_entry.build(typed)["k1_income"]["schedules"][0]["beginning_basis"] == ""


def test_a_blank_amount_on_a_2026_schedule_k1_is_not_zero():
    with pytest.raises(DiagnosticError, match="distributions"):
        f.compute(shareholder(distributions=""))
    with pytest.raises(DiagnosticError, match="amt_adjustment"):
        f.compute(shareholder(amt_adjustment=""))


def dividends(amount="1000", wages="60000", **income):
    q = wage(wages)
    q["income"].update(dividends=amount, **income)
    return q


def test_2026_section_199a_dividends_lower_tax():
    """20% of 1,000, without a business. The $400 minimum is only for a business the owner works in."""
    q = dividends(section_199a_dividends="1000", reit_ptp_loss_from_2025="0")
    assert amounts(q, "13a", "15") == [200, 44700]
    from taxora import individual_2026 as year
    page = year._form8995(q, f._compute(q)[3]["qbi"], "Sam Sample", income=f._compute(q)[3]["income"])
    assert [Decimal(page[1, n]) for n in ("6", "8", "9", "10", "17")] == [1000, 1000, 200, 200, 200] and (1, "w3") not in page
    assert any("Qualified Business Income Deduction" in p.extract_text() for p in copy_of(q).pages)
    both = owner("51000")
    both["income"].update(dividends="1000", section_199a_dividends="1000", reit_ptp_loss_from_2025="0")
    assert Decimal(f._compute(both)[3]["qbi"]["line_candidates"]["9"]) == 200
    q["income"]["reit_ptp_loss_from_2025"] = "400"
    assert amounts(q, "13a") == [120]


def test_a_small_2026_foreign_tax_credit():
    from taxora.individual_other_income import FOREIGN_TAX_FACTS
    def taxed(paid, **change):
        q = dividends(**change)
        q["foreign_tax"] = {"tax_paid": paid, "facts": dict.fromkeys(FOREIGN_TAX_FACTS, True)}
        return q
    assert amounts(taxed("250"), "20") == [250]
    assert "Foreign tax credit" in "".join(p.extract_text() for p in copy_of(taxed("250")).pages)
    with pytest.raises(DiagnosticError, match="Form 1116"):
        f.compute(taxed("301"))
    q = taxed("250", wages="17000")                          # 1,900 of taxable income owes 190 or so, all of it taken by the credit
    q["decline_earned_income_credit"] = True
    got = f.compute(q)
    assert Decimal(got["20"]) == Decimal(got["16"]) > 0 and Decimal(got["22"]) == 0


def test_a_capital_loss_carried_into_2026():
    def sold(**income):
        return dividends("0", **income)
    gain = dict(long_term_proceeds="8000", long_term_cost="3000")
    assert amounts(sold(**gain, long_term_loss_carryover="2000"), "7a") == [3000]
    assert amounts(sold(short_term_loss_carryover="10000"), "7a") == [-3000]
    assert amounts(sold(**gain, short_term_loss_carryover="10000"), "7a") == [-3000]
    extra = f._compute(sold(**gain, long_term_loss_carryover="2000"))[3]
    assert Decimal(extra["schedule_d"]["lines"]["14"]) == -2000
    text = "".join(p.extract_text() for p in copy_of(sold(**gain, long_term_loss_carryover="2000")).pages)
    assert "2000.00" in text and "3000.00" in text


def test_2026_schedule_k1_capital_gains_go_on_schedule_d():
    q = shareholder(amt_adjustment="0")
    q["income"].update(k1_short_term_gains="200", k1_long_term_gains="1500")
    assert amounts(q, "7a") == [1700]
    lines = f._compute(q)[3]["schedule_d"]["lines"]
    assert [Decimal(lines[n]) for n in ("5", "12")] == [200, 1500]
    paid = paid_shareholder(capital_gains="1500")
    paid["income"].update(k1_long_term_gains="1500")
    assert amounts(paid, "7a") == [1500]


@pytest.mark.parametrize("income, word", [
    (dict(section_199a_dividends="600", qualified_dividends="500"), "section_199a_dividends"),
    (dict(k1_long_term_gains="5"), "k1_income"),
    (dict(section_199a_dividends="600"), "reit_ptp_loss_from_2025"),
    (dict(reit_ptp_loss_from_2025="600"), "reit_ptp_loss_from_2025"),
])
def test_2026_dividend_and_gain_entries_it_cannot_take(income, word):
    with pytest.raises(DiagnosticError, match=word):
        f.compute(dividends(**income))


def test_the_entry_form_takes_the_2026_dividend_and_loss_entries():
    from taxora import individual_entry
    from taxora.individual_other_income import FOREIGN_TAX_FACTS
    typed = {"tax_year": "2026", "filing_status": "single", "income.section_199a_dividends": "10", "income.reit_ptp_loss_from_2025": "5", "income.short_term_loss_carryover": "20",
             "income.long_term_loss_carryover": "30", "income.k1_short_term_gains": "40", "income.k1_long_term_gains": "50",
             "foreign_tax.tax_paid": "60", "foreign_tax.facts_true": "1"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    got = individual_entry.build(typed)
    assert got["foreign_tax"] == {"tax_paid": "60", "facts": dict.fromkeys(FOREIGN_TAX_FACTS, True)}
    assert got["income"]["long_term_loss_carryover"] == "30"


def mover(**change):
    """A retired filer of 72: 12,000 moved to another IRA, 5,000 given to charity, 20,000 of pension moved, 3,000 of premiums."""
    from test_individual_filing import GIFT_FACTS, OFFICER_FACTS, ROLLOVER_FACTS
    q = wage("30000")
    q["taxpayer"]["born_before_1962"] = q["confirm"]["age_65_or_blind"] = True
    q["income"].update(ira_distributions="27000", ira_taxable="10000", pensions="63000", pensions_taxable="40000")
    q.update(rollovers={"ira": "12000", "pension": "20000", "facts": dict(ROLLOVER_FACTS)},
             charitable_ira_gifts={"taxpayer": "5000", "facts": dict(GIFT_FACTS)},
             public_safety_premiums={"amount": "3000", "facts": dict(OFFICER_FACTS)})
    q.update(change)
    return q


def first_page(q):
    from taxora import individual_2026 as year
    lines, _, _, extra = f._compute(q)
    return year.header(q, [], lines, untaxed=extra["untaxed"])


def test_2026_money_moved_or_given_checks_its_boxes():
    assert amounts(mover(), "4a", "4b", "5a", "5b", "11a") == [27000, 10000, 63000, 40000, 80000]
    page = first_page(mover())
    assert {(1, "cb48"), (1, "cb49"), (1, "cb51"), (1, "cb52")} <= set(page) and not {(1, "cb50"), (1, "cb53")} & set(page)
    assert not {(1, "cb48"), (1, "cb49")} & set(first_page(wage()))


def test_a_2026_form_8606_leaves_out_a_rollover():
    from test_individual_filing import ROLLOVER_FACTS
    q = drawn()
    q["income"]["ira_distributions"] = "12000"
    q["rollovers"] = {"ira": "4000", "pension": "0", "facts": dict(ROLLOVER_FACTS)}
    assert amounts(q, "4a", "4b") == [12000, 6400]


@pytest.mark.parametrize("change, word", [
    ({"charitable_ira_gifts": {"taxpayer": "111001"}}, "111,000"),
    ({"rollovers": {"ira": "12001", "pension": "0"}}, "IRA total"),
    ({"public_safety_premiums": {"amount": "3001"}}, "3,000"),
])
def test_2026_money_moved_it_cannot_check(change, word):
    q = mover()
    for name, amounts_given in change.items():
        q[name].update(amounts_given)
    with pytest.raises(DiagnosticError, match=word):
        f.compute(q)
    young = mover()
    young["taxpayer"].pop("born_before_1962")
    young["confirm"]["age_65_or_blind"], young["no_early_withdrawals"] = False, True
    with pytest.raises(DiagnosticError, match="70 1/2"):
        f.compute(young)


def test_a_2026_foreign_account_fills_schedule_b():
    from test_individual_filing import account_holder
    text = "".join(p.extract_text() for p in copy_of(account_holder(wage())).pages)
    assert "Canada, France" in text
    from taxora import individual_schedules
    page = f._schedule_b(account_holder(wage(), False, ""), [], [])
    assert {(1, "cb1"), (1, "cb4"), (1, "cb6")} <= set(page) and not {(1, "cb2"), (1, "cb3")} & set(page)
    q = wage()
    q["confirm"]["foreign_accounts"] = True
    with pytest.raises(DiagnosticError, match="foreign_accounts"):
        f.compute(q)
    del q["confirm"]
    bad = account_holder(wage())
    bad["foreign_accounts"]["facts"] = {}
    with pytest.raises(DiagnosticError, match="foreign_accounts"):
        f.compute(bad)


def test_the_entry_form_takes_2026_rollovers_and_foreign_accounts():
    from taxora import individual_entry
    from test_individual_filing import account_holder
    typed = {"tax_year": "2026", "filing_status": "single", "none_apply": "1", "rollovers.ira": "12000", "rollovers.pension": "20000", "rollovers.facts_true": "1",
             "charitable_ira_gifts.taxpayer": "5000", "charitable_ira_gifts.facts_true": "1", "public_safety_premiums.amount": "3000",
             "public_safety_premiums.facts_true": "1", "foreign_accounts.have": "1", "foreign_accounts.fbar_required": "1",
             "foreign_accounts.countries": "Canada, France", "foreign_accounts.facts_true": "1"}
    assert set(typed) <= {name for _title, fields in individual_entry.SECTIONS for name, *_ in fields}
    got = individual_entry.build(typed)
    for name in ("rollovers", "charitable_ira_gifts", "public_safety_premiums"):
        assert got[name] == mover()[name]
    assert got["foreign_accounts"] == account_holder(wage())["foreign_accounts"] and got["confirm"]["foreign_accounts"] is True
    assert "foreign_accounts" not in individual_entry.build({"tax_year": "2026", "none_apply": "1"})


def survivor(**change):
    from taxora.individual_status import SURVIVOR_FACTS_2026
    q = with_dependents(single(), child(1, born="2018-05-01"), wages="90000", withheld="9000")
    q.update(filing_status="qss", surviving_spouse=dict.fromkeys(SURVIVOR_FACTS_2026, True), **change)
    return to_2026(q)


def test_a_2026_surviving_spouse_uses_the_joint_figures():
    # 90,000 less 32,200 is 57,800. The joint tax on the 57,800 to 57,850 row: 2,480 + 12% of (57,825 - 24,800) = 6,443.
    assert amounts(survivor(), "12e", "15", "16", "19") == [32200, 57800, 6443, 2200]
    old = survivor()
    old["taxpayer"]["born_before_1962"] = old["confirm"]["age_65_or_blind"] = True
    assert amounts(old, "12e") == [33850]                 # 1,650, not the 2,050 of an unmarried filer


def test_a_2026_surviving_spouse_deducts_an_ira_contribution_up_to_the_joint_limit():
    from taxora.individual_ira_2026 import AGE_50, FACTS
    q = survivor(ira_deduction={"taxpayer": {"contribution": "7500", "covered_by_plan_at_work": True, AGE_50: False},
                                "facts": dict.fromkeys(FACTS, True)})
    assert amounts(q, "10") == [7500]                     # a single filer's would have ended at 91,000


def test_a_2026_surviving_spouse_needs_the_facts_and_a_child_at_home():
    from test_individual_dependents import child as kid
    bad = survivor()
    bad["surviving_spouse"]["paid_over_half_of_home_costs"] = False
    gone, foster, none, stray, old = (survivor() for _ in range(5))
    gone["dependents"][0].update(lived_with_you_over_half_year=False, lived_in_us=False)
    foster["dependents"] = [kid(1, relationship="Foster child")]
    del none["surviving_spouse"]
    stray["filing_status"] = "single"
    for q, word in ((bad, "paid_over_half"), (gone, "child"), (foster, "child"), (none, "surviving_spouse"), (stray, "surviving_spouse")):
        with pytest.raises(DiagnosticError, match=word):
            f.compute(q)
    del old["tax_year"], old["citizen_or_work_authorized"], old["surviving_spouse"]
    with pytest.raises(DiagnosticError, match="filing_status"):
        f.compute(old)


def released(**change):
    return {"first": "Kim", "last": "Sample", "ssn": "000-00-0177", "relationship": "Daughter", "birth_date": "2015-03-02",
            "unmarried": True, "lived_with_you_in_us_over_half_of_2026": True, "form_8332_signed_for_2026": True, "student": False,
            "disabled": False, "ssn_valid_for_work": True, "months_lived_with_you": 9, **change}


def releasing(**change):
    q = wage("70000")
    q.update(filing_status="hoh", paid_over_half_cost_of_home=True, released_children=[released(**change)])
    return q


def test_a_2026_child_the_other_parent_claims_still_gives_head_of_household():
    assert amounts(releasing(), "12e", "19") == [24150, 0]
    low = releasing()
    low["income"].update(wages="40000", medicare_wages="40000")     # over the limit without a child, under it with one
    with pytest.raises(DiagnosticError, match="earned income credit"):
        f.compute(low)


@pytest.mark.parametrize("change, word", [({"form_8332_signed_for_2026": False}, "8332"), ({"months_lived_with_you": 5}, "months"),
                                          ({"birth_date": "2001-01-01"}, "under 19"), ({"ssn": "000-00-0001"}, "same")])
def test_2026_released_children_it_cannot_take(change, word):
    with pytest.raises(DiagnosticError, match=word):
        f.compute(releasing(**change))


def test_a_2026_child_released_to_the_filer_gets_the_child_credit():
    q = to_2026(with_dependents(single(), child(1, born="2018-05-01", lived_with_you_over_half_year=False, lived_in_us=False), wages="60000"))
    assert amounts(q, "19") == [500]
    q["dependents"][0]["form_8332"] = True
    assert amounts(q, "19") == [2200]
    q["dependents"][0].update(lived_with_you_over_half_year=True)
    with pytest.raises(DiagnosticError, match="form_8332"):
        f.compute(q)


def test_the_2025_home_energy_credit_carries_into_2026():
    q = wage()                                             # 50,000 of wages, tax 3,823
    q["energy_credit_from_2025"] = "1500"
    assert amounts(q, "20", "22") == [1500, 2323]
    q["energy_credit_from_2025"] = "5000"
    assert amounts(q, "20", "22") == [3823, 0]
    q["energy_credit_from_2025"] = "0"
    with pytest.raises(DiagnosticError, match="energy_credit_from_2025"):
        f.compute(q)


def test_2026_home_energy_credit_comes_after_the_child_credit():
    q = family()
    tax = amounts(q, "18")[0]
    q["energy_credit_from_2025"] = str(tax - 2200)
    assert amounts(q, "19", "20", "22") == [2200, tax - 2200, 0]
    q["energy_credit_from_2025"] = str(tax - 2199)         # the order then matters, and the 2026 worksheet isn't out
    with pytest.raises(DiagnosticError, match="worksheet"):
        f.compute(q)


@needs_2026
def test_the_2026_copy_prints_these_statuses_and_form_5695():
    q = survivor()
    q["energy_credit_from_2025"] = "1000"
    text = "".join(p.extract_text() for p in copy_of(q).pages)
    assert "Form 5695 (2026)" in text and "1,000" in text
    assert first_page(q)[1, "cb12"] == "X" and (1, "w29") not in first_page(q)
    assert first_page(releasing())[1, "w29"] == "Kim Sample"


def test_the_entry_form_takes_2026_survivors_released_children_and_energy():
    from taxora import individual_entry as e
    from test_individual_entry import SINGLE
    base = dict(SINGLE, **{"tax_year": "2026", "taxpayer_citizen": "yes", "income.wages": "90000", "income.medicare_wages": "90000"})
    kid = {"first": "Kid", "last": "Sample", "ssn": "000-00-0101", "relationship": "Daughter", "birth_date": "2018-05-01",
           "lived_with_you_over_half_year": "1", "lived_in_us": "1", "us_citizen_or_resident": "1", "meets_dependent_tests": "1"}
    q = e.build({**base, "filing_status": "qss", "surviving_spouse.facts_true": "1", "energy_credit_from_2025": "800",
                 **{f"dependents.0.{k}": v for k, v in kid.items()}})
    assert amounts(q, "12e", "19", "20") == [32200, 2200, 800]
    row = {"first": "Kim", "last": "Sample", "ssn": "000-00-0177", "relationship": "Daughter", "birth_date": "2015-03-02",
           "months_lived_with_you": "9", "ssn_valid_for_work": "1", "facts_true": "1"}
    q = e.build({**base, "filing_status": "hoh", "paid_over_half_cost_of_home": "1", **{f"released_children.0.{k}": v for k, v in row.items()}})
    assert amounts(q, "12e") == [24150]


@needs_2026
def test_a_2026_form_with_a_nine_digit_box_keeps_the_whole_ssn():
    q = wage()
    q["energy_credit_from_2025"] = "1000"
    text = "".join(copy_of(q).pages[-1].extract_text().split())
    assert "Form56952026" in text and "000000001" in text


@needs_2026
def test_text_too_long_for_its_box_is_refused_not_cut():
    from taxora import pdf_fill, print_2026
    with pytest.raises(Exception, match="holds 9 characters"):
        pdf_fill.fill_form("5695", 2026, templates() / print_2026.PRINT_FORMS_2026["5695"], {(1, "w_ssn"): "000-00-0001234"})


def second(receipts="12000", **change):
    return {"who": "taxpayer", "description": "Photography", "code": "541920", "gross_receipts": receipts, "expenses": {"22": "1000"},
            "materially_participated": True, "made_1099_payments": False, **change}


def two_trades(**change):
    return {**owner(), "second_business": second(**change)}


def working_couple(wages="30000"):
    """One business each: 39,000 and 11,000."""
    q = to_2026(joint())
    q["income"] = {"wages": wages, "medicare_wages": wages}
    q["payments"] = {"w2_withholding": "3000"}
    q["business"] = {**owner()["business"], "social_security_wages": "0"}
    q["second_business"] = second(who="spouse", social_security_wages=wages)
    return q


def test_two_2026_businesses_of_one_owner_owe_what_one_of_their_size_would():
    lines = ("8", "10", "11a", "13a", "15", "16", "23", "34", "37")
    assert amounts(two_trades(), *lines) == amounts(owner("51000"), *lines)


def test_each_2026_spouse_with_a_business_files_a_schedule_se():
    q = working_couple()
    # 39,000 x 0.9235 = 36,016.50: 4,466.05 at 12.4% and 1,044.48 at 2.9% is 5,510.53. 11,000 gives 1,259.65 and 294.60, 1,554.25.
    # Half of each, rounded up, is 2,755.27 and 777.13.
    assert amounts(q, "8", "10", "23") == [50000, Decimal("3532.40"), Decimal("7064.78")]
    text = [p.extract_text() for p in copy_of(q).pages]
    sheets = [t for t in text if "SCHEDULE SE" in t]
    assert len([t for t in text if "SCHEDULE C" in t]) == 2 and len(sheets) == 2
    assert "5510.53" in sheets[0] and "1554.25" in sheets[1] and "30000.00" in sheets[1] and "30000.00" not in sheets[0]


def test_a_2026_second_business_can_lose_money():
    q = two_trades(receipts="0", loss_all_at_risk=True)
    lines = ("8", "11a", "23")
    assert amounts(q, *lines) == amounts(owner("39000"), *lines)


def test_form_8995_lists_both_2026_businesses():
    from taxora import individual_2026 as year
    _, _, _, extra = f._compute(two_trades())
    page = year._form8995(two_trades(), extra["qbi"], "Sam Sample", income=extra["income"])
    assert page[1, "w6"] == "Photography" and Decimal(page[1, "w5"]) + Decimal(page[1, "w8"]) == Decimal(page[1, "2"])


@pytest.mark.parametrize("make, word", [
    (lambda: {**wage(), "second_business": second()}, "without a business"),
    (lambda: two_trades(home_office={}), "second business.*home_office"),
    (lambda: two_trades(qbi_loss_from_2025="5"), "second business.*qbi_loss"),
    (lambda: two_trades(receipts="0"), "second business.*loss_all_at_risk"),
    (lambda: {**working_couple(), "business": owner()["business"]}, "social_security_wages"),
    (lambda: {**working_couple(), "second_business": second(who="spouse", social_security_wages="30001")}, "medicare_wages"),
    (lambda: {**two_trades(), "business": {**insured()["business"]}}, "two businesses"),
])
def test_2026_second_businesses_it_cannot_take(make, word):
    with pytest.raises(DiagnosticError, match=word):
        f.compute(make())


def test_a_2026_business_beside_wages_over_the_social_security_base():
    # Base 184,500 less wages of 180,000 leaves 4,500 at 12.4% = 558; 36,016.50 x 2.9% = 1,044.48.
    q = owner(wages="180000")
    with pytest.raises(DiagnosticError, match="social_security_wages"):
        f.compute(q)
    q = owner("21000", wages="170000")                       # 20,000 of profit, 18,470 of net earnings
    q["business"]["social_security_wages"] = "170000"
    # 14,500 x 12.4% = 1,798; 18,470 x 2.9% = 535.63.
    assert amounts(q, "23") == [Decimal("2333.63")]


def test_the_entry_form_takes_a_second_2026_business():
    from taxora import individual_entry as e
    from test_individual_entry import SINGLE
    typed = {**SINGLE, "tax_year": "2026", "taxpayer_citizen": "yes"}
    for name in ("income.wages", "income.medicare_wages", "payments.w2_withholding"):
        del typed[name]
    for entry, b in (("business", owner()["business"]), ("second_business", second())):
        typed.update({f"has_{entry}": "1", f"{entry}.who": "taxpayer", f"{entry}.materially_participated": "1", f"{entry}.no_1099_payments": "1",
                      **{f"{entry}.{k}": b[k] for k in ("description", "code", "gross_receipts")},
                      **{f"{entry}.expenses.{k}": v for k, v in b["expenses"].items()}})
    typed["business.qbi_loss_from_2025"] = "0"
    assert set(typed) <= {name for _title, fields in e.SECTIONS for name, *_ in fields}
    q = e.build(typed)
    assert q["second_business"] == second() and amounts(q, "8") == [50000]
