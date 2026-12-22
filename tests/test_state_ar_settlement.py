import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ar_ar1000f import personal_tax_credits, settle_ar1000f


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                personal_tax_credits(filing_status=1)
            with self.assertRaisesRegex(ValueError, "not active"):
                settle_ar1000f(line30_tax="0")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class SettlementTests(unittest.TestCase):
    def test_personal_credits(self):
        r = personal_tax_credits(filing_status=2, dependents=2, taxpayer={"age_65": True},
                                 spouse={"age_65": True, "blind": True, "claims_line18_retirement_exemption": True},
                                 reviewed=True)
        # taxpayer: self, 65, 65 special; spouse: self, 65, blind
        self.assertEqual((r["line7a"], r["line7b"], r["line7c"]), (D(174), D(58), D(232)))
        self.assertEqual(personal_tax_credits(filing_status=3, reviewed=True)["line7c"], D(58))

    def test_refund_and_due(self):
        r = settle_ar1000f(line30_tax="1000", line34_personal_credits="58", line39a="1200", line48="100",
                           line49="8", reviewed=True)
        self.assertEqual((r["line38"], r["line47"], r["line50"], r["line51"]), (D(942), D(258), D(150), D(0)))
        r = settle_ar1000f(line30_tax="20", line34_personal_credits="58", reviewed=True)
        self.assertEqual(r["line38"], D(0))
        self.assertEqual(settle_ar1000f(line30_tax="500", line39b="100", reviewed=True)["line51"], D(400))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(line42="1"), dict(line48="1"), dict(line43_early_childhood="10"),
                   dict(line35_child_care="10", line43_early_childhood="10", ar2441_allowed="15")):
            base = dict(line30_tax="0", reviewed=True)
            base.update(kw)
            with self.assertRaises(ValueError):
                settle_ar1000f(**base)
