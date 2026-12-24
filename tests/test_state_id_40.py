import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_id_40 import compute_id40, standard_deduction, tax_worksheet


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "id-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((standard_deduction, dict(filing_status="single")),
                           (tax_worksheet, dict(filing_status="single", taxable_income="0")),
                           (compute_id40, dict(filing_status="single", federal_agi="0"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IdTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="50000", reviewed=True)
        base.update(kw)
        return compute_id40(**base)

    def test_single(self):
        r = self.run_(food_credit_people=1, withholding="1500")
        # 34,250 taxable; (34,250 - 4,811) x 5.3% = 1,560.27
        self.assertEqual((r["19"], r["20"], r["32"], r["50"], r["55"]), (D(34250), D(1560), D(1570), D(1655), D(85)))

    def test_joint_child_credit_limited_to_tax(self):
        r = self.run_(filing_status="mfj", federal_agi="42000", children_16_or_under=3)
        # 10,500 taxable; (10,500 - 9,622) x 5.3% = 46.53
        self.assertEqual((r["20"], r["24"], r["26"], r["32"], r["54"]), (D(47), D(47), D(0), D(10), D(10)))

    def test_standard_deduction_worksheet(self):
        f = lambda **k: standard_deduction(filing_status="single", claimed_as_dependent=True, **k)
        self.assertEqual((f(earned_income="900"), f(earned_income="901"), f(earned_income="50000")),
                         (D(1350), D(1351), D(15750)))
        self.assertEqual(standard_deduction(filing_status="mfj", boxes=2), D(34700))
        self.assertEqual(standard_deduction(filing_status="hoh", boxes=1), D(25625))

    def test_itemized_beats_standard(self):
        r = self.run_(itemized="30000", itemized_salt="5000", building_fund_exempt=True)
        self.assertEqual((r["15"], r["19"], r["31"]), (D(25000), D(25000), D(0)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(claimed_as_dependent=True, food_credit_people=1), dict(prior_year_credit="99999"),
                   dict(boxes=3), dict(use_tax="-1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
