import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_az_140 import compute_az140, dependent_credit, excise_credit, family_credit


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "az-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)
        for f in data["files"]:
            self.assertEqual(len(f["sha256"]), 64)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((compute_az140, dict(filing_status="single", federal_agi="0")),
                           (dependent_credit, dict(filing_status="single", federal_agi="0")),
                           (family_credit, dict(filing_status="single", income="0")),
                           (excise_credit, dict(filing_status="single", federal_agi="0"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class AzTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="60000", reviewed=True)
        base.update(kw)
        return compute_az140(**base)

    def test_single(self):
        r = self.run_(withholding="1500")
        # 60,000 - 15,750 = 44,250; 2.5% = 1,106.25
        self.assertEqual((r["45"], r["46"], r["61"], r["63"]), (D(44250), D(1106), D(394), D(394)))

    def test_charitable_increase_and_gain_subtraction(self):
        r = self.run_(net_capital_gain_after_2011="1000", charitable_gifts="1000", charitable_credit_gifts="200")
        self.assertEqual((r["24"], r["44"], r["45"]), (D(250), D(272), D(43728)))

    def test_dependent_credit_table_v(self):
        f = lambda agi: dependent_credit(filing_status="single", federal_agi=agi, under_17=2, age_17_up=1)
        self.assertEqual((f("200000"), f("201500"), f("219000"), f("219001")), (D(225), D(203), D(11), D(0)))

    def test_family_and_excise(self):
        self.assertEqual(family_credit(filing_status="mfj", income="23600", dependents=2), D(160))
        self.assertEqual(family_credit(filing_status="mfj", income="23601", dependents=2), D(0))
        self.assertEqual(family_credit(filing_status="hoh", income="26575", dependents=7), D(240))
        self.assertEqual(family_credit(filing_status="single", income="10000", dependents=3), D(120))
        self.assertEqual(excise_credit(filing_status="mfj", federal_agi="25000", dependents=3, eligible=True), D(100))
        self.assertEqual(excise_credit(filing_status="single", federal_agi="12501", eligible=True), D(0))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(government_pension="2501"), dict(apply_to_estimates="1"), dict(age_65_boxes=2),
                   dict(itemized_deduction="20000", charitable_gifts="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
