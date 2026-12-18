import unittest
from decimal import Decimal as D

from taxora.form8283_noncash import route


def item(**kw):
    base = dict(description="x", property_type="other", deduction="300")
    base.update(kw)
    return base


class Form8283Tests(unittest.TestCase):
    def test_threshold(self):
        self.assertFalse(route([item(deduction="500")], reviewed=True)["attach_form"])
        self.assertTrue(route([item(deduction="300"), item(deduction="201")], reviewed=True)["attach_form"])

    def test_routing(self):
        full = dict(date_acquired="2019-05", how_acquired="purchase", cost_basis="1000")
        r = route([item(deduction="4000", **full), item(property_type="securities", publicly_traded=True,
                                                          deduction="9000", **full),
                   item(property_type="art_under_20000", deduction="8000", qualified_appraisal=True)], reviewed=True)
        self.assertEqual(len(r["section_a"]), 2)
        self.assertEqual(r["section_b_forms"], 1)
        self.assertEqual(r["total_deduction"], D("21000.00"))

    def test_refusals(self):
        with self.assertRaises(ValueError):
            route([item(property_type="equipment", deduction="6000")], reviewed=True)
        with self.assertRaises(ValueError):
            route([item(property_type="vehicles", deduction="900", date_acquired="2020-01", how_acquired="p",
                        cost_basis="1")], reviewed=True)
        with self.assertRaises(ValueError):
            route([item(deduction="600")], reviewed=True)
        with self.assertRaises(ValueError):
            route([item(property_type="nope")], reviewed=True)
        with self.assertRaises(ValueError):
            route([item(deduction="-1")], reviewed=True)
        with self.assertRaises(ValueError):
            route([item()], reviewed=False)

    def test_small_item_skips_optional_columns(self):
        r = route([item(deduction="400")], reviewed=True)
        self.assertEqual(len(r["section_a"]), 1)


if __name__ == "__main__":
    unittest.main()
