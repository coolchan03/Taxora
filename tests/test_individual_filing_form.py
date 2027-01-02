"""The typed Form 1040 filing copy form: every sample return can be typed, and loading a file loses nothing."""
import json
import sys
from pathlib import Path

import pytest

import test_individual_filing as cases
from taxora import individual_business, individual_eic, individual_equipment, individual_filing, individual_filing_form as form
from taxora import individual_adjustments, individual_home
from taxora import individual_rollovers, individual_sales, individual_schedules
from taxora.diagnostics import DiagnosticError

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ("single", "two_job_waiter", "joint", "family", "household", "saver", "older_couple", "older_single", "retired_couple",
           "itemizer", "parent_eic", "couple_eic", "worker_eic", "banked", "designer", "home_designer", "home_owner", "renter", "losing", "driver", "old_driver", "changed_driver", "insured", "graduate", "separated", "survivor", "laid_off", "high_earner", "high_earning_couple", "high_earning_owner", "high_earning_consultant", "fund_holder", "fund_holding_designer", "fund_holding_consultant", "retirement_saver", "health_saver", "two_savers", "overfunded_hsa", "small_giver", "goods_giver", "losing_gambler", "big_mortgage", "seller_financed", "part_year_saver", "early_withdrawer", "early_home_buyer", "early_couple", "account_holder", "saving_account_holder", "insured_at_market", "repaying", "insured_late_in_the_year", "improved_home", "solar_home", "world_investor", "backdoor_roth", "hsa_spender", "shareholder", "k1_investor", "k1_gains", "big_family", "three_children", "custodial", "custodial_eic", "through_parent", "through_relative", "released_child", "movers", "rolled_over", "shopkeeper", "two_shops", "two_trades", "working_couple", "partner", "paid_partner", "shareholding_landlord", "shareholding_designer", "nanny_employer", "small_employer", "summer_employer", "basis_user", "basis_couple", "solar_family", "saving_student_family", "waiter", "minded_student_family", "student_family", "minded", "with_care_benefits", "landlord", "limited_landlord", "new_landlord", "furnished_landlord",
           "investor")


def _vehicle():
    q = cases.designer()
    q["business"]["expenses"]["9"] = "700"
    q["business"].update(address={"street": "5 Oak St", "city_state_zip": "Austin, TX 78701"}, made_1099_payments=True,
                         will_file_1099s=True,
                         vehicle={"placed_in_service": "2023-04-09", "business_miles": 1000, "commuting_miles": 0,
                                  "other_miles": 5000, "available_off_duty": True, "another_vehicle": False,
                                  "evidence_is_written": True})
    return q


def _equipped():
    return cases.equipped(cases.item("9000", "4000"), older=[cases.OLDER], carryover="50")


@pytest.mark.parametrize("make", [*(getattr(cases, name) for name in SAMPLES), _vehicle, _equipped],
                         ids=[*SAMPLES, "vehicle", "equipped"])
def test_a_return_survives_loading_and_typing(make):
    q = make()
    again = form.to_return(form.from_return(q))
    assert again == q
    assert individual_filing.digest(again) == individual_filing.digest(q)


def test_a_claimed_filer_survives_loading_and_typing():
    from test_individual_claimed import student
    from test_individual_kiddie import child
    for q in (student(2025), child()):
        values = form.from_return(q)
        assert form.to_return(values) == q and form.unanswered(values) == []


def test_every_question_the_return_needs_is_on_the_form():
    paths = {f["path"] for s in form.screens() for f in s["fields"]} | {s["gate"]["path"] for s in form.screens() if s["gate"]}
    wanted = {f"confirm.{name}" for name in individual_filing.CONFIRM_NOT}
    # Four questions answer this one: tips from one job or several, overtime and car loans.
    wanted = wanted - {"confirm.tips_overtime_or_car_loan_deduction"} | {"gate.tips", "gate.tips_by_employer", "gate.overtime", "gate.car_loans"}
    wanted |= {f"business.facts.{n}" for n in individual_business.FACTS if n not in ("no_inventory_or_cost_of_goods", "no_home_office", "no_depreciation_or_form_4562",
                                                                                    "no_health_insurance_or_retirement_plan_deduction")}
    wanted |= {f"business.sep.facts.{n}" for n in individual_business.SEP_FACTS}
    wanted |= {f"business.health_insurance.facts.{n}" for n in individual_business.HEALTH_FACTS}
    wanted |= {f"adjustments.facts.{n}" for n in individual_adjustments.FACTS}
    wanted |= {f"ira_deduction.facts.{n}" for n in individual_adjustments.IRA_FACTS}
    wanted |= {f"depreciation.facts.{n}" for n in individual_equipment.FACTS}
    wanted |= {"business.has_inventory"} | {f"business.inventory.facts.{n}" for n in individual_business.STOCK_FACTS}
    wanted |= {"business.home_office_method"} | {f"business.home_expenses.facts.{n}" for n in individual_home.FACTS} | {f"business.home_office.facts.{n}" for n in individual_home.SIMPLE_FACTS}
    wanted |= {f"business.expenses.{n}" for n in individual_business.LINES}
    wanted |= {f"capital_gains.facts.{n}" for n in individual_sales.FACTS}
    wanted |= {f"itemized.facts.{n}" for n in individual_schedules.ITEM_FACTS}
    wanted |= {f"retirement.facts.{n}" for n in individual_schedules.RETIREMENT_FACTS if n not in ("no_early_distribution_tax", "no_rollover_qcd_or_pso")}
    wanted |= {"gate.rollovers", "gate.ira_gifts", "gate.officer"} | {f"{name}.facts.{n}" for name, facts in individual_rollovers.FACTS.items() for n in facts}
    wanted |= {f"earned_income_credit.facts.{n}" for n in individual_eic.FACTS if n != "no_disallowed_credit_before"}
    assert wanted <= paths


