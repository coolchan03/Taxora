import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_ca_540 import compute_540, tax_on_taxable_income


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "ca-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 4)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((tax_on_taxable_income, dict(filing_status="single", taxable_income="0")),
                           (compute_540, dict(filing_status="single", federal_agi="0"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CaTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="60000", reviewed=True)
        base.update(kw)
        return compute_540(**base)

    def test_table_and_schedules(self):
        for st, income, tax in (("single", 50, 0), ("single", 1000, 10), ("single", 13050, 149), ("mfj", 13050, 130),
                                ("hoh", 13050, 130), ("mfj", 125000, 4768)):
            self.assertEqual(tax_on_taxable_income(filing_status=st, taxable_income=str(income)), D(tax), (st, income))

    def test_return(self):
        r = self.run_(withholding="2000", paid_rent_qualifies=True)
        # 60,000 - 5,706 = 54,294; row middle 54,300 = 1,022.01 + 6% of 12,848 = 1,793; less 153
        self.assertEqual((r["19"], r["31"], r["32"], r["46"], r["48"]), (D(54294), D(1793), D(153), D(0), D(1640)))
        self.assertEqual(r["115"], D(360))
        self.assertEqual(self.run_(federal_agi="40000", paid_rent_qualifies=True)["46"], D(60))

    def test_phaseout_and_behavioral_tax(self):
        r = self.run_(filing_status="mfj", federal_agi="1500000", dependents=1)
        # steps = ceil(995,589 / 2,500) = 399; reductions wipe out every exemption
        self.assertEqual((r["32"], r["62"]), (D(0), D(4886)))
        r = self.run_(federal_agi="262203")
        self.assertEqual(r["32"], D(129))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(apply_to_estimates="1"), dict(claimed_dependent=True, senior=1), dict(senior=2),
                   dict(filing_status="mfs", federal_agi="1000", paid_rent_qualifies=True), dict(use_tax="-1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
