import unittest
from datetime import date
from decimal import Decimal as D

from taxora.form4868_extension import extension, filing_address


def run(**kw):
    base = dict(estimated_total_tax="12000", total_payments="9000", amount_paying="3000", reviewed=True)
    base.update(kw)
    return extension(**base)


class Form4868Tests(unittest.TestCase):
    def test_balance_due_and_dates(self):
        r = run()
        self.assertEqual(r["line6"], D("3000.00"))
        self.assertEqual(r["original_due_date"], date(2026, 4, 15))
        self.assertEqual(r["extended_due_date"], date(2026, 10, 15))
        self.assertIsNone(r["automatic_out_of_country_date"])

    def test_overpaid_balance_zero(self):
        self.assertEqual(run(total_payments="15000")["line6"], D("0.00"))

    def test_out_of_country_and_nr_dates(self):
        self.assertEqual(run(out_of_country=True)["automatic_out_of_country_date"], date(2026, 6, 15))
        self.assertEqual(run(form_1040nr_no_wages=True)["original_due_date"], date(2026, 6, 15))

    def test_fiscal_year_dates_and_confirmation(self):
        r = run(tax_year_end="2025-06-30", payment_confirmation=" EFT-12345 ")
        self.assertEqual(r["original_due_date"], date(2025, 10, 15))
        self.assertEqual(r["extended_due_date"], date(2026, 4, 15))
        self.assertTrue(r["fiscal_year"])
        self.assertEqual(r["payment_confirmation"], "EFT-12345")
        self.assertEqual(run(tax_year_end="2025-06-30", out_of_country=True)["automatic_out_of_country_date"], date(2025, 12, 15))
        nr = run(tax_year_end="2025-06-30", form_1040nr_no_wages=True)
        self.assertEqual((nr["original_due_date"], nr["extended_due_date"]), (date(2025, 12, 15), date(2026, 6, 15)))

    def test_filing_address_rows(self):
        def addr(**kw):
            r = filing_address(**kw)
            return r["kind"], r["address"]
        self.assertIn("Box 1302, Charlotte, NC 28201-1302", addr(state="TX", making_payment=True)[1])
        self.assertIn("Austin, TX 73301-0045", addr(state="AL", making_payment=False)[1])
        self.assertIn("Box 931300, Louisville, KY 40293-1300", addr(state="AZ", making_payment=True)[1])
        self.assertIn("Austin, TX 73301-0045", addr(state="OK", making_payment=False)[1])
        self.assertIn("Kansas City, MO 64999-0045", addr(state="NY", making_payment=False)[1])
        self.assertIn("Ogden, UT 84201-0045", addr(state="CA", making_payment=False)[1])
        self.assertIn("Box 1303, Charlotte, NC 28201-1303 USA", addr(foreign=True, making_payment=True)[1])
        self.assertIn("Austin, TX 73301-0215 USA", addr(foreign=True, making_payment=False)[1])
        self.assertIn("Austin, TX 73301-0215 USA", addr(form_1040nr=True, making_payment=False)[1])
        self.assertIn("Kansas City, MO 64999-0045 USA",
                      addr(form_1040nr=True, foreign_estate_or_trust=True, making_payment=False)[1])
        self.assertEqual(addr(state="TX", making_payment=True)[0], "payment")
        with self.assertRaises(ValueError):
            filing_address(state="XX", making_payment=True)
        with self.assertRaises(ValueError):
            filing_address(state="TX", making_payment="yes")

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(fiscal_year=True), dict(estimated_total_tax="-1"), dict(amount_paying="-1"),
                   dict(tax_year_end="06/30/2025"), dict(payment_confirmation="x" * 121)):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
