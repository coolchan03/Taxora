"""Extraordinary items together with special allocations under proration (synthetic)."""
import unittest

from taxora.individual_payroll import digest
from taxora.partnership_workpapers import VARYING_EI_SPECIAL_SCOPE, allocate
from tests.test_partnership_extraordinary_items import ei_fixture, item
from tests.test_partnership_varying_special import sa


def run(q):
    return allocate(q, digest(q))


class ExtraordinarySpecialTests(unittest.TestCase):
    def test_item_follows_the_special_ratio_of_its_period(self):
        q = ei_fixture([item("cod-1", "1", 2000, "2025-10-01", "vi"), item("sale-1", "9a", 5000, "2025-03-01")])
        q["scope"] = dict.fromkeys(VARYING_EI_SPECIAL_SCOPE, True)
        q["special_allocations"] = [sa("ord", ["1"], {"A": 1}, {"B": 1, "C": 1})]
        r = run(q)
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        o = r["owners"]
        # Box 1: the 2,000 item on October 1 goes B 1,000 / C 1,000 under the agreed ratio for that period
        # (1.706-4(e)(1): interests "in the partnership item"); the other 38,000 is prorated by day under the
        # special ratios: A 38,000 x 181/365 = 18,843.84, B and C 38,000 x 92/365 = 9,578.08 each.
        self.assertEqual([o[p]["box_candidates"]["1"] for p in "ABC"], ["18843.84", "10578.08", "10578.08"])
        # Box 9a has no special allocation: the item follows holdings on March 1 (A 60, B 40).
        self.assertEqual([o[p]["box_candidates"]["9a"] for p in "ABC"], ["3000.00", "2000.00", "0.00"])
        self.assertEqual(len(r["special_allocations"]), 1)
        self.assertEqual(len(r["extraordinary_items"]), 2)


if __name__ == "__main__":
    unittest.main()
