import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form709_entry import build_donee_entry


class Form709EntryTests(unittest.TestCase):
    def test_rows_are_normalized_and_duplicate_donees_aggregate(self):
        result = build_donee_entry([
            {"donee": " Alice ", "gift": "10000"},
            {"donee": "Bob", "gift": "25000.50"},
            {"donee": "Alice", "gift": "12000"},
        ])
        self.assertEqual(result["rows"][0], {"donee": "Alice", "gift": Decimal("10000.00")})
        self.assertEqual(result["gifts"], {"Alice": Decimal("22000.00"),
                                           "Bob": Decimal("25000.50")})

    def test_empty_malformed_and_negative_rows_are_refused(self):
        for rows in ([], [{"donee": "Alice"}], [{"donee": "Alice", "gift": "-1"}],
                     [{"donee": "", "gift": "1"}], ["bad"]):
            with self.assertRaises(DiagnosticError) as ctx:
                build_donee_entry(rows)
            self.assertEqual(ctx.exception.diagnostic.form, "Form 709")

    def test_extra_keys_are_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            build_donee_entry([{"donee": "Alice", "gift": "1", "note": "x"}])
        self.assertIn("only donee and gift", ctx.exception.diagnostic.message)


if __name__ == "__main__":
    unittest.main()
