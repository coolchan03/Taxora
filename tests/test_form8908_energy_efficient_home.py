import unittest
from decimal import Decimal as D

from taxora.form8908_energy_efficient_home import energy_efficient_home_credit


def run(**kw):
    base = dict(homes={"1": 2, "2": 1, "5": 4}, certified_homes_line_e=7, answer_a=True, answer_b=True, answer_c=True,
                flow_through_credit="300", reviewed=True)
    base.update(kw)
    return energy_efficient_home_credit(**base)


class Form8908Tests(unittest.TestCase):
    def test_amounts(self):
        r = run()
        self.assertEqual(r["line1b"], D("5000.00"))
        self.assertEqual(r["line2b"], D("5000.00"))
        self.assertEqual(r["line5b"], D("2000.00"))
        self.assertEqual(r["line6b"], D("0.00"))
        self.assertEqual(r["line8"], D("12300.00"))  # 5000+5000+2000+300

    def test_all_rates(self):
        r = run(homes={"1": 1, "2": 1, "3": 1, "4": 1, "5": 1, "6": 1}, certified_homes_line_e=6, flow_through_credit="0")
        self.assertEqual(r["line8"], D("16500.00"))

    def test_refusals(self):
        cases = (dict(answer_b=False), dict(certified_homes_line_e=6), dict(homes={"1": -1}), dict(homes={"9": 1}),
                 dict(flow_through_credit="-1"), dict(reviewed=False))
        for kw in cases:
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
