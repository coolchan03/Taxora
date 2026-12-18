"""Box-level special allocations from the partnership agreement (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import SPECIAL_SCOPE, allocate, basis
from tests.test_partnership_workpapers import basis_fixture, fixture


def special(aid, boxes, units):
    return {"allocation_id": aid, "boxes": boxes, "units": units,
            "agreement_source_id": "agreement-section-" + aid, "reviewed": True}


def sa_fixture(allocs):
    q = fixture()
    q["scope"] = dict.fromkeys(SPECIAL_SCOPE, True)
    q["special_allocations"] = allocs
    return q


def run(q):
    return allocate(q, digest(q))


class SpecialAllocationTests(unittest.TestCase):
    def test_specially_allocated_box_uses_its_own_ratio(self):
        # Box 12 (section 179) all to B; charitable 13A 50/50; everything else 60/40.
        r = run(sa_fixture([special("s179", ["12"], {"B": 1}), special("charity", ["13A"], {"A": 1, "B": 1})]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        a, b = r["owners"]["A"]["box_candidates"], r["owners"]["B"]["box_candidates"]
        self.assertEqual((a["12"], b["12"]), ("0.00", "6000.00"))
        self.assertEqual((a["13A"], b["13A"]), ("500.00", "500.00"))
        self.assertEqual((a["1"], b["1"]), ("24000.00", "16000.00"))
        self.assertEqual(len(r["special_allocations"]), 2)

    def test_dividends_move_together(self):
        r = run(sa_fixture([special("div", ["6a", "6b"], {"A": 3, "B": 1})]))
        a = r["owners"]["A"]["box_candidates"]
        self.assertEqual((a["6a"], a["6b"]), ("1500.00", "1125.00"))
        with self.assertRaisesRegex(WorkpaperError, "6a and 6b"):
            run(sa_fixture([special("div", ["6a"], {"A": 1})]))

    def test_refusals(self):
        with self.assertRaisesRegex(WorkpaperError, "only one special allocation"):
            run(sa_fixture([special("x", ["12"], {"A": 1}), special("y", ["12"], {"B": 1})]))
        with self.assertRaisesRegex(WorkpaperError, "known partners"):
            run(sa_fixture([special("x", ["12"], {"Z": 1})]))
        with self.assertRaisesRegex(WorkpaperError, "pro-rata"):
            run(sa_fixture([special("x", ["4a"], {"A": 1})]))
        with self.assertRaisesRegex(WorkpaperError, "at least one"):
            run(sa_fixture([]))
        q = fixture()
        q["special_allocations"] = [special("x", ["12"], {"A": 1})]
        with self.assertRaises(WorkpaperError):
            run(q)  # standard scope still says there are no special allocations

    def test_basis_accepts_special_allocation_source(self):
        q = basis_fixture("B", sa_fixture([special("s179", ["12"], {"B": 1})]))
        self.assertTrue(basis(q, digest(q))["component_reconciled"])


if __name__ == "__main__":
    unittest.main()
