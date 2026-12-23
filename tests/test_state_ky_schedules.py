"""Kentucky 2025 schedules, Form 740 status 2 and Form 740-NP (unverified copies). Figures worked by hand."""
import unittest
from decimal import Decimal as D

from taxora.state_ky_schedules import (compute_740_combined, compute_740np, compute_8863k, compute_pension_exclusion, compute_schedule_a,
                                       compute_schedule_itc, compute_schedule_m)
from test_state_mo_schedules import keys


class KentuckySchedules(unittest.TestCase):
    def refuse(self, function, base, *cases):
        for kw, words in cases:
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                keys(function, **{**base, **kw})

    def test_schedule_m_and_pension(self):
        r = keys(compute_schedule_m, line_1="100", line_5="50", line_9="31110", line_10="5000", line_16="40")
        self.assertEqual((r["6"], r["15"], r["17"]), (150, 36110, 36150))
        self.assertTrue(r["verification"].startswith("UNVERIFIED"))
        self.assertEqual(keys(compute_pension_exclusion, line_1b="40000", line_1a="10000", line_3a="500")["9"], 41610)
        self.assertEqual(keys(compute_pension_exclusion, line_1b="40000", government_or_railroad_retirement_income=True,
                              schedule_p_exclusion_yourself="38000")["9"], 38000)
        self.refuse(compute_pension_exclusion, dict(line_1b="40000"), (dict(government_or_railroad_retirement_income=True), "Schedule P"),
                    (dict(schedule_p_exclusion_yourself="38000"), "only for government"))

    def test_schedule_a(self):
        # 8,000 interest + 2,000 gifts + 500 losses = 10,500, split 40,000 : 60,000.
        r = keys(compute_schedule_a, line_1="8000", line_7="2000", line_12="500", line_g="700", line_k="100000", line_i="40000", line_j="60000")
        self.assertEqual((r["6"], r["11"], r["15"], r["y"], r["s"]), (8000, 2000, 10500, 4200, 6300))
        self.refuse(compute_schedule_a, dict(line_k="1000"), (dict(line_7="601"), "60 percent"), (dict(line_12="1"), "winnings"))

    def test_schedule_itc(self):
        # Tax on 50,000 is 2,000; without the 10,000 it is 1,600: 400 saved, 450 paid elsewhere -> 400. LLET 300 of 200 saved -> 200.
        r = keys(compute_schedule_itc, line_a="50000", line_b="5000", line_c="300", line_d="10000", line_e="450", people_65_or_over_count=2,
                 blind_people_count=1, national_guard_count=1)
        self.assertEqual((r["1"], r["6"], r["25"], r["26"]), (200, 400, 600, 140))
        self.refuse(compute_schedule_itc, {}, (dict(people_65_or_over_count=3), "65"))

    def test_8863k(self):
        r = keys(compute_8863k, line_7="2500", line_9="400", american_opportunity_students_count=1, line_13="800", line_14="200")
        self.assertEqual((r["11"], r["12"], r["15"], r["16"], r["17"], r["18"]), (2900, 725, 600, 600, 800, 125))
        self.refuse(compute_8863k, {}, (dict(line_7="1"), "2,500"), (dict(line_9="2001"), "2,000"))

    def test_combined(self):
        # Spouse 23,270 - 3,270 = 20,000 -> 800; you 33,270 + 1,000 - 1,000 -> 30,000 -> 1,200; child care 20% of 600.
        base = dict(line_5a="23270", line_5b="33270", use_tax_reviewed=True)
        r = keys(compute_740_combined, **base, line_6b="1000", line_8b="1000", line_f="600", line_31a="2500", line_38a="20", line_40="100")
        self.assertEqual((r["12a"], r["12b"], r["19"], r["21"], r["24"], r["26"], r["37"], r["41"]), (800, 1200, 2000, 0, 120, 1880, 620, 500))
        # Family of four, 33,000 in all, one a loss year counted as zero: 90% (instruction example 2).
        self.assertEqual(keys(compute_740_combined, line_5a="-5000", line_5b="33000", family_size_count=4, use_tax_reviewed=True)["20"], D("0.9"))
        self.refuse(compute_740_combined, base, (dict(use_tax_reviewed=False), "use tax"), (dict(line_10a="5"), "itemize"),
                    (dict(family_size_count=5), "1 to 4"), (dict(line_40="1"), "overpayment"), (dict(line_5a="0", line_5b="0", line_6a="-1"), "negative"))

    def test_740np(self):
        # Kentucky 20,000 wages + 5,000 pension - 5,000 excluded = 20,000 of 50,000 -> 40%. 20,000 - 3,270 = 16,730 x 4% = 669.
        base = dict(filing_status="single", use_tax_reviewed=True, line_b1a="45000", line_b1b="20000", line_b10a="5000", line_b10b="5000", line_x10="5000")
        r = keys(compute_740np, **base, line_17="40", line_31a="700")
        self.assertEqual((r["b33a"], r["b33b"], r["7"], r["10"], r["13"], r["14"], r["18"], r["19"], r["37"]), (50000, 20000, 40, 3270, 16730, 669, 16, 653, 47))
        # Itemized 10,000 x 40% = 4,000; care credit 600 x 0.50 x 20% = 60.
        r = keys(compute_740np, **base, itemized=True, line_11="10000", line_f="600", line_e="4000", line_r="2000")
        self.assertEqual((r["12"], r["13"], r["14"], r["24"], r["36"]), (4000, 16000, 640, 60, 580))
        self.refuse(compute_740np, base, (dict(filing_status="hoh"), "status"), (dict(reciprocal_state_wages_only=True), "740-NP-R"),
                    (dict(line_x10="5001"), "pension exclusion"), (dict(line_b10b="40000", line_x10="31111"), "31,110"), (dict(line_11="5"), "itemize"),
                    (dict(line_f="5", full_year_nonresident=True), "nonresident"), (dict(line_r="5"), "while a resident"))


if __name__ == "__main__":
    unittest.main()
