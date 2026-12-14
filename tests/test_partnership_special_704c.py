"""Section 704(c) property together with special allocations (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import SPECIAL_704C_SCOPE, allocate
from tests.test_partnership_section704c import c_fixture, prop


def sa(aid, boxes, units):
    return {"allocation_id": aid, "boxes": boxes, "units": units, "agreement_source_id": "agreement-" + aid,
            "reviewed": True}


def fixture(props, allocs):
    q = c_fixture(props)
    q["scope"] = dict.fromkeys(SPECIAL_704C_SCOPE, True)
    q["special_allocations"] = allocs
    return q


def run(q):
    return allocate(q, digest(q))


class Special704cTests(unittest.TestCase):
    def test_book_shares_follow_the_box_1_special_ratio(self):
        # Box 1 is shared 50/50 by agreement. Without the 400 of tax depreciation, 40,400 splits
        # 20,200 / 20,200. B's book share of the 1,000 book depreciation is now 500, so all 400 of
        # tax depreciation goes to B and the ceiling rule limits B (500 > 400).
        r = run(fixture([prop()], [sa("ord", ["1"], {"A": 1, "B": 1})]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        a, b = r["owners"]["A"]["box_candidates"], r["owners"]["B"]["box_candidates"]
        self.assertEqual((a["1"], b["1"]), ("20200.00", "19800.00"))
        ev = r["section_704c"][0]
        self.assertEqual(ev["tax_depreciation"], {"A": "0.00", "B": "400.00"})
        self.assertTrue(ev["depreciation_ceiling_rule_applied"])
        self.assertEqual(r["special_allocations"][0]["units"], {"A": 1, "B": 1})

    def test_sale_needs_one_book_ratio(self):
        p = prop(sale={"amount_realized": "10000"}, gain_box="10", tax_dep="0", book_dep="0", book="9000",
                 tax="3600")
        with self.assertRaisesRegex(WorkpaperError, "same book sharing"):
            run(fixture([p], [sa("ord", ["1"], {"A": 1, "B": 1})]))
        r = run(fixture([p], [sa("ord", ["1", "10"], {"A": 1, "B": 1})]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])


if __name__ == "__main__":
    unittest.main()
