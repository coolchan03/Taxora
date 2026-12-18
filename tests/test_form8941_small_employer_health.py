import unittest
from decimal import Decimal as D

from taxora.form8941_small_employer_health import credit


def run(**kw):
    base = dict(shop_yes=True, prior_credit_year=False, employees=8, total_hours=8 * 2080, total_wages="240000",
                premiums_paid="40000", premiums_average="50000", tax_exempt=False, reviewed=True)
    base.update(kw)
    return credit(**base)


class Form8941Tests(unittest.TestCase):
    def test_small_employer_full_credit(self):
        r = run()
        self.assertEqual(r["line2"], 8)
        self.assertEqual(r["line3"], D("30000.00"))
        self.assertEqual(r["line6"], D("40000.00"))
        self.assertEqual(r["line7"], D("20000.00"))
        self.assertEqual(r["line9"], D("20000.00"))
        self.assertEqual(r["line12"], D("20000.00"))

    def test_fte_phaseout_worksheet5(self):
        # 15 FTEs: line 7 x (5/15) removed. line 7 = 20,000 -> 13,333.33 (fraction .333333)
        r = run(employees=15, total_hours=15 * 2080, total_wages="450000")
        self.assertEqual(r["line8"], D("13333.34"))
        self.assertEqual(r["line12"], min(r["line9"], D("40000.00")))

    def test_wage_phaseout_worksheet6(self):
        # 8 FTEs, average wages 40,000 -> (40,000-33,300)/33,300 = 0.201201
        r = run(total_wages="320000")
        self.assertEqual(r["line3"], D("40000.00"))
        self.assertEqual(r["line9"], D("20000.00") - D("20000.00") * D("0.201201"))

    def test_zero_cases(self):
        self.assertEqual(run(employees=25, total_hours=25 * 2080, total_wages="500000")["line12"], D("0.00"))
        self.assertEqual(run(total_wages=str(67000 * 8))["line12"], D("0.00"))

    def test_state_subsidy_and_fte_floor(self):
        r = run(total_hours=1000, employees=1, total_wages="20000", state_subsidies="30000")
        self.assertEqual(r["line2"], 1)
        self.assertEqual(r["line11"], D("10000.00"))
        self.assertEqual(r["line12"], D("10000.00"))

    def test_tax_exempt_uses_35_percent_and_line20(self):
        r = run(tax_exempt=True, payroll_taxes="5000")
        self.assertEqual(r["line7"], D("14000.00"))
        self.assertEqual(r["line20"], D("5000.00"))
        with self.assertRaises(ValueError):
            run(tax_exempt=True)

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(shop_yes=False), dict(prior_credit_year=True), dict(allocation=True),
                   dict(employees=0), dict(premiums_paid="-1")):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
