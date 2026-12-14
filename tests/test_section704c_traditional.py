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


class RemedialMethodTests(unittest.TestCase):
    """Treas. Reg. 1.704-3(d)(7) Example 1: L contributes property with $4,000 tax basis and
    $10,000 book value (4 years left of a 10-year straight-line period); M contributes cash; 50/50."""
    BASE = dict(contributor="L", book_sharing_units={"L": 1, "M": 1}, method="remedial")

    def test_years_1_to_4_no_remedial_items(self):
        r = traditional_year(**self.BASE, book_value_start="10000", tax_basis_start="4000",
                             book_depreciation="1600", tax_depreciation="1000")
        self.assertEqual(r["tax_depreciation"], {"L": D("200.00"), "M": D("800.00")})
        self.assertEqual(r["remedial_depreciation"], {"L": D("0.00"), "M": D("0.00")})

    def test_year_5_remedial_depreciation(self):
        # After year 4: book value 10,000 - 4 x 1,600 = 3,600; tax basis 0.
        r = traditional_year(**self.BASE, book_value_start="3600", tax_basis_start="0",
                             book_depreciation="600", tax_depreciation="0")
        self.assertEqual(r["tax_depreciation"], {"L": D("0.00"), "M": D("0.00")})
        # M gets a $300 remedial deduction; L gets $300 of offsetting income.
        self.assertEqual(r["remedial_depreciation"], {"L": D("-300.00"), "M": D("300.00")})

    def test_remedial_on_a_book_loss_sale(self):
        r = traditional_year(contributor="A", book_sharing_units={"A": 1, "B": 1}, method="remedial",
                             book_value_start="9000", tax_basis_start="3600", book_depreciation="0",
                             tax_depreciation="0", sale={"amount_realized": "8000"})
        self.assertEqual(r["tax_gain"], {"A": D("4400.00"), "B": D("0.00")})
        # B's $500 book loss is limited by the ceiling rule: remedial loss to B, offsetting gain to A.
        self.assertEqual(r["remedial_gain"], {"A": D("500.00"), "B": D("-500.00")})

    def test_traditional_has_no_remedial_items_and_unknown_method_is_refused(self):
        r = traditional_year(contributor="L", book_sharing_units={"L": 1, "M": 1}, book_value_start="3600",
                             tax_basis_start="0", book_depreciation="600", tax_depreciation="0")
        self.assertNotIn("remedial_depreciation", r)
        with self.assertRaisesRegex(ValueError, "traditional, remedial or curative"):
            traditional_year(**dict(self.BASE, method="other"), book_value_start="1", tax_basis_start="1",
                             book_depreciation="0", tax_depreciation="0")


