import unittest

from taxora.diagnostics import DiagnosticError
from taxora.schedule_r_1040 import schedule_r


def run(box=1, **kw):
    args = dict(part1_box=box, agi="10000", tax_liability_limit="1000", reviewed=True)
    args.update(kw)
    return schedule_r(**args)


class ScheduleRArithmetic(unittest.TestCase):
    def test_box_1_age_65_or_older(self):
        # 5,000 - half of (10,000 - 7,500) = 5,000 - 1,250 = 3,750; 15% = 562.50.
        r = run(1)
        self.assertEqual(r["line10"], "5000.00")
        self.assertNotIn("line11", r)
        self.assertFalse(r["line11_completed"])
        self.assertEqual((r["line12"], r["line14"], r["line15"]), ("5000.00", "10000.00", "7500.00"))
        self.assertEqual((r["line16"], r["line17"], r["line18"]), ("2500.00", "1250.00", "1250.00"))
        self.assertEqual((r["line19"], r["line20"], r["line21"], r["line22"]),
                         ("3750.00", "562.50", "1000.00", "562.50"))
        self.assertEqual(r["schedule3_line6d"], "562.50")
        self.assertFalse(r["stop_at_line19"])
        self.assertEqual(r["tax_year"], 2025)
        self.assertEqual(r["part1_box"], 1)

    def test_box_2_disability_income_limits_line_12(self):
        # 5,000 base, but line 11 disability income is 3,000. AGI 5,000 is below 7,500.
        r = run(2, agi="5000", taxable_disability_income="3000")
        self.assertEqual(r["line11"], "3000.00")
        self.assertTrue(r["line11_completed"])
        self.assertEqual(r["line12"], "3000.00")
        self.assertEqual((r["line15"], r["line16"], r["line17"], r["line18"]),
                         ("7500.00", "0.00", "0.00", "0.00"))
        self.assertEqual((r["line19"], r["line20"], r["line22"]), ("3000.00", "450.00", "450.00"))

    def test_box_3_married_both_65_or_older(self):
        # 7,500 - half of (20,000 - 10,000) = 7,500 - 5,000 = 2,500; 15% = 375.
        r = run(3, agi="20000")
        self.assertEqual((r["line10"], r["line15"], r["line16"]), ("7500.00", "10000.00", "10000.00"))
        self.assertEqual((r["line17"], r["line18"], r["line19"], r["line20"]), ("5000.00", "5000.00", "2500.00", "375.00"))

    def test_box_4_one_spouse_disabled(self):
        r = run(4, agi="19000", taxable_disability_income="4000")
        self.assertEqual((r["line10"], r["line11"], r["line12"]), ("5000.00", "4000.00", "4000.00"))
        self.assertEqual((r["line15"], r["line16"], r["line17"]), ("10000.00", "9000.00", "4500.00"))
        self.assertEqual((r["line19"], r["line22"]), ("0.00", "0.00"))

    def test_box_5_both_spouses_disabled_adds_both_incomes(self):
        r = run(5, agi="12000", taxable_disability_income="2500", spouse_taxable_disability_income="1500")
        self.assertEqual((r["line10"], r["line11"], r["line12"]), ("7500.00", "4000.00", "4000.00"))
        self.assertEqual((r["line15"], r["line16"], r["line17"]), ("10000.00", "2000.00", "1000.00"))
        self.assertEqual((r["line19"], r["line20"]), ("3000.00", "450.00"))

    def test_box_6_adds_5000_to_the_under_65_spouses_income(self):
        # Line 11 = 5,000 + 3,000 = 8,000; line 12 = smaller of 7,500 or 8,000 = 7,500.
        r = run(6, agi="22000", spouse_taxable_disability_income="3000")
        self.assertEqual((r["line10"], r["line11"], r["line12"]), ("7500.00", "8000.00", "7500.00"))
        self.assertEqual((r["line15"], r["line16"], r["line17"]), ("10000.00", "12000.00", "6000.00"))
        self.assertEqual((r["line19"], r["line20"]), ("1500.00", "225.00"))

    def test_box_6_zero_spouse_disability_income_gives_5000_on_line_11(self):
        r = run(6, agi="10000", spouse_taxable_disability_income="0")
        self.assertEqual((r["line11"], r["line12"]), ("5000.00", "5000.00"))

    def test_box_7_one_spouse_65_or_older(self):
        r = run(7, agi="10000")
        self.assertEqual((r["line10"], r["line12"], r["line15"]), ("5000.00", "5000.00", "10000.00"))
        self.assertEqual((r["line16"], r["line17"], r["line19"]), ("0.00", "0.00", "5000.00"))

    def test_box_8_married_filing_separately_lived_apart(self):
        r = run(8, agi="4000")
        self.assertEqual((r["line10"], r["line12"], r["line15"]), ("3750.00", "3750.00", "5000.00"))
        self.assertEqual((r["line16"], r["line17"], r["line19"], r["line22"]), ("0.00", "0.00", "3750.00", "562.50"))

    def test_box_9_disabled_separated(self):
        r = run(9, agi="6000", taxable_disability_income="2000")
        self.assertEqual((r["line10"], r["line11"], r["line12"], r["line15"]),
                         ("3750.00", "2000.00", "2000.00", "5000.00"))
        self.assertEqual((r["line16"], r["line17"], r["line18"], r["line19"]), ("1000.00", "500.00", "500.00", "1500.00"))
        self.assertEqual(r["line20"], "225.00")

    def test_line_13c_and_stop_at_line_19(self):
        # AGI 20,000: line 16 = 12,500, line 17 = 6,250, line 13c = 500.
        r = run(1, agi="30000", line13a="300", line13b="200")
        self.assertEqual((r["line13a"], r["line13b"], r["line13c"]), ("300.00", "200.00", "500.00"))
        self.assertEqual((r["line16"], r["line17"], r["line18"], r["line19"]), ("22500.00", "11250.00", "11750.00", "0.00"))
        self.assertTrue(r["stop_at_line19"])
        self.assertEqual((r["line20"], r["line22"], r["schedule3_line6d"]), ("0.00", "0.00", "0.00"))

    def test_tax_liability_limit_caps_the_credit(self):
        # Box 1 AGI 8,000: line 17 = 250, line 19 = 4,750, line 20 = 712.50; limit 300.
        r = run(1, agi="8000", tax_liability_limit="300")
        self.assertEqual((r["line17"], r["line19"], r["line20"], r["line21"], r["line22"]),
                         ("250.00", "4750.00", "712.50", "300.00", "300.00"))
        self.assertEqual(r["schedule3_line6d"], "300.00")

    def test_line_20_rounds_half_up_to_cents(self):
        # Box 2 line 12 = 0.10, AGI 0: line 19 = 0.10, 15% = 0.015 -> 0.02.
        r = run(2, agi="0", taxable_disability_income="0.10")
        self.assertEqual(r["line19"], "0.10")
        self.assertEqual(r["line20"], "0.02")
        self.assertEqual(r["line22"], "0.02")

    def test_line_17_rounds_half_up_to_cents(self):
        # Box 2 line 12 = 5,000, AGI 7,500.01: line 16 = 0.01, half = 0.005 -> 0.01.
        r = run(2, agi="7500.01", taxable_disability_income="5000")
        self.assertEqual((r["line16"], r["line17"], r["line19"]), ("0.01", "0.01", "4999.99"))

    def test_sources_are_reported(self):
        r = run(1)
        self.assertEqual(r["sources"]["url"], "https://www.irs.gov/pub/irs-prior/f1040sr--2025.pdf")
        self.assertEqual(r["sources"]["sha256"], "9b1acf56189a88a347d38936e0792552f7466040494b73bf779af17734620b79")
        self.assertEqual(r["sources"]["field_map"], "data/pdf_field_maps/1040sr-2025.json")


