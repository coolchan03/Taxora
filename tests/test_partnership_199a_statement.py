"""Section 199A statement (Schedule K-1 box 20 code Z) for a partnership, tax year 2025."""
import copy
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_199a_statement import calculate


def business(**over):
    b = {"business_id": "shop", "name": "Hardware shop", "sstb": False, "aggregation": None,
         "qbi": "10000.01", "qbi_allocation": {"A": "60", "B": "40"},
         "w2_wages": "5000.00", "wage_expense_allocation": {"A": "1", "B": "1"},
         "ubia": "100000.00", "year_end_depreciation_allocation": {"A": "70", "B": "30"},
         "source_id": "tb-2025", "reviewed": True}
    b.update(over)
    return b


def request(**over):
    q = {"tax_year": 2025, "partners": ["A", "B"], "businesses": [business()], "lower_tier_items": [],
         "qualified_reit_dividends": None, "qualified_ptp_income": None,
         "source_id": "ws-199a", "reviewed": True}
    q.update(over)
    return q


def run(q):
    return calculate(q, digest(q))


class Section199AStatementTests(unittest.TestCase):
    def test_each_item_follows_its_own_allocation(self):
        out = run(request())
        a = out["statements"]["A"]["direct"][0]
        b = out["statements"]["B"]["direct"][0]
        self.assertEqual((a["qbi"], b["qbi"]), ("6000.01", "4000.00"))
        self.assertEqual((a["w2_wages"], b["w2_wages"]), ("2500.00", "2500.00"))
        self.assertEqual((a["ubia"], b["ubia"]), ("70000.00", "30000.00"))
        self.assertFalse(a["sstb"])
        self.assertEqual(out["business_totals"][0]["qbi"], "10000.01")

    def test_qbi_loss_splits_to_the_cent(self):
        out = run(request(businesses=[business(qbi="-301.00", qbi_allocation={"A": "2", "B": "1"})]))
        self.assertEqual(out["statements"]["A"]["direct"][0]["qbi"], "-200.67")
        self.assertEqual(out["statements"]["B"]["direct"][0]["qbi"], "-100.33")

    def test_negative_wages_or_ubia_refused(self):
        for field in ("w2_wages", "ubia"):
            with self.assertRaises(WorkpaperError):
                run(request(businesses=[business(**{field: "-1.00"})]))

    def test_allocation_must_cover_exactly_the_partners(self):
        with self.assertRaises(WorkpaperError):
            run(request(businesses=[business(qbi_allocation={"A": "1"})]))
        with self.assertRaises(WorkpaperError):
            run(request(businesses=[business(qbi_allocation={"A": "1", "B": "0", "C": "1"})]))
        with self.assertRaises(WorkpaperError):
            run(request(businesses=[business(qbi_allocation={"A": "0", "B": "0"})]))

    def test_aggregation_disclosure_and_sstb_bar(self):
        trades = [{"description": "Retail hardware", "entity_name": "Shop LLC", "ein": "12-3456789",
                   "change_this_year": "none"},
                  {"description": "Tool rental", "entity_name": "Shop LLC", "ein": "12-3456789",
                   "change_this_year": "formed"}]
        agg = {"trades": trades, "requirements_reviewed": True}
        out = run(request(businesses=[business(aggregation=agg)]))
        self.assertTrue(out["statements"]["A"]["direct"][0]["aggregated"])
        self.assertEqual(out["aggregation_disclosures"][0]["trades"][1]["change_this_year"], "formed")
        with self.assertRaises(WorkpaperError):
            run(request(businesses=[business(aggregation=agg, sstb=True)]))
        with self.assertRaises(WorkpaperError):
            run(request(businesses=[business(aggregation={"trades": trades[:1], "requirements_reviewed": True})]))
        bad = copy.deepcopy(agg)
        bad["trades"][0]["ein"] = "123456789"
        with self.assertRaises(WorkpaperError):
            run(request(businesses=[business(aggregation=bad)]))

    def test_lower_tier_reit_and_ptp_items(self):
        lower = {"item_id": "lt1", "rpe_name": "Lower LP", "rpe_ein": "98-7654321", "business_name": "Lodging",
                 "sstb": False, "qbi": "900.00", "w2_wages": "300.00", "ubia": "0.00",
                 "allocation": {"A": "2", "B": "1"}, "source_id": "k1-lower", "reviewed": True}
        reit = {"amount": "150.00", "allocation": {"A": "1", "B": "2"}, "source_id": "1099-div", "reviewed": True}
        ptp = {"amount": "-30.00", "allocation": {"A": "1", "B": "1"}, "source_id": "k1-ptp", "reviewed": True}
        out = run(request(lower_tier_items=[lower], qualified_reit_dividends=reit, qualified_ptp_income=ptp))
        a = out["statements"]["A"]
        self.assertEqual(a["lower_tier"][0]["qbi"], "600.00")
        self.assertEqual(a["lower_tier"][0]["reported_by"], "Lower LP")
        self.assertEqual(a["qualified_reit_dividends"], "50.00")
        self.assertEqual(out["statements"]["B"]["qualified_reit_dividends"], "100.00")
        self.assertEqual(a["qualified_ptp_income"], "-15.00")
        neg_reit = dict(reit, amount="-1.00")
        with self.assertRaises(WorkpaperError):
            run(request(qualified_reit_dividends=neg_reit))

    def test_review_digest_and_scope(self):
        q = request()
        with self.assertRaises(WorkpaperError):
            calculate(q, "0" * 64)
        for bad in (request(tax_year=2023), request(reviewed=False), request(businesses=[business(), business()]),
                    request(businesses=[business(sstb="no")])):
            with self.assertRaises(WorkpaperError):
                run(bad)
        self.assertIn("presumed to be zero", run(q)["review"][0])
        # 2024: the 2024 i1065 box 20 code Z text reads the same, so the statement is figured for 2024 too.
        r = run(request(tax_year=2024))
        self.assertEqual(r["tax_year"], 2024)


if __name__ == "__main__":
    unittest.main()
