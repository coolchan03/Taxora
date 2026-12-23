import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_co_0104 import compute_dr0104, tabor_refund, tax_on_taxable_income


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "co-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, args, kw in ((tax_on_taxable_income, ("1",), {}), (tabor_refund, (), dict(modified_agi="1", joint=False)),
                                 (compute_dr0104, (), dict(filing_status="single", federal_taxable_income="0",
                                                           federal_agi="0"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(*args, **kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CoTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_taxable_income="40000", federal_agi="55750", reviewed=True)
        base.update(kw)
        return compute_dr0104(**base)

    def test_printed_table_rows(self):
        for income, tax in (("10", 0), ("11", 1), ("75", 3), ("100", 4), ("101", 7), ("5200", 227),
                            ("40000", 1758), ("50000", 2198), ("60000", 2640)):
            self.assertEqual(tax_on_taxable_income(income), D(tax), income)

    def test_return_with_tabor(self):
        r = self.run_(withholding="1800", tabor_eligible=True)
        self.assertEqual((r["13"], r["38"], r["40"], r["42"]), (D(1758), D(25), D(67), D(67)))
        self.assertEqual((tabor_refund(modified_agi="52000", joint=True), tabor_refund(modified_agi="299001", joint=False)),
                         (D(38), D(59)))

    def test_high_income_addbacks(self):
        r = self.run_(filing_status="mfj", federal_agi="1000001", deduction_12e="50000",
                      state_income_tax_addback="10000", qbi_deduction="2000")
        self.assertEqual((r["3"], r["4"], r["12"]), (D(2000), D(24000), D(76000)))
        self.assertEqual(self.run_(federal_agi="300000", deduction_12e="50000")["4"], D(0))
        self.assertEqual(self.run_(federal_agi="600000", qbi_deduction="5", files_schedule_f=True)["3"], D(0))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="widowed"),
                   dict(credits_cr="999999"), dict(apply_to_estimates="1"), dict(withholding="5000", penalty="1"),
                   dict(subtractions="-1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
