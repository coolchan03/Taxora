"""Schedule SE (Form 1040), 2025 printed form, Part I lines 1a-13.

Source: https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf (printed 2025 Schedule SE) and
https://www.irs.gov/pub/irs-prior/i1040sse--2025.pdf (2025 instructions), extracted with pdftotext.
Wage base $176,100 printed on line 7; rates 12.4% (line 10) and 2.9% (line 11); 92.35% on line 4a;
$400 stop on line 4c; $100 floor on line 5b.
"""
import unittest

from taxora.schedule_se import schedule_se, review_record, ScheduleSEError


def run(**kw):
    d = dict(line_1a="0", line_1b="0", line_2="0", line_5a="0", line_8a="0", line_8b="0",
             line_8c="0", optional_method=False)
    d.update(kw)
    return schedule_se(**d)


class ScheduleSETests(unittest.TestCase):
    def test_review_record_returns_self_employment_tax(self):
        self.assertEqual(review_record({"line_1a": "0", "line_1b": "0", "line_2": "100000.00",
            "line_5a": "0", "line_8a": "0", "line_8b": "0", "line_8c": "0",
            "optional_method": False})["lines"]["12"], "14129.55")

    def test_review_record_requires_complete_inputs(self):
        with self.assertRaises(ScheduleSEError):
            review_record({"line_2": "1.00"})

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

    def test_line_1b_crp_is_included_in_line_3_and_tax(self):
        result = run(line_2="100000.00", line_1b="500.00")
        self.assertEqual(result["lines"]["3"], "100500.00")
        self.assertEqual(result["lines"]["4a"], "92811.75")
        self.assertEqual(result["lines"]["12"], "14200.20")

    def test_optional_methods_part_ii_is_refused(self):
        with self.assertRaises(ScheduleSEError) as ctx:
            run(line_2="100000.00", optional_method=True)
        self.assertIn("Part II", str(ctx.exception))

    def test_non_decimal_input_is_refused(self):
        with self.assertRaises(ValueError):
            run(line_2=100000.5)


if __name__ == "__main__":
    unittest.main()