def test_every_field_has_its_own_label_and_path():
    for screen in form.screens():
        assert screen["title"]
        for group in [screen["fields"], *(t["fields"] for t in screen["tables"])]:
            labels = [(f["label"], str(f["when"])) for f in group]
            assert all(label for label, _ in labels) and len(labels) == len(set(labels)), screen["title"]


def test_the_rental_facts_are_on_the_form():
    from taxora import individual_rental
    paths = {f["path"] for s in form.screens() for f in s["fields"]}
    assert {f"rentals.facts.{name}" for name in individual_rental.FACTS} <= paths


@pytest.mark.parametrize("name", SAMPLES)
def test_a_saved_return_has_nothing_unanswered(name):
    assert form.unanswered(form.from_return(getattr(cases, name)())) == []


def test_unanswered_questions_name_their_section_and_row():
    values = form.from_return(cases.landlord())
    values["fields"].update({"confirm.deceased": "", "rentals.facts.no_personal_use": ""})
    values["tables"]["rentals.properties"][0]["rents"] = " "
    titles = [s["title"] for s in form.screens()]
    rental, last = titles.index("Rental property (Schedule E)"), len(titles) - 1
    assert form.unanswered(values) == [
        (rental, ("rentals.facts.no_personal_use",)), (rental, ("rentals.properties", 0, "rents")), (last, ("confirm.deceased",))]
    values["tables"]["rentals.properties"] = []
    assert (rental, ("rentals.properties",)) in form.unanswered(values)
    values["fields"]["gate.rentals"] = "no"
    assert form.unanswered(values) == [(last, ("confirm.deceased",))]
    values["fields"]["gate.rentals"] = ""
    assert form.unanswered(values)[0] == (rental, ("gate.rentals",))


def test_a_question_left_blank_is_named():
    values = form.from_return(cases.single())
    values["fields"]["confirm.deceased"] = ""
    with pytest.raises(DiagnosticError, match="die|dece"):
        form.to_return(values)


def test_a_section_switched_off_leaves_nothing_behind():
    values = form.from_return(cases.itemizer())
    values["fields"]["confirm.itemizes"] = "no"
    q = form.to_return(values)
    assert "itemized" not in q and q["confirm"]["itemizes"] is False


def test_a_file_with_entries_the_form_cannot_show_is_refused():
    q = cases.single()
    q["income"]["royalties"] = "5"
    with pytest.raises(DiagnosticError, match="royalties"):
        form.from_return(q)


@pytest.mark.parametrize("bad", ["[]", "{", '{"income": 5}', "null"])
def test_a_file_that_is_not_a_return_is_refused(bad):
    sys.path.insert(0, str(ROOT / "web" / "api"))
    import web_filing
    with pytest.raises((DiagnosticError, ValueError)):
        web_filing.filing_form_load(bad)


def test_the_page_can_reach_the_form():
    sys.path.insert(0, str(ROOT / "web" / "api"))
    import web_filing
    from taxora_web import METHODS
    assert {"filing_form", "filing_form_load", "filing_form_text"} <= set(METHODS)
    json.dumps(web_filing.filing_form())
    text = json.dumps(cases.investor())
    assert json.loads(web_filing.filing_form_text(web_filing.filing_form_load(text))) == cases.investor()


@pytest.mark.parametrize("name", SAMPLES)
def test_a_return_in_this_format_is_never_taken_for_a_released_one(name):
    from taxora import individual_simple
    assert not individual_simple.wants(getattr(cases, name)())


def test_a_released_return_file_says_to_use_it_as_the_return_file():
    import test_individual_2026
    with pytest.raises(DiagnosticError, match="return file instead"):
        form.from_return(test_individual_2026.wage())
