import unittest

from taxora.form8863 import calculate, digest
from taxora.individual_payroll import WorkpaperError


def student(student_id="s1", kind="aotc", expenses="4000", *, eligible=True):
    return {
        "student_id": student_id,
        "source_document_id": "student:" + student_id,
        "credit_type": kind,
        "qualified_expenses_paid": expenses,
        "tax_free_assistance_2025": "0",
        "tax_free_assistance_2026_before_filing": "0",
        "refunds_before_filing": "0",
        "eligible_institution_reviewed": eligible,
        "eligible_expenses_reviewed": eligible,
        "form1098t_compliance_reviewed": eligible,
        "tin_issued_by_due_date_reviewed": eligible,
        "aotc_facts": None if kind == "llc" else {
            "prior_claim_years": 0,
            "half_time_credential_program": True,
            "completed_first_four_years": False,
            "controlled_substance_felony": False,
            "institution_ein_reviewed": True,
        },
        "reviewed": True,
    }


def fixture(students=None, *, magi="50000", line18="10000", priority=None,
            status="single", taxpayer_age=30, full_time=False, earned="0",
            support="0", parent_alive=False, claimant_tin=True):
    return {
        "schema": "taxora/reviewed-form8863/1",
        "tax_year": 2025,
        "client_id": "demo",
        "revision_id": "r1",
        "source_document_id": "8863:review",
        "filing_status": status,
        "claimant_eligibility_reviewed": True,
        "claimant_tin_issued_by_due_date_reviewed": claimant_tin,
        "magi": magi,
        "line18_tax": line18,
        "schedule3_lines": {k: "0" for k in ("1", "2", "4", "5a", "5b", "6a", "6b", "6c", "6d", "6e", "6f", "6g", "6h", "6i", "6j", "6k", "6l", "6m", "6z")} if priority is None else {
            **{k: "0" for k in ("1", "2", "4", "5a", "5b", "6a", "6b", "6c", "6d", "6e", "6f", "6g", "6h", "6i", "6j", "6k", "6l", "6m", "6z")}, **priority},
        "students": [student()] if students is None else students,
        "taxpayer_refundability_facts": {
            "age": taxpayer_age,
            "full_time_student": full_time,
            "earned_income": earned,
            "support": support,
            "parent_alive": parent_alive,
            "reviewed": True,
        },
        "reviewed": True,
    }


def run(q):
    return calculate(q, digest(q))


