"""Schedule R (Form 1040) 2025, credit for the elderly or the disabled (taxora/schedule_r_2025.py).

Sources: f1040sr--2025.pdf Parts I-III; i1040sr--2025.pdf Credit Limit Worksheet and Examples
1 and 2. The examples round line 20 to whole dollars; this module keeps cents.
"""
import unittest
from decimal import Decimal as D

from taxora.schedule_r_2025 import schedule_r


class Examples(unittest.TestCase):
    def test_example_1_jesse(self):
        # Single, 58, retired on disability (box 2): pension 15,900, nontaxable social security
        # 700, AGI 16,000. Line 12 5,000; line 17 (16,000 - 7,500) / 2 = 4,250; line 18 4,950;
        # line 19 50; line 20 7.50 (the example shows $8); tax limit 26.
        r = schedule_r(filing_status="single", box=2, disability_statement=True,
                       taxable_disability_income="15900", nontaxable_social_security="700",
                       other_nontaxable_pensions="0", agi="16000", form1040_line18="26",
                       schedule3_lines_1_2_6l="0")
        self.assertEqual((r["10"], r["11"], r["12"], r["17"], r["18"], r["19"], r["20"], r["21"],
                          r["22"]),
                         (D("5000"), D("15900.00"), D("5000"), D("4250.00"), D("4950.00"),
                          D("50.00"), D("7.50"), D("26.00"), D("7.50")))

    def test_example_2_riley_and_parker(self):
        # Joint, both under 65 and both retired on disability (box 5): disability pensions
        # 13,000 together, nontaxable social security 2,000, AGI 40,000. Line 12 7,500;
        # line 18 2,000 + 15,000 = 17,000; line 19 is less than zero, so no credit.
        r = schedule_r(filing_status="mfj", box=5, disability_statement=True,
                       taxable_disability_income="8000", spouse_taxable_disability_income="5000",
                       nontaxable_social_security="2000", other_nontaxable_pensions="0",
                       agi="40000", form1040_line18="3000", schedule3_lines_1_2_6l="0")
        self.assertEqual((r["11"], r["12"], r["17"], r["18"], r["22"]),
                         (D("13000.00"), D("7500"), D("15000.00"), D("17000.00"), D("0.00")))
        self.assertEqual(r["no_credit_reason"], "line 19 is zero or less")


class OtherCases(unittest.TestCase):
    def test_age_65_limited_by_tax(self):
        # Single, 70 (box 1), AGI 9,000: 5,000 - (9,000 - 7,500) / 2 = 4,250; 15% = 637.50;
        # Form 1040 line 18 500 less Schedule 3 lines 1, 2 and 6l of 100 limits it to 400.
        r = schedule_r(filing_status="single", box=1, nontaxable_social_security="0",
                       other_nontaxable_pensions="0", agi="9000", form1040_line18="500",
                       schedule3_lines_1_2_6l="100")
        self.assertEqual((r["19"], r["20"], r["21"], r["22"], r["schedule3_6d"]),
                         (D("4250.00"), D("637.50"), D("400.00"), D("400.00"), D("400.00")))

    def test_box_6_adds_5000(self):
        # One spouse 65+, the other under 65 and disabled with 1,000 of disability income:
        # line 11 = 6,000, line 12 = smaller of 7,500 and 6,000.
        r = schedule_r(filing_status="mfj", box=6, disability_statement=True,
                       taxable_disability_income="1000", nontaxable_social_security="0",
                       other_nontaxable_pensions="0", agi="10000", form1040_line18="1000",
                       schedule3_lines_1_2_6l="0")
        self.assertEqual((r["11"], r["12"], r["19"], r["22"]),
                         (D("6000.00"), D("6000.00"), D("6000.00"), D("900.00")))

    def test_refusals(self):
        base = dict(filing_status="single", box=1, nontaxable_social_security="0",
                    other_nontaxable_pensions="0", agi="9000", form1040_line18="500",
                    schedule3_lines_1_2_6l="0")
        for kw, msg in ((dict(box=3), "isn't a Part I box"),
                        (dict(box=2, taxable_disability_income="100"), "Part II"),
                        (dict(taxable_disability_income="100"), "isn't completed"),
                        (dict(resident_for_the_credit=False), "nonresident"),
                        (dict(nontaxable_social_security="-1"), "negative")):
            args = dict(base)
            args.update(kw)
            with self.assertRaisesRegex(ValueError, msg):
                schedule_r(**args)


if __name__ == "__main__":
    unittest.main()
