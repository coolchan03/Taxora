"""Schedule K-1 items M and N (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora import k1_items_mn
from taxora.section704c_traditional import traditional_year


def contribution(pid, when, fmv, basis):
    return {"property_id": pid, "description": "Equipment " + pid, "contribution_date": when,
            "fair_market_value": fmv, "adjusted_basis": basis}


def request(contribs=(), balances=(), summarize=(), method=None):
    return {"tax_year": 2025, "tax_year_begin": "2025-01-01", "tax_year_end": "2025-12-31", "partner_id": "A",
            "contributions": list(contribs), "summarize_dates": list(summarize),
            "section_704c_balances": list(balances), "reasonable_method": method,
            "source_id": "ws-mn", "reviewed": True}


def run(q):
    return k1_items_mn.calculate(q, digest(q))


class ItemsMN(unittest.TestCase):
    def test_item_m_statement(self):
        out = run(request([contribution("p1", "2025-04-01", "10000.00", "4000.00"),
                           contribution("p2", "2025-04-01", "3000.00", "5000.00"),
                           contribution("p3", "2025-05-01", "100.00", "100.00")]))
        self.assertTrue(out["item_m_yes"])
        self.assertEqual([s["built_in_gain_or_loss"] for s in out["item_m_statement"]], ["6000.00", "-2000.00"])
        self.assertIsNone(out["item_n"])

    def test_no_built_in_gain_or_loss_means_no(self):
        out = run(request([contribution("p3", "2025-05-01", "100.00", "100.00")]))
        self.assertFalse(out["item_m_yes"])
        self.assertEqual(out["item_m_statement"], [])

    def test_more_than_ten_properties_on_one_date_may_be_summarized(self):
        props = [contribution(f"p{i}", "2025-06-30", "200.00" if i % 2 else "50.00", "100.00") for i in range(11)]
        out = run(request(props, summarize=["2025-06-30"]))
        self.assertEqual(out["item_m_statement"], [{"contribution_date": "2025-06-30", "number_of_properties": 11,
                                                    "total_built_in_gain": "500.00",
                                                    "total_built_in_loss": "300.00"}])
        with self.assertRaises(WorkpaperError):
            run(request(props[:10], summarize=["2025-06-30"]))

    def test_item_n_from_traditional_method(self):
        # 1.704-3(b)(2) Example 1 facts: book 10,000, tax basis 4,000, 1,000 book and 400 tax depreciation.
        year = traditional_year(contributor="A", book_sharing_units={"A": 1, "B": 1}, book_value_start="10000.00",
                                tax_basis_start="4000.00", book_depreciation="1000.00", tax_depreciation="400.00")
        bal = k1_items_mn.item_n_from_traditional("p1", "10000.00", "4000.00", year)
        self.assertEqual(bal, {"property_id": "p1", "beginning": "6000.00", "end": "5400.00"})
        out = run(request(balances=[bal, {"property_id": "p9", "beginning": "-500.00", "end": "-400.00"}],
                          method={"description": "Book value less tax basis, property by property", "reviewed": True}))
        self.assertEqual(out["item_n"], {"beginning": "5500.00", "end": "5000.00"})

    def test_refusals(self):
        bad = [request([contribution("p1", "2024-12-31", "1.00", "0.00")]),
               request([contribution("p1", "2025-01-01", "1.00", "0.00"), contribution("p1", "2025-01-02", "1.00", "0.00")]),
               request(balances=[{"property_id": "p1", "beginning": "1.00", "end": "1.00"}]),
               request(method={"description": "x", "reviewed": True}),
               request([contribution("p1", "2025-01-01", "1.00", "0.00")], summarize=["2025-02-01"])]
        for q in bad:
            with self.assertRaises(WorkpaperError):
                run(q)


if __name__ == "__main__":
    unittest.main()
