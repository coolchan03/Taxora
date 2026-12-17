import unittest
from decimal import Decimal as D

from taxora.state_al_form40 import dependent_amount, federal_tax_deduction, form40, standard_deduction, tax_on


def run(**kw):
    base = dict(status="single", agi="60000", reviewed=True)
    base.update(kw)
    return form40(**base)


class AlabamaForm40Tests(unittest.TestCase):
    def test_booklet_tax_table_example(self):
        # printed example: joint, taxable income 23,360 -> 1,088 (single column 1,128 on the same row)
        self.assertEqual(tax_on("23360", "mfj"), D(1088))
        self.assertEqual(tax_on("23360", "single"), D(1128))

    def test_tax_table_matches_statutory_rates(self):
        # row 49,000-49,100, midpoint 49,050: single 10 + 100 + 5% x 46,050 = 2,412.50 -> 2,413; joint 20 + 200 + 5% x 43,050 = 2,372.50 -> 2,373
        self.assertEqual(tax_on("49000", "single"), D(2413))
        self.assertEqual(tax_on("49000", "mfj"), D(2373))

    def test_low_rows_and_over_100000(self):
        self.assertEqual(tax_on("49", "single"), D(0))
        self.assertEqual(tax_on("75", "single"), D(1))
        self.assertEqual(tax_on("100000", "single"), D("4958.00"))
        self.assertEqual(tax_on("100000", "mfj"), D("4918.00"))
        self.assertEqual(tax_on("150000", "mfj"), D("7418.00"))      # 4,918 + 5% x 50,000
        self.assertEqual(tax_on("120000", "hof"), D("5958.00"))

    def test_standard_deduction_charts(self):
        self.assertEqual(standard_deduction("single", "25999"), D(3000))
        self.assertEqual(standard_deduction("single", "26000"), D(2975))
        self.assertEqual(standard_deduction("single", "60000"), D(2500))
        self.assertEqual(standard_deduction("mfj", "26500"), D(8150))     # booklet prints "25,500" for this row (typo)
        self.assertEqual(standard_deduction("mfj", "35500"), D(5000))
        self.assertEqual(standard_deduction("hof", "26000"), D(5065))
        self.assertEqual(standard_deduction("mfs", "13000"), D(4162))
        self.assertEqual(standard_deduction("mfs", "17750"), D(2500))

    def test_dependent_chart(self):
        self.assertEqual((dependent_amount("50000"), dependent_amount("50001"), dependent_amount("100000"),
                          dependent_amount("100001")), (D(1000), D(500), D(500), D(300)))

    def test_full_return_standard_deduction(self):
        # AGI 60,000 single: standard 2,500 + federal tax deduction 5,000 + personal 1,500 + 2 x 500 dependents = 10,000 -> taxable 50,000
        r = run(federal_tax_deduction_line12="5000", dependents=2)
        self.assertEqual(r["line11"], D(2500))
        self.assertEqual(r["line14"], D(1000))
        self.assertEqual(r["line15"], D("10000.00"))
        self.assertEqual(r["line16"], D("50000.00"))
        self.assertEqual(r["line17"], D(2463))     # row 50,000-50,100 midpoint 50,050: 110 + 5% x 47,050 = 2,462.50 -> 2,463

    def test_itemized_and_floor(self):
        r = run(agi="9000", itemized_deductions="15000")
        self.assertEqual(r["deduction_method"], "itemized")
        self.assertEqual(r["line16"], D("0.00"))
        self.assertEqual(r["line17"], D(0))

    def test_federal_tax_deduction_worksheet(self):
        self.assertEqual(federal_tax_deduction(federal_tax_line22="8000", niit_form8960="200", eic="0",
                                               additional_child_credit="1500", american_opportunity="500",
                                               refundable_adoption="0", form_2439_credits="0"), D("6200.00"))
        self.assertEqual(federal_tax_deduction(federal_tax_line22="100", niit_form8960="0", eic="900",
                                               additional_child_credit="0", american_opportunity="0",
                                               refundable_adoption="0", form_2439_credits="0"), D("0.00"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(status="qss"), dict(part_year=True), dict(nol_carryback_or_carryforward=True),
                   dict(status="mfs", mfs_different_deductions=True), dict(dependents=-1), dict(agi="-1")):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