class ScheduleRRefusals(unittest.TestCase):
    def assertRefused(self, regex, **kw):
        with self.assertRaisesRegex(DiagnosticError, regex):
            run(**kw)

    def test_missing_or_unknown_part1_box(self):
        self.assertRefused("Choose one Part I box", part1_box=None)
        for box in (0, 10, "1", True):
            self.assertRefused("Choose one Part I box", part1_box=box)

    def test_unreviewed_is_refused(self):
        self.assertRefused("mark the workpaper reviewed", reviewed=False)

    def test_wrong_year_is_refused(self):
        self.assertRefused("built for 2025", tax_year=2024)

    def test_missing_required_lines(self):
        self.assertRefused("AGI from Form 1040 line 11a is required", agi=None)
        self.assertRefused("Tax liability limit from the Credit Limit Worksheet is required",
                           tax_liability_limit=None)

    def test_negative_or_bad_amounts_refused(self):
        self.assertRefused("AGI from Form 1040 line 11a cannot be negative", agi="-1")
        self.assertRefused("Tax liability limit from the Credit Limit Worksheet cannot be negative",
                           tax_liability_limit="-1")
        self.assertRefused("Line 13a.*cannot be negative", line13a="-1")
        self.assertRefused("Line 13b.*cannot be negative", line13b="-1")
        self.assertRefused("Line 14.*at most two decimals", agi="1.005")
        self.assertRefused("Line 14.*must be an amount", agi=True)

    def test_box_2_4_9_need_own_disability_income_and_no_spouse_amount(self):
        for box in (2, 4, 9):
            self.assertRefused("Your taxable disability income is required", part1_box=box)
            self.assertRefused("Box 2, 4 or 9 uses your taxable disability income only",
                               part1_box=box, taxable_disability_income="1000",
                               spouse_taxable_disability_income="1000")

    def test_box_5_needs_both_incomes(self):
        self.assertRefused("Your taxable disability income is required", part1_box=5,
                           spouse_taxable_disability_income="1000")
        self.assertRefused("Your spouse's taxable disability income is required", part1_box=5,
                           taxable_disability_income="1000")

    def test_box_6_uses_only_spouse_income_field(self):
        self.assertRefused("Under-65 spouse's taxable disability income is required", part1_box=6)
        self.assertRefused("Box 6 uses only the taxable disability income of the spouse under age 65",
                           part1_box=6, taxable_disability_income="1000",
                           spouse_taxable_disability_income="1000")

    def test_non_disability_box_refuses_disability_income(self):
        for box in (1, 3, 7, 8):
            self.assertRefused("Line 11 is completed only for boxes 2, 4, 5, 6 or 9",
                               part1_box=box, taxable_disability_income="1000")
            self.assertRefused("Line 11 is completed only for boxes 2, 4, 5, 6 or 9",
                               part1_box=box, spouse_taxable_disability_income="1000")


if __name__ == "__main__":
    unittest.main()
