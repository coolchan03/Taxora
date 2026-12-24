import unittest
from decimal import Decimal as D

from taxora.form8911_refueling_property import refueling_credit


def run(**kw):
    base = dict(schedule_a_part2_credit="1000", flow_through_credit="250", schedule_a_part3_credit="600",
                regular_tax_before_credits="9000", foreign_tax_credit="500", other_allowable_credits="1500",
                tentative_minimum_tax="4000", reviewed=True)
    base.update(kw)
    return refueling_credit(**base)


class Form8911Tests(unittest.TestCase):
    def test_flow(self):
        r = run()
        self.assertEqual(r["line3"], D("1250.00"))
        self.assertEqual(r["line6c"], D("2000.00"))
        self.assertEqual(r["line7"], D("7000.00"))
        self.assertEqual(r["line9"], D("3000.00"))
        self.assertEqual(r["line10"], D("600.00"))

    def test_zero_net_tax_with_no_personal_credit(self):
        r = run(schedule_a_part3_credit="0", regular_tax_before_credits="1000")
        self.assertEqual(r["line7"], D("0.00"))
        self.assertEqual(r["line10"], D("0.00"))

    def test_refuses_binding_limit(self):
        with self.assertRaises(ValueError):
            run(tentative_minimum_tax="8500")  # line 9 = 500 < 600

    def test_refusals(self):
        for kw in (dict(schedule_a_part2_credit="-1"), dict(reviewed=False)):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
