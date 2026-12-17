import unittest
from decimal import Decimal as D

from taxora.form8936_clean_vehicle import clean_vehicle

Z = ["0"] * 4


def run(**kw):
    base = dict(magi_2025=["120000"] + Z, magi_2024=["110000"] + Z, filing_status_2024="S", part3_credit="7500",
                line10="9000", line11="500", reviewed=True)
    base.update(kw)
    return clean_vehicle(**base)


class Form8936Tests(unittest.TestCase):
    def test_personal_credit_limited_by_tax(self):
        r = run()
        self.assertEqual(r["magi_test_amount"], D("110000.00"))
        self.assertEqual(r["line12"], D("8500.00"))
        self.assertEqual(r["line13"], D("7500.00"))
        r = run(line10="3000", line11="500")
        self.assertEqual(r["line13"], D("2500.00"))

    def test_either_year_within_limit_qualifies(self):
        r = run(magi_2025=["200000"] + Z, magi_2024=["140000"] + Z)
        self.assertEqual(r["line13"], D("7500.00"))

    def test_over_both_years_disallowed(self):
        r = run(magi_2025=["200000"] + Z, magi_2024=["190000"] + Z)
        self.assertEqual(r["line13"], D("0.00"))
        self.assertIn("MAGI", r["part2_part3_reason"])

    def test_previously_owned_within_limit(self):
        r = run(magi_2025=["60000"] + Z, magi_2024=["70000"] + Z, part3_credit="0", part4_credit="4000", line15="5000", line16="1000")
        self.assertEqual(r["line17"], D("4000.00"))
        self.assertEqual(r["line18"], D("4000.00"))

    def test_previously_owned_over_limit(self):
        r = run(part3_credit="0", part4_credit="4000", line15="5000", line16="1000")
        self.assertEqual(r["line18"], D("0.00"))

    def test_estates_and_commercial(self):
        r = run(filing_status_2024="ESTATE", part3_credit="0", part4_credit="1000", line15="2000")
        self.assertEqual(r["line18"], D("0.00"))
        r = run(part5_credit="15000", part5_from_pass_through="2000", part2_credit="500", part2_from_pass_through="250")
        self.assertEqual(r["line21"], D("17000.00"))
        self.assertEqual(r["line8"], D("750.00"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(filing_status_2024="X"), dict(magi_2025=["1"] * 4), dict(line10="-1")):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
