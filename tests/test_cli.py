import contextlib
import io
import json
import unittest
from unittest.mock import Mock
from taxora.__main__ import main, _json_file

class CommandLineTests(unittest.TestCase):
    def test_standard_calculate_action_routes_2026_regular_tax(self):
        payload = {"tax_year": 2026, "form": "regular-income-tax",
                   "inputs": {"taxable_income_cents": 2530000, "filing_status": "mfj"},
                   "input_sources": {"taxable_income_cents": "reviewed-1040/line15"}}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open",
                   return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--calculate", "synthetic-2026-regular-tax.json"])
        self.assertEqual(code, 2)
        result = json.loads(output.getvalue())
        self.assertEqual(result["lines"]["line16"], "2543.00")
        self.assertEqual(result["trace"]["line16"]["method"], "irs_tax_table")
        self.assertFalse(result["can_file"])

    def test_standard_calculate_returns_diagnostic_for_invalid_2026_tax_input(self):
        payload = {"tax_year": 2026, "form": "regular-income-tax",
                   "inputs": {"taxable_income_cents": -1, "filing_status": "single"}}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open",
                   return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--calculate", "synthetic-2026-invalid-tax.json"])
        self.assertEqual(code, 2)
        result = json.loads(output.getvalue())
        self.assertIn("INVALID_INPUT", [item["code"] for item in result["diagnostics"]])
        self.assertFalse(result["can_file"])

    def test_form8863_action_prints_reviewed_education_credit(self):
        from test_form8863 import fixture
        from taxora.form8863 import digest
        questionnaire = fixture()
        payload = {"questionnaire": questionnaire, "source_digest": digest(questionnaire)}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open",
                   return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form8863", "synthetic-8863.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["line_candidates"]["8"], "1000.00")
        self.assertFalse(result["can_file"])

    def test_form1040nr_action_prints_income_chain(self):
        payload = {
            "w2_wages": "50000.00", "household_wages": "0.00", "unreported_tips": "0.00",
            "medicaid_waiver": "0.00", "dependent_care": "0.00", "adoption_benefits": "0.00",
            "form_8919_wages": "0.00", "other_earned": "0.00", "treaty_exempt_1k": "0.00",
            "reserved_line_6": "0.00", "taxable_interest": "1000.00", "ordinary_dividends": "0.00",
            "ira_taxable": "0.00", "pensions_taxable": "0.00", "capital_gain": "0.00",
            "schedule1_line8": "0.00", "adjustments_line10": "0.00",
            "eci_split": {"taxable_interest": "1000.00", "ordinary_dividends": "0.00",
                          "ira_taxable": "0.00", "pensions_taxable": "0.00",
                          "capital_gain": "0.00", "schedule1_line8": "0.00"},
        }
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open",
                   return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1040nr", "synthetic-nr.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["9"], "51000.00")

    def test_form1040nr_action_calculates_taxable_income_core(self):
        income = {
            "w2_wages": "50000.00", "household_wages": "0.00", "unreported_tips": "0.00",
            "medicaid_waiver": "0.00", "dependent_care": "0.00", "adoption_benefits": "0.00",
            "form_8919_wages": "0.00", "other_earned": "0.00", "treaty_exempt_1k": "0.00",
            "reserved_line_6": "0.00", "taxable_interest": "1000.00", "ordinary_dividends": "0.00",
            "ira_taxable": "0.00", "pensions_taxable": "0.00", "capital_gain": "0.00",
            "schedule1_line8": "0.00", "adjustments_line10": "0.00",
            "eci_split": {"taxable_interest": "1000.00", "ordinary_dividends": "0.00",
                          "ira_taxable": "0.00", "pensions_taxable": "0.00",
                          "capital_gain": "0.00", "schedule1_line8": "0.00"},
        }
        payload = {"mode": "return", "income": income,
                   "deductions": {"line12": "10000.00", "line12_kind": "itemized",
                                  "india_standard_eligible_reviewed": False,
                                  "line13a": "0.00", "qbi_eligibility_reviewed": True,
                                  "line13b": "0.00", "entity_type": "individual",
                                  "line13c": "0.00", "line13c_reviewed": True},
                   "tax": {"filing_status": "single", "filing_status_reviewed": True,
                           "qualified_dividends": "0.00",
                           "unsupported_tax_forms_absent_reviewed": True},
                   "settlement": {
                       "line17": "0.00", "line19": "0.00", "line20": "0.00",
                       "line23a": "0.00", "line23b": "0.00", "line23c": "0.00",
                       "line25a": "5000.00", "line25b": "0.00", "line25c": "0.00",
                       "line25e": "0.00", "line25f": "0.00", "line25g": "0.00",
                       "line26": "0.00", "line27": "0.00", "line28": "0.00",
                       "line29": "0.00", "line30": "0.00", "line31": "0.00",
                       "line35a": "315.00", "line36": "0.00", "line38": "0.00"}}
        output = io.StringIO()
        from unittest.mock import patch
        with (
            patch("pathlib.Path.open",
                  return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))),
            contextlib.redirect_stdout(output),
        ):
            code = main(["--form1040nr", "synthetic-nr.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["lines"]["15"], "41000.00")
        self.assertEqual(result["lines"]["16"], "4685.00")
        self.assertEqual(result["lines"]["24"], "4685.00")
        self.assertEqual(result["lines"]["33"], "5000.00")
        self.assertEqual(result["lines"]["34"], "315.00")

    def test_form1040nr_print_action_renders_income_summary(self):
        result = {line: "0.00" for line in ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1z",
                                             "2b", "3b", "4b", "5b", "7a", "8", "9", "10", "11a", "11b")}
        result.update({"1a": "50000.00", "1z": "50000.00", "9": "51000.00",
                       "11a": "51000.00", "11b": "51000.00", "non_effectively_connected": "0.00"})
        payload = {"result": result}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1040nr-print", "synthetic-nr-print.json"])
        self.assertEqual(code, 0)
        self.assertIn("DRAFT - NOT FOR FILING", output.getvalue())
        self.assertIn("51000.00", output.getvalue())

    def test_2026_federal_tax_worksheet_action(self):
        payload = {"taxable_income_cents": 10_000_000, "filing_status": "single"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--tax-rates-2026", "synthetic-tax-2026.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["regular_tax_cents"], 1_671_200)

    def test_2026_federal_tax_table_action(self):
        payload = {"taxable_income_cents": 2_530_000, "filing_status": "mfj"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--tax-rates-2026", "synthetic-tax-table-2026.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["regular_tax_cents"], 254_300)
        self.assertEqual(result["tax_method"], "irs_tax_table")

    def test_2026_louisiana_individual_slice_action(self):
        payload = {"mode": "individual", "taxable_income": 50000}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--la-tax-2026", "synthetic-la-2026.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["tax"], 1500)
        self.assertFalse(result["can_file"])

    def test_form1120s_action_prints_page_one_chain(self):
        fields = {
            "gross_receipts": "100000.00", "returns_allowances": "0.00",
            "cost_of_goods_sold": "20000.00", "gain_form_4797": "0.00",
            "other_income": "0.00", "compensation_officers": "10000.00",
            "salaries": "10000.00", "repairs": "0.00", "bad_debts": "0.00",
            "rents": "0.00", "taxes_licenses": "0.00", "interest": "0.00",
            "depreciation": "0.00", "depletion": "0.00", "advertising": "0.00",
            "pension": "0.00", "employee_benefits": "0.00",
            "energy_efficient_buildings": "0.00", "other_deductions": "0.00",
            "estimated_payments": "0.00", "tax_deposited_7004": "0.00",
            "fuel_credit": "0.00", "elective_payment_3800": "0.00",
            "excess_net_passive_income_tax": "0.00", "schedule_d_tax": "0.00",
            "estimated_penalty": "0.00",
        }
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(fields)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1120s", "synthetic-scorp.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["22"], "60000.00")

    def test_form1041_action_prints_page_one_chain(self):
        fields = {"entity_type": "other_trust", "no_distributions": True}
        fields.update({name: "0.00" for name in (
            "interest", "ordinary_dividends", "qualified_dividends_beneficiaries",
            "qualified_dividends_estate", "business_income", "capital_gain",
            "rents_royalties", "farm_income", "ordinary_gain", "other_income",
            "interest_expense", "taxes", "fiduciary_fees", "charitable",
            "attorney_accountant_fees", "other_deductions", "nol_deduction",
            "estate_tax_deduction", "qbi_deduction", "inversion_gain",
            "excess_inclusions", "other_schedule_g_taxes")})
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(fields)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1041", "synthetic-trust.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["24"], "0.00")

    def test_form1041_action_computes_qualified_dividend_tax(self):
        fields = {"entity_type": "other_trust", "no_distributions": True,
                  "interest": "8000.00", "ordinary_dividends": "1000.00",
                  "qualified_dividends_beneficiaries": "0.00",
                  "qualified_dividends_estate": "1000.00", "business_income": "0.00",
                  "capital_gain": "0.00", "rents_royalties": "0.00", "farm_income": "0.00",
                  "ordinary_gain": "0.00", "other_income": "0.00", "interest_expense": "0.00",
                  "taxes": "0.00", "fiduciary_fees": "0.00", "charitable": "0.00",
                  "attorney_accountant_fees": "0.00", "other_deductions": "0.00",
                  "nol_deduction": "0.00", "estate_tax_deduction": "0.00",
                  "qbi_deduction": "0.00", "inversion_gain": "0.00", "excess_inclusions": "0.00",
                  "other_schedule_g_taxes": "0.00", "schedule_d_not_required": True,
                  "investment_interest_deduction": "0.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(fields)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1041", "synthetic-trust.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["24"], "1605.00")

    def test_form1065_action_prints_page_one_chain(self):
        fields = {name: "0.00" for name in (
            "gross_receipts", "returns_allowances", "cost_of_goods_sold",
            "ordinary_income_other_partnerships", "net_farm_profit", "net_gain_4797",
            "other_income", "salaries", "guaranteed_payments", "repairs", "bad_debts",
            "rent", "taxes_licenses", "interest", "depreciation_16a",
            "depreciation_1125a_16b", "depletion", "retirement", "employee_benefits",
            "energy_efficient_20", "other_deductions")}
        fields.update(gross_receipts="100000.00", salaries="10000.00")
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(fields)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1065", "synthetic-partnership.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["23"], "90000.00")

    def test_form1120_action_prints_page_one_chain(self):
        fields = {name: "0.00" for name in (
            "dividends", "interest", "other_income", "salaries", "taxes_licenses",
            "depreciation", "advertising", "other_deductions")}
        fields.update(gross_receipts="100000.00", returns_allowances="0.00",
                      cost_of_goods_sold="0.00", payments="0.00",
                      nol_deduction="0.00", special_deductions="0.00")
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(fields)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1120", "synthetic-corporation.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["31"], "21000.00")

    def test_form2441_action_prints_credit_lines(self):
        payload = {"qualified_expenses": "3000.00", "qualifying_persons": 1,
                   "earned_income": "50000.00", "agi": "50000.00", "tax_limit": "1000.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form2441", "synthetic-care.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["11"], "600.00")

    def test_form2441_action_prints_part_three_when_requested(self):
        payload = {"part3": {"benefits_12": "1000.00", "carryover_13": "0.00",
                              "forfeited_14": "0.00", "qualified_16": "1000.00",
                              "earned_18": "5000.00", "qualifying_persons": 1,
                              "sole_prop_22": "0.00", "sole_prop_flag_22": False,
                              "column_d_total_30": "1000.00"}}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form2441", "synthetic-care-part3.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["31"], "1000.00")

    def test_form4797_action_prints_part_one_and_two_lines(self):
        payload = {"part1": [{"proceeds": "5000.00", "cost": "2000.00", "depreciation": "1000.00"}],
                   "line8": "0.00", "line10": "0.00", "line13": "0.00", "line14": "0.00",
                   "line15": "0.00", "line16": "0.00", "line18a": "0.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form4797", "synthetic-sale.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["lines"]["17"], "0.00")

    def test_form4797_action_prints_part_three_recap(self):
        payload = {"mode": "part3", "properties": [{"section": "1245", "proceeds": "12000",
                   "basis": "10000", "depreciation": "4000"}]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form4797", "synthetic-sale-part3.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["lines"]["32"], "2000.00")

    def test_schedule_j_action_prints_credit_and_other_tax_lines(self):
        payload = {"taxable_income": "100000.00", "credits": "100.00", "other_taxes": "25.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--schedule-j", "synthetic-schedule-j.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["6"], "100.00")
        self.assertEqual(result["12"], "20925.00")

    def test_bonus_depreciation_action_prints_allowance(self):
        payload = {"mode": "allowance", "tax_year": 2025, "depreciable_basis": "10000.00",
                   "acquired_after_jan19_2025": True, "long_production_or_aircraft": False}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--bonus-depreciation", "synthetic-bonus.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["allowance"], "10000.00")

    def test_form4562_action_prints_part_v_totals(self):
        payload = {"rows": [{"pct": "80", "h": "1000.00", "i": "500.00"}]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form4562", "synthetic-depreciation.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["part_v_totals"]["line28"], "1000.00")

    def test_form709_action_calculates_reviewed_gift_splitting(self):
        payload = {
            "tax_year": 2025, "gifts": {"Morgan": "23000.00"},
            "spouse_gifts": {"Morgan": "20000.00"},
            "gift_splitting": True, "future_interest": False,
            "gst_allocations": None,
            "gift_splitting_review": {
                "eligibility_confirmed": True,
                "spousal_consent_obtained": True,
                "all_calendar_year_gifts_included": True,
            },
        }
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form709", "synthetic-gift-splitting.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["donees"][0]["taxable_gift"], "2500.00")
        self.assertTrue(result["gift_splitting"])

    def test_form709_action_calculates_reviewed_direct_skip_gst(self):
        payload = {
            "tax_year": 2025, "gifts": {"grandchild": "40000.00"},
            "gift_splitting": False, "future_interest": False,
            "gst_allocations": {
                "prior_exemption_used": "0.00",
                "all_direct_skips_reviewed": True,
                "automatic_indirect_allocations": "0.00",
                "other_transfer_allocations": "0.00",
                "other_allocations_reviewed": True,
                "transfers": [{
                    "item_number": 1, "donee": "grandchild", "value": "40000.00",
                    "nontaxable_portion": "19000.00", "exemption_allocated": "10000.00",
                    "direct_skip_confirmed": True,
                }],
            },
        }
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form709", "synthetic-gst.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["gst"]["total_gst_tax"], "4401.60")

    def test_form706_action_calculates_reviewed_prior_spouse_dsue(self):
        payload = {
            "tax_year": 2025,
            "gross_estate": {key: "0.00" for key in (
                "real_estate", "stocks_and_bonds", "cash", "insurance", "joint_property",
                "business_interests", "transfers", "annuities", "trusts", "other_property")},
            "deductions": {key: "0.00" for key in (
                "debts", "mortgages", "funeral_expenses", "administration_expenses",
                "charitable_deduction", "marital_deduction", "other_deductions")},
            "adjusted_taxable_gifts": "0.00", "tax_review": {
                "gift_tax_payable": "0.00", "state_death_tax_deduction": "0.00",
                "dsue_amount": "1000000.00", "restored_exclusion_amount": "0.00",
                "applicable_credit_adjustment": "0.00", "foreign_death_tax_credit": "0.00",
                "prior_transfer_credit": "0.00", "pre1977_gift_tax_credit": "0.00",
                "canadian_protocol_credit": "0.00", "prior_payments": "0.00"},
            "prior_dsue_review": {
                "decedent_date_of_death": "2025-12-31",
                "decedent_was_surviving_spouse_confirmed": True,
                "all_elected_prior_spouses_included": True,
                "spouses": [{"name": "Prior spouse", "date_of_death": "2020-05-01",
                             "portability_election": True, "dsue_received": "1000000.00",
                             "uses": []}],
            },
        }
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form706", "synthetic-form706.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["prior_dsue"]["section_d"]["4"], "1000000.00")
        self.assertEqual(result["estate_tax"]["9b"], "1000000.00")

    def test_form4562_action_calculates_listed_property_depreciation(self):
        payload = {"rows": [{"business_use_pct":"80", "qualified_business_use_pct":"80",
            "cost_basis":"10000.00", "section_179":"0.00", "bonus":"0.00",
            "recovery_years":5, "convention":"half_year", "recovery_year":1,
            "property_kind":"other", "passenger_automobile":False,
            "no_recapture_required":True, "placed_in_service_date":"2025-03-01",
            "half_year_convention_confirmed":True}]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form4562", "synthetic-listed-property.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())["part_v_totals"]
        self.assertEqual(result["line26_h"], "1600.00")
        self.assertIn("publication_946", result["source_evidence"])

    def test_form4562_action_calculates_part_vi_amortization(self):
        payload = {"tax_year": 2025, "amortizations": [{
            "description": "Synthetic acquired goodwill", "code_section": "197",
            "amortizable_basis": "18000.00", "start_date": "2025-04",
            "amortization_months": 180, "basis_and_treatment_reviewed": True,
            "disposed": False,
        }]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form4562", "synthetic-amortization.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())["part_vi"]
        self.assertEqual((result["line42"], result["line43"], result["line44"]),
                         ("900.00", "0.00", "900.00"))

    def test_form4562_depreciation_action_prints_reviewed_asset_result(self):
        from taxora.form4562_depreciation import SCHEMA, SCOPE
        payload = {"schema": SCHEMA, "tax_year": 2025, "client_id": "CLIENT-SYN-001",
                   "return_id": "RET-SYN-001", "revision_id": "REV-SYN-001",
                   "scope": {key: True for key in SCOPE},
                   "assets": [{"asset_id": "ASSET-1", "description": "Synthetic equipment",
                               "basis": "10000.00", "business_use_percent": 100,
                               "placed_in_service_year": 2025, "recovery_years": 7}]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form4562-depreciation", "synthetic-depreciation-workpaper.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["total_depreciation"], "1429.00")

    def test_form8949_action_prints_schedule_d_totals(self):
        payload = {"rows": [{"box": "A", "description": "sample", "proceeds": "5000.00",
                              "cost": "3000.00", "adjustment": "0.00", "code": "",
                              "reviewed": True}]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form8949", "synthetic-capital.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["schedule_d_7"], "2000.00")

    def test_form1040_action_prints_tax_chain(self):
        lines = {name: "0.00" for name in ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8",
                                             "10", "12e", "13a", "13b", "16", "17", "19", "20",
                                             "23", "25d", "26", "27a", "28", "29", "30", "31")}
        lines.update({"1z": "50000.00", "12e": "15000.00", "16": "3500.00"})
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps({"lines": lines})))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1040", "synthetic-individual.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["18"], "3500.00")

    def test_form3800_action_prints_allowed_credit(self):
        payload = {"regular_tax": "10000.00", "amt": "0.00", "tmt": "0.00",
                   "ftc": "0.00", "other_10b": "0.00", "credits": "5000.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form3800", "synthetic-credit.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["allowed"], "5000.00")

    def test_form5329_action_prints_parts_and_schedule2_total(self):
        payload = {"parts": {"part1": {"1": "1000.00", "2": "0.00"},
                              "part3": {"9": "1000.00", "10": "0.00", "11": "0.00",
                                         "12": "0.00", "15": "0.00", "ira_value": "5000.00"}}}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form5329", "synthetic-retirement.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["lines"]["4"], "100.00")
        self.assertEqual(result["schedule2_line8"], "160.00")

    def test_form6251_action_prints_amt(self):
        payload = {"filing_status": "single", "agi": "300000.00", "line14": "20000.00",
                   "sch1a37": "0.00", "salt_addback": "0.00", "refund": "0.00",
                   "nol": "0.00", "regular_tax": "40000.00", "other_adjustments": {},
                   "net_capital_gain": "0.00", "qualified_dividends": "0.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form6251", "synthetic-amt.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["line11"], "9894.00")

    def test_form8960_action_prints_net_investment_tax(self):
        payload = {"nii": "10000.00", "magi": "250000.00", "status": "single"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form8960", "synthetic-niit.json"])
        self.assertEqual(code, 0)
        result=json.loads(output.getvalue())
        self.assertEqual(result["line17"],"380.00")
        self.assertEqual(result["line_candidates"]["14"],"200000.00")

    def test_schedules23_action_prints_schedule_totals(self):
        payload = {"schedule2": {"1a": "100.00", "8": "25.00"},
                   "schedule3": {"1": "50.00"}}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--schedules23", "synthetic-schedules.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["schedule2"]["21"], "25.00")
        self.assertEqual(result["schedule3"]["8"], "50.00")

    def test_form8995a_action_prints_qbi_lines(self):
        payload = {"trades": [{"name": "Trade A", "qbi": "100000.00", "w2": "0.00",
                                "ubia": "0.00", "sstb": False, "patron": "0.00"}],
                   "taxable_income": "150000.00", "filing_status": "single",
                   "reit_ptp": "0.00", "reit_ptp_carryforward": "0.00",
                   "net_capital_gain_and_qualified_dividends": "0.00", "dpad": "0.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form8995a", "synthetic-qbi.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["lines"]["39"], "20000.00")

    def test_form8582_action_prints_rental_limitations(self):
        payload = {"mode": "form", "filing_status": "single", "magi": "100000.00",
                   "rental_income": "0.00", "rental_loss": "-30000.00", "rental_prior": "0.00",
                   "other_income": "0.00", "other_loss": "0.00", "other_prior": "0.00",
                   "lived_with_spouse": False}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form8582", "synthetic-passive.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["line9"], "25000.00")

    def test_form8582_action_prints_split_form_passive_loss_allocation(self):
        payload = {"mode": "allocation", "filing_status": "single", "magi": "200000.00",
                   "activities": [{"name": "Capital activity", "kind": "other", "current": "-4000.00",
                       "prior": "0.00", "form": "Form 8949", "parts": [
                           {"form": "Form 8949 28% rate", "loss": "1000.00", "prior": "0.00", "income": "0.00"},
                           {"form": "Form 8949 non-28% rate", "loss": "3000.00", "prior": "0.00", "income": "0.00"}]}]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form8582", "synthetic-passive-allocation.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["part9"][0]["col_d"], "1000.00")
        self.assertEqual(result["part9"][1]["col_d"], "3000.00")

    def test_form8990_action_prints_interest_limitation(self):
        payload = {"current_bie": "40000.00", "carryforward": "0.00",
                   "taxable_income": "100000.00", "avg_gross_receipts": "50000000.00",
                   "bii": "0.00", "floor_plan": "0.00", "adjustments": {}}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form8990", "synthetic-interest.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["line30"], "30000.00")

    def test_form8990_action_prints_multi_year_rollforward(self):
        payload = {"mode": "rollforward", "years": [
            {"tax_year": 2025, "current_bie": "50000.00", "taxable_income": "100000.00",
             "avg_gross_receipts": "40000000.00", "bii": "0.00", "floor_plan": "0.00",
             "adjustments": {}},
            {"tax_year": 2026, "current_bie": "10000.00", "taxable_income": "200000.00",
             "avg_gross_receipts": "40000000.00", "bii": "0.00", "floor_plan": "0.00",
             "adjustments": {}}
        ]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form8990", "synthetic-interest-rollforward.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["years"][1]["carryforward_in"], "20000.00")

    def test_corporate_charitable_action_prints_limit_and_carryforward(self):
        payload = {"taxable_before_contributions": "100000.00", "nol_carryover": "0.00",
                   "contributions": "15000.00", "carryforward_in": "0.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--corporate-charitable", "synthetic-charity.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["deductible"], "10000.00")

    def test_corporate_nol_action_rolls_consecutive_years(self):
        payload = {"prior_balance": "100000.00", "years": [
            {"tax_year": 2025, "base": "50000.00", "generated": "0.00"},
            {"tax_year": 2026, "base": "0.00", "generated": "20000.00"}]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--corporate-nol", "synthetic-nol.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["carryover_out"], "80000.00")

    def test_corporate_charitable_action_rolls_consecutive_years(self):
        payload = {"mode": "rollforward", "years": [
            {"tax_year": 2025, "taxable_before_contributions": "100000.00",
             "nol_carryover": "0.00", "contributions": "15000.00"},
            {"tax_year": 2026, "taxable_before_contributions": "100000.00",
             "nol_carryover": "0.00", "contributions": "2000.00"}]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--corporate-charitable", "synthetic-charity-rollforward.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["years"][1]["carryforward_in"], "5000.00")

    def test_schedule_b_action_prints_interest_and_dividend_totals(self):
        payload = {"interest": [["Bank", "1000.00"]], "excludable": "0.00",
                   "dividends": [["Fund", "2000.00"]],
                   "part3": {"7a": False, "8": False}}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--schedule-b", "synthetic-schedule-b.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["line4"], "1000.00")
        self.assertTrue(result["part3_required"])

    def test_schedule_c_action_prints_profit(self):
        payload = {"gross_receipts": "10000.00", "returns": "500.00", "other_income": "0.00",
                   "cogs": "1000.00", "expenses": {}, "line27a": "0.00",
                   "other_expenses": [], "home_office": "0.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--schedule-c", "synthetic-schedule-c.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["line31"], "8500.00")

    def test_schedule_e_action_prints_rental_total(self):
        payload = {"mode": "part1", "properties": [
            {"name": "Rental", "rents": "12000.00", "royalties": "0.00",
             "expenses": {"5": "2000.00"}}]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--schedule-e", "synthetic-schedule-e.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["line26"], "10000.00")

    def test_schedule_se_action_prints_self_employment_tax(self):
        payload = {"line_1a": "10000.00", "line_1b": "0.00", "line_2": "0.00",
                   "line_5a": "0.00", "line_8a": "0.00", "line_8b": "0.00",
                   "line_8c": "0.00", "optional_method": False}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--schedule-se", "synthetic-schedule-se.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["lines"]["12"], "1412.96")

    def test_social_security_action_prints_taxable_benefits(self):
        payload = {"benefits": "20000.00", "status": "single", "other_income": "30000.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--social-security", "synthetic-social-security.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["taxable_benefits"], "9600.00")

    def test_form1065_schedules_action_aggregates_supported_k1_boxes(self):
        payload = {"mode": "schedule-k", "partners": [
            {"1": "1000.00", "5": "20.00"}, {"1": "500.00", "5": "10.00"}]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1065-schedules", "synthetic-1065-schedules.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["1"], "1500.00")
        self.assertEqual(json.loads(output.getvalue())["5"], "30.00")

    def test_credits_action_prints_schedule_8812_candidates(self):
        from taxora.individual_credits import digest
        payload = {"schema": "taxora/reviewed-child-credits/3", "tax_year": 2025,
                   "client_id": "demo", "revision_id": "r1", "source_document_id": "credits:review",
                   "filing_status": "single", "scope_reviewed": True,
                   "ordinary_earned_income_reviewed": True, "no_prior_disallowance_reviewed": True,
                   "agi": "50000.00",
                   "magi": "50000.00", "filers": [{"owner_id": "p1", "role": "taxpayer",
                   "tin_status": "valid_ssn", "reviewed": True}], "dependents": [],
                   "line18_tax": "10000.00", "schedule3_line8": "0.00",
                   "credit_limit_schedule3": {k: "0.00" for k in ("1", "2", "3", "4", "5b", "6d", "6f", "6l", "6m")},
                   "earned_income": "50000.00",
                   "social_medicare_withheld": "0.00", "half_se_tax": "0.00", "eitc": "0.00",
                   "excess_ss_credit": "0.00", "worksheet_b": {"reviewed": True,
                   "claims": {"mortgage_interest": False, "adoption": False,
                   "residential_clean_energy": False, "dc_homebuyer": False},
                   "form2555_filed": False, "schedule2_lines": {"5": "0", "6": "0", "13": "0"},
                   "schedule3_lines": {"5a": "0", "6c": "0", "6g": "0", "6h": "0", "11": "0"},
                   "line27a": "0.00", "form8959_lines": {"7": "0", "13": "0", "22": "0"},
                   "rrta_not_applicable_reviewed": True},
                   "controls": {"source_document_id": "credits:control",
                   "ctc_count": 0, "odc_count": 0, "19": "0.00", "28": "0.00", "reviewed": True}}
        payload["pin"] = digest(payload)
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--individual-credits", "synthetic-credits.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["return_line_candidates"]["1040.19"], "0.00")

    def test_form1120s_schedules_action_prints_schedule_k_line18(self):
        payload = {"mode": "k", "items": {key: "0.00" for key in
                   ("1", "2", "3c", "4", "5a", "6", "7", "8a", "9", "10",
                    "11", "12a", "12b", "12c", "12d", "12e", "16f")}}
        payload["items"]["1"] = "1000.00"
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1120s-schedules", "synthetic-1120s-schedules.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["line18"], "1000.00")

    def test_form4835_action_prints_net_farm_rental_income(self):
        payload = {"income": {"1": "10000.00"}, "expenses": {"8": "2500.00"}}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form4835", "synthetic-4835.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["line32"], "7500.00")

    def test_texas_franchise_action_prints_tax(self):
        payload = {"total_revenue": "5000000.00", "tx_gross_receipts": "5000000.00",
                   "everywhere_gross_receipts": "5000000.00", "cogs": "1000000.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--tx-franchise", "synthetic-tx.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["tax"], "26250.00")

    def test_mississippi_corporate_action_prints_income_and_franchise_tax(self):
        payload = {"taxable_income": "20000.00", "capital": "150000.00",
                   "assessed_property_value": "0.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--ms-corporate", "synthetic-ms.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["income_tax"], "700.00")
        self.assertEqual(result["franchise_tax"], "37.50")

    def test_mississippi_corporate_action_uses_assessed_property_floor(self):
        payload = {"taxable_income": "20000.00", "capital": "150000.00",
                   "assessed_property_value": "300000.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--ms-corporate", "synthetic-ms.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["franchise_tax"], "150.00")

    def test_mississippi_corporate_action_prints_full_settlement(self):
        payload = {
            "mode": "return", "taxable_income": "30000", "capital": "300000",
            "assessed_property_value": "300000", "franchise_credit": "50",
            "income_credit": "200", "prior_overpayment": "100",
            "estimated_payments": "500", "pte_credit": "0",
            "estimated_tax_penalty": "10", "interest": "5",
            "late_payment_penalty": "3", "late_filing_penalty": "0",
            "overpayment_to_next_year": "0",
        }
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--ms-corporate", "synthetic-ms.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["lines"]["19"], "518.00")

    def test_mississippi_corporate_action_calculates_form_83_122_income(self):
        amount_fields = {
            "federal_taxable_income": "100000", "state_income_taxes": "0",
            "other_state_interest": "0", "depletion_excess": "0",
            "federal_capital_loss": "0", "federal_special_depreciation": "0",
            "other_additions": "0", "us_obligation_interest": "0",
            "credit_wage_reduction": "0", "flow_through_income": "0",
            "contracting_mineral_income": "0", "state_depreciation_difference": "0",
            "other_deductions": "0", "nonbusiness_income_adjustment": "0",
            "nonbusiness_income_mississippi": "0", "flow_through_income_mississippi": "0",
            "contracting_mineral_income_mississippi": "0", "credit_adjustments": "0",
            "capital_loss_deduction": "0", "other_mississippi_adjustments": "0",
            "nol_deduction": "0", "income_exemption": "0",
        }
        payload = {"mode": "income", **amount_fields,
                   "all_income_mississippi": True, "apportionment_ratio": None}
        output = io.StringIO()
        from unittest.mock import patch
        with (
            patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))),
            contextlib.redirect_stdout(output),
        ):
            code = main(["--ms-corporate", "synthetic-ms.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["lines"]["30"], "100000")
        self.assertFalse(result["return_complete"])

    def test_mississippi_individual_action_prints_reviewed_return(self):
        from test_state_ms_individual import reviewed_inputs
        payload = reviewed_inputs(line38=40000, line24=1000)
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--ms-individual", "synthetic-ms-individual.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["lines"]["line17"], "954.80")
        self.assertFalse(result["can_file"])

    def test_louisiana_action_prints_individual_tax(self):
        payload = {"mode": "individual", "year": 2025, "filing_status": 1,
                   "line7": 100000, "line9d": 0}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--la-tax", "synthetic-la.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["line11"], 2625)

    def test_corporate_schedules_action_prints_m1_reconciliation(self):
        payload = {"mode": "m1", "net_income_per_books": "10000.00",
                   "federal_income_tax_per_books": "1000.00", "excess_capital_losses": "0.00",
                   "income_not_recorded_on_books": "0.00", "expenses_not_deducted": "0.00",
                   "income_on_books_not_on_return": "0.00", "deductions_not_charged_to_books": "0.00"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--corporate-schedules", "synthetic-corporate-schedules.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["10"], "11000.00")

    def test_corporate_schedules_action_prints_m3_part2_summary(self):
        payload = {
            "mode": "m3-summary",
            "line26": {"a": "100.00", "b": "0.00", "c": "0.00", "d": "100.00"},
            "line27": {"a": "-100.00", "b": "0.00", "c": "0.00", "d": "-100.00"},
            "line28": {"a": "0.00", "b": "0.00", "c": "0.00", "d": "0.00"},
            "part1_line11": "0.00", "page1_line28": "0.00",
        }
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--corporate-schedules", "synthetic-corporate-schedules.json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["line29a"]["d"], "0.00")
        self.assertEqual(result["line30"], result["line29a"])

    def test_corporate_schedules_action_prints_m3_part2_income_total(self):
        payload = {"mode": "m3-income-total", "lines": {
            str(number): {"a": "0.00", "b": "0.00", "c": "0.00", "d": "0.00"}
            for number in range(1, 26)
        }}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--corporate-schedules", "synthetic-corporate-schedules.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue()), {
            "a": "0.00", "b": "0.00", "c": "0.00", "d": "0.00"})

    def test_corporate_schedules_action_prints_m3_part3_expense_total(self):
        payload = {"mode": "m3-expense-total", "lines": {
            str(number): {"a": "0.00", "b": "0.00", "c": "0.00", "d": "0.00"}
            for number in range(1, 39)
        }}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--corporate-schedules", "synthetic-corporate-schedules.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue()), {
            "line39": {"a": "0.00", "b": "0.00", "c": "0.00", "d": "0.00"},
            "part2_line27": {"a": "0.00", "b": "0.00", "c": "0.00", "d": "0.00"},
        })

    def test_form1040_print_action_renders_captioned_draft(self):
        payload = {"values": {"11a": "50000.00", "15": "30000.00"},
                   "extra": ["Schedule A"]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1040-print", "synthetic-1040-print.json"])
        self.assertEqual(code, 0)
        text = output.getvalue()
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("Schedule A (Sequence No. 07)", text)

    def test_form1041_print_action_renders_reviewed_summary(self):
        result = {line: "0.00" for line in ("9", "16", "17", "18", "19", "20", "21", "22", "23", "24")}
        payload = {"result": result, "entity_type": "simple trust"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1041-print", "synthetic-1041-print.json"])
        self.assertEqual(code, 0)
        self.assertIn("DRAFT - NOT FOR FILING", output.getvalue())
        self.assertIn("Form 1041 (2025) - simple trust", output.getvalue())

    def test_form1120_print_action_renders_draft_page_one(self):
        payload = {"lines": {"1c": "990000.00", "3": "590000.00", "11": "598000.00",
                   "27": "200000.00", "28": "398000.00", "29c": "0.00", "30": "398000.00",
                   "31": "83580.00", "35": "0.00", "36": "0.00"},
                   "entity_name": "Synthetic C Corp", "ein": "00-0000000"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1120-print", "synthetic-1120-print.json"])
        self.assertEqual(code, 0)
        self.assertIn("DRAFT - NOT FOR FILING", output.getvalue())
        self.assertIn("398000.00", output.getvalue())

    def test_form1120_print_action_can_append_schedule_j(self):
        payload = {"lines": {"31": "20925.00"},
                   "schedule_j": {"1a": "21000.00", "2": "21000.00", "4": "21000.00",
                                  "5a": "100.00", "5b": "0.00", "5c": "0.00", "5d": "0.00",
                                  "5e": "0.00", "5f": "0.00", "6": "100.00", "7": "20900.00",
                                  "9": "25.00", "10": "25.00", "11a": "20925.00", "12": "20925.00"},
                   "entity_name": "Synthetic C Corp", "ein": "00-0000000"}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1120-print", "synthetic-1120-print-with-j.json"])
        self.assertEqual(code, 0)
        self.assertIn("Schedule J", output.getvalue())
        self.assertIn("20925.00", output.getvalue())

    def test_form1120s_print_action_renders_draft_page_one(self):
        payload = {"lines": {key: "0.00" for key in ("1c", "3", "6", "21", "22", "23c", "24z", "25", "26", "27")},
                   "entity_name": "Synthetic S Corp", "ein": "00-0000000"}
        payload["lines"]["22"] = "5000.00"
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1120s-print", "synthetic-1120s-print.json"])
        self.assertEqual(code, 0)
        self.assertIn("DRAFT - NOT FOR FILING", output.getvalue())
        self.assertIn("5,000.00", output.getvalue())

    def test_form1120s_print_action_can_append_schedule_k1(self):
        payload = {"lines": {key: "0.00" for key in ("1c", "3", "6", "21", "22", "23c", "24z", "25", "26", "27")}, "entity_name": "Synthetic S Corp",
                   "ein": "00-0000000", "k1": {"shareholder": "Synthetic Holder",
                   "lines": {"1": "5000.00"}}}
        payload["lines"]["22"] = "5000.00"
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1120s-print", "synthetic-1120s-print-with-k1.json"])
        self.assertEqual(code, 0)
        self.assertIn("Schedule K-1 (Form 1120-S)", output.getvalue())
        self.assertIn("5000.00", output.getvalue())

    def test_form1065_print_action_renders_draft_page_one(self):
        keys = ("1c", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13",
                "14", "15", "16c", "17", "18", "19", "20", "21", "22", "23")
        payload = {"lines": {key: "0.00" for key in keys}}
        payload["lines"]["1c"] = "208000.00"
        payload["lines"]["3"] = "208000.00"
        payload["lines"]["8"] = "208000.00"
        payload["lines"]["23"] = "208000.00"
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1065-print", "synthetic-1065-print.json"])
        self.assertEqual(code, 0)
        self.assertIn("DRAFT - NOT FOR FILING", output.getvalue())
        self.assertIn("208000.00", output.getvalue())

    def test_form1065_print_action_can_append_schedule_k1(self):
        keys = ("1c", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13",
                "14", "15", "16c", "17", "18", "19", "20", "21", "22", "23")
        payload = {"lines": {key: "0.00" for key in keys},
                   "k1": {"partner_name": "Synthetic Partner", "amounts": {"1": "100.00"}}}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1065-print", "synthetic-1065-print-with-k1.json"])
        self.assertEqual(code, 0)
        self.assertIn("Schedule K-1 (Form 1065)", output.getvalue())
        self.assertIn("100.00", output.getvalue())

    def test_form1065_schedules_action_validates_k2_k3_items(self):
        payload = {"mode": "k2k3", "items": [{"form": "K-3", "part": "II", "line": "1",
                   "amount": "100.00", "source": "foreign", "country_code": "CA",
                   "category": "passive category income"}]}
        output = io.StringIO()
        from unittest.mock import patch
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--form1065-schedules", "synthetic-k2-k3.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["items"][0]["country_code"], "CA")
    def test_coverage_does_not_imply_supported_year(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(["--coverage", "--year", "2023", "--form", "1120-H"])
        data = json.loads(output.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(data["calculation"], "unsupported")
        self.assertFalse(data["return_complete"])

    def test_json_duplicate_and_float_values_are_rejected(self):
        for value in ('{"tax_year":2024,"tax_year":2023}',
                      '{"amount":1.10}', '{"amount":NaN}'):
            path = Mock()
            path.open.return_value = contextlib.nullcontext(io.StringIO(value))
            with self.subTest(value=value), self.assertRaises(ValueError):
                _json_file(path)

    def test_prepare_import_requires_selected_entity(self):
        error = io.StringIO()
        with contextlib.redirect_stderr(error):
            code = main(["--prepare-import", "not-read.json"])
        self.assertEqual(code, 1)
        self.assertIn("--company-id", error.getvalue())

class MalformedReferenceCLITests(unittest.TestCase):
    def test_malformed_source_references_produce_clean_cli_error(self):
        from unittest.mock import patch
        for value in (1, True, False, "", [], [["interest", "manual:x"]]):
            with self.subTest(value=value):
                raw = json.dumps({"tax_year": 2024, "form": "1120-H", "inputs": {}, "input_sources": value})
                error, output = io.StringIO(), io.StringIO()
                with patch("pathlib.Path.open",
                        return_value=contextlib.nullcontext(io.StringIO(raw))), contextlib.redirect_stderr(error), contextlib.redirect_stdout(output):
                    code = main(["--calculate", "synthetic-input.json"])
                self.assertEqual(code, 1)
                self.assertIn("source", error.getvalue().lower())
