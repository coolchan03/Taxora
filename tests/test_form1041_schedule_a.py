"""Schedule A (Form 1041) 2025 and its Schedule B helper lines, hand-checked.

Sources: i1041--2025.pdf Schedule A (lines 1-7) and Schedule B (lines 2, 4 and 5);
f1041--2025.pdf page 2.
"""
import unittest
from decimal import Decimal as D

from taxora.form1041_schedule_a import (
    schedule_a, schedule_b_line2, schedule_b_line4, schedule_b_line5,
)


class ScheduleA1041Tests(unittest.TestCase):
    def test_fraction_allocation_and_corpus_gains(self):
        # 10,000 x 1,000 / 40,000 = 250; base 9,750; + 2,000 corpus gains = 11,750;
        # less 500 section 1202 exclusion -> 11,250 on page 1 line 13.
        r = schedule_a(entity_type="other_trust", paid_or_set_aside="10000",
                       corpus_gains_to_charity="2000", section_1202_exclusion="500",
                       tax_exempt_income="1000", gross_income="40000")
        self.assertEqual((r["1"], r["2"], r["3"]), (D("10000.00"), D("250.00"), D("9750.00")))
        self.assertEqual((r["4"], r["5"], r["6"], r["7"]),
                         (D("2000.00"), D("11750.00"), D("500.00"), D("11250.00")))
        self.assertEqual(r["page1_line13"], D("11250.00"))
        self.assertEqual(r["line2_method"], "fraction")

    def test_governing_instrument_amount_controls_line2(self):
        # The instrument names 1,200; the tax-exempt/gross fraction inputs are ignored.
        r = schedule_a(entity_type="other_trust", paid_or_set_aside="10000",
                       corpus_gains_to_charity="2000", section_1202_exclusion="500",
                       tax_exempt_income="9999", gross_income="10000",
                       instrument_tax_exempt_amount="1200")
        self.assertEqual((r["2"], r["3"], r["5"], r["7"]),
                         (D("1200.00"), D("8800.00"), D("10800.00"), D("10300.00")))
        self.assertEqual(r["line2_method"], "governing instrument")

    def test_zero_line1_needs_no_gross_income(self):
        r = schedule_a(entity_type="other_trust", paid_or_set_aside="0",
                       tax_exempt_income="100")
        self.assertEqual((r["2"], r["7"]), (D("0.00"), D("0.00")))

    def test_schedule_a_refusals(self):
        for entity in ("simple_trust", "pooled_income_fund", "section_4947a1_trust"):
            with self.assertRaisesRegex(ValueError, "isn't completed"):
                schedule_a(entity_type=entity, paid_or_set_aside="100")
        cases = (
            dict(paid_or_set_aside="100", tax_exempt_income="0"),          # gross income missing
            dict(paid_or_set_aside="100", tax_exempt_income="101", gross_income="100"),
            dict(paid_or_set_aside="100", tax_exempt_income="0", gross_income="100",
                 instrument_tax_exempt_amount="101"),
            dict(paid_or_set_aside="100", tax_exempt_income="0", gross_income="100",
                 section_1202_exclusion="101"),
            dict(paid_or_set_aside="-1", tax_exempt_income="0", gross_income="100"),
            dict(paid_or_set_aside="0", tax_exempt_income="-1"),
        )
        for kw in cases:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                schedule_a(entity_type="other_trust", **kw)

    def test_schedule_b_line2(self):
        # Step 1 = 500 + 100 + 200 = 800; 5,000 - 800 = 4,200.
        r = schedule_b_line2(tax_exempt_interest_received="5000", schedule_a_line2="500",
                             section_212_allocable="100", interest_expense_allocable="200")
        self.assertEqual((r["step1"], r["2"]), (D("800.00"), D("4200.00")))
        with self.assertRaisesRegex(ValueError, "more than the tax-exempt"):
            schedule_b_line2(tax_exempt_interest_received="100", schedule_a_line2="101")
        with self.assertRaises(ValueError):
            schedule_b_line2(tax_exempt_interest_received="-1")

    def test_schedule_b_line4(self):
        # Schedule A line 4 2,000 less allocable section 1202 exclusion 300 = 1,700.
        self.assertEqual(schedule_b_line4(schedule_a_line4="2000",
                                          section_1202_allocable="300"), D("1700.00"))
        with self.assertRaisesRegex(ValueError, "more than Schedule A line 4"):
            schedule_b_line4(schedule_a_line4="2000", section_1202_allocable="2001")
        with self.assertRaises(ValueError):
            schedule_b_line4(schedule_a_line4="-1")

    def test_schedule_b_line5_fraction_and_instrument(self):
        # Fraction: 10,000 x 2,000 / 40,000 = 500; less 300 = 200.
        self.assertEqual(schedule_b_line5(
            schedule_a_line1="10000", charity_gain_in_accounting_income="2000",
            dni_income_items="40000", section_1202_allocable="300"), D("200.00"))
        # Instrument names 800; less 100 = 700; fraction inputs are not needed.
        self.assertEqual(schedule_b_line5(
            schedule_a_line1="10000", instrument_amount="800",
            section_1202_allocable="100"), D("700.00"))
        with self.assertRaisesRegex(ValueError, "needs the total of income items included in DNI"):
            schedule_b_line5(schedule_a_line1="10000",
                             charity_gain_in_accounting_income="2000")
        with self.assertRaisesRegex(ValueError, "more than Schedule A line 1"):
            schedule_b_line5(schedule_a_line1="10000", instrument_amount="10001")
        with self.assertRaisesRegex(ValueError, "more than the gain"):
            schedule_b_line5(schedule_a_line1="10000", instrument_amount="800",
                             section_1202_allocable="801")
        with self.assertRaisesRegex(ValueError, "numerator can't be more than the denominator"):
            schedule_b_line5(schedule_a_line1="10000",
                             charity_gain_in_accounting_income="40001",
                             dni_income_items="40000")


if __name__ == "__main__":
    unittest.main()
