import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_nc_d400_schedule_a import schedule_a


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                schedule_a(filing_status="single", federal_agi="0")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleATests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="mfj", federal_agi="100000", reviewed=True)
        base.update(kw)
        return schedule_a(**base)

    def test_caps_and_floor(self):
        r = self.run_(mortgage_interest="15000", real_estate_tax="12000", charitable="1000", medical="9000")
        self.assertEqual((r["line2"], r["line5"], r["line7d"], r["line10"]), (D(10000), D(20000), D(1500), D(22500)))

    def test_separate_proration(self):
        r = self.run_(filing_status="mfs", mortgage_interest="12000", real_estate_tax="8000",
                      spouse_interest_and_tax="13000")
        self.assertEqual((r["line3"], r["line4"], r["line5"]), (D(17000), D(11333), D(11333)))

    def test_claim_of_right(self):
        self.assertEqual(self.run_(claim_of_right_repayment="3000")["line8"], D(1000))
        self.assertEqual(self.run_(claim_of_right_repayment="3001")["line8"], D(3001))
        self.assertEqual(self.run_(claim_of_right_repayment="1000")["line8"], D(0))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(medical="-1"), dict(spouse_interest_and_tax="1")):
            with self.assertRaises(ValueError):
                self.run_(**kw)
