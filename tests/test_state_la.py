import unittest
from taxora.diagnostics import DiagnosticError
from taxora.state_la import (
    la_status, individual_income_tax, individual_return, corporate_income_tax,
    LaUnsupported, LaInvalidInput, IT540_SOURCE_EVIDENCE,
)


class LaStatusTests(unittest.TestCase):
    def test_2025_individual_and_corporate_are_pinned(self):
        self.assertEqual(la_status("individual", 2025)["status"], "pinned_2025")
        self.assertEqual(la_status("corporate", 2025)["status"], "pinned_2025")

    def test_other_years_are_unsupported_with_diagnostic(self):
        info = la_status("individual", 2026)
        self.assertEqual(info["status"], "unsupported")
        self.assertIn("2026", info["reason"])
        self.assertEqual(la_status("corporate", 2024)["status"], "unsupported")

    def test_unknown_kind_refused(self):
        with self.assertRaises(LaInvalidInput):
            la_status("franchise", 2025)


class LaIndividualTests(unittest.TestCase):
    def test_single_standard_deduction_and_flat_rate(self):
        r = individual_income_tax(2025, 1, 50000)
        self.assertEqual(r["line8"], 12500)
        self.assertEqual(r["line10"], 37500)
        self.assertEqual(r["line11"], 1125)

    def test_joint_standard_deduction(self):
        r = individual_income_tax(2025, 2, 50000)
        self.assertEqual(r["line8"], 25000)
        self.assertEqual(r["line11"], 750)

    def test_excess_federal_itemized_reduces_taxable_income(self):
        r = individual_income_tax(2025, 1, 50000, line9d=5000)
        self.assertEqual(r["line10"], 32500)
        self.assertEqual(r["line11"], 975)

    def test_rounds_half_up_to_nearest_dollar(self):
        # line10 = 50 -> 1.50 -> 2
        self.assertEqual(individual_income_tax(2025, 1, 12550)["line11"], 2)
        # line10 = 17517 -> 525.51 -> 526
        self.assertEqual(individual_income_tax(2025, 1, 30017)["line11"], 526)

    def test_negative_taxable_income_clamps_to_zero(self):
        r = individual_income_tax(2025, 1, 4000)
        self.assertEqual(r["line10"], 0)
        self.assertEqual(r["line11"], 0)

    def test_unknown_filing_status_refused(self):
        with self.assertRaises(LaInvalidInput):
            individual_income_tax(2025, 6, 50000)

    def test_non_integer_inputs_refused(self):
        with self.assertRaises(LaInvalidInput):
            individual_income_tax(2025, 1, 50000.5)
        with self.assertRaises(LaInvalidInput):
            individual_income_tax(2025, 1, True)

    def test_negative_excess_itemized_refused(self):
        with self.assertRaises(LaInvalidInput) as ctx:
            individual_income_tax(2025, 1, 50000, line9d=-1)
        self.assertEqual(ctx.exception.diagnostic.line, "9D")
        self.assertEqual(ctx.exception.diagnostic.form, "Louisiana IT-540")

    def test_other_year_refused_with_diagnostic(self):
        with self.assertRaises(LaUnsupported) as ctx:
            individual_income_tax(2026, 1, 50000)
        self.assertIn("2026", str(ctx.exception))
        self.assertIsInstance(ctx.exception, DiagnosticError)
        self.assertEqual(ctx.exception.diagnostic.form, "Louisiana IT-540")
        self.assertEqual(ctx.exception.diagnostic.line, "tax year")
        self.assertTrue(ctx.exception.diagnostic.fix)

    def test_result_carries_source_lines(self):
        r = individual_income_tax(2025, 1, 50000)
        self.assertIn("IT-540", " ".join(r["sources"]))

    def test_official_form_sources_are_hash_pinned(self):
        self.assertEqual(len(IT540_SOURCE_EVIDENCE), 2)
        self.assertTrue(all(len(source["sha256"]) == 64 and source["url"].startswith("https://dam.ldr.la.gov/")
                            for source in IT540_SOURCE_EVIDENCE))

    def test_reviewed_return_calculates_credit_payment_and_settlement_lines(self):
        inputs = {key: 0 for key in (
            "line12", "line14", "line15", "line16", "line17", "line21", "line23a",
            "line23b", "line26", "line27", "line28", "line29", "line30", "line33",
            "line35", "line37", "line40", "line41", "line42", "line43", "line44",
            "line45", "line46")}
        inputs.update(line7=50000, line9d=0, federal_filing_required=True,
                      line16=100, line27=1500, line29=200)
        result = individual_return(2025, 1, inputs)
        self.assertEqual(result["lines"]["line11"], 1125)
        self.assertEqual(result["lines"]["line18"], 100)
        self.assertEqual(result["lines"]["line24"], 1025)
        self.assertEqual(result["lines"]["line31"], 1700)
        self.assertEqual(result["lines"]["line32"], 675)
        self.assertEqual(result["lines"]["line38"], 675)
        self.assertEqual(result["lines"]["line47"], 0)
        self.assertFalse(result["can_file"])

    def test_refund_credits_and_overpayment_limits_are_reconciled(self):
        inputs = {key: 0 for key in (
            "line12", "line14", "line15", "line16", "line17", "line21", "line23a",
            "line23b", "line26", "line27", "line28", "line29", "line30", "line33",
            "line35", "line37", "line40", "line41", "line42", "line43", "line44",
            "line45", "line46")}
        inputs.update(line7=20000, line9d=0, federal_filing_required=True,
                      line14=1000, line21=500, line35=300, line37=200)
        lines = individual_return(2025, 1, inputs)["lines"]
        self.assertEqual((lines["line13"], lines["line19"], lines["line20"]), (225, 0, 775))
        self.assertEqual((lines["line21"], lines["line22"], lines["line24"]), (0, 0, 0))
        self.assertEqual((lines["line31"], lines["line32"], lines["line36"]), (775, 775, 475))
        self.assertEqual((lines["line38"], lines["line39"], lines["line47"]), (275, 0, 0))

    def test_no_federal_filing_returns_zero_tax_line_after_priority_one_credit(self):
        inputs = {key: 0 for key in (
            "line12", "line14", "line15", "line16", "line17", "line21", "line23a",
            "line23b", "line26", "line27", "line28", "line29", "line30", "line33",
            "line35", "line37", "line40", "line41", "line42", "line43", "line44",
            "line45", "line46")}
        inputs.update(line7=50000, line9d=0, federal_filing_required=False)
        self.assertEqual(individual_return(2025, 1, inputs)["lines"]["line13"], 0)

    def test_complete_inputs_and_refund_bounds_are_required(self):
        with self.assertRaises(LaInvalidInput):
            individual_return(2025, 1, {"line7": 50000, "line9d": 0})
        inputs = {key: 0 for key in (
            "line12", "line14", "line15", "line16", "line17", "line21", "line23a",
            "line23b", "line26", "line27", "line28", "line29", "line30", "line33",
            "line35", "line37", "line40", "line41", "line42", "line43", "line44",
            "line45", "line46")}
        inputs.update(line7=50000, line9d=0, federal_filing_required=True, line27=2000, line37=1000)
        with self.assertRaises(LaInvalidInput) as ctx:
            individual_return(2025, 1, inputs)
        self.assertEqual(ctx.exception.diagnostic.line, "37")

    def test_excess_line33_penalty_routes_to_line39_and_requires_zero_lines43_to45(self):
        inputs = {key: 0 for key in (
            "line12", "line14", "line15", "line16", "line17", "line21", "line23a",
            "line23b", "line26", "line27", "line28", "line29", "line30", "line33",
            "line35", "line37", "line40", "line41", "line42", "line43", "line44",
            "line45", "line46")}
        inputs.update(line7=50000, line9d=0, federal_filing_required=True, line33=100,
                      line43=1)
        with self.assertRaises(LaInvalidInput) as ctx:
            individual_return(2025, 1, inputs)
        self.assertEqual(ctx.exception.diagnostic.line, "43-45")
        inputs["line43"] = 0
        lines = individual_return(2025, 1, inputs)["lines"]
        self.assertEqual((lines["line34"], lines["line39"], lines["line47"]), (0, 1225, 1225))


class LaCorporateTests(unittest.TestCase):
    def test_flat_5_5_percent_for_2025_periods(self):
        r = corporate_income_tax(2025, 100000)
        self.assertEqual(r["rate"], "0.055")
        self.assertEqual(r["tax"], 5500)

    def test_rounds_half_up(self):
        self.assertEqual(corporate_income_tax(2025, 10)["tax"], 1)  # 0.55 -> 1
        self.assertEqual(corporate_income_tax(2025, 1)["tax"], 0)   # 0.055 -> 0

    def test_negative_taxable_income_gives_zero_with_flag(self):
        r = corporate_income_tax(2025, -5000)
        self.assertEqual(r["tax"], 0)
        self.assertTrue(r["negative_taxable_income"])

    def test_other_period_years_refused(self):
        with self.assertRaises(LaUnsupported):
            corporate_income_tax(2026, 100000)

    def test_non_integer_income_refused(self):
        with self.assertRaises(LaInvalidInput):
            corporate_income_tax(2025, 1000.0)


if __name__ == "__main__":
    unittest.main()
