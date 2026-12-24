import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_nd_nd1 import compute_nd1, marriage_penalty_credit, rate_schedule_tax, tax_on_taxable_income


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "nd-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((rate_schedule_tax, dict(filing_status="single", taxable_income="0")),
                           (tax_on_taxable_income, dict(filing_status="single", taxable_income="0")),
                           (marriage_penalty_credit, dict(taxable_income="0", qualified_income="0",
                                                          spouse_qualified_income="0")),
                           (compute_nd1, dict(filing_status="single", federal_agi="0", federal_taxable_income="0"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NdTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="100000", federal_taxable_income="83025", reviewed=True)
        base.update(kw)
        return compute_nd1(**base)

    def test_printed_table_rows(self):
        for st, income, tax in (("single", 83000, 674), ("mfj", 83000, 40), ("mfs", 83000, 830), ("hoh", 83049, 352),
                                ("single", 98000, 966), ("mfj", 99950, 371), ("single", 48000, 0)):
            self.assertEqual(tax_on_taxable_income(filing_status=st, taxable_income=str(income)), D(tax), (st, income))

    def test_rate_schedules(self):
        self.assertEqual(tax_on_taxable_income(filing_status="single", taxable_income="244825"), D(3829))
        self.assertEqual(rate_schedule_tax(filing_status="mfj", taxable_income="308075"), D(4483))

    def test_subtractions_and_balance(self):
        r = self.run_(schedule_d_line15="1000", schedule_d_line16="800", qualified_dividends="500",
                      college_save="9000", withholding="600")
        self.assertEqual((r["6"], r["13"], r["12"], r["18"]), (D(320), D(200), D(5000), D(77505)))
        self.assertEqual((r["20"], r["29"]), (D(566), D(34)))
        self.assertEqual(self.run_(withholding="678")["29"], D(0))

    def test_marriage_penalty(self):
        # part 44,250 is below the single 0% bracket; 155,750 taxed single 2,092; joint 200,000 taxed 2,321
        f = lambda t, a: marriage_penalty_credit(taxable_income=t, qualified_income=a, spouse_qualified_income="200000")
        self.assertEqual(f("200000", "60000"), D(229))
        self.assertEqual((f("81036", "60000"), f("200000", "47550")), (D(0), D(0)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(apply_to_estimates="1"), dict(withholding="5000", penalty_interest="1"),
                   dict(us_interest="-1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
