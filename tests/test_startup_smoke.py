"""Windows desktop startup smoke test (checklist 16.1).

Import-level checks always run. The window-construction check runs only when a
display is available; otherwise it is skipped and the skip reason is reported.
"""
import pathlib
import re
import inspect
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
ENTRY_MODULE = "taxora.__main__"


def _display_error():
    """Return None if Tk can open a root window, else the error text."""
    try:
        import tkinter
    except ImportError as exc:
        return "tkinter unavailable: " + str(exc)
    try:
        root = tkinter.Tk()
    except tkinter.TclError as exc:
        return "no display: " + str(exc)
    root.destroy()
    return None


class DesktopEntryImportTests(unittest.TestCase):
    def test_entry_module_imports_without_display(self):
        module = __import__(ENTRY_MODULE, fromlist=["main"])
        self.assertTrue(callable(getattr(module, "main", None)))

    def test_ui_launch_function_exists(self):
        from taxora import ui
        self.assertTrue(callable(getattr(ui, "launch", None)))
        self.assertTrue(callable(getattr(ui, "TaxoraApp", None)))
        self.assertIn("store_opener", inspect.signature(ui.TaxoraApp).parameters)
        self.assertIn("store_creator", inspect.signature(ui.TaxoraApp).parameters)
        self.assertIn("store_opener", inspect.signature(ui.launch).parameters)
        self.assertIn("store_creator", inspect.signature(ui.launch).parameters)
        self.assertTrue(callable(getattr(ui, "launch_encrypted", None)))
        self.assertTrue(callable(getattr(ui, "launch_encrypted_prompt", None)))

    def test_desktop_coverage_marks_reviewed_calculation_forms(self):
        from taxora.ui.app import _APP_CALCULATION_FORMS
        self.assertTrue({"1040", "1040-NR", "1041", "706", "990-EZ", "1065", "1120", "1120-S", "1120-H"}
                        .issubset(_APP_CALCULATION_FORMS))
        self.assertIn("LA-IT-540", _APP_CALCULATION_FORMS)
        self.assertIn("MS-80-105", _APP_CALCULATION_FORMS)

    def test_form461_line8p_routes_through_reviewed_schedule_c_and_e(self):
        from test_excess_business_loss import fixture as form461_fixture
        from test_individual_nol import fixture as nol_fixture, refresh as refresh_nol, vintage
        from test_individual_retirement_income import income_fixture, ipins
        from taxora.individual_payroll import digest
        from taxora.ui.app import _calculation_record, _input_specs_for_context
        specs, _ = _input_specs_for_context("1040", 2025)
        inputs = {spec.name: "0.00" for spec in specs}
        questionnaire = form461_fixture()
        questionnaire["client_id"] = "demo"
        questionnaire["revision_id"] = "r1"
        questionnaire["loss_workpaper"]["client_id"] = "demo"
        questionnaire["loss_workpaper"]["revision_id"] = "r1"
        questionnaire["loss_digest"] = digest(questionnaire["loss_workpaper"])
        questionnaire["additional_items"] = [item for item in questionnaire["additional_items"]
            if item["kind"] not in ("ordinary_form4797", "other_business_income", "other_business_deduction")]
        questionnaire["line_controls"]["4"]["amount"] = "0"
        questionnaire["line_controls"]["8"]["amount"] = "0"
        form461_record = {"questionnaire": questionnaire, "source_digest": digest(questionnaire)}

        nol = nol_fixture(100000, [vintage(2021, 100000)], 80000)
        nol["client_id"] = "demo"
        nol["revision_id"] = "r1"
        nol["form461"] = questionnaire
        nol["form461_digest"] = form461_record["source_digest"]
        nol["capital"]["client_id"] = "demo"
        nol["capital"]["source_revision_id"] = "r1"
        nol["prior_vintages"]["client_id"] = "demo"
        nol["current_vintages"]["client_id"] = "demo"
        nol["current_vintages"]["source_revision_id"] = "r1"
        nol["controls"]["schedule1_line8p"]["amount"] = "147000"
        refresh_nol(nol)
        form172_record = {"questionnaire": nol, "source_digest": digest(nol)}

        income_records = income_fixture(vals={"7a": "40000"}, benefits="0", expected_ss="0")
        income_record = {"current": income_records[0], "retirement_current": income_records[1],
            "retirement_prior": income_records[2], "payroll_request": income_records[3],
            "trusted": ipins(income_records)}
        inputs["7a"] = "40000.00"
        result = _calculation_record(2025, "1040", {"inputs": inputs, "reviews": {
            "form461": form461_record,
            "form172": form172_record,
            "individual_income": income_record,
            "schedule_c": {"gross_receipts": "0.00", "returns": "0.00", "other_income": "0.00",
                "cogs": "0.00", "expenses": {"8": "600000.00"}, "line27a": "0.00",
                "other_expenses": [], "home_office": "0.00", "vehicle": None,
                "form8829": False, "part3": None},
            "schedule_e": {"part1": [], "partnerships": [{"name": "K1",
                "passive_loss_allowed": "0.00", "passive_income": "135000.00",
                "nonpassive_loss": "0.00", "sec179": "0.00", "nonpassive_income": "0.00"}],
                "estates_trusts": [], "farm_4835_line32": "0.00"}}})
        self.assertEqual(result.get("lines",{}).get("8"), "-398000.00", result)
        self.assertEqual(result["reviewed_form461"]["outputs"]["schedule1_line8p_candidate"], "147000.00")
        self.assertEqual(result["reviewed_form172"]["outputs"]["schedule1_line8a_candidate"], "-80000.00")
        self.assertIn("SCHEDULE1_INCOME_WIRED", {d["code"] for d in result["diagnostics"]})
        self.assertFalse(result["can_file"])

    def test_mississippi_80105_desktop_bridge_is_source_backed_and_partial(self):
        from taxora.ui.app import _calculation_record, _input_specs_for_context
        specs, groups = _input_specs_for_context("MS-80-105", 2025)
        inputs = {spec.name: "0" for spec in specs if spec.kind == "money"}
        inputs.update({"filing_status": "5", "deduction_kind": "standard", "amended": "No",
                       "line7_dependents": "0", "line8_exemptions": "0", "line38": "40000"})
        result = _calculation_record(2025, "MS-80-105", {"inputs": inputs})
        self.assertEqual(result["jurisdiction"], "US-MS")
        self.assertEqual(result["form"], "80-105")
        self.assertEqual(result["lines"]["line17"], "955")
        self.assertEqual(len(result["source_catalog"]), 2)
        self.assertFalse(result["can_file"])
        self.assertTrue(any(title == "Mississippi income" for title, _ in groups))

    def test_louisiana_it540_desktop_inputs_and_calculation_bridge(self):
        from taxora.ui.app import _calculation_record, _input_specs_for_context
        specs, groups = _input_specs_for_context("LA-IT-540", 2025)
        names = {spec.name for spec in specs}
        self.assertIn("filing_status", names)
        self.assertIn("federal_filing_required", names)
        self.assertIn("line27", names)
        self.assertTrue(any(title == "Payments and settlement" for title, _ in groups))
        inputs = {spec.name: "0" for spec in specs if spec.kind == "money"}
        inputs.update(filing_status="1", federal_filing_required="Yes", line7="50000")
        result = _calculation_record(2025, "LA-IT-540", {"inputs": inputs})
        self.assertEqual(result["jurisdiction"], "US-LA")
        self.assertEqual(result["form"], "IT-540")
        self.assertEqual(result["lines"]["line11"], "1125")
        self.assertIn("sha256", next(iter(result["source_catalog"].values())))
        self.assertFalse(result["can_file"])

    def test_louisiana_it540_desktop_blocks_unsupported_year(self):
        from taxora.ui.app import _calculation_record
        result = _calculation_record(2024, "LA-IT-540", {"inputs": {}})
        self.assertEqual(result["lines"], {})
        self.assertEqual(result["diagnostics"][0]["code"], "CALCULATION_UNAVAILABLE")

    def test_form_1120h_coverage_text_describes_reviewed_calculation(self):
        source = (REPO / "taxora" / "ui" / "app.py").read_text(encoding="utf-8")
        self.assertIn("Reviewed calculation available; filing and official package assembly are blocked.", source)

    def test_form4562_amortization_desktop_review_bridge(self):
        from taxora.ui.app import _calculation_record, _input_specs_for_context
        specs, _ = _input_specs_for_context("1040", 2025)
        inputs = {spec.name: "0.00" for spec in specs if spec.kind == "money"}
        result = _calculation_record(2025, "1040", {"inputs": inputs, "reviews": {
            "form4562_amortization": {"tax_year": 2025, "amortizations": [{
                "description": "Synthetic acquired goodwill", "code_section": "197",
                "amortizable_basis": "18000.00", "start_date": "2025-04",
                "amortization_months": 180, "basis_and_treatment_reviewed": True,
                "disposed": False,
            }]}
        }})
        self.assertEqual(result["reviewed_form4562_amortization"]["line42"], "900.00")
        self.assertIn("FORM4562_AMORTIZATION_REVIEW_PARTIAL",
                      {item["code"] for item in result["diagnostics"]})

    def test_form706_portability_review_flows_into_desktop_lines(self):
        from taxora.ui.app import _calculation_record
        gross = {name: "0.00" for name in (
            "real_estate", "stocks_and_bonds", "cash", "insurance", "joint_property",
            "business_interests", "transfers", "annuities", "trusts", "other_property")}
        gross["real_estate"] = "10000000.00"
        deductions = {name: "0.00" for name in (
            "debts", "mortgages", "funeral_expenses", "administration_expenses",
            "charitable_deduction", "marital_deduction", "other_deductions")}
        tax_review = {
            "gift_tax_payable": "0.00", "state_death_tax_deduction": "0.00",
            "dsue_amount": "1000000.00", "restored_exclusion_amount": "0.00",
            "applicable_credit_adjustment": "0.00", "foreign_death_tax_credit": "0.00",
            "prior_transfer_credit": "0.00", "pre1977_gift_tax_credit": "0.00",
            "canadian_protocol_credit": "0.00", "prior_payments": "0.00",
        }
        reviewed = {
            "tax_year": 2025, "gross_estate": gross, "deductions": deductions,
            "adjusted_taxable_gifts": "0.00", "portability_election": True,
            "gst_tax": False, "valuation_method": None, "tax_review": tax_review,
            "portability_review": {
                "cumulative_gifts_taxed": "0.00", "qdot": False,
                "filing_eligibility_confirmed": True, "eligible_decedent_confirmed": True,
            },
            "prior_dsue_review": {
                "decedent_date_of_death": "2025-12-31",
                "decedent_was_surviving_spouse_confirmed": True,
                "all_elected_prior_spouses_included": True,
                "spouses": [{"name": "Prior spouse", "date_of_death": "2020-05-01",
                             "portability_election": True, "dsue_received": "1000000.00",
                             "uses": []}],
            },
        }
        result = _calculation_record(2025, "706", {"inputs": {}, "reviews": {"form706": reviewed}})
        self.assertEqual(result["lines"]["part_vi_10"], "4990000.00")
        self.assertEqual(result["lines"]["part_ii_9b"], "1000000.00")
        self.assertEqual(result["lines"]["part_vi_d_3"], "0.00")
        self.assertEqual(result["lines"]["part_vi_d_4"], "1000000.00")
        self.assertEqual(result["reviewed_form706_prior_dsue"]["section_d"]["1"]["A"],
                         "Prior spouse")
        self.assertEqual(result["reviewed_form706_prior_dsue"]["section_d"]["1"]["D"],
                         "1000000.00")

    def test_form706_line7_history_flows_through_desktop_result(self):
        from taxora.ui.app import _calculation_record
        gross = {name: "0.00" for name in (
            "real_estate", "stocks_and_bonds", "cash", "insurance", "joint_property",
            "business_interests", "transfers", "annuities", "trusts", "other_property")}
        deductions = {name: "0.00" for name in (
            "debts", "mortgages", "funeral_expenses", "administration_expenses",
            "charitable_deduction", "marital_deduction", "other_deductions")}
        reviewed = {
            "tax_year": 2025, "gross_estate": gross, "deductions": deductions,
            "adjusted_taxable_gifts": "15000000.00", "portability_election": False,
            "gst_tax": False, "valuation_method": None,
            "tax_review": {
                "gift_tax_payable": "0.00", "state_death_tax_deduction": "0.00",
                "dsue_amount": "0.00", "restored_exclusion_amount": "0.00",
                "applicable_credit_adjustment": "0.00", "foreign_death_tax_credit": "0.00",
                "prior_transfer_credit": "0.00", "pre1977_gift_tax_credit": "0.00",
                "canadian_protocol_credit": "0.00", "prior_payments": "0.00",
            },
            "line7_review": {"pre1977_specific_exemption": "0.00",
                             "pre1977_taxable_gifts": "0.00",
                             "special_gift_tax_adjustments_confirmed_zero": True,
                             "periods": [
                {"period": "2025", "taxable_gifts": "15000000.00",
                 "dsue_restored_exclusion_applied": "0.00"}]},
        }
        result = _calculation_record(2025, "706", {"inputs": {}, "reviews": {"form706": reviewed}})
        self.assertEqual(result["lines"]["part_ii_7"], "404000.00")
        self.assertEqual(result["reviewed_form706_line7"]["part_a"][0]["o"], "404000.00")

    def test_form709_review_bridge_routes_gift_split_and_direct_skip_gst(self):
        from taxora.ui.app import _calculation_record
        reviewed = {
            "tax_year": 2025, "gifts": {"grandchild": "40000.00"},
            "gift_splitting": True, "future_interest": False,
            "spouse_gifts": {"grandchild": "0.00"},
            "gift_splitting_review": {
                "eligibility_confirmed": True,
                "spousal_consent_obtained": True,
                "all_calendar_year_gifts_included": True,
            },
            "gst_allocations": {
                "prior_exemption_used": "0.00",
                "all_direct_skips_reviewed": True,
                "automatic_indirect_allocations": "0.00",
                "other_transfer_allocations": "0.00",
                "other_allocations_reviewed": True,
                "transfers": [{
                    "item_number": 1, "donee": "grandchild", "value": "20000.00",
                    "nontaxable_portion": "19000.00", "exemption_allocated": "500.00",
                    "direct_skip_confirmed": True,
                }],
            },
            "tax_review": {
                "prior_taxable_gifts": "0.00", "prior_period_credit": "0.00",
                "specific_exemption_adjustment": "0.00", "dsue_amount": "0.00",
                "restored_exclusion_amount": "0.00", "foreign_gift_tax_credit": "0.00",
                "extension_payments": "0.00",
            },
        }
        result = _calculation_record(2025, "709", {"inputs": {}, "reviews": {"form709": reviewed}})
        self.assertEqual(result["lines"]["part_ii_16"], "200.00")
        self.assertEqual(result["lines"]["schedule_d_part2_7"], "500.00")
        self.assertEqual(result["lines"]["spouse_gifts_total"], "0.00")
        self.assertEqual(result["reviewed_form709"]["gst"]["total_gst_tax"], "200.00")
        self.assertEqual(result["reviewed_form709"]["donees"][0]["split_gift"], "20000.00")

    def test_form709_future_interest_review_flows_to_desktop(self):
        from taxora.ui.app import _calculation_record
        reviewed = {"tax_year": 2025, "gifts": {"trust": "20000.00"},
                    "gift_splitting": False, "future_interest": True,
                    "gst_allocations": None}
        result = _calculation_record(
            2025, "709", {"inputs": {}, "reviews": {"form709": reviewed}})
        self.assertEqual(result["lines"]["annual_exclusion"], "0.00")
        self.assertEqual(result["reviewed_form709"]["future_interest"], True)
        self.assertEqual(result["reviewed_form709"]["donees"][0]["taxable_gift"], "20000.00")

    def test_main_app_exposes_the_reviewed_hoa_screen_action(self):
        from taxora.ui.app import TaxoraApp
        self.assertTrue(callable(getattr(TaxoraApp, "_open_hoa_screen", None)))

    def test_launcher_runs_the_same_entry_module(self):
        text = (REPO / "Launch_Taxora.cmd").read_text(encoding="ascii", errors="replace")
        match = re.search(r"python\s+-B\s+-m\s+(\S+)", text)
        self.assertIsNotNone(match, "Launch_Taxora.cmd must run python -B -m <module>")
        self.assertEqual(match.group(1), "taxora")
        self.assertEqual(ENTRY_MODULE, "taxora.__main__")

    def test_encrypted_launcher_option_is_documented_by_cli_parser(self):
        result = subprocess.run([sys.executable, "-m", "taxora", "--help"],
                                cwd=REPO, capture_output=True, text=True, check=True)
        self.assertIn("--encrypted", result.stdout)
        rejected = subprocess.run([sys.executable, "-m", "taxora", "--encrypted", "--coverage"],
                                  cwd=REPO, capture_output=True, text=True)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("only valid when launching", rejected.stderr)

    def test_reviewed_settlement_updates_desktop_form1040(self):
        from taxora.ui.app import _calculation_record, _input_specs_for_context
        from taxora.individual_payroll import digest
        from test_individual_settlement import fixture as settlement_fixture
        specs, _ = _input_specs_for_context("1040", 2025, ())
        current, inventory, payroll = settlement_fixture(values={"16":1000000,"25a":1200000})
        reviews = {"settlement":{"current":current,"inventory":inventory,"payroll":payroll,
            "trusted":{"current":digest(current),"inventory":digest(inventory),"payroll":digest(payroll)}}}
        result = _calculation_record(2025,"1040",{"inputs":{
            spec.name:("10000.00" if spec.name=="16" else "0.00") for spec in specs},"reviews":reviews})
        self.assertEqual(result["lines"]["25d"],"12000.00")
        self.assertEqual(result["lines"]["33"],"12000.00")
        self.assertEqual(result["lines"]["34"],"2000.00")
        self.assertIn("SETTLEMENT_WIRED",{item["code"] for item in result["diagnostics"]})

    def test_reviewed_schedule_a_election_updates_desktop_form1040(self):
        from taxora.ui.app import _calculation_record, _input_specs_for_context
        from taxora.individual_payroll import digest
        from test_individual_schedule_a import fixture as schedule_a_fixture, expense
        from test_individual_deductions import req as deduction_fixture
        current, prior = schedule_a_fixture(agi="50000.00",expenses=[expense("state_income","20000.00")])
        deductions = deduction_fixture("single","50000.00")
        deductions["standard"].update(method="itemized",itemized_allowed="20000.00")
        records={"current":current,"prior":prior,"deductions":deductions}
        trusted={key:digest(value) for key,value in records.items()}
        request={"schema":"taxora/individual-workpaper-request/1","tax_year":2025,
            "workpaper":"itemized-and-standard","records":records,"trusted":trusted}
        specs,_=_input_specs_for_context("1040",2025,())
        result=_calculation_record(2025,"1040",{"inputs":{
            spec.name:("50000.00" if spec.name=="1z" else "0.00") for spec in specs},
            "reviews":{"workpaper":{"request":request,"source_digest":digest(request)}}})
        self.assertEqual(result["reviewed_workpaper"]["schedule_a"]["line_candidates"]["17"],"20000.00")
        self.assertEqual(result["lines"]["12e"],"20000.00")
        self.assertEqual(result["lines"]["15"],"30000.00")

    def test_composed_income_tax_and_settlement_updates_desktop_form1040(self):
        from taxora.ui.app import _calculation_record, _input_specs_for_context
        from taxora.individual_payroll import digest
        from test_individual_regular_tax import Composition, chain_pins
        from taxora.individual_workpapers import SCHEMA
        records=Composition().settlement()
        request={"schema":SCHEMA,"tax_year":2025,"workpaper":"income-tax-settlement",
            "records":records,"trusted":chain_pins(records)}
        specs,_=_input_specs_for_context("1040",2025,())
        result=_calculation_record(2025,"1040",{"inputs":{
            spec.name:"0.00" for spec in specs},
            "reviews":{"workpaper":{"request":request,"source_digest":digest(request)}}})
        composed=result["reviewed_workpaper"]
        self.assertEqual(result["lines"]["16"],composed["regular_tax"]["1040_line_candidates"]["16"])
        self.assertEqual(result["lines"]["25d"],composed["settlement"]["line_candidates"]["25d"])
        self.assertEqual(result["lines"]["35a"],composed["settlement"]["line_candidates"]["35a"])
        self.assertIn("TAX_CHAIN_WIRED",{item["code"] for item in result["diagnostics"]})

    def test_reviewed_schedule_b_updates_form1040_interest_and_dividend_lines(self):
        from taxora.ui.app import _calculation_record, _input_specs_for_context
        specs,_=_input_specs_for_context("1040",2025,())
        schedule_b={"interest":[("Bank","100.00")],"excludable":"20.00",
            "dividends":[("Fund","50.00")],"part3":None}
        result=_calculation_record(2025,"1040",{"inputs":{
            spec.name:"0.00" for spec in specs},"reviews":{"schedule_b":schedule_b}})
        self.assertEqual(result["lines"]["2b"],"80.00")
        self.assertEqual(result["lines"]["3b"],"50.00")
        self.assertEqual(result["lines"]["9"],"130.00")
        self.assertIn("SCHEDULE_B_WIRED",{item["code"] for item in result["diagnostics"]})

    def test_reviewed_schedule_c_and_e_route_positive_total_to_form1040_line8(self):
        from taxora.ui.app import _calculation_record, _input_specs_for_context
        specs,_=_input_specs_for_context("1040",2025,())
        schedule_c={"gross_receipts":"1000.00","returns":"0.00","other_income":"0.00",
            "cogs":"0.00","expenses":{},"line27a":"0.00","other_expenses":[],
            "home_office":"0.00","vehicle":None,"form8829":False,"part3":None}
        schedule_e={"part1":[{"name":"Rental","rents":"500.00","royalties":"0.00",
            "expenses":{},"line22":None}],"partnerships":[],"estates_trusts":[],"farm_4835_line32":"0.00"}
        result=_calculation_record(2025,"1040",{"inputs":{
            spec.name:"0.00" for spec in specs},"reviews":{"schedule_c":schedule_c,"schedule_e":schedule_e}})
        self.assertEqual(result["reviewed_schedule_c"]["line31"],"1000.00")
        self.assertEqual(result["reviewed_schedule_e"]["total"]["line41"],"500.00")
        self.assertEqual(result["lines"]["8"],"1500.00")
        self.assertEqual(result["lines"]["9"],"1500.00")
        self.assertIn("SCHEDULE1_INCOME_WIRED",{item["code"] for item in result["diagnostics"]})

    def test_reviewed_form4797_ordinary_gain_routes_through_schedule1(self):
        from taxora.ui.app import _calculation_record, _input_specs_for_context
        specs,_=_input_specs_for_context("1040",2025,())
        form4797={"part1":[],"line10":"250.00"}
        result=_calculation_record(2025,"1040",{"inputs":{
            spec.name:"0.00" for spec in specs},"reviews":{"form4797":form4797}})
        self.assertEqual(result["reviewed_schedules"]["schedule1_income"]["line4"],"250.00")
        self.assertEqual(result["lines"]["8"],"250.00")

    def test_form4797_section1231_gain_reconciles_to_schedule_d_line11(self):
        from taxora.ui.app import _calculation_record, _input_specs_for_context
        specs,_=_input_specs_for_context("1040",2025,())
        reviews={"form4797":{"part1":[{"proceeds":"100.00","cost":"40.00","depreciation":"0.00"}]},
            "form8949":{"rows":[],"line11":"60.00"}}
        result=_calculation_record(2025,"1040",{"inputs":{
            spec.name:"0.00" for spec in specs},"reviews":reviews})
        self.assertEqual(result["reviewed_form4797"]["part1_2"]["lines"]["9"],"60.00")
        self.assertEqual(result["reviewed_form8949"]["carry_in_lines"]["11"],"60.00")
        self.assertEqual(result["lines"]["7a"],"60.00")

    def test_form4835_reconciles_to_schedule_e_and_form1040_line8(self):
        from taxora.ui.app import _calculation_record, _input_specs_for_context
        specs,_=_input_specs_for_context("1040",2025,())
        reviews={"form4835":{"income":{"1":"1000.00"},"expenses":{"8":"850.00"}},
            "schedule_e":{"part1":[],"partnerships":[],"estates_trusts":[],"farm_4835_line32":"150.00"}}
        result=_calculation_record(2025,"1040",{"inputs":{
            spec.name:"0.00" for spec in specs},"reviews":reviews})
        self.assertEqual(result["reviewed_form4835"]["line32"],"150.00")
        self.assertEqual(result["reviewed_schedule_e"]["total"]["line40"],"150.00")
        self.assertEqual(result["lines"]["8"],"150.00")

    def test_input_builder_uses_verified_fields_before_saved_draft_fallback(self):
        from taxora.ui.app import (_draft_package_model, _input_specs_for_context,
                                   _next_field_name,
                                   _write_draft_package,
                                   _preview_is_current, _preview_model)
        from taxora.package_assembly import assemble_package
        specs, groups = _input_specs_for_context("1065", 2025, ("legacy",))
        self.assertIn("gross_receipts", {spec.name for spec in specs})
        self.assertEqual(groups[0][0], "Form 1065 page 1")
        corporate, corporate_groups = _input_specs_for_context("1120", 2025, ("legacy",))
        self.assertIn("gross_receipts", {spec.name for spec in corporate})
        self.assertEqual(corporate_groups[0][0], "Form 1120 page 1")
        current, current_groups = _input_specs_for_context("1120-H", 2025, ())
        self.assertIn("association_type", {spec.name for spec in current})
        self.assertEqual(current_groups[0], ("Association", ("association_type",)))
        nr, nr_groups = _input_specs_for_context("1040-NR", 2025, ("legacy",))
        self.assertIn("taxable_interest_eci", {spec.name for spec in nr})
        self.assertEqual(nr_groups[0][0], "Form 1040-NR income")
        individual, individual_groups = _input_specs_for_context("1040", 2025, ("legacy",))
        self.assertIn("1z", {spec.name for spec in individual})
        self.assertEqual(individual_groups[0][0], "Form 1040 reviewed calculation chain")
        trust, trust_groups = _input_specs_for_context("1041", 2025, ("legacy",))
        self.assertIn("entity_type", {spec.name for spec in trust})
        self.assertEqual(trust_groups[0][0], "Form 1041 page 1")
        exempt, exempt_groups = _input_specs_for_context("990-EZ", 2025, ())
        self.assertIn("contributions", {spec.name for spec in exempt})
        self.assertEqual(exempt_groups[0][0], "Form 990-EZ Parts I-II")
        postcard, postcard_groups = _input_specs_for_context("990-N", 2025, ())
        self.assertEqual({spec.name for spec in postcard},
                         {"organization_type", "gross_receipts", "terminated"})
        self.assertEqual(postcard_groups[0][0], "Form 990-N eligibility")
        estate, estate_groups = _input_specs_for_context("706", 2025, ())
        self.assertIn("gross_estate", {spec.name for spec in estate})
        self.assertIn("gross_estate_cash", {spec.name for spec in estate})
        self.assertIn("form706_gift_tax_payable", {spec.name for spec in estate})
        self.assertEqual([group[0] for group in estate_groups],
                         ["Form 706 page 1", "Form 706 reviewed workpaper"])
        gift, gift_groups = _input_specs_for_context("709", 2025, ())
        self.assertEqual([spec.name for spec in gift], ["donee_rows"])
        self.assertEqual(gift_groups[0][0], "Form 709 donee gifts")
        fallback, fallback_groups = _input_specs_for_context("990", 2025, ("legacy",))
        self.assertEqual([spec.name for spec in fallback], ["legacy"])
        self.assertEqual(fallback_groups[0][0], "Saved draft inputs")
        model = _preview_model({"lines": {"line8": "12.00"},
                                "trace": {"line8": {"label": "8 Gross income"}}}, "1120-H")
        self.assertEqual(model.lines[0].line, "8")
        with self.assertRaises(ValueError):
            _preview_model({}, "1120-H")
        self.assertTrue(_preview_is_current((1, 2), (1, 2)))
        self.assertFalse(_preview_is_current(None, (1, 2)))
        self.assertFalse(_preview_is_current((1, 2), (1, 3)))
        self.assertEqual(_next_field_name(("a", "b", "c"), "b"), "c")
        self.assertEqual(_next_field_name(("a", "b", "c"), "c"), "a")
        self.assertIsNone(_next_field_name((), "a"))

        from taxora.ui.app import _calculation_record
        calculation = _calculation_record(2025, "1120", {"inputs": {
            "gross_receipts": "1000.00", "returns_allowances": "0.00",
            "cost_of_goods_sold": "0.00", "dividends": "0.00",
            "interest": "0.00", "other_income": "0.00",
            "salaries": "0.00", "taxes_licenses": "0.00",
            "depreciation": "0.00", "advertising": "0.00",
            "other_deductions": "0.00", "nol_deduction": "0.00",
            "special_deductions": "0.00", "credits": "0.00",
            "other_taxes": "0.00", "payments": "0.00",
        }})
        self.assertEqual(calculation["lines"]["30"], "1000.00")
        self.assertIn("CALCULATION_PARTIAL", {d["code"] for d in calculation["diagnostics"]})
        estate_inputs = {spec.name: "0.00" for spec in estate if spec.kind == "money"}
        estate = _calculation_record(2025, "706", {"inputs": estate_inputs})
        self.assertEqual(estate["lines"]["taxable_estate"], "0.00")
        self.assertIn("CALCULATION_PARTIAL", {d["code"] for d in estate["diagnostics"]})
        gift = _calculation_record(2025, "709", {"inputs": {
            "donee_rows": [{"donee": "child", "gift": "20000"}]
        }})
        self.assertEqual(gift["lines"]["total_taxable_gifts_after_exclusion"], "1000.00")
        self.assertIn("CALCULATION_PARTIAL", {d["code"] for d in gift["diagnostics"]})
        postcard = _calculation_record(2025, "990-N", {"inputs": {
            "organization_type": "other_exempt_organization",
            "gross_receipts": "50000.00",
            "terminated": "no",
        }})
        self.assertEqual(postcard["lines"]["gross_receipts"], "50000.00")
        self.assertIn("CALCULATION_PARTIAL", {d["code"] for d in postcard["diagnostics"]})
        hoa_specs, _ = _input_specs_for_context("1120-H", 2025, ())
        hoa_inputs = {spec.name: ("residential" if spec.kind == "choice" else "0.00")
                      for spec in hoa_specs}
        hoa = _calculation_record(2025, "1120-H", {"inputs": hoa_inputs})
        self.assertEqual(hoa["lines"]["line24"], "0.00")
        self.assertIn("FILING_UNAVAILABLE", {d["code"] for d in hoa["diagnostics"]})
        scorp_specs, _ = _input_specs_for_context("1120-S", 2025, ())
        scorp = _calculation_record(2025, "1120-S", {"inputs": {
            spec.name: "0.00" for spec in scorp_specs
            if spec.kind == "money"
        }})
        self.assertEqual(scorp["lines"]["22"], "0.00")
        self.assertIn("CALCULATION_PARTIAL", {d["code"] for d in scorp["diagnostics"]})
        from taxora.form1120s_schedules import K_ALL_LINES
        scorp_schedule = {
            "schedule_k": {key: "0.00" for key in K_ALL_LINES},
            "schedule_l": {"assets": {"cash": "100.00"},
                            "liabilities": {"ap": "40.00"}, "equity": {"capital": "60.00"}},
        }
        bridged_scorp = _calculation_record(2025, "1120-S", {
            "inputs": {spec.name: "0.00" for spec in scorp_specs if spec.kind == "money"},
            "reviews": {"form1120s_schedules": scorp_schedule},
        })
        self.assertEqual(bridged_scorp["reviewed_schedules"]["schedule_k"]["18"], "0.00")
        self.assertTrue(bridged_scorp["reviewed_schedules"]["schedule_l"]["balanced"])
        partnership_specs, _ = _input_specs_for_context("1065", 2025, ())
        partnership = _calculation_record(2025, "1065", {"inputs": {
            spec.name: "0.00" for spec in partnership_specs
            if spec.kind == "money"
        }})
        self.assertEqual(partnership["lines"]["23"], "0.00")
        self.assertIn("CALCULATION_PARTIAL", {d["code"] for d in partnership["diagnostics"]})
        corporate_schedules = {
            "schedule_l": {"assets": {"cash": "100.00"},
                            "liabilities": {"ap": "40.00"}, "equity": {"capital": "60.00"}},
        }
        bridged_corporate = _calculation_record(2025, "1120", {
            "inputs": {spec.name: "0.00" for spec in _input_specs_for_context("1120", 2025, ())[0]
                       if spec.kind == "money"},
            "reviews": {"form1120_schedules": corporate_schedules},
        })
        self.assertTrue(bridged_corporate["reviewed_schedules"]["schedule_l"]["balanced"])
        schedule_review = {
            "schedule_l": {"assets": {"cash": "1000.00"},
                           "liabilities": {"ap": "400.00"},
                           "capital": {"capital": "600.00"}},
            "k1_partners": [{"1": "100.00"}],
        }
        bridged_partnership = _calculation_record(2025, "1065", {
            "inputs": {spec.name: "0.00" for spec in partnership_specs if spec.kind == "money"},
            "reviews": {"form1065_schedules": schedule_review},
        })
        self.assertEqual(bridged_partnership["reviewed_schedules"]["schedule_k"]["1"], "100.00")
        self.assertEqual(bridged_partnership["lines"]["23"], "0.00")
        trust_specs, _ = _input_specs_for_context("1041", 2025, ())
        trust_inputs = {spec.name: ("decedent_estate" if spec.name == "entity_type"
                                    else "no_distributions" if spec.name == "distribution_mode"
                                    else "0.00")
                        for spec in trust_specs}
        trust = _calculation_record(2025, "1041", {"inputs": trust_inputs})
        self.assertEqual(trust["lines"]["23"], "0.00")
        self.assertIn("CALCULATION_PARTIAL", {d["code"] for d in trust["diagnostics"]})
        refused = _calculation_record(2025, "1041", {"inputs": {
            **trust_inputs, "distribution_mode": "schedule_b_required"
        }})
        self.assertEqual(refused["diagnostics"][0]["code"], "CALCULATION_PARTIAL")
        self.assertEqual(refused["lines"]["23"], "0.00")
        from taxora.form1041_chain import SCHEDULE_B_FIELDS
        schedule_inputs = {f"schedule_b_{name}": "0.00" for name in SCHEDULE_B_FIELDS}
        schedule_inputs["schedule_b_accounting_income"] = "100.00"
        bridged = _calculation_record(2025, "1041", {"inputs": {
            **trust_inputs, "distribution_mode": "schedule_b_required", **schedule_inputs
        }})
        self.assertEqual(bridged["lines"]["23"], "0.00")
        self.assertIn("CALCULATION_PARTIAL", {d["code"] for d in bridged["diagnostics"]})
        trust_qd = _calculation_record(2025, "1041", {"inputs": {
            **trust_inputs, "interest": "8000.00", "ordinary_dividends": "1000.00",
            "qualified_dividends_estate": "1000.00", "schedule_d_status": "not_required",
            "investment_interest_deduction": "0.00",
        }})
        self.assertEqual(trust_qd["lines"]["24"], "1485.00")
        self.assertIn("CALCULATION_PARTIAL", {d["code"] for d in trust_qd["diagnostics"]})
        nr_specs, _ = _input_specs_for_context("1040-NR", 2025, ())
        nr_inputs = {spec.name: "0.00" for spec in nr_specs if spec.kind == "money"}
        nr = _calculation_record(2025, "1040-NR", {"inputs": nr_inputs})
        self.assertEqual(nr["lines"]["11b"], "0.00")
        self.assertIn("CALCULATION_PARTIAL", {d["code"] for d in nr["diagnostics"]})
        exempt_specs, _ = _input_specs_for_context("990-EZ", 2025, ())
        exempt = _calculation_record(2025, "990-EZ", {"inputs": {
            spec.name: "0.00" for spec in exempt_specs if spec.kind == "money"
        }})
        self.assertEqual(exempt["lines"]["total_revenue"], "0.00")
        self.assertIn("CALCULATION_PARTIAL", {d["code"] for d in exempt["diagnostics"]})
        individual_specs, _ = _input_specs_for_context("1040", 2025, ())
        individual = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }})
        self.assertEqual(individual["lines"]["9"], "0.00")
        self.assertIn("CALCULATION_PARTIAL", {d["code"] for d in individual["diagnostics"]})
        from test_individual_retirement_income import income_fixture, ipins
        income_input=income_fixture(vals={"2b":"30000"},benefits="20000",expected_ss="9600")
        income_review={"current":income_input[0],"retirement_current":income_input[1],
            "retirement_prior":income_input[2],"payroll_request":income_input[3],"trusted":ipins(income_input)}
        income_return=_calculation_record(2025,"1040",{"inputs":{
            spec.name:"0.00" for spec in individual_specs},"reviews":{"individual_income":income_review}})
        self.assertEqual(income_return["lines"]["2b"],"30000.00")
        self.assertEqual(income_return["lines"]["6b"],"9600.00")
        self.assertEqual(income_return["lines"]["9"],"39600.00")
        self.assertEqual(income_return["lines"]["11a"],"39600.00")
        from test_individual_deductions import req as deduction_fixture
        from taxora.individual_deductions import digest as deduction_digest
        deduction_request=deduction_fixture(agi="50000.00")
        individual_deduction_return=_calculation_record(2025,"1040",{"inputs": {
            spec.name: "0.00" for spec in individual_specs
        } | {"1z":"50000.00"},"reviews":{"individual_deductions":{
            "request":deduction_request,"expected_digest":deduction_digest(deduction_request)}}})
        self.assertEqual(individual_deduction_return["lines"]["12e"],"15750.00")
        self.assertEqual(individual_deduction_return["lines"]["13b"],"0.00")
        self.assertEqual(individual_deduction_return["lines"]["14"],"15750.00")
        from test_individual_credits import fixture as credit_fixture, dep
        from taxora.individual_credits import digest as credit_digest
        credit_q = credit_fixture([dep()], agi="100", tax="100", earned="0", ctc="100")
        credit_inputs = {spec.name: "0.00" for spec in individual_specs}
        credit_inputs.update({"1z": "100.00", "16": "100.00"})
        wired_credit = _calculation_record(2025, "1040", {"inputs": credit_inputs,
            "reviews": {"form8812": {"questionnaire": credit_q,
                "source_digest": credit_digest(credit_q)}}})
        self.assertEqual(wired_credit["lines"]["19"], "100.00")
        self.assertEqual(wired_credit["lines"]["28"], "0.00")
        self.assertEqual(wired_credit["lines"]["22"], "0.00")
        self.assertIn("FORM8812_WIRED", {d["code"] for d in wired_credit["diagnostics"]})
        for field, value in (("agi", "99"), ("line18_tax", "99"), ("schedule3_line8", "1")):
            with self.subTest(form8812_mismatch=field):
                mismatched = dict(credit_q); mismatched[field] = value
                mismatched["controls"] = dict(credit_q["controls"])
                mismatched["controls"]["19"] = "99"
                result = _calculation_record(2025, "1040", {"inputs": credit_inputs,
                    "reviews": {"form8812": {"questionnaire": mismatched,
                        "source_digest": credit_digest(mismatched)}}})
                self.assertEqual(result["lines"], {})
                self.assertIn("CALCULATION_UNAVAILABLE", {d["code"] for d in result["diagnostics"]})
        from test_form8863 import fixture as education_fixture
        from taxora.form8863 import digest as education_digest
        education_q = education_fixture(magi="50000", line18="100.00")
        education_inputs = {spec.name: "0.00" for spec in individual_specs}
        education_inputs.update({"1z": "50000.00", "16": "100.00", "20": "100.00"})
        wired_education = _calculation_record(2025, "1040", {"inputs": education_inputs,
            "filing_status": "single",
            "reviews": {"form8863": {"questionnaire": education_q,
                "source_digest": education_digest(education_q)}}})
        self.assertEqual(wired_education["lines"]["29"], "1000.00")
        self.assertEqual(wired_education["reviewed_form8863"]["line_candidates"]["19"], "100.00")
        self.assertEqual(wired_education["reviewed_schedules"]["schedule3"]["3"], "100.00")
        self.assertEqual(wired_education["reviewed_schedules"]["schedule3"]["8"], "100.00")
        self.assertEqual(wired_education["lines"]["20"], "100.00")
        self.assertIn("FORM8863_WIRED", {d["code"] for d in wired_education["diagnostics"]})
        from test_individual_credits import fixture as child_credit_fixture
        from taxora.individual_credits import digest as child_credit_digest
        child_credit_q = child_credit_fixture([], agi="50000", tax="100", priority="100",
            earned="0", credit_limit_lines={"1": "0", "2": "0", "3": "100", "4": "0",
                                             "5b": "0", "6d": "0", "6f": "0", "6l": "0", "6m": "0"})
        combined = _calculation_record(2025, "1040", {"inputs": education_inputs,
            "filing_status": "single", "reviews": {
                "form8812": {"questionnaire": child_credit_q,
                    "source_digest": child_credit_digest(child_credit_q)},
                "form8863": {"questionnaire": education_q,
                    "source_digest": education_digest(education_q)}}})
        self.assertEqual(combined["lines"]["29"], "1000.00")
        self.assertEqual(combined["reviewed_form8812"]["credit_limit_worksheet_a"]["schedule3_lines"]["3"], "100.00")
        mismatched_child = dict(child_credit_q)
        mismatched_child["credit_limit_schedule3"] = dict(child_credit_q["credit_limit_schedule3"])
        mismatched_child["credit_limit_schedule3"]["3"] = "0"
        blocked_combined = _calculation_record(2025, "1040", {"inputs": education_inputs,
            "filing_status": "single", "reviews": {
                "form8812": {"questionnaire": mismatched_child,
                    "source_digest": child_credit_digest(mismatched_child)},
                "form8863": {"questionnaire": education_q,
                    "source_digest": education_digest(education_q)}}})
        self.assertEqual(blocked_combined["lines"], {})
        self.assertIn("CALCULATION_UNAVAILABLE", {d["code"] for d in blocked_combined["diagnostics"]})
        mismatched_education = dict(education_q); mismatched_education["magi"] = "50001"
        blocked_education = _calculation_record(2025, "1040", {"inputs": education_inputs,
            "filing_status": "single",
            "reviews": {"form8863": {"questionnaire": mismatched_education,
                "source_digest": education_digest(mismatched_education)}}})
        self.assertEqual(blocked_education["lines"], {})
        self.assertIn("CALCULATION_UNAVAILABLE", {d["code"] for d in blocked_education["diagnostics"]})
        for field, value in (("line18_tax", "99.00"),):
            with self.subTest(form8863_mismatch=field):
                mismatched = dict(education_q); mismatched[field] = value
                result = _calculation_record(2025, "1040", {"inputs": education_inputs,
                    "filing_status": "single",
                    "reviews": {"form8863": {"questionnaire": mismatched,
                        "source_digest": education_digest(mismatched)}}})
                self.assertEqual(result["lines"], {})
                self.assertIn("CALCULATION_UNAVAILABLE", {d["code"] for d in result["diagnostics"]})
        bad_schedule3_total = dict(education_inputs); bad_schedule3_total["20"] = "99.00"
        result = _calculation_record(2025, "1040", {"inputs": bad_schedule3_total,
            "filing_status": "single",
            "reviews": {"form8863": {"questionnaire": education_q,
                "source_digest": education_digest(education_q)}}})
        self.assertEqual(result["lines"], {})
        self.assertIn("CALCULATION_UNAVAILABLE", {d["code"] for d in result["diagnostics"]})
        result = _calculation_record(2025, "1040", {"inputs": education_inputs,
            "filing_status": "hoh",
            "reviews": {"form8863": {"questionnaire": education_q,
                "source_digest": education_digest(education_q)}}})
        self.assertEqual(result["lines"], {})
        self.assertIn("CALCULATION_UNAVAILABLE", {d["code"] for d in result["diagnostics"]})
        reviewed_individual = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {
            "individual_schedules_2_3": {"schedule2": {"4": "10.00"}, "schedule3": {"1": "5.00"}}
        }})
        self.assertEqual(reviewed_individual["reviewed_schedules"]["schedule2"]["21"], "10.00")
        self.assertEqual(reviewed_individual["lines"]["23"], "10.00")
        self.assertEqual(reviewed_individual["lines"]["24"], "10.00")
        self.assertIn("SCHEDULE_REVIEW_PARTIAL", {d["code"] for d in reviewed_individual["diagnostics"]})
        reviewed_2441 = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        } | {"1z": "1000.00"}, "reviews": {"form2441": {"part2": {
            "qualified_expenses": "100.00", "qualifying_persons": 1,
            "earned_income": "200.00", "agi": "1000.00", "tax_limit": "50.00"
        }}}})
        self.assertEqual(reviewed_2441["reviewed_form2441"]["part2"]["11"], "35.00")
        self.assertEqual(reviewed_2441["reviewed_schedules"]["schedule3"]["2"], "35.00")
        self.assertEqual(reviewed_2441["lines"]["20"], "35.00")
        self.assertIn("FORM2441_REVIEW_PARTIAL", {d["code"] for d in reviewed_2441["diagnostics"]})
        reviewed_8995a = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {"form8995a": {
            "trades": [{"name": "Trade A", "qbi": "100.00", "w2": "0.00", "ubia": "0.00",
                        "sstb": False, "patron": "0.00"}],
            "taxable_income": "150.00", "filing_status": "single", "reit_ptp": "0.00",
            "reit_ptp_carryforward": "0.00", "net_capital_gain_and_qualified_dividends": "0.00",
            "dpad": "0.00"
        }}})
        self.assertEqual(reviewed_8995a["reviewed_form8995a"]["lines"]["39"], "20.00")
        self.assertIn("FORM8995A_REVIEW_PARTIAL", {d["code"] for d in reviewed_8995a["diagnostics"]})
        reviewed_5329 = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {"form5329": {"part1": {"1": "100.00", "2": "0.00"}}}})
        self.assertEqual(reviewed_5329["reviewed_form5329"]["schedule2_line8"], "10.00")
        self.assertEqual(reviewed_5329["reviewed_schedules"]["schedule2"]["8"], "10.00")
        self.assertEqual(reviewed_5329["lines"]["23"], "10.00")
        self.assertEqual(reviewed_5329["lines"]["24"], "10.00")
        self.assertIn("FORM5329_REVIEW_PARTIAL", {d["code"] for d in reviewed_5329["diagnostics"]})
        reviewed_8960 = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        } | {"1z": "300000.00"}, "reviews": {
            "form8960": {"nii": "100000.00", "magi": "300000.00", "status": "single"}}})
        self.assertEqual(reviewed_8960["reviewed_form8960"]["line17"], "3800.00")
        self.assertEqual(reviewed_8960["reviewed_schedules"]["schedule2"]["12"], "3800.00")
        self.assertEqual(reviewed_8960["lines"]["23"], "3800.00")
        self.assertEqual(reviewed_8960["lines"]["24"], "3800.00")
        self.assertIn("FORM8960_REVIEW_PARTIAL", {d["code"] for d in reviewed_8960["diagnostics"]})
        reviewed_6251 = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        } | {"1z": "300000.00", "12e": "20000.00", "16": "40000.00"}, "reviews": {"form6251": {
            "filing_status": "single", "agi": "300000.00", "line14": "20000.00",
            "sch1a37": "0.00", "salt_addback": "0.00", "refund": "0.00", "nol": "0.00",
            "regular_tax": "40000.00", "other_adjustments": {}, "net_capital_gain": "0.00",
            "qualified_dividends": "0.00"
        }}})
        self.assertEqual(reviewed_6251["reviewed_form6251"]["line11"], "9894.00")
        self.assertEqual(reviewed_6251["reviewed_schedules"]["schedule2"]["2"], "9894.00")
        self.assertEqual(reviewed_6251["reviewed_schedules"]["schedule2"]["3"], "9894.00")
        self.assertEqual(reviewed_6251["lines"]["17"], "9894.00")
        self.assertEqual(reviewed_6251["lines"]["18"], "49894.00")
        self.assertIn("FORM6251_REVIEW_PARTIAL", {d["code"] for d in reviewed_6251["diagnostics"]})
        reviewed_8949 = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {"form8949": {"rows": [{"box": "A", "description": "sample",
            "proceeds": "100.00", "cost": "40.00", "adjustment": "0.00", "code": "",
            "reviewed": True}]}}})
        self.assertEqual(reviewed_8949["reviewed_form8949"]["schedule_d_16"], "60.00")
        self.assertEqual(reviewed_8949["lines"]["7a"], "60.00")
        self.assertEqual(reviewed_8949["lines"]["9"], "60.00")
        self.assertIn("FORM8949_REVIEW_PARTIAL", {d["code"] for d in reviewed_8949["diagnostics"]})
        reviewed_ss = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {"social_security": {"benefits": "10000.00", "status": "single",
            "other_income": "30000.00", "adjustments": "0.00", "schedule1_adjustments": "0.00"}}})
        self.assertEqual(reviewed_ss["reviewed_social_security"]["line6b"], "5350.00")
        self.assertEqual(reviewed_ss["lines"]["6b"], "5350.00")
        self.assertEqual(reviewed_ss["lines"]["11a"], "5350.00")
        self.assertIn("SOCIAL_SECURITY_REVIEW_PARTIAL", {d["code"] for d in reviewed_ss["diagnostics"]})
        reviewed_4797 = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {"form4797": {"part1": [{"proceeds": "100.00", "cost": "40.00",
            "depreciation": "0.00"}]}}})
        self.assertEqual(reviewed_4797["reviewed_form4797"]["part1_2"]["lines"]["7"], "60.00")
        self.assertIn("FORM4797_REVIEW_PARTIAL", {d["code"] for d in reviewed_4797["diagnostics"]})
        reviewed_4562 = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {"form4562_depreciation": {
            "schema": "taxora/reviewed-form4562-macrs/1", "tax_year": 2025,
            "client_id": "CLIENT-SYN-001", "return_id": "RET-SYN-001", "revision_id": "REV-SYN-001",
            "scope": {"complete_depreciable_asset_inventory_reviewed": True,
                      "gds_half_year_convention_confirmed": True,
                      "no_section_179_bonus_or_ads_claimed": True,
                      "business_use_percentages_reviewed": True},
            "assets": [{"asset_id": "ASSET-1", "description": "Synthetic office equipment",
                        "basis": "10000.00", "business_use_percent": 100,
                        "placed_in_service_year": 2025, "recovery_years": 7}]
        }}})
        self.assertIn("total_depreciation", reviewed_4562["reviewed_form4562_depreciation"])
        self.assertIn("FORM4562_REVIEW_PARTIAL", {d["code"] for d in reviewed_4562["diagnostics"]})
        reviewed_3800 = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {"form3800": {"part2": {
            "regular_tax": "30000.00", "amt": "0.00", "tmt": "10000.00",
            "ftc": "0.00", "other_10b": "0.00", "credits": "15000.00"
        }}}})
        self.assertEqual(reviewed_3800["reviewed_form3800"]["part2"]["allowed"], "15000.00")
        self.assertIn("FORM3800_REVIEW_PARTIAL", {d["code"] for d in reviewed_3800["diagnostics"]})
        reviewed_8582 = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {"form8582": {"filing_status": "single", "magi": "100000.00",
            "rental_income": "0.00", "rental_loss": "-10000.00", "rental_prior": "0.00",
            "other_income": "0.00", "other_loss": "0.00", "other_prior": "0.00",
            "lived_with_spouse": False, "crd": None, "prior_crd": "0.00"}}})
        self.assertEqual(reviewed_8582["reviewed_form8582"]["line9"], "10000.00")
        self.assertIn("FORM8582_REVIEW_PARTIAL", {d["code"] for d in reviewed_8582["diagnostics"]})
        reviewed_schedule_b = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {"schedule_b": {"interest": [("Bank", "100.00")],
            "excludable": "0.00", "dividends": [("Fund", "50.00")], "part3": None}}})
        self.assertEqual(reviewed_schedule_b["reviewed_schedule_b"]["line6"], "50.00")
        self.assertIn("SCHEDULE_B_REVIEW_PARTIAL", {d["code"] for d in reviewed_schedule_b["diagnostics"]})
        reviewed_schedule_c = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {"schedule_c": {"gross_receipts": "10000.00", "returns": "0.00",
            "other_income": "0.00", "cogs": "0.00", "expenses": {"8": "500.00", "18": "200.00"},
            "line27a": "0.00", "other_expenses": [], "home_office": "0.00", "vehicle": None,
            "form8829": False, "part3": None}}})
        self.assertEqual(reviewed_schedule_c["reviewed_schedule_c"]["line31"], "9300.00")
        self.assertIn("SCHEDULE_C_REVIEW_PARTIAL", {d["code"] for d in reviewed_schedule_c["diagnostics"]})
        reviewed_schedule_e = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {"schedule_e": {"part1": [{"name": "Rental A", "rents": "12000.00",
            "royalties": "0.00", "expenses": {"14": "2000.00"}, "line22": None}],
            "partnerships": [], "estates_trusts": [], "farm_4835_line32": "0.00"}}})
        self.assertEqual(reviewed_schedule_e["reviewed_schedule_e"]["total"]["line41"], "10000.00")
        self.assertIn("SCHEDULE_E_REVIEW_PARTIAL", {d["code"] for d in reviewed_schedule_e["diagnostics"]})
        reviewed_schedule_se = _calculation_record(2025, "1040", {"inputs": {
            spec.name: "0.00" for spec in individual_specs
        }, "reviews": {"schedule_se": {"line_1a": "0", "line_1b": "0", "line_2": "100000.00",
            "line_5a": "0", "line_8a": "0", "line_8b": "0", "line_8c": "0", "optional_method": False}}})
        self.assertEqual(reviewed_schedule_se["reviewed_schedule_se"]["lines"]["12"], "14129.55")
        self.assertIn("SCHEDULE_SE_REVIEW_PARTIAL", {d["code"] for d in reviewed_schedule_se["diagnostics"]})
        package_model = _draft_package_model({"lines": {"line8": "12.00"},
                                              "diagnostics": [{"code": "review"}]})
        self.assertEqual([page["kind"] for page in package_model["pages"]],
                         ["return", "diagnostic"])
        assembled = assemble_package(form="1120-H", tax_year=2025,
                                     model=package_model, fileable=False)
        self.assertEqual(assembled["schema"], "taxora/return-package/1")
        with tempfile.TemporaryDirectory() as scratch:
            exported = _write_draft_package(assembled, scratch, "1120-H", 2025)
            self.assertTrue(exported.is_file())
            self.assertIn('"fileable": false', exported.read_text(encoding="utf-8"))
        with self.assertRaises(ValueError):
            _write_draft_package({"fileable": True}, tempfile.gettempdir(), "1120-H", 2025)
        with self.assertRaises(ValueError):
            _draft_package_model({})

    def test_storage_worker_accepts_explicit_store_provider(self):
        from taxora.storage import ClientStore
        from taxora.ui.app import StorageWorker

        with tempfile.TemporaryDirectory() as workspace:
            path = pathlib.Path(workspace) / "client.taxora"
            with ClientStore.create(path, client_number="SYN-1", client_code="SYN",
                                    display_name="Synthetic", entity_type="individual"):
                opened = []

                def opener(candidate):
                    opened.append(pathlib.Path(candidate))
                    return ClientStore(candidate)

                worker = StorageWorker(workspace, store_opener=opener,
                                       store_creator=ClientStore.create)
                try:
                    store = worker._store(path)
                    self.assertEqual(store.client["client_number"], "SYN-1")
                    self.assertEqual(opened, [path.absolute()])
                finally:
                    store.close()

    def test_storage_worker_rejects_non_callable_provider(self):
        from taxora.ui.app import StorageWorker

        with self.assertRaises(TypeError):
            StorageWorker(tempfile.gettempdir(), store_opener=None)


class DesktopWindowSmokeTests(unittest.TestCase):
    def setUp(self):
        reason = _display_error()
        if reason is not None:
            self.skipTest("Desktop window check skipped: " + reason)

    def test_main_window_constructs_and_destroys(self):
        import tkinter
        from taxora.ui import TaxoraApp
        root = tkinter.Tk()
        app = None
        try:
            with tempfile.TemporaryDirectory() as workspace:
                app = TaxoraApp(root, pathlib.Path(workspace), demo=False)
                root.update_idletasks()
                self.assertTrue(root.winfo_exists())
        finally:
            calc = getattr(app, "calculator", None)
            if calc is not None:
                calc.close()
            root.destroy()


if __name__ == "__main__":
    unittest.main()
