import unittest
from datetime import date
from decimal import Decimal as D

from taxora.form4868_extension import extension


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

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(fiscal_year=True), dict(estimated_total_tax="-1"), dict(amount_paying="-1")):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
