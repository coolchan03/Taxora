"""Kentucky 2025 schedules, Schedule P/J, Form 740 status 2 and Form 740-NP (official pinned sources). Figures worked by hand."""
import unittest
from decimal import Decimal as D

from taxora.state_ky_schedules import (compute_740_combined, compute_740np, compute_8863k, compute_pension_exclusion,
                                       compute_schedule_a, compute_schedule_itc, compute_schedule_j, compute_schedule_m,
                                       compute_schedule_p)
from test_state_mo_schedules import keys


class KentuckySchedules(unittest.TestCase):
    def refuse(self, function, base, *cases):
        for kw, words in cases:
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                keys(function, **{**base, **kw})

    def test_schedule_m_and_pension(self):
        r = keys(compute_schedule_m, line_1="100", line_5="50", line_9="31110", line_10="5000", line_16="40")
        self.assertEqual((r["6"], r["15"], r["17"]), (150, 36110, 36150))
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Kentucky"))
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
        r = keys(compute_schedule_itc, line_a="50000", line_b="5000", line_c="300", line_d="10000", line_e="450", line_7="100",
                 people_65_or_over_count=1, blind_people_count=1, national_guard_count=1,
                 spouse_65_or_over_count=1, spouse_national_guard_count=1)
        self.assertEqual((r["1"], r["6"], r["7"], r["25"]), (200, 400, 100, 700))
        # Section B lines: taxpayer 40 + 40 + 20 = 100; spouse 40 + 20 = 60; joint assignment 160.
        self.assertEqual((r["b1"], r["b2"], r["b3"], r["b4"], r["b5"], r["b6"], r["b7"], r["b8"]),
                         (40, 40, 20, 100, 40, 0, 20, 60))
        self.assertEqual((r["b9"], r["b10"], r["b11"], r["b12"], r["26"]), (100, 100, 60, 160, 160))
        self.assertEqual(keys(compute_schedule_itc, line_24="50")["25"], 50)
        self.refuse(compute_schedule_itc, {}, (dict(people_65_or_over_count=2), "65"),
                    (dict(spouse_65_or_over_count=2), "spouse 65"))

    def test_schedule_p(self):
        # You: post-1997 pension 20,000, 300 months total, 120 after 12/31/97 -> 60% exempt = 12,000;
        # the 8,000 remainder is line 2; line 3 = 8,000; line 4 = 20,000.
        # Spouse: pre-1998 pension 40,000 (fully exempt) + 35,000 other -> line 3 = 31,110; line 4 = 71,110.
        r = compute_schedule_p(post_1997_pension_you="20000", total_service_months_you=300, post_1997_months_you=120,
                               pre_1998_pension_spouse="40000", other_retirement_spouse="35000", reviewed=True)
        self.assertEqual((r["exempt_percent_you"], r["1b_you"], r["1c_you"], r["2_you"], r["3_you"], r["4_you"]),
                         (D("60"), 12000, 12000, 8000, 8000, 20000))
        self.assertEqual((r["1c_spouse"], r["2_spouse"], r["3_spouse"], r["4_spouse"]), (40000, 35000, 31110, 71110))
        self.assertEqual(r["4_total"], 91110)
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Kentucky"))
        # Direct exempt percentage: 50% of 30,000 = 15,000; remainder 15,000 in line 2; line 3 = 15,000; line 4 = 30,000.
        r = compute_schedule_p(post_1997_pension_you="30000", exempt_percent_you="50", reviewed=True)
        self.assertEqual((r["1b_you"], r["2_you"], r["3_you"], r["4_you"], r["4_spouse"]), (15000, 15000, 15000, 30000, 0))
        with self.assertRaisesRegex(ValueError, "not both"):
            compute_schedule_p(post_1997_pension_you="30000", exempt_percent_you="50", total_service_months_you=120, reviewed=True)
        with self.assertRaisesRegex(ValueError, "cannot exceed total"):
            compute_schedule_p(post_1997_pension_you="30000", total_service_months_you=100, post_1997_months_you=120, reviewed=True)
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            compute_schedule_p(pre_1998_pension_you="-1", reviewed=True)
        with self.assertRaisesRegex(ValueError, "must be reviewed"):
            compute_schedule_p(pre_1998_pension_you="1")

    def test_schedule_j(self):
        # 200,000 taxable, 90,000 elected farm income: line 3 110,000, line 4 4,400; line 6 30,000;
        # prior years 20,000 / 30,000 / 40,000 (tax 1,000 / 1,400 / 1,800): lines 8 2,500, 12 2,700, 16 2,800.
        r = keys(compute_schedule_j, line_1="200000", line_2="90000", line_5="20000", line_9="30000", line_13="40000",
                 line_18="1000", line_19="1400", line_20="1800")
        self.assertEqual((r["3"], r["4"], r["6"], r["7"], r["8"], r["11"], r["12"], r["15"], r["16"], r["17"], r["21"], r["22"]),
                         (110000, 4400, 30000, 50000, 2500, 60000, 2700, 70000, 2800, 12400, 4200, 8200))
        self.assertFalse(r["use_regular_tax"])
        # Averaged tax 1,600 is less than the regular 4% tax of 4,000: use the regular tax and flag it.
        r = keys(compute_schedule_j, line_1="100000", line_2="30000", line_5="0", line_9="-50000", line_13="0",
                 line_18="100", line_19="100", line_20="100")
        self.assertEqual((r["11"], r["12"], r["17"], r["21"], r["22"]), (-40000, -1800, 1900, 300, 4000))
        self.assertTrue(r["use_regular_tax"])
        self.refuse(compute_schedule_j, {}, (dict(line_1="-1"), "negative"), (dict(line_2="-1"), "negative"))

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
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Kentucky"))
        # Itemized 10,000 x 40% = 4,000; care credit 600 x 0.50 x 20% = 60.
        r = keys(compute_740np, **base, itemized=True, line_11="10000", line_f="600", line_e="4000", line_r="2000")
        self.assertEqual((r["12"], r["13"], r["14"], r["24"], r["36"]), (4000, 16000, 640, 60, 580))
        self.refuse(compute_740np, base, (dict(filing_status="hoh"), "status"), (dict(reciprocal_state_wages_only=True), "740-NP-R"),
                    (dict(line_x10="5001"), "pension exclusion"), (dict(line_b10b="40000", line_x10="31111"), "31,110"), (dict(line_11="5"), "itemize"),
                    (dict(line_f="5", full_year_nonresident=True), "nonresident"), (dict(line_r="5"), "while a resident"))
        # Schedule P: a government pension exclusion over $31,110 is allowed when its line 4 total matches line 10b.
        gov = {**base, "line_b10a": "71110", "line_b10b": "71110", "line_x10": "71110", "schedule_p_total": "71110"}
        r = keys(compute_740np, **gov)
        self.assertEqual((r["b17b"], r["b33b"], r["10"]), (20000, 20000, 3270))


if __name__ == "__main__":
    unittest.main()
