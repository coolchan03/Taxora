"""Form 8813 vouchers (Rev. December 2008, the revision in use for 2025; synthetic payments)."""
import unittest

from taxora.form8813 import vouchers
from taxora.individual_payroll import WorkpaperError

from test_form1446_installments import q, run


def paid(payments, **kw):
    p = q(**kw)
    p["partners"][0]["payments"] = payments
    return run(p)


ARGS = dict(ein="12-3456789", name="Example Partners LP", address="1 Example St, Anytown 00000",
            tax_year=2025, year_start_month=1, applied_1446_6=False, forms_8804c_attached=False)


class Vouchers(unittest.TestCase):
    def test_one_voucher_per_payment(self):
        v = vouchers(paid(["9.25", "9.25", "0", "9.25"]), **ARGS)["vouchers"]
        self.assertEqual([(x["installment"], x["2"]) for x in v], [(1, "9.25"), (2, "9.25"), (4, "9.25")])
        self.assertEqual(v[0]["tax_year"], {"calendar_year": 2025})
        self.assertEqual(v[0]["due"], run(q())["installments"][0]["due"])

    def test_fiscal_year_and_1446_6(self):
        v = vouchers(paid(["9.25", "0", "0", "0"], year_start_month=7),
                     **dict(ARGS, year_start_month=7, applied_1446_6=True, forms_8804c_attached=True))["vouchers"]
        self.assertEqual(v[0]["tax_year"], {"beginning": "2025-07-01", "ending": "2026-06-30"})
        self.assertTrue(v[0]["attach_8804c"])

    def test_refusals(self):
        m = paid(["9.25", "0", "0", "0"])
        for change in ({"ein": "123456789"}, {"name": " "}, {"applied_1446_6": True},
                       {"year_start_month": 13}):
            with self.assertRaises(WorkpaperError):
                vouchers(m, **dict(ARGS, **change))
        with self.assertRaises(WorkpaperError):
            vouchers(run(q()), **ARGS)


if __name__ == "__main__":
    unittest.main()
