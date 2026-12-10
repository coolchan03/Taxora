import unittest

from taxora.form1040_schedule1_wiring import bind_schedule_c_e
from taxora.diagnostics import DiagnosticError


class Schedule1IncomeBridgeTests(unittest.TestCase):
    def test_positive_schedule_c_and_e_total(self):
        result=bind_schedule_c_e({"8":"0.00"},{"line31":"1000.00"},
            {"total":{"line41":"500.00"}})
        self.assertEqual(result["line8"],"1500.00")
        self.assertEqual(result["source_line_candidates"],{
            "schedule_c_line31":"1000.00","schedule_e_line41":"500.00"})
        self.assertEqual(result["source"]["sha256"],
            "8dafec719f6a4716c259a2bdaca546d9bb9e262d1eabef885fe116a7327458fa")
        self.assertFalse(result["can_file"])

    def test_income_workpaper_must_include_exact_schedule_c_and_e_total(self):
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"8":"1500.00"},{"line31":"1000.00"},
                {"total":{"line41":"500.00"}},
                {"1040_line_candidates":{"8":"1600.00"}})

    def test_losses_require_limitations_before_posting(self):
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"8":"0.00"},{"line31":"-100.00"})

    def test_form461_addback_is_composed_and_reconciled_to_schedule_sources(self):
        form461={"component_reconciled":True,"line_candidates":{"2":"-100.00","5":"-200.00"},
            "outputs":{"schedule1_line8p_candidate":"150.00"}}
        result=bind_schedule_c_e({"8":"-150.00"},{"line31":"-100.00"},
            {"total":{"line41":"-200.00"}},form461_result=form461)
        self.assertEqual(result["line8"],"-150.00")
        self.assertEqual(result["source_line_candidates"]["form461_line8p"],"150.00")

    def test_real_reviewed_form461_calculation_routes_line8p(self):
        from test_excess_business_loss import fixture as form461_fixture
        from taxora.excess_business_loss import review_record
        from taxora.individual_payroll import digest
        questionnaire=form461_fixture()
        reviewed=review_record({"questionnaire":questionnaire,"source_digest":digest(questionnaire)})
        self.assertEqual(reviewed["outputs"]["schedule1_line8p_candidate"],"162000.00")
        result=bind_schedule_c_e({"8":"-303000.00"},{"line31":"-600000.00"},
            {"total":{"line41":"135000.00"}},form461_result=reviewed)
        self.assertEqual(result["line8"],"-303000.00")

    def test_form461_must_reconcile_to_schedule_c_and_e(self):
        form461={"component_reconciled":True,"line_candidates":{"2":"-99.00","5":"-200.00"},
            "outputs":{"schedule1_line8p_candidate":"150.00"}}
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"8":"-150.00"},{"line31":"-100.00"},
                {"total":{"line41":"-200.00"}},form461_result=form461)
        form461["line_candidates"]["2"]="-100.00"
        form461["line_candidates"]["5"]="-199.00"
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"8":"-150.00"},{"line31":"-100.00"},
                {"total":{"line41":"-200.00"}},form461_result=form461)

    def test_form461_is_required_to_post_a_schedule_c_or_e_loss(self):
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"8":"-100.00"},{"line31":"-100.00"},form461_result={})

    def test_other_direct_line8_amount_must_be_explicitly_composed(self):
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"8":"2000.00"},{"line31":"1000.00"})

    def test_form4797_ordinary_gain_routes_as_schedule1_line4(self):
        form4797={"part1_2":{"lines":{"18b":"250.00"},"schedule_d_long_term_gain":"0.00"}}
        result=bind_schedule_c_e({"8":"0.00"},form4797_result=form4797)
        self.assertEqual(result["line4"],"250.00")
        self.assertEqual(result["line8"],"250.00")

    def test_form4797_long_term_gain_requires_matching_schedule_d_line11(self):
        form4797={"part1_2":{"lines":{"18b":"250.00"},"schedule_d_long_term_gain":"500.00"}}
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"8":"0.00"},form4797_result=form4797)
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"8":"0.00"},form4797_result=form4797,
                schedule_d_result={"carry_in_lines":{"11":"499.00"}})
        result=bind_schedule_c_e({"8":"0.00"},form4797_result=form4797,
            schedule_d_result={"carry_in_lines":{"11":"500.00"}})
        self.assertEqual(result["line8"],"250.00")


if __name__=="__main__":
    unittest.main()
