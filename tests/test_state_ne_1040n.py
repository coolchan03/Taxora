import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_ne_1040n import compute_1040n, standard_deduction, tax_calculation


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "ne-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 3)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((standard_deduction, dict(filing_status="single")),
                           (tax_calculation, dict(filing_status="single", taxable_income="0")),
                           (compute_1040n, dict(filing_status="single", federal_agi="0", exemptions=1))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NeTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="50000", exemptions=1, federal_tax_before_credits="3900",
                    reviewed=True)
        base.update(kw)
        return compute_1040n(**base)

    def test_schedule_bases(self):
        for st, income, tax in (("single", "4030", 99), ("single", "40000", 1602), ("mfj", "77730", 3086),
                                ("hoh", "58630", 2282)):
            self.assertEqual(tax_calculation(filing_status=st, taxable_income=income), D(tax), (st, income))

    def test_return(self):
        r = self.run_(w2_withholding="2000", federal_eic="500")
        # 41,400 taxable: 1,543.28 + 5.2% x 2,530 = 1,674.84
        self.assertEqual((r["14"], r["15"], r["18"], r["35"], r["60"]), (D(41400), D(1675), D(171), D(1504), D(546)))

    def test_federal_limit_and_deductions(self):
        r = self.run_(federal_tax_before_credits="1000")
        self.assertEqual((r["35"], r["federal_tax_limit_used"]), (D(1000), True))
        self.assertEqual(self.run_(federal_tax_before_credits=None, increases="5000")["federal_tax_limit_used"], False)
        self.assertEqual(standard_deduction(filing_status="mfj", boxes=4), D(23800))
        self.assertEqual(standard_deduction(filing_status="single", claimed_as_dependent=True,
                                            federal_deduction="1350"), D(1350))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(federal_tax_before_credits=None), dict(child_care_refundable="1"),
                   dict(federal_agi="29000", child_care_nonrefundable="1"), dict(apply_to_estimates="1"),
                   dict(boxes=3)):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
