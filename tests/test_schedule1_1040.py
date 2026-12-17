"""Schedule 1 (2025) hand-checked cases. Sources: f1040s1--2025.pdf lines 1-26 and the 2025
Form 1040 instructions' line 11 rule, Self-Employed Health Insurance, IRA Deduction and
Student Loan Interest Deduction Worksheets (i1040gi--2025.pdf pages 95-98)."""
import unittest
from taxora.schedule1_1040 import schedule1, ira_deduction, student_loan_interest
from taxora.individual_payroll import WorkpaperError

ME = dict(covered=True, age_50=False, contribution="7000")


class PartsIandII(unittest.TestCase):
    def test_lines_9_10_25_26_and_1040_candidates(self):
        r = schedule1("single", {"1": "500", "3": "20000", "5": "-3000", "7": "4000", "8a": "1000",
                                 "8b": "2000", "8d": "5000", "8z": "300"},
                      {"18": "50", "24a": "200", "24z": "100"},
                      form1040_other_income="60000", se_line13="1412.96")
        l = r["lines"]
        # 9 = -1,000 + 2,000 - 5,000 + 300; 10 = 500 + 20,000 - 3,000 + 4,000 - 3,700.
        self.assertEqual((l["9"], l["10"]), ("-3700.00", "17800.00"))
        self.assertEqual((l["15"], l["25"], l["26"]), ("1412.96", "300.00", "1762.96"))
        self.assertEqual(r["1040_line_candidates"], {"8": "17800.00", "9": "77800.00", "10": "1762.96"})

    def test_educators_and_se_health(self):
        l = schedule1("mfj", {}, {}, educators=["400", "250"],
                      se_health=dict(premiums="9000", business_earned_income="8000"))["lines"]
        self.assertEqual((l["11"], l["17"], l["26"]), ("550.00", "8000.00", "8550.00"))

    def test_refusals(self):
        for call in (lambda: schedule1("single", {}, {"22": "1"}),
                     lambda: schedule1("single", {"1": "-5"}, {}),
                     lambda: schedule1("single", {}, {"15": "1"}, se_line13="1"),
                     lambda: schedule1("single", {}, {}, educators=["1", "2"]),
                     lambda: schedule1("mfs", {}, {"21": "100"}),
                     lambda: schedule1("single", {}, {}, se_health=dict(premiums="1", business_earned_income="1",
                                                                         form7206_case=True))):
            with self.assertRaises(WorkpaperError):
                call()


class StudentLoanWorksheet(unittest.TestCase):
    def test_single_phaseout(self):
        # 1 = 2,500 cap; 4 = 90,000; 6 = 5,000; 7 = 0.333; 8 = 832.50; 9 = 1,667.50.
        d, w = student_loan_interest("single", "3000", "90000", "0")
        self.assertEqual((w["1"], w["6"], w["7"], w["8"]), ("2500.00", "5000.00", "0.333", "832.50"))
        self.assertEqual(d, 166750)

    def test_mfj_half_and_full_phaseout_and_through_schedule1(self):
        self.assertEqual(student_loan_interest("mfj", "2000", "185000", "0")[0], 100000)
        self.assertEqual(student_loan_interest("mfj", "2000", "200000", "0")[0], 0)
        # Line 3 includes line 11-20 adjustments: 85,500 - 500 = 85,000 is not over $85,000.
        l = schedule1("single", {}, {"18": "500"}, form1040_other_income="85500",
                      student_loan=dict(interest_paid="1000"))["lines"]
        self.assertEqual((l["21"], l["26"]), ("1000.00", "1500.00"))

    def test_refusals(self):
        for kw in (dict(filing_status="mfs"), dict(claimed_as_dependent=True),
                   dict(foreign_or_puerto_rico_exclusion=True)):
            status = kw.pop("filing_status", "single")
            with self.assertRaises(WorkpaperError):
                student_loan_interest(status, "100", "1", "0", **kw)


class IraWorksheet(unittest.TestCase):
    def run_ira(self, status, total, you, spouse=None, wages="84000", se="0", **kw):
        return ira_deduction(status, total, "0", you, spouse, earned_wages=wages,
                             earned_self_employment=se, **kw)

    def test_single_covered_partial(self):
        # 2 = 89,000; 5 = 84,000; 6 = 5,000; 7 = 5,000 x 70% = 3,500.
        d, w = self.run_ira("single", "84000", ME)
        self.assertEqual((w["2a"], w["6a"], w["7a"], w["12a"]), ("89000.00", "5000.00", "3500.00", "3500.00"))
        # Age 50: 80% -> 4,000.
        self.assertEqual(self.run_ira("single", "84000", dict(ME, age_50=True, contribution="8000"))[0], 400000)

    def test_rounding_up_to_ten_and_200_floor(self):
        # 6 = 1,234.56; x 70% = 864.19 -> 870.
        self.assertEqual(self.run_ira("single", "87765.44", ME)[1]["7a"], "870.00")
        # 6 = 100; x 70% = 70 -> $200 floor.
        self.assertEqual(self.run_ira("single", "88900", ME)[1]["7a"], "200.00")
        self.assertEqual(self.run_ira("single", "89000", ME)[0], 0)

    def test_mfj_one_covered(self):
        # You covered: 146,000 <= 200,000 -> 0. Spouse not covered: 246,000 - 200,000 = 46,000 -> 7,000.
        d, w = self.run_ira("mfj", "200000", ME, dict(covered=False, age_50=False, contribution="7000"),
                            wages="200000")
        self.assertEqual((w["7a"], w["2b"], w["6b"], w["7b"], d), ("0.00", "246000.00", "46000.00", "7000.00", 700000))

    def test_mfj_both_covered_35_percent(self):
        d, w = self.run_ira("mfj", "136000", ME, dict(ME), wages="136000")
        self.assertEqual((w["6a"], w["7a"], w["7b"], d), ("10000.00", "3500.00", "3500.00", 700000))

    def test_not_covered_earned_income_limit(self):
        d, w = self.run_ira("single", "5000", dict(ME, covered=False), wages="5000")
        self.assertEqual((w["7a"], w["10"], d), ("7000.00", "5000.00", 500000))

    def test_mfs_spouse_covered_lived_together(self):
        # Considered covered; 2 = 10,000; 6 = 6,000; 7 = 4,200.
        you = dict(covered=False, age_50=False, contribution="7000", spouse_covered=True)
        self.assertEqual(self.run_ira("mfs", "4000", you, wages="4000")[0], 400000)
        self.assertEqual(self.run_ira("mfs", "4000", you, wages="4300")[0], 420000)
        # Lived apart all year: not treated as covered, so the full $7,000 (limited by earnings).
        self.assertEqual(self.run_ira("mfs", "90000", you, wages="90000", mfs_lived_apart=True)[0], 700000)

    def test_through_schedule1_and_refusals(self):
        l = schedule1("single", {}, {}, form1040_other_income="84000",
                      ira=dict(you=ME, earned_wages="84000", earned_self_employment="0"))["lines"]
        self.assertEqual((l["20"], l["26"]), ("3500.00", "3500.00"))
        with self.assertRaises(WorkpaperError):
            self.run_ira("mfj", "13000", dict(ME, covered=False), dict(ME, covered=False), wages="13000")
        with self.assertRaises(WorkpaperError):
            self.run_ira("single", "50000", ME, pub590a_case=True)
        with self.assertRaises(WorkpaperError):
            schedule1("single", {}, {"20": "1"}, ira=dict(you=ME, earned_wages="1", earned_self_employment="0"))


if __name__ == "__main__":
    unittest.main()
