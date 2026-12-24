import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ca_540nr import compute_540nr


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_540nr(filing_status="single", federal_agi="0", ca_agi="0")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Ca540nrTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="60000", ca_agi="30000", reviewed=True)
        base.update(kw)
        return compute_540nr(**base)

    def test_proration(self):
        r = self.run_(withholding="1000", renter_months=7)
        # line 31 1,793 on 54,294; CA share 30,000/60,000 = .5; deductions 2,853; line 35 27,147
        self.assertEqual((r["19"], r["31"], r["35"]), (D(54294), D(1793), D(27147)))
        # rate 1,793/54,294 = .0330; 37 = 896; percentage .5000; exemption 77
        self.assertEqual((r["36"], r["37"], r["38"], r["39"], r["40"]), (D("0.0330"), D(896), D("0.5000"), D(77), D(819)))
        self.assertEqual((r["61"], r["63"], r["125"]), (D(0), D(819), D(181)))  # AGI above the renter limit

    def test_renter_months_and_credits(self):
        r = self.run_(federal_agi="40000", ca_agi="40000", renter_months=8)
        self.assertEqual(r["61"], D(40))
        r = self.run_(filing_status="hoh", federal_agi="40000", ca_agi="20000", renter_months=12,
                      senior_hoh_credit=True)
        # 19 = 28,588; 53 = 572 prorated by line 38 (.5000) = 286
        self.assertEqual((r["61"], r["53"], r["54"], r["55"]), (D(120), D(572), D("0.5000"), D(286)))

    def test_high_income(self):
        r = self.run_(federal_agi="2005706", ca_agi="2005706")
        self.assertEqual((r["35"], r["72"], r["39"]), (D(2000000), D(10000), D(0)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(filing_status="x"), dict(renter_months=13),
                   dict(joint_custody_credit=True, dependent_parent_credit=True),
                   dict(filing_status="mfj", joint_custody_credit=True), dict(dependent_parent_credit=True),
                   dict(senior_hoh_credit=True, federal_agi="99000"), dict(apply_to_estimates="1"),
                   dict(filing_status="mfs", federal_agi="1000", ca_agi="1000", renter_months=12)):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