class Form8863Tests(unittest.TestCase):
    def test_aotc_maximum_and_refund_split(self):
        r = run(fixture())
        self.assertEqual(r["student_lines"]["s1"]["30"], "2500.00")
        self.assertEqual(r["line_candidates"]["7"], "2500.00")
        self.assertEqual(r["line_candidates"]["8"], "1000.00")
        self.assertEqual(r["line_candidates"]["9"], "1500.00")
        self.assertEqual(r["return_line_candidates"], {"1040.29": "1000.00", "Schedule3.3": "1500.00"})

    def test_aotc_magiphaseout_and_refundability_restriction(self):
        q = fixture(magi="85000", taxpayer_age=19, full_time=True, earned="1000", support="4000", parent_alive=True)
        r = run(q)
        self.assertEqual(r["line_candidates"]["6"], "0.500")
        self.assertEqual(r["line_candidates"]["7"], "1250.00")
        self.assertEqual(r["line_candidates"]["8"], "0.00")
        self.assertEqual(r["line_candidates"]["9"], "1250.00")

    def test_lifetime_learning_credit_and_credit_limit(self):
        q = fixture([student("a", "aotc", "4000"), student("b", "llc", "12000")], magi="85000", line18="2000",
                    priority={"1": "250", "2": "0", "6d": "0", "6l": "0"})
        r = run(q)
        self.assertEqual(r["line_candidates"]["10"], "12000.00")
        self.assertEqual(r["line_candidates"]["11"], "10000.00")
        self.assertEqual(r["line_candidates"]["12"], "2000.00")
        self.assertEqual(r["line_candidates"]["17"], "0.500")
        self.assertEqual(r["line_candidates"]["18"], "1000.00")
        self.assertEqual(r["line_candidates"]["9"], "750.00")
        self.assertEqual(r["credit_limit_worksheet"]["7"], "1750.00")
        self.assertEqual(r["line_candidates"]["19"], "1750.00")
        self.assertEqual(r["credit_limit_worksheet"]["4"], "2000.00")
        self.assertEqual(r["credit_limit_worksheet"]["5"], "250.00")
        self.assertEqual(r["schedule3_line8"], "2000.00")

    def test_magi_at_or_above_limit_yields_zero(self):
        r = run(fixture(magi="90000"))
        self.assertEqual(r["line_candidates"]["6"], "0.000")
        self.assertEqual(r["line_candidates"]["7"], "0.00")
        self.assertEqual(r["line_candidates"]["8"], "0.00")

    def test_result_carries_pinned_sources_and_schedule3_trace(self):
        r = run(fixture(priority={"1": "25.00"}))
        self.assertEqual(r["source_hashes"], {
            "form": "a251a1cfbd613d5dd81646b276b1cc3562d7efb8bed969491eada7c8eb0d8e00",
            "instructions": "195cfd5e93892f0db4162c5b8882236c4d27b26e2934ed99493743ceccf9ea29"})
        self.assertEqual(r["schedule3_other_lines"]["1"], "25.00")
        self.assertEqual(r["schedule3_line8"], "1525.00")

    def test_student_expenses_reduce_by_assistance_and_refunds(self):
        s = student(expenses="5000")
        s.update(tax_free_assistance_2025="500", tax_free_assistance_2026_before_filing="250", refunds_before_filing="250")
        r = run(fixture([s]))
        self.assertEqual(r["student_lines"]["s1"]["adjusted_expenses"], "4000.00")
        self.assertEqual(r["student_lines"]["s1"]["30"], "2500.00")

    def test_duplicate_students_refused(self):
        with self.assertRaises(WorkpaperError):
            run(fixture([student("same"), student("same", "llc")]))

    def test_ineligible_student_refused(self):
        with self.assertRaises(WorkpaperError):
            run(fixture([student(eligible=False)]))

    def test_aotc_eligibility_facts_refuse_disqualified_student(self):
        s = student()
        s["aotc_facts"]["prior_claim_years"] = 4
        with self.assertRaises(WorkpaperError):
            run(fixture([s]))

    def test_credit_limit_schedule3_requires_exact_lines(self):
        q = fixture()
        del q["schedule3_lines"]["6l"]
        with self.assertRaises(WorkpaperError):
            run(q)

    def test_schedule3_priority_cannot_exceed_tax(self):
        with self.assertRaises(WorkpaperError):
            run(fixture(line18="1", priority={"1": "2", "2": "0", "6d": "0", "6l": "0"}))

    def test_mfs_and_unreviewed_claimant_are_refused(self):
        with self.assertRaises(WorkpaperError):
            run(fixture(status="mfs"))
        q = fixture()
        q["claimant_eligibility_reviewed"] = False
        with self.assertRaises(WorkpaperError):
            run(q)

    def test_claimant_tin_not_issued_by_due_date_is_refused(self):
        with self.assertRaises(WorkpaperError) as cm:
            run(fixture(claimant_tin=False))
        self.assertIn("claimant must have a TIN", cm.exception.diagnostic.message)

    def test_same_student_cannot_claim_both_education_credits(self):
        a = student("same", "aotc")
        b = student("same", "llc")
        with self.assertRaises(WorkpaperError):
            run(fixture([a, b]))

    def test_review_record_and_stale_digest(self):
        from taxora.form8863 import review_record
        q = fixture()
        self.assertEqual(review_record({"questionnaire": q, "source_digest": digest(q)})["line_candidates"]["7"], "2500.00")
        with self.assertRaises(WorkpaperError):
            review_record({"questionnaire": q, "source_digest": "stale"})

    def test_aotc_expense_cap_and_single_parent_joint_exception(self):
        q = fixture([student(expenses="10000")], status="mfj", taxpayer_age=17,
                    full_time=True, earned="0", support="10000", parent_alive=True)
        r = run(q)
        self.assertEqual(r["student_lines"]["s1"]["27"], "4000.00")
        self.assertEqual(r["line_candidates"]["8"], "1000.00")
        self.assertFalse(r["refundable_aotc_blocked"])

    def test_phaseout_fraction_rounds_to_three_decimals(self):
        r = run(fixture(magi="87501"))
        self.assertEqual(r["line_candidates"]["6"], "0.250")
        self.assertEqual(r["line_candidates"]["7"], "625.00")

    def test_negative_assistance_and_invalid_student_shape_refused(self):
        s = student()
        s["refunds_before_filing"] = "-1.00"
        with self.assertRaises(WorkpaperError):
            run(fixture([s]))
        s = student()
        s["unexpected"] = True
        with self.assertRaises(WorkpaperError) as cm:
            run(fixture([s]))
        self.assertEqual(cm.exception.diagnostic.form, "Form 8863")


if __name__ == "__main__":
    unittest.main()
