import unittest
from datetime import date
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_va_form760 import age_deduction_worksheet as age, spouse_tax_adjustment_worksheet as sta


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                age(filing_status=1, federal_agi="1", birth_date=date(1950, 1, 1))
            with self.assertRaisesRegex(ValueError, "not active"):
                sta(filing_status=2, your_vagi="1", spouse_vagi="1", taxable_income="1")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class AgeDeductionTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status=1, federal_agi="55000", birth_date=date(1950, 6, 1), reviewed=True)
        base.update(kw)
        return age(**base)

    def test_single_reduced_dollar_for_dollar(self):
        self.assertEqual(self.run_()["line4"], D("7000"))  # 12,000 - (55,000 - 50,000)
        self.assertEqual(self.run_(taxable_social_security="5000")["line4"], D("12000"))
        self.assertEqual(self.run_(federal_agi="62000")["line4"], D("0"))

    def test_born_by_1939_is_flat(self):
        self.assertEqual(self.run_(federal_agi="900000", birth_date=date(1939, 1, 1))["line4"], D("12000"))
        self.assertEqual(self.run_(federal_agi="900000", birth_date=date(1939, 1, 2))["line4"], D("0"))

    def test_too_young(self):
        self.assertEqual(self.run_(birth_date=date(1961, 1, 2))["line4"], D("0"))

    def test_married_both_split(self):
        kw = dict(federal_agi="85000", spouse_birth_date=date(1955, 1, 1), spouse_claims=True)
        r = self.run_(filing_status=2, **kw)
        self.assertEqual((r["you"], r["spouse"], r["line4"]), (D("7000"), D("7000"), D("14000")))
        self.assertEqual(self.run_(filing_status=3, **kw)["line4"], D("7000"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(low_income_or_eic_credit_claimed=True), dict(spouse_claims=True),
                   dict(disability_subtraction_claimed=True), dict(birth_date="1950-01-01")):
            with self.assertRaises(ValueError):
                self.run_(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class SpouseAdjustmentTests(unittest.TestCase):
    def test_booklet_example(self):
        # separate VAGI chosen so line 3 is 35,000 and 12,000
        self.assertEqual(sta(filing_status=2, your_vagi="35930", spouse_vagi="12930", taxable_income="47000",
                             reviewed=True), D("220"))

    def test_cap_shortcut_and_no_income(self):
        self.assertEqual(sta(filing_status=2, your_vagi="50000", spouse_vagi="40000", taxable_income="70000",
                             reviewed=True), D("259"))
        self.assertEqual(sta(filing_status=2, your_vagi="50000", spouse_vagi="900", taxable_income="40000",
                             reviewed=True), D("0"))

    def test_status_refused(self):
        with self.assertRaises(ValueError):
            sta(filing_status=3, your_vagi="1", spouse_vagi="1", taxable_income="1", reviewed=True)