class CurativeMethodTests(unittest.TestCase):
    def test_example_1(self):
        # Treas. Reg. 1.704-3(c)(4) Example 1: E contributes equipment (tax basis 4,000, book
        # 10,000; book depreciation 1,000 and tax 400 a year); F contributes cash used for
        # inventory sold at a 700 gain; 50/50. F's tax depreciation is 100 short of book,
        # so 100 of the inventory income goes to E instead of F.
        r = traditional_year(contributor="E", book_sharing_units={"E": 1, "F": 1}, method="curative",
                             book_value_start="10000", tax_basis_start="4000", book_depreciation="1000",
                             tax_depreciation="400", curative_income="700")
        self.assertEqual(r["tax_depreciation"], {"E": D("0.00"), "F": D("400.00")})
        self.assertEqual(r["curative_income_shift"], {"E": D("-100.00"), "F": D("100.00")})
        self.assertEqual(r["curative_shortfall_left"], {"F": D("0.00")})

    def test_curative_limited_by_available_income(self):
        r = traditional_year(contributor="E", book_sharing_units={"E": 1, "F": 1}, method="curative",
                             book_value_start="10000", tax_basis_start="4000", book_depreciation="1000",
                             tax_depreciation="400", curative_income="120")
        self.assertEqual(r["curative_income_shift"], {"E": D("-60.00"), "F": D("60.00")})
        self.assertEqual(r["curative_shortfall_left"], {"F": D("40.00")})

    def test_refusals(self):
        base = dict(contributor="E", book_sharing_units={"E": 1, "F": 1}, book_value_start="10000",
                    tax_basis_start="4000", book_depreciation="1000", tax_depreciation="400")
        with self.assertRaisesRegex(ValueError, "curative_income"):
            traditional_year(**base, method="curative")
        with self.assertRaisesRegex(ValueError, "curative_income"):
            traditional_year(**base, curative_income="1")
        with self.assertRaisesRegex(ValueError, "curative allocations only"):
            traditional_year(**base, prior_shortfall={"F": "1"})
        with self.assertRaisesRegex(ValueError, "needs a sale"):
            traditional_year(**base, method="curative", curative_income="1", sale_gain_cures_depreciation=True)
        with self.assertRaisesRegex(ValueError, "contribution-year"):
            traditional_year(**base, method="curative", curative_income="1", prior_shortfall={"F": "1"})
        with self.assertRaisesRegex(ValueError, "noncontributing"):
            traditional_year(**base, method="curative", curative_income="1", prior_shortfall={"E": "1"},
                             catch_up_agreement=True)

    def test_example_3_reasonable_period_and_catch_up(self):
        # 1.704-3(c)(4) Example 3(ii)(C): J's equipment (basis 1,000, book 10,000) has one year
        # of cost recovery left; K's tax depreciation is 4,000 short; 8,000 of sales income;
        # over the 10-year economic life only 400 of K's share goes to J this year.
        year1 = traditional_year(contributor="J", book_sharing_units={"J": 1, "K": 1}, method="curative",
                                 book_value_start="10000", tax_basis_start="1000", book_depreciation="10000",
                                 tax_depreciation="1000", curative_income="8000", curative_cap="400")
        self.assertEqual(year1["curative_income_shift"], {"J": D("-400.00"), "K": D("400.00")})
        self.assertEqual(year1["curative_shortfall_left"], {"K": D("3600.00")})
        year2 = dict(contributor="J", book_sharing_units={"J": 1, "K": 1}, method="curative",
                     book_value_start="0", tax_basis_start="0", book_depreciation="0", tax_depreciation="0",
                     curative_income="1000", curative_cap="400", prior_shortfall={"K": "3600"})
        r = traditional_year(**year2, catch_up_agreement=True)
        self.assertEqual(r["curative_income_shift"], {"J": D("-400.00"), "K": D("400.00")})
        self.assertEqual(r["curative_shortfall_left"], {"K": D("3200.00")})

    def test_curative_gain_on_sale_covers_prior_years(self):
        # Synthetic: Example 1's equipment in a later year with 100 of F's shortfall left
        # from before, sold for 9,000 after this year's depreciation; the agreement lets
        # gain on the sale cure limited depreciation (1.704-3(c)(3)(iii)(B)).
        base = dict(contributor="E", book_sharing_units={"E": 1, "F": 1}, method="curative",
                    book_value_start="9000", tax_basis_start="3600", book_depreciation="1000",
                    tax_depreciation="400", curative_income="0", prior_shortfall={"F": "100"},
                    sale={"amount_realized": "9000"})
        r = traditional_year(**base, sale_gain_cures_depreciation=True)
        self.assertEqual(r["book_gain"], {"E": D("500.00"), "F": D("500.00")})
        self.assertEqual(r["curative_gain_shift"], {"E": D("-200.00"), "F": D("200.00")})
        self.assertEqual(r["tax_gain"], {"E": D("5500.00"), "F": D("300.00")})
        self.assertEqual(r["curative_shortfall_left"], {"F": D("0.00")})
        plain = traditional_year(**base)
        self.assertEqual(plain["tax_gain"], {"E": D("5300.00"), "F": D("500.00")})
        self.assertEqual(plain["curative_shortfall_left"], {"F": D("200.00")})


if __name__ == "__main__":
    unittest.main()
