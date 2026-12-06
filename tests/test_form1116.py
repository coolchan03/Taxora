import unittest

from taxora.form1116 import Form1116Error, credit


def run(**kw):
    base = dict(foreign_source_taxable_income="2000.00", total_taxable_income="47450.00",
                us_tax_before_credit="5459.00", foreign_taxes_paid="450.00")
    base.update(kw)
    return credit(**base)


class Form1116Tests(unittest.TestCase):
    def test_limit_binds_and_carryover(self):
        r = run()
        self.assertEqual((r["19"], r["21"], r["24"], r["carryover_to_next_year"]),
                         ("0.0421", "229.82", "229.82", "220.18"))

    def test_taxes_below_limit_credit_all_taxes(self):
        r = run(foreign_taxes_paid="310.00", foreign_source_taxable_income="20000.00")
        self.assertEqual(r["24"], "310.00")
        self.assertEqual(r["carryover_to_next_year"], "0.00")

    def test_ratio_capped_at_one(self):
        r = run(foreign_source_taxable_income="60000.00")
        self.assertEqual(r["19"], "1.0000")
        self.assertEqual(r["21"], "5459.00")

    def test_zero_total_income_gives_zero_limit(self):
        r = run(total_taxable_income="0.00")
        self.assertEqual((r["19"], r["24"]), ("0.0000", "0.00"))

    def test_de_minimis_refused(self):
        with self.assertRaises(Form1116Error):
            run(foreign_taxes_paid="300.00")

    def test_negative_amounts_refused(self):
        with self.assertRaises(Form1116Error):
            run(foreign_source_taxable_income="-1.00")
        with self.assertRaises(Form1116Error):
            run(us_tax_before_credit="-5.00")

    def test_unknown_status_refused(self):
        with self.assertRaises(Form1116Error):
            run(filing_status="partner")


if __name__ == "__main__":
    unittest.main()
