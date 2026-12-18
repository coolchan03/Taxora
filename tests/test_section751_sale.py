"""Section 751(a) sale of a partnership interest (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.section751_sale import calculate


def q(**kw):
    x = {"tax_year": 2025, "partner_id": "B", "date_of_sale": "2025-09-30", "share_sold": "1",
         "holding_period_long_term": True, "cash_received": "15000.00", "fmv_other_property": "0",
         "liabilities_relieved": "1000.00", "selling_expenses": "0", "basis_of_interest_sold": "10000.00",
         "section_751_items": [{"item_id": "AR", "kind": "unrealized_receivable",
                                "share_of_gain_or_loss": "7000.00"}],
         "collectibles_gain": "0", "unrecaptured_section_1250_gain": "0", "source_id": "src-751", "reviewed": True}
    x.update(kw)
    return x


def run(x):
    return calculate(x, digest(x))


class Section751(unittest.TestCase):
    def test_example_1(self):
        m = run(q())
        self.assertEqual((m["amount_realized"], m["total_gain_or_loss"]), ("16000.00", "6000.00"))
        self.assertEqual((m["section_751_ordinary"], m["capital_gain_or_loss"]), ("7000.00", "-1000.00"))
        self.assertIn("(ii) Gain or loss attributable to section 751 property: 7000.00", m["statement"])
        self.assertTrue(m["review"])

    def test_look_through_and_inventory_loss(self):
        items = [{"item_id": "INV", "kind": "inventory", "share_of_gain_or_loss": "-500.00"},
                 {"item_id": "EQ", "kind": "section_1245_recapture", "share_of_gain_or_loss": "2000.00"}]
        m = run(q(section_751_items=items, collectibles_gain="1000.00", unrecaptured_section_1250_gain="1500.00"))
        self.assertEqual(m["section_751_ordinary"], "1500.00")
        self.assertEqual(m["capital_gain_or_loss"], "4500.00")
        self.assertEqual(m["residual_long_term_capital_gain_or_loss"], "2000.00")
        m = run(q(section_751_items=[], holding_period_long_term=False))
        self.assertEqual((m["capital_gain_or_loss"], m["capital_character"]), ("6000.00", "short-term"))
        self.assertIsNone(m["residual_long_term_capital_gain_or_loss"])

    def test_refusals(self):
        for x in (q(share_sold="0"), q(share_sold="1.5"), q(date_of_sale="2024-12-31"),
                  q(section_751_items=[{"item_id": "EQ", "kind": "section_1245_recapture",
                                        "share_of_gain_or_loss": "-1.00"}]),
                  q(holding_period_long_term=False, collectibles_gain="1.00"),
                  q(section_751_items=[{"item_id": "X", "kind": "goodwill", "share_of_gain_or_loss": "1.00"}])):
            with self.assertRaises(WorkpaperError):
                run(x)


if __name__ == "__main__":
    unittest.main()
