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
        from test_excess_business_loss import fixture as form461_fixture
        from taxora.excess_business_loss import review_record
        from taxora.individual_payroll import digest
        q=form461_fixture()
        q["additional_items"]=[x for x in q["additional_items"]
            if x["kind"] not in ("other_business_income","other_business_deduction")]
        q["line_controls"]["8"]["amount"]="0"
        ebl_record={"questionnaire":q,"source_digest":digest(q)}
        reviewed=review_record(ebl_record)
        self.assertEqual(reviewed["outputs"]["schedule1_line8p_candidate"],"167000.00")
        from test_individual_nol import fixture as nol_fixture, refresh as refresh_nol, run as run_nol
        nq=nol_fixture(-195750,[],0)
        nq["form461"]=q;nq["form461_digest"]=ebl_record["source_digest"]
        nq["controls"]["schedule1_line8p"]["amount"]="167000"
        refresh_nol(nq)
        nol_record={"questionnaire":nq,"source_digest":digest(nq)}
        nol=run_nol(nq)
        income={"client_id":q["client_id"],"revision_id":q["revision_id"],
            "filing_status":q["filing_status"],"1040_line_candidates":{"7a":"40000.00","8":"0.00"}}
        form4797={"part1_2":{"lines":{"18b":"-20000.00"},"schedule_d_long_term_gain":"0.00"}}
        result=bind_schedule_c_e({"7a":"40000.00","8":"-318000.00"},
            {"line31":"-600000.00"},{"total":{"line41":"135000.00"}},income,
            form4797_result=form4797,form461_result=reviewed,form172_result=nol,
            form461_record=ebl_record,form172_record=nol_record)
        self.assertEqual(result["line8"],"-318000.00")
        self.assertEqual(result["source_line_candidates"]["form461_line8p"],"167000.00")

    def test_real_reviewed_form461_calculation_routes_line8p(self):
        from test_excess_business_loss import fixture as form461_fixture
        from taxora.excess_business_loss import review_record
        from taxora.individual_payroll import digest
        questionnaire=form461_fixture()
        reviewed=review_record({"questionnaire":questionnaire,"source_digest":digest(questionnaire)})
        self.assertEqual(reviewed["outputs"]["schedule1_line8p_candidate"],"162000.00")
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"8":"-303000.00"},{"line31":"-600000.00"},
                {"total":{"line41":"135000.00"}},form461_result=reviewed)

    def test_form461_must_reconcile_to_schedule_c_and_e(self):
        form461={"component_reconciled":True,"line_candidates":{"2":"-99.00","5":"-200.00"},
            "outputs":{"schedule1_line8p_candidate":"150.00"}}
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"8":"-150.00"},{"line31":"-100.00"},
                {"total":{"line41":"-200.00"}},form461_result=form461)

    def test_form461_full_return_components_must_be_explicitly_reconciled(self):
        # A component_reconciled flag only validates Form 461's own controls;
        # it cannot prove lines 3, 4, 6, or 8 match the assembled return.
        from test_excess_business_loss import fixture as form461_fixture
        from taxora.excess_business_loss import review_record
        from taxora.individual_payroll import digest
        q=form461_fixture();reviewed=review_record({"questionnaire":q,"source_digest":digest(q)})
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"7a":"250.00","8":"-300.00"},
                {"line31":"-600000.00"},{"total":{"line41":"135000.00"}},
                form461_result=reviewed)

    def test_form461_stale_digest_and_unlinked_other_sources_fail_closed(self):
        from test_excess_business_loss import fixture as form461_fixture
        from taxora.excess_business_loss import review_record
        from taxora.individual_payroll import digest
        q=form461_fixture()
        ebl_record={"questionnaire":q,"source_digest":digest(q)}
        reviewed=review_record(ebl_record)
        reviewed["input_digest"]="0"*64
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"7a":"40000.00","8":"0.00"},
                {"line31":"-600000.00"},{"total":{"line41":"135000.00"}},
                form461_result=reviewed,form461_record=ebl_record)

    def test_form172_must_reconcile_prior_nol_once_to_schedule1_line8a(self):
        from test_excess_business_loss import fixture as form461_fixture
        from taxora.excess_business_loss import review_record as review_461
        from taxora.individual_payroll import digest
        eq=form461_fixture()
        eq["additional_items"]=[x for x in eq["additional_items"]
            if x["kind"] not in ("other_business_income","other_business_deduction")]
        eq["line_controls"]["8"]["amount"]="0"
        ebl_record={"questionnaire":eq,"source_digest":digest(eq)}
        ebl=review_461(ebl_record)
        from test_individual_nol import fixture as nol_fixture, refresh as refresh_nol, vintage, run as run_nol
        nq=nol_fixture(100000,[vintage(2021,100000)],80000)
        nq["form461"]=eq;nq["form461_digest"]=digest(eq)
        nq["controls"]["schedule1_line8p"]["amount"]="167000"
        refresh_nol(nq)
        nol_record={"questionnaire":nq,"source_digest":digest(nq)}
        nol=run_nol(nq)
        income={"client_id":eq["client_id"],"revision_id":eq["revision_id"],
            "filing_status":eq["filing_status"],"1040_line_candidates":{"7a":"40000.00","8":"0.00"}}
        form4797={"part1_2":{"lines":{"18b":"-20000.00"},"schedule_d_long_term_gain":"0.00"}}
        result=bind_schedule_c_e({"7a":"40000.00","8a":"-80000.00","8":"-398000.00"},
            {"line31":"-600000.00"},{"total":{"line41":"135000.00"}},income,
            form4797_result=form4797,form461_result=ebl,form172_result=nol,
            form461_record=ebl_record,form172_record=nol_record)
        self.assertEqual(result["line8"],"-398000.00")
        self.assertEqual(result["source_line_candidates"]["form172_line8a"],"-80000.00")
        self.assertEqual(result["source_line_candidates"]["form461_line8p"],"167000.00")
        nol["source_digests"]["form461_digest"]="0"*64
        with self.assertRaises(DiagnosticError):
            bind_schedule_c_e({"7a":"40000.00","8a":"-80000.00","8":"-398000.00"},
                {"line31":"-600000.00"},{"total":{"line41":"135000.00"}},income,
                form4797_result=form4797,form461_result=ebl,form172_result=nol,
                form461_record=ebl_record,form172_record=nol_record)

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
