import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_in_it40 import COUNTY_RATES, compute_it40, county_tax, exemptions


class SourceTests(unittest.TestCase):
    def test_pins_and_rate_chart(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "in-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 4)
        self.assertEqual(sorted(COUNTY_RATES), list(range(1, 93)))


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: county_tax(49, "1"), lambda: exemptions(filing_status="single", federal_agi="0"),
                         lambda: compute_it40(filing_status="single", federal_agi="0", county=49)):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class InTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="51000", county=49, reviewed=True)
        base.update(kw)
        return compute_it40(**base)

    def test_marion_single(self):
        r = self.run_(credits="2510")  # 50000 x .03 = 1500; x .0202 = 1010
        self.assertEqual((r["6"], r["8"], r["9"], r["11"], r["18"], r["23"]), (D(1000), D(1500), D(1010), D(2510), D(0), D(0)))

    def test_joint_two_counties_and_exemptions(self):
        r = self.run_(filing_status="mfj", federal_agi="38000", county=29, spouse_county=49, spouse_taxable="10000",
                      dependents=1, qualifying_children=1, age_65_or_blind_boxes=1, age_65_boxes=1)
        # 2000 + 1000 + 1500 + 1000 + 500 = 6000; line 7 32000; state 960; county 22000 x .011 = 242, 10000 x .0202 = 202
        self.assertEqual((r["6"], r["7"], r["8"], r["9"], r["23"]), (D(6000), D(32000), D(960), D(444), D(1404)))

    def test_negative_income_no_tax(self):
        r = self.run_(federal_agi="-500")
        self.assertEqual((r["8"], r["9"]), (D(0), D(0)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="hoh"), dict(county=93),
                   dict(county=62), dict(age_65_boxes=1), dict(spouse_county=49, spouse_taxable="1"),
                   dict(donations="1"), dict(qualifying_children=1)):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
