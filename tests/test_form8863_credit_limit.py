"""Form 8863 Credit Limit Worksheet (line 19), 2025. Source: references/federal/irs/2025/i8863--2025.pdf
page 8 (lines 1-7). Synthetic values."""
import unittest
from taxora.form8863_credit_limit import credit_limit, CreditLimitError
from taxora.form8863 import american_opportunity


def wk(**kw):
    base = dict(line18_lifetime="0.00", line9_american="1500.00", form1040_line18="5000.00",
                schedule3_1="0.00", schedule3_2="0.00", schedule3_6d="0.00", schedule3_6l="0.00")
    base.update(kw)
    return credit_limit(**base)


class CreditLimit(unittest.TestCase):
    def test_smaller_of_line3_and_line6(self):
        r = wk()
        self.assertEqual((r["3"], r["6"], r["7"]), ("1500.00", "5000.00", "1500.00"))

    def test_lifetime_credit_adds_to_line3(self):
        r = wk(line18_lifetime="400.00")
        self.assertEqual((r["3"], r["7"]), ("1900.00", "1900.00"))

    def test_schedule3_credits_reduce_line6(self):
        r = wk(schedule3_1="4500.00")
        self.assertEqual((r["5"], r["6"], r["7"]), ("4500.00", "500.00", "500.00"))

    def test_schedule3_lines_1_2_6d_6l_all_counted(self):
        r = wk(schedule3_2="100.00", schedule3_6d="200.00", schedule3_6l="300.00")
        self.assertEqual(r["5"], "600.00")

    def test_line6_negative_gives_zero_credit(self):
        r = wk(schedule3_1="6000.00")
        self.assertEqual((r["6"], r["7"]), ("-1000.00", "0.00"))

    def test_missing_input_refused(self):
        with self.assertRaises(CreditLimitError):
            credit_limit(line18_lifetime="0.00", line9_american="1.00", form1040_line18=None,
                         schedule3_1="0", schedule3_2="0", schedule3_6d="0", schedule3_6l="0")

    def test_negative_input_refused(self):
        with self.assertRaises(CreditLimitError):
            wk(schedule3_6l="-1.00")

    def test_aotc_line19_uses_worksheet(self):
        r = american_opportunity(filing_status="single", magi="30000", expenses="4000.00",
                                 lifetime_line18="0.00", form1040_line18="5000.00",
                                 schedule3_1="4000.00", schedule3_2="0.00", schedule3_6d="0.00",
                                 schedule3_6l="0.00", line23_prior_claims=False,
                                 line24_half_time=True, line25_first_four_years=False,
                                 line26_felony=False)
        self.assertEqual(r["9"], "1500.00")
        self.assertEqual(r["19"], "1000.00")


if __name__ == "__main__":
    unittest.main()
