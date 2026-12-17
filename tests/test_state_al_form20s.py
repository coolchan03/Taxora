import unittest
from decimal import Decimal as D

from taxora.state_al_form20s import form20s, schedule_a


def run(**kw):
    base = dict(gross_receipts="1000000", returns_allowances="10000", cost_of_goods_sold="400000", form4797_gain="5000",
                other_income="5000", deductions_7_20=["100000"] + ["0"] * 13, schedule_a_line13="2000",
                nonbusiness_everywhere="0", apportionment_factor="0.5", nonbusiness_alabama="0", health_insurance_deduction="0",
                special_tax_line32="0", nonrefundable_credits="0", estimated_payments="0", extension_payments="0",
                prior_payments="0", refundable_credits="0", credit_to_next_year="0", penalty_interest="0", reviewed=True)
    base.update(kw)
    return form20s(**base)


class AlabamaForm20STests(unittest.TestCase):
    def test_income_and_apportionment(self):
        r = run()
        self.assertEqual(r["line1c"], D("990000.00"))
        self.assertEqual(r["line3"], D("590000.00"))
        self.assertEqual(r["line6"], D("600000.00"))
        self.assertEqual(r["line22"], D("500000.00"))
        self.assertEqual(r["line24"], D("502000.00"))
        self.assertEqual(r["line28"], D("251000.00"))
        self.assertEqual(r["line31"], D("251000.00"))
        self.assertEqual(r["line37"], D("0.00"))

    def test_nonbusiness_income_removed_before_apportionment(self):
        r = run(nonbusiness_everywhere="-20000", nonbusiness_alabama="12000", health_insurance_deduction="-1000")
        self.assertEqual(r["line26"], D("482000.00"))
        self.assertEqual(r["line28"], D("241000.00"))
        self.assertEqual(r["line31"], D("252000.00"))        # 241,000 + 12,000 - 1,000

    def test_special_tax_payments_and_refund(self):
        r = run(special_tax_line32="9000", nonrefundable_credits="1000", estimated_payments="5000", penalty_interest="50")
        self.assertEqual(r["line34"], D("8000.00"))
        self.assertEqual(r["line37"], D("3050.00"))
        self.assertEqual(r["amount_due"], D("3050.00"))
        r = run(estimated_payments="500", credit_to_next_year="100")
        self.assertEqual(r["line37"], D("-400.00"))
        self.assertEqual(r["refund"], D("400.00"))

    def test_schedule_a(self):
        r = schedule_a(additions=["100", "200", "0", "0", "50"], deductions=["0", "30", "0", "0", "20"])
        self.assertEqual((r["line6"], r["line12"], r["line13"]), (D("350.00"), D("50.00"), D("300.00")))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(apportionment_factor="1.5"), dict(apportionment_factor="-0.1"),
                   dict(special_tax_line32="100", nonrefundable_credits="200"), dict(estimated_payments="-1"),
                   dict(deductions_7_20=["1"] * 13)):
            with self.assertRaises(ValueError):
                run(**kw)
        with self.assertRaises(ValueError):
            schedule_a(additions=["1"] * 4, deductions=["1"] * 5)


if __name__ == "__main__":
    unittest.main()
