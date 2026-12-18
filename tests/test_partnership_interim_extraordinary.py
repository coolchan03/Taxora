"""Extraordinary items under the interim closing method (Treas. Reg. 1.706-4(e)(1)), synthetic."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import INTERIM_EI_SCOPE, allocate
from tests.test_partnership_interim_closing import interim_fixture


def ei_fixture(items, nine_a_first=5000):
    q = interim_fixture()
    # Monthly convention: C's purchase on June 20 is deemed to happen at the end of
    # June, but the reviewed record shows C already held its 20 units on June 25.
    q["closing_agreement"] = {"source_id": "agreement", "agreement_date": "2026-01-15",
                              "return_due_date": "2026-03-16", "reviewed": True,
                              "convention": "monthly", "regular_closings": False}
    first, second = q["segments"][0]["items"], q["segments"][1]["items"]
    total = int(first["9a"]["amount"]) + int(second["9a"]["amount"])
    first["9a"]["amount"], second["9a"]["amount"] = str(nine_a_first), str(total - nine_a_first)
    q["scope"] = dict.fromkeys(INTERIM_EI_SCOPE, True)
    q["extraordinary_items"] = items
    return q


def item(box="9a", amount="5000", day="2025-06-25", holdings=None):
    holdings = holdings or {"A": 40, "B": 40, "C": 20}
    return {"item_id": "sale-" + day, "box": box, "amount": amount, "date": day, "category": "i",
            "source_id": "closing-statement", "reviewed": True,
            "total_units": sum(holdings.values()), "holdings": holdings}


def run(q):
    return allocate(q, digest(q))


class InterimExtraordinaryItemTests(unittest.TestCase):
    def test_item_follows_holdings_at_the_time_not_the_segment(self):
        r = run(ei_fixture([item()]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        got = [r["owners"][p]["box_candidates"]["9a"] for p in "ABC"]
        # Without the rule the first segment's 60/40 would give A 3,000 and B 2,000.
        self.assertEqual(got, ["2000.00", "2000.00", "1000.00"])
        ev = r["extraordinary_items"][0]
        self.assertEqual((ev["segment_start"], ev["category"]), ("2025-01-01", "Treas. Reg. 1.706-4(e)(2)(i)"))
        # Segment evidence still shows the closed-books amount, item included.
        self.assertEqual(r["segments"][0]["items"]["9a"], "5000.00")

    def test_refusals(self):
        with self.assertRaisesRegex(WorkpaperError, "larger than its segment"):
            # Box 13A can't be negative, and the first segment's books show none of it.
            run(ei_fixture([item(box="13A", amount="500")]))
        with self.assertRaisesRegex(WorkpaperError, "known partners"):
            run(ei_fixture([item(holdings={"Z": 1})]))
        with self.assertRaisesRegex(WorkpaperError, "other than dividends"):
            run(ei_fixture([item(box="6a")]))
        with self.assertRaisesRegex(WorkpaperError, "Duplicate"):
            run(ei_fixture([item(amount="2500"), item(amount="2500")]))
        q = interim_fixture()
        q["extraordinary_items"] = [item()]
        with self.assertRaises(WorkpaperError):
            run(q)  # the standard interim scope still says there are no extraordinary items


if __name__ == "__main__":
    unittest.main()
