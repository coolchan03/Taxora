import unittest
from decimal import Decimal as D

from taxora.form8396_mortgage_interest_credit import mortgage_interest_credit


def run(**kw):
    base = dict(interest_paid="8000", credit_rate_percent="20", credit_limit_line8="5000", reviewed=True)
    base.update(kw)
    return mortgage_interest_credit(**base)


class Form8396Tests(unittest.TestCase):
    def test_within_limit_no_part2(self):
        r = run()
        self.assertEqual(r["line3"], D("1600.00"))
        self.assertEqual(r["line9"], D("1600.00"))
        self.assertNotIn("line10", r)

    def test_limit_binds_and_carryforward(self):
        # line3 = 1600, carry 2022 100, 2023 200, 2024 300 -> line7 2200; limit 1000 -> line9 1000
        r = run(credit_limit_line8="1000", carry_2022="100", carry_2023="200", carry_2024="300")
        self.assertEqual(r["line7"], D("2200.00"))
        self.assertEqual(r["line9"], D("1000.00"))
        self.assertEqual(r["line10"], D("1700.00"))   # 1600 + 100
        self.assertEqual(r["line12"], D("1700.00"))   # larger of 1000 / 1700
        self.assertEqual(r["line13"], D("500.00"))    # 2200 - 1700
        self.assertEqual(r["line14"], D("300.00"))    # min(300, 500)
        self.assertEqual(r["line15"], D("200.00"))
        self.assertEqual(r["line16"], D("200.00"))    # min(200, 200)
        self.assertEqual(r["line17"], D("600.00"))    # 1600 - 1000

    def test_rounding(self):
        self.assertEqual(run(interest_paid="1001.00", credit_rate_percent="15")["line3"], D("150.15"))

    def test_refusals(self):
        for kw in (dict(credit_rate_percent="25"), dict(reissued_certificate=True), dict(interest_paid="-1"),
                   dict(credit_rate_percent="-5"), dict(reviewed=False)):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
