"""Section 704(c) property under the proration method with varying interests (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import VARYING_704C_SCOPE, allocate
from tests.test_partnership_section704c import prop
from tests.test_partnership_varying_allocation import varying_fixture


def fixture(props):
    q = varying_fixture()
    q["scope"] = dict.fromkeys(VARYING_704C_SCOPE, True)
    q["section_704c_properties"] = props
    return q


def run(q):
    return allocate(q, digest(q))


class Varying704cTests(unittest.TestCase):
    def test_book_shares_are_day_weighted(self):
        # B contributed the property and held 40% all year. Day-weighted shares: A 911/1825, B 730/1825,
        # C 184/1825. Noncontributors' book shares of 1,000 book depreciation: A 499.18, C 100.82 (600 in all),
        # more than the 400 of tax depreciation, so the ceiling rule shares 400 between A and C by book share:
        # A 400 x 911/1095 = 332.79, C 67.21.
        r = run(fixture([prop(contributor="B")]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        ev = r["section_704c"][0]
        self.assertEqual(ev["tax_depreciation"], {"A": "332.79", "B": "0.00", "C": "67.21"})
        self.assertTrue(ev["depreciation_ceiling_rule_applied"])

    def test_contributor_must_hold_all_year(self):
        with self.assertRaisesRegex(WorkpaperError, "all year"):
            run(fixture([prop(contributor="C")]))



class VaryingSpecial704cTests(unittest.TestCase):
    """Section 704(c) property with special allocations under proration (Regs. 1.704-3(b), 1.706-4)."""
    def fixture(self, props):
        from taxora.partnership_workpapers import VARYING_SPECIAL_704C_SCOPE
        from tests.test_partnership_varying_special import sa
        q = fixture(props)
        q["scope"] = dict.fromkeys(VARYING_SPECIAL_704C_SCOPE, True)
        # Box 1: A and B equally for Jan 1-Jun 30 (181 days); A 1, B 1, C 2 for Jul 1-Dec 31 (184 days).
        q["special_allocations"] = [sa("ord", ["1"], {"A": 1, "B": 1}, {"A": 1, "B": 1, "C": 2})]
        return q

    def test_book_shares_follow_box_1_special_ratio(self):
        # Year box 1 ratio: A (90.5 + 46)/365, B the same, C 92/365. Noncontributors' book shares of the
        # 1,000 book depreciation (A 373.97, C 252.05) exceed the 400 of tax depreciation, so the ceiling
        # rule shares 400 by book share: A 400 x 136.5/228.5 = 238.95, C 400 x 92/228.5 = 161.05.
        r = run(self.fixture([prop(contributor="B")]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        self.assertEqual(r["section_704c"][0]["tax_depreciation"], {"A": "238.95", "B": "0.00", "C": "161.05"})
        # Box 1: 40,400 before the property's tax depreciation, shared by the year ratio, less each share.
        got = {o: r["owners"][o]["box_candidates"]["1"] for o in "ABC"}
        self.assertEqual(got["B"], "15108.49")
        self.assertEqual(got["A"], "14869.54")

    def test_sold_property_needs_the_same_ratio_on_its_gain_box(self):
        q = self.fixture([prop(contributor="B", sale={"amount_realized": "12000"}, gain_box="9a")])
        with self.assertRaisesRegex(WorkpaperError, "same book sharing"):
            run(q)

    def test_extraordinary_items_still_refused(self):
        from tests.test_partnership_extraordinary_items import item
        q = self.fixture([prop(contributor="B")])
        q["extraordinary_items"] = [item("sale", "9a", 500, "2025-03-10")]
        with self.assertRaisesRegex(WorkpaperError, "extraordinary"):
            run(q)


if __name__ == "__main__":
    unittest.main()
