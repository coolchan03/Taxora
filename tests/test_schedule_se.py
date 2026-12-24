"""Schedule SE (Form 1040), 2025 printed form, Part I lines 1a-13.

Source: https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf (printed 2025 Schedule SE) and
https://www.irs.gov/pub/irs-prior/i1040sse--2025.pdf (2025 instructions), extracted with pdftotext.
Wage base $176,100 printed on line 7; rates 12.4% (line 10) and 2.9% (line 11); 92.35% on line 4a;
$400 stop on line 4c; $100 floor on line 5b.
"""
import unittest

from taxora.schedule_se import schedule_se, ScheduleSEError


def run(**kw):
    d = dict(line_1a="0", line_1b="0", line_2="0", line_5a="0", line_8a="0", line_8b="0",
             line_8c="0", optional_method=False)
    d.update(kw)
    return schedule_se(**d)


class ScheduleSETests(unittest.TestCase):
    def test_net_profit_100000_full_wage_base_room(self):
        # 100,000 x 92.35% = 92,350.00 (4a). 10 = 92,350 x 12.4% = 11,451.40.
        # 11 = 92,350 x 2.9% = 2,678.15. 12 = 14,129.55. 13 = 7,064.775 -> 7,064.78.
        r = run(line_2="100000.00")
        self.assertEqual(r["lines"]["3"], "100000.00")
        self.assertEqual(r["lines"]["4a"], "92350.00")
        self.assertEqual(r["lines"]["4c"], "92350.00")
        self.assertEqual(r["lines"]["6"], "92350.00")
        self.assertEqual(r["lines"]["7"], "176100.00")
        self.assertEqual(r["lines"]["9"], "176100.00")
        self.assertEqual(r["lines"]["10"], "11451.40")
        self.assertEqual(r["lines"]["11"], "2678.15")
        self.assertEqual(r["lines"]["12"], "14129.55")
        self.assertEqual(r["lines"]["13"], "7064.78")
        self.assertFalse(r["stop"])

    def test_wages_reduce_line_9_and_cap_line_10(self):
        # 8d = 150,000; 9 = 176,100 - 150,000 = 26,100; line 10 = 26,100 x 12.4% = 3,236.40.
        # 12 = 3,236.40 + 2,678.15 = 5,914.55; 13 = 2,957.275 -> 2,957.28.
        r = run(line_2="100000.00", line_8a="150000.00")
        self.assertEqual(r["lines"]["9"], "26100.00")
        self.assertEqual(r["lines"]["10"], "3236.40")
        self.assertEqual(r["lines"]["12"], "5914.55")
        self.assertEqual(r["lines"]["13"], "2957.28")

    def test_wages_at_or_above_base_skip_lines_8b_to_10(self):
        # 8a >= 176,100: skip 8b-10, so line 10 is zero; line 12 = 2,678.15; 13 = 1,339.075 -> 1,339.08.
        r = run(line_2="100000.00", line_8a="200000.00")
        self.assertEqual(r["lines"]["10"], "0.00")
        self.assertEqual(r["lines"]["12"], "2678.15")
        self.assertEqual(r["lines"]["13"], "1339.08")

    def test_below_400_after_92_35_percent_stops_with_zero_tax(self):
        # 433.00 x 92.35% = 399.88 (line 4a) < 400: no self-employment tax.
        r = run(line_2="433.00")
        self.assertEqual(r["lines"]["4a"], "399.88")
        self.assertEqual(r["lines"]["12"], "0.00")
        self.assertEqual(r["lines"]["13"], "0.00")
        self.assertTrue(r["stop"])

    def test_exactly_434_is_at_the_400_threshold_and_computes_tax(self):
        # 434.00 x 92.35% = 400.799 -> 400.80: not less than 400, so tax computes.
        # 10 = 400.80 x 12.4% = 49.70; 11 = 400.80 x 2.9% = 11.62; 12 = 61.32.
        r = run(line_2="434.00")
        self.assertEqual(r["lines"]["4a"], "400.80")
        self.assertFalse(r["stop"])
        self.assertEqual(r["lines"]["12"], "61.32")

    def test_loss_stops_and_keeps_negative_line_4a(self):
        r = run(line_2="-5000.00")
        self.assertEqual(r["lines"]["4a"], "-5000.00")
        self.assertEqual(r["lines"]["12"], "0.00")
        self.assertTrue(r["stop"])

    def test_church_employee_income_floor_and_continue(self):
        # 5a = 1,000.00 -> 5b = 923.50 (>= 100). 4c enters -0- since no other SE income.
        # 6 = 923.50; 10 = 114.51; 11 = 26.78; 12 = 141.29; 13 = 70.645 -> 70.65.
        r = run(line_5a="1000.00")
        self.assertEqual(r["lines"]["4c"], "0.00")
        self.assertEqual(r["lines"]["5b"], "923.50")
        self.assertEqual(r["lines"]["6"], "923.50")
        self.assertEqual(r["lines"]["10"], "114.51")
        self.assertEqual(r["lines"]["11"], "26.78")
        self.assertEqual(r["lines"]["12"], "141.29")
        self.assertEqual(r["lines"]["13"], "70.65")
        self.assertFalse(r["stop"])

    def test_church_line_5b_under_100_is_zero(self):
        # 100.00 x 92.35% = 92.35 < 100, so line 5b is -0-.
        r = run(line_5a="100.00")
        self.assertEqual(r["lines"]["5b"], "0.00")
        self.assertEqual(r["lines"]["12"], "0.00")

    def test_farm_line_1a_combines_with_nonfarm_line_2(self):
        # 1a 30,000 + 2 70,000 = 100,000 (line 3), as the 100,000 example above.
        r = run(line_1a="30000.00", line_2="70000.00")
        self.assertEqual(r["lines"]["3"], "100000.00")
        self.assertEqual(r["lines"]["12"], "14129.55")

    def test_line_1b_crp_is_subtracted(self):
        # 2025 Schedule SE line 3 = 1a - 1b + 2 = 10,000 - 2,000 = 8,000; 4a = 7,388.00;
        # 10 = 916.11, 11 = 214.25, 12 = 1,130.36, 13 = 565.18.
        l = run(line_1a="10000.00", line_1b="2000.00")["lines"]
        self.assertEqual((l["1b"], l["3"], l["4a"], l["10"], l["11"], l["12"], l["13"]),
                         ("2000.00", "8000.00", "7388.00", "916.11", "214.25", "1130.36", "565.18"))

    def test_crp_filing_note_under_400(self):
        # 600 - 300 = 300; 4a 277.05 < $400, but 1a + 2 = 600 >= $434: file through 4c, no tax.
        r = run(line_1a="600.00", line_1b="300.00")
        self.assertTrue(r["stop"])
        self.assertTrue(r["crp_filing_required"])
        self.assertEqual(r["lines"]["12"], "0.00")
        self.assertFalse(run(line_1a="400.00", line_1b="100.00")["crp_filing_required"])

    def test_farm_optional_method_with_a_farm_loss(self):
        # Gross farm income 9,000 <= 10,860: line 15 = min(2/3 x 9,000, 7,240) = 6,000.
        # Lines 1a and 1b are skipped, so 4c = 6,000; 12 = 744 + 174 = 918; 13 = 459.
        l = run(line_1a="-2000.00", optional_method="farm", gross_farm_income="9000.00")["lines"]
        self.assertEqual((l["14"], l["15"], l["3"], l["4b"], l["4c"], l["12"], l["13"]),
                         ("7240.00", "6000.00", "0.00", "6000.00", "6000.00", "918.00", "459.00"))

    def test_nonfarm_optional_method(self):
        # 3,000 < 7,840 and < 72.189% x 6,000 = 4,331.34. 16 = 7,240; 17 = min(4,000, 7,240);
        # actual 3,000 x 92.35% = 2,770.50 <= 4,000. 12 = 496 + 116 = 612.
        l = run(line_2="3000.00", optional_method="nonfarm", gross_nonfarm_income="6000.00",
                nonfarm_prior_years_400=True)["lines"]
        self.assertEqual((l["16"], l["17"], l["3"], l["4c"], l["12"], l["13"]),
                         ("7240.00", "4000.00", "0.00", "4000.00", "612.00", "306.00"))

    def test_both_optional_methods_share_7240(self):
        # Farm: 2/3 x 6,000 = 4,000. Nonfarm: 16 = 3,240; 17 = min(4,000, 3,240) = 3,240.
        l = run(line_1a="3000.00", line_2="3000.00", optional_method="both",
                gross_farm_income="6000.00", gross_nonfarm_income="6000.00",
                nonfarm_prior_years_400=True)["lines"]
        self.assertEqual((l["15"], l["16"], l["17"], l["4b"]),
                         ("4000.00", "3240.00", "3240.00", "7240.00"))

    def test_optional_method_refusals(self):
        cases = (
            dict(line_2="100000.00", optional_method=True),
            dict(line_2="8000.00", optional_method="nonfarm", gross_nonfarm_income="20000.00",
                 nonfarm_prior_years_400=True),
            dict(line_2="3000.00", optional_method="nonfarm", gross_nonfarm_income="6000.00"),
            dict(line_2="3000.00", optional_method="nonfarm", gross_nonfarm_income="6000.00",
                 nonfarm_prior_years_400=True, nonfarm_years_used_before=5),
            dict(line_1a="9000.00", optional_method="farm", gross_farm_income="12000.00"),
            # Farm 7,240 leaves line 16 = 0, below actual nonfarm earnings of 923.50.
            dict(line_1a="3000.00", line_2="1000.00", optional_method="both",
                 gross_farm_income="12000.00", gross_nonfarm_income="3000.00",
                 nonfarm_prior_years_400=True),
            dict(line_2="1000.00", line_1b="-1.00"),
        )
        for kw in cases:
            with self.assertRaises(ScheduleSEError, msg=kw):
                run(**kw)

    def test_non_decimal_input_is_refused(self):
        with self.assertRaises(ValueError):
            run(line_2=100000.5)


if __name__ == "__main__":
    unittest.main()
