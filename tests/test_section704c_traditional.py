"""Section 704(c) traditional method, reproducing Treas. Reg. 1.704-3(b)(2) Example 1."""
import unittest
from decimal import Decimal as D

from taxora.section704c_traditional import traditional_year

BASE = dict(contributor="A", book_sharing_units={"A": 50, "B": 50},
            book_value_start="10000", tax_basis_start="4000",
            book_depreciation="1000", tax_depreciation="400")


class TraditionalMethodTests(unittest.TestCase):
    def test_example_1_year_1_ceiling_rule(self):
        r = traditional_year(**BASE)
        self.assertEqual(r["book_depreciation"], {"A": D("500.00"), "B": D("500.00")})
        # Tax depreciation is only 400; all of it goes to B.
        self.assertEqual(r["tax_depreciation"], {"A": D("0.00"), "B": D("400.00")})
        self.assertTrue(r["depreciation_ceiling_rule_applied"])
        self.assertEqual((r["book_value_end"], r["tax_basis_end"], r["built_in_gain_end"]),
                         (D("9000.00"), D("3600.00"), D("5400.00")))

    def test_example_1_year_2_sales(self):
        # The regulation's sale is at the start of year 2: no year-2 depreciation.
        y2 = dict(BASE, book_value_start="9000", tax_basis_start="3600",
                  book_depreciation="0", tax_depreciation="0")
        r = traditional_year(**y2, sale={"amount_realized": "9000"})
        self.assertEqual(r["tax_gain"], {"A": D("5400.00"), "B": D("0.00")})
        r = traditional_year(**y2, sale={"amount_realized": "10000"})
        # 5,400 built-in gain to A, the other 1,000 split equally.
        self.assertEqual(r["tax_gain"], {"A": D("5900.00"), "B": D("500.00")})
        self.assertFalse(r["sale_ceiling_rule_applied"])

    def test_book_loss_does_not_give_noncontributor_a_tax_loss(self):
        y2 = dict(BASE, book_value_start="9000", tax_basis_start="3600",
                  book_depreciation="0", tax_depreciation="0")
        r = traditional_year(**y2, sale={"amount_realized": "8000"})
        self.assertEqual(r["book_gain"], {"A": D("-500.00"), "B": D("-500.00")})
        self.assertEqual(r["tax_gain"], {"A": D("4400.00"), "B": D("0.00")})

    def test_built_in_loss_property(self):
        r = traditional_year(contributor="A", book_sharing_units={"A": 1, "B": 1},
                             book_value_start="10000", tax_basis_start="12000",
                             book_depreciation="1000", tax_depreciation="1200",
                             sale={"amount_realized": "8000"})
        self.assertEqual(r["tax_depreciation"], {"A": D("700.00"), "B": D("500.00")})
        # After depreciation: book 9,000, tax 10,800; sale at 8,000: book loss -1,000, tax loss -2,800.
        self.assertEqual(r["tax_gain"], {"A": D("-2300.00"), "B": D("-500.00")})

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "at least one other partner"):
            traditional_year(**dict(BASE, book_sharing_units={"A": 1}))
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            traditional_year(**dict(BASE, tax_depreciation="5000"))
        with self.assertRaisesRegex(ValueError, "amount_realized"):
            traditional_year(**BASE, sale={"price": "1"})


if __name__ == "__main__":
    unittest.main()
