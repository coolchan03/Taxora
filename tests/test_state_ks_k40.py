import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_ks_k40 import compute_k40, standard_deduction, tax_on_taxable_income


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "ks-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((standard_deduction, dict(filing_status="single")),
                           (tax_on_taxable_income, dict(filing_status="single", taxable_income="0")),
                           (compute_k40, dict(filing_status="single", federal_agi="0"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class KsTests(unittest.TestCase):
    def test_printed_table_rows(self):
        for st, income, tax in (("single", 26, 2), ("single", 100, 4), ("single", 3350, 173),
                                ("single", 92401, 5070), ("mfj", 92450, 4983), ("hoh", 100000, 5491),
                                ("mfj", 99951, 5404), ("single", 25, 0)):
            self.assertEqual(tax_on_taxable_income(filing_status=st, taxable_income=str(income)), D(tax), (st, income))
        self.assertEqual(tax_on_taxable_income(filing_status="single", taxable_income="100001"), D(5493))

    def test_return_with_eitc(self):
        r = compute_k40(filing_status="hoh", federal_agi="30000", dependents=2, federal_eitc="3000",
                        withholding="100", reviewed=True)
        # 30,000 - 6,180 - (9,160 + 3 x 2,320) = 7,700 taxable; table row 7,651-7,700 = 399
        self.assertEqual((r["5"], r["7"], r["8"]), (D(16120), D(7700), D(399)))
        self.assertEqual((r["17"], r["22"], r["43"]), (D(399), D(111), D(211)))

    def test_standard_chart_and_refusals(self):
        self.assertEqual((standard_deduction(filing_status="mfj", boxes=4), standard_deduction(filing_status="hoh")),
                         (D(11040), D(6180)))
        base = dict(filing_status="single", federal_agi="50000", reviewed=True)
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="widowed"),
                   dict(claimed_as_dependent=True), dict(credit_forward="1"), dict(born_this_year=1),
                   dict(withholding="9999", penalty="1"), dict(boxes=3)):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_k40(**{**base, **kw})
