import unittest
from decimal import Decimal as D

from taxora.state_fl_f1120 import compute_f1120


def run(**kw):
    base = dict(federal_taxable_income="400000", state_income_taxes_deducted="20000", additions="5000", subtractions="15000",
                credits="1800", penalty_and_interest="100", payments="17000", reviewed=True)
    base.update(kw)
    return compute_f1120(**base)


class FlF1120Tests(unittest.TestCase):
    def test_florida_only_full_year(self):
        r = run()
        self.assertEqual(r["line4"], D("425000"))
        self.assertEqual(r["line6"], D("410000"))
        self.assertEqual(r["line9"], D("50000"))
        self.assertEqual(r["line10"], D("360000"))
        self.assertEqual(r["line11"], D("19800"))     # 360,000 x 5.5%
        self.assertEqual(r["line13"], D("18000"))
        self.assertEqual(r["line15"], D("18100"))
        self.assertEqual(r["line17"], D("1100"))

    def test_exemption_is_lesser_of_cap_or_income(self):
        r = run(federal_taxable_income="30000", state_income_taxes_deducted="0", additions="0", subtractions="0",
                credits="0", penalty_and_interest="0", payments="0")
        self.assertEqual(r["line9"], D("30000"))
        self.assertEqual(r["line10"], D("0"))
        self.assertEqual(r["line11"], D("0"))

    def test_short_year_prorates_exemption(self):
        r = run(days_in_tax_year=200, federal_taxable_income="100000", state_income_taxes_deducted="0", additions="0",
                subtractions="0", credits="0", penalty_and_interest="0", payments="0")
        self.assertEqual(r["line9"], D("27397"))      # 50,000 x 200 / 365 = 27,397.26
        self.assertEqual(r["line10"], D("72603"))
        self.assertEqual(r["line11"], D("3993"))      # 72,603 x 5.5% = 3,993.165

    def test_loss_has_no_tax_and_overpayment_shown(self):
        r = run(federal_taxable_income="-50000", state_income_taxes_deducted="0", additions="0", subtractions="0",
                credits="0", penalty_and_interest="0", payments="500")
        self.assertEqual(r["line10"], D("0"))
        self.assertEqual(r["line17"], D("0"))
        self.assertEqual(r["overpayment"], D("500"))

    def test_multistate_uses_schedule_iv(self):
        r = run(business_only_in_florida=False, apportioned_income="200000", nonbusiness_income_allocated="1000",
                state_income_taxes_deducted="0", additions="0", subtractions="0", credits="0", penalty_and_interest="0", payments="0")
        self.assertEqual(r["line10"], D("151000"))   # 201,000 - 50,000
        self.assertEqual(r["line11"], D("8305"))     # 151,000 x 5.5% = 8,305

    def test_refusals(self):
        cases = (dict(controlled_group=True), dict(credits="999999"), dict(days_in_tax_year=0), dict(days_in_tax_year=400),
                 dict(apportioned_income="1"), dict(business_only_in_florida=False), dict(additions="-1"),
                 dict(nonbusiness_income_allocated="5"), dict(reviewed=False))
        for kw in cases:
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
