import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ny_credits import empire_state_child_credit, it215_state
from taxora.state_ny_it201 import state_tax
from taxora.state_ny_it203 import compute_it203


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((compute_it203, dict(filing_status="single", federal_agi="0", ny_source_amount="0")),
                           (empire_state_child_credit, dict(filing_status="single", federal_agi="0")),
                           (it215_state, dict(federal_eic="1", investment_income="0", state_tax_amount="0"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Ny203Tests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="60000", ny_source_amount="20000", reviewed=True)
        base.update(kw)
        return compute_it203(**base)

    def test_income_percentage(self):
        r = self.run_(payments_and_refundable_credits="1000")
        tax = state_tax(filing_status="single", ny_agi="60000", taxable_income="52000")
        self.assertEqual((r["36"], r["38"], r["45"]), (D(52000), tax, D("0.3333")))
        self.assertEqual(r["46"], (tax * D("0.3333")).quantize(D(1), "ROUND_HALF_UP"))
        self.assertEqual(r["67"], D(1000) - r["46"])
        self.assertEqual(self.run_(ny_source_amount="90000")["45"], D("1.5000"))
        r = self.run_(ny_source_amount="0", other_taxes="5")
        self.assertEqual((r["38"], r["45"], r["50"]), (D(0), D(0), D(5)))

    def test_child_credit(self):
        r = empire_state_child_credit(filing_status="mfj", federal_agi="120999", children_under_4=1,
                                      children_4_to_16=2, reviewed=True)
        # 1,660 less 1.65% of 10,000
        self.assertEqual((r["5"], r["6"], r["9"]), (D(1660), D(120000), D(1495)))
        r = empire_state_child_credit(filing_status="mfs", federal_agi="300000", children_4_to_16=1, reviewed=True)
        self.assertEqual(r["9"], D(0))

    def test_earned_income_credit(self):
        r = it215_state(federal_eic="1000", investment_income="0", state_tax_amount="40",
                        household_credit_amount="75", reviewed=True)
        self.assertEqual((r["12"], r["15"], r["16"]), (D(300), D(40), D(260)))
        r = it215_state(federal_eic="1000", investment_income="0", state_tax_amount="0", part_year=True,
                        it203_line_42="60", resident_period_agi="10000", federal_agi="30000", reviewed=True)
        self.assertEqual((r["20"], r["25"], r["26"]), (D(240), D("0.3333"), D(80)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(filing_status="x"), dict(apply_to_estimates="1"),
                   dict(filing_status="mfj", claimed_dependent=True), dict(use_tax="-1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
        for kw in (dict(investment_income="11951"), dict(federal_eic="0"), dict(part_year=True)):
            base = dict(federal_eic="1", investment_income="0", state_tax_amount="0", reviewed=True)
            base.update(kw)
            with self.assertRaises(ValueError, msg=str(kw)):
                it215_state(**base)
