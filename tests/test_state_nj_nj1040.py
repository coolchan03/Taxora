import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_nj_nj1040 import compute_nj1040, pension_exclusion, tax_on_taxable_income


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "nj-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 4)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((tax_on_taxable_income, dict(filing_status="single", taxable_income="0")),
                           (pension_exclusion, dict(filing_status="single", total_income="0", pension_income="0")),
                           (compute_nj1040, dict(filing_status="single"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NjTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", wages="60000", reviewed=True)
        base.update(kw)
        return compute_nj1040(**base)

    def test_printed_table_rows(self):
        for st, income, tax in (("single", 39875, 713), ("mfj", 39875, 628), ("single", 49, 0), ("single", 50, 1),
                                ("hoh", 39950, 630), ("single", 100000, 4244)):
            self.assertEqual(tax_on_taxable_income(filing_status=st, taxable_income=str(income)), D(tax), (st, income))

    def test_property_tax_deduction_or_credit(self):
        r = self.run_(property_taxes="9000", property_tax_eligible=True)
        self.assertEqual((r["39"], r["41"], r["56"], r["42"]), (D(59000), D(9000), D(0), D(50000)))
        r = self.run_(property_taxes="300", property_tax_eligible=True)
        self.assertEqual((r["41"], r["56"]), (D(0), D(50)))

    def test_credits(self):
        r = self.run_(filing_status="mfj", wages="45000", dependent_children=2, children_5_or_under=1,
                      federal_eic="1000", federal_care_credit="600", medical_expenses="1900")
        # 45,000 - 5,000 exemptions - 1,000 medical = 39,000 -> 800 child credit, 40% care
        self.assertEqual((r["13"], r["31"], r["42"]), (D(5000), D(1000), D(39000)))
        self.assertEqual((r["58"], r["64"], r["65"]), (D(400), D(240), D(800)))

    def test_threshold_and_pension(self):
        self.assertEqual(self.run_(wages="10000")["43"], D(0))
        f = lambda st, inc: pension_exclusion(filing_status=st, total_income=inc, pension_income="80000")
        self.assertEqual((f("single", "100000"), f("mfj", "125000"), f("mfs", "150000"), f("hoh", "150001")),
                         (D(75000), D(40000), D(10000), D(0)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(filing_status="mfs", children_5_or_under=0, federal_care_credit="1"),
                   dict(property_taxes="1", other_state_credit="1"), dict(apply_to_estimates="1"),
                   dict(business="-1"), dict(college_dependents=1)):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
