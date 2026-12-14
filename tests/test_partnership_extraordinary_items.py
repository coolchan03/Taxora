"""Extraordinary items under the proration method (Treas. Reg. 1.706-4(e)), synthetic."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import VARYING_EI_SCOPE, allocate
from tests.test_partnership_varying_allocation import varying_fixture


def item(item_id, box, amount, when, category="i"):
    return {"item_id": item_id, "box": box, "amount": str(amount), "date": when,
            "category": category, "source_id": "closing-statement-" + item_id, "reviewed": True}


def ei_fixture(items):
    q = varying_fixture()
    q["scope"] = dict.fromkeys(VARYING_EI_SCOPE, True)
    q["extraordinary_items"] = items
    return q


def run(q):
    return allocate(q, digest(q))


class ExtraordinaryItemTests(unittest.TestCase):
    def test_item_follows_interests_on_its_date_not_proration(self):
        # The whole 5,000 of box 9a is a capital gain from selling a capital asset outside the ordinary course on March 1 (category (i)), when A held 60 and B 40.
        r = run(ei_fixture([item("sale-1", "9a", 5000, "2025-03-01")]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        o = r["owners"]
        self.assertEqual([o[p]["box_candidates"]["9a"] for p in "ABC"], ["3000.00", "2000.00", "0.00"])
        # Box 1 is still prorated by day.
        self.assertEqual(o["A"]["box_candidates"]["1"], "19967.12")
        self.assertEqual(r["extraordinary_items"][0]["category"], "Treas. Reg. 1.706-4(e)(2)(i)")

    def test_partial_box_prorates_the_rest(self):
        # 2,000 of box 1 is a debt discharge on October 1 (A40/B40/C20); 38,000 is prorated.
        r = run(ei_fixture([item("cod-1", "1", 2000, "2025-10-01", "vi")]))
        o = r["owners"]
        self.assertEqual(o["C"]["box_candidates"]["1"],
                         "4231.23")  # 38,000 x 184/1825 = 3831.23..., plus 20% of 2,000
        total = sum(float(o[p]["box_candidates"]["1"]) for p in "ABC")
        self.assertAlmostEqual(total, 40000.0, places=2)

    def test_refusals(self):
        with self.assertRaisesRegex(WorkpaperError, "time of day"):
            run(ei_fixture([item("x", "9a", 5000, "2025-06-30")]))
        with self.assertRaisesRegex(WorkpaperError, "i through xiii"):
            run(ei_fixture([item("x", "9a", 5000, "2025-03-01", "xiv")]))
        with self.assertRaisesRegex(WorkpaperError, "other than dividends"):
            run(ei_fixture([item("x", "6a", 100, "2025-03-01")]))
        with self.assertRaisesRegex(WorkpaperError, "Duplicate"):
            run(ei_fixture([item("x", "9a", 1, "2025-03-01"), item("x", "9a", 1, "2025-03-02")]))
        with self.assertRaisesRegex(WorkpaperError, "zero"):
            run(ei_fixture([item("x", "9a", 0, "2025-03-01")]))

    def test_unsigned_box_items_cannot_exceed_schedule_k(self):
        # Box 13A is 1,000 on Schedule K; an extraordinary item of 1,500 can't fit.
        with self.assertRaisesRegex(WorkpaperError, "more than the Schedule K amount"):
            run(ei_fixture([item("gift-1", "13A", 1500, "2025-03-01", "xiii")]))

    def test_scope_must_switch_when_items_are_listed(self):
        q = varying_fixture()
        q["extraordinary_items"] = []
        with self.assertRaises(WorkpaperError):
            run(q)
        self.assertNotIn("extraordinary_items", run(varying_fixture()))


if __name__ == "__main__":
    unittest.main()
