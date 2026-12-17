import unittest
from decimal import Decimal as D

from taxora.state_al_form65 import form65


def run(**kw):
    base = dict(gross_receipts="800000", returns_allowances="0", cost_of_goods_sold="300000", other_partnerships_income="1000",
                farm_profit="0", form4797_gain="-500", other_income="500", deductions_9_15=["100000", "50000", "0", "0", "20000", "5000", "10000"],
                depreciation_16a="30000", depreciation_16b="10000", deductions_17_21=["0", "0", "0", "0", "15000"],
                schedule_a_line11="3000", nonbusiness_everywhere="0", apportionment_factor="0.4", nonbusiness_alabama="0",
                health_insurance_deduction="0", reviewed=True)
    base.update(kw)
    return form65(**base)


class AlabamaForm65Tests(unittest.TestCase):
    def test_lines(self):
        r = run()
        self.assertEqual(r["line3"], D("500000.00"))
        self.assertEqual(r["line8"], D("501000.00"))          # 500,000 + 1,000 - 500 + 500
        self.assertEqual(r["line16"], D("20000.00"))
        self.assertEqual(r["line22"], D("220000.00"))         # 185,000 + 20,000 + 15,000
        self.assertEqual(r["line23"], D("281000.00"))
        self.assertEqual(r["line25"], D("284000.00"))
        self.assertEqual(r["line29"], D("113600.00"))
        self.assertEqual(r["line32"], D("113600.00"))

    def test_nonbusiness_and_insurance(self):
        r = run(nonbusiness_everywhere="-4000", nonbusiness_alabama="2500", health_insurance_deduction="-1200")
        self.assertEqual(r["line27"], D("280000.00"))
        self.assertEqual(r["line29"], D("112000.00"))
        self.assertEqual(r["line32"], D("113300.00"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(apportionment_factor="2"), dict(depreciation_16b="40000"),
                   dict(deductions_9_15=["1"] * 6), dict(deductions_17_21=["-1", "0", "0", "0", "0"])):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
