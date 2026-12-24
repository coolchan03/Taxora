"""Form 1065 (2025) page 1 line 21 other deductions statement (synthetic; 2025 i1065, Line 21)."""
import unittest

from taxora.form1065_other_deductions import compute_line21


def item(ref, amount, **extra):
    return dict({"description": "Utilities", "source_reference": ref, "amount": amount,
                 "allowable_trade_or_business": True, "reported_elsewhere": False}, **extra)


class Line21Kinds(unittest.TestCase):
    def test_examples_accepted(self):
        r = compute_line21([item("a", "100.00", kind="utilities"), item("b", "50.25", kind="amortization"),
                            item("c", "10.00")])
        self.assertEqual(str(r["line21"]), "160.25")
        self.assertEqual(r["statement"][1]["kind"], "amortization")
        self.assertNotIn("kind", r["statement"][2])

    def test_items_the_instructions_bar(self):
        for kind, words in (("government_fines_and_penalties", "18c"), ("net_operating_loss", "corporations"),
                            ("political_expenses", "18c"), ("entertainment", "274")):
            with self.assertRaisesRegex(ValueError, words):
                compute_line21([item("a", "1.00", kind=kind)])
        with self.assertRaisesRegex(ValueError, "kind must be one of"):
            compute_line21([item("a", "1.00", kind="gifts")])


if __name__ == "__main__":
    unittest.main()
