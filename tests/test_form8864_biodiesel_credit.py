import unittest
from decimal import Decimal as D

from taxora.form8864_biodiesel_credit import biodiesel_credit


def run(**kw):
    base = dict(gallons_before_july_2025="12000", gallons_after_june_2025="5000", flow_through_credit="75.50", reviewed=True)
    base.update(kw)
    return biodiesel_credit(**base)


class Form8864Tests(unittest.TestCase):
    def test_lines(self):
        r = run()
        self.assertEqual(r["line7"], D("1200.00"))
        self.assertEqual(r["line8"], D("1000.00"))
        self.assertEqual(r["line9"], D("2200.00"))
        self.assertEqual(r["line11"], D("2275.50"))
        self.assertNotIn("line13", r)

    def test_rounding(self):
        self.assertEqual(run(gallons_before_july_2025="0.55", gallons_after_june_2025="0")["line7"], D("0.06"))

    def test_trust_allocation(self):
        r = run(cooperative_estate_or_trust=True, allocated_to_patrons_or_beneficiaries="1000")
        self.assertEqual(r["line13"], D("1275.50"))

    def test_refusals(self):
        cases = (dict(gallons_before_july_2025="-1"), dict(allocated_to_patrons_or_beneficiaries="5"),
                 dict(cooperative_estate_or_trust=True, allocated_to_patrons_or_beneficiaries="99999"), dict(reviewed=False))
        for kw in cases:
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
