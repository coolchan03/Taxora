import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_ia_1040 import compute_ia1040, tuition_credit


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "ia-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 3)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                tuition_credit(("1",))
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_ia1040(filing_status="single", federal_agi="0", federal_taxable_income="0")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IaTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="50000", federal_taxable_income="34250",
                    deduction_1d="15750", reviewed=True)
        base.update(kw)
        return compute_ia1040(**base)

    def test_flat_tax_surtax_and_eitc(self):
        r = self.run_(surtax_percent="5", withholding="1500", federal_eitc="1000")
        # 3.8% x 34,250 = 1,301.50 -> 1,302; less 40; surtax 5% of 1,262 = 63
        self.assertEqual((r["5"], r["12"], r["19"], r["25"], r["31a"]), (D(1302), D(1262), D(63), D(150), D(325)))

    def test_reduction_and_low_income(self):
        low = dict(federal_agi="25000", federal_taxable_income="9250")
        r = self.run_(**low, modifications="-9000")
        self.assertEqual((r["5"], r["12"]), (D(10), D(0)))
        # total 24,750 above 9,000: worksheet smaller of 15,750 and line 12
        self.assertEqual(self.run_(**low)["12"], D(312))
        self.assertTrue(self.run_(federal_agi="9000", federal_taxable_income="0")["exempt"])

    def test_alternate_tax(self):
        r = self.run_(filing_status="hoh", federal_agi="30000", federal_taxable_income="14000", deduction_1d="16000")
        # regular 532; alternate 4.3% x (30,000 - 13,500) = 710, regular is smaller
        self.assertEqual((r["5"], r["alternate"]), (D(532), False))
        r = self.run_(filing_status="mfj", federal_agi="36000", federal_taxable_income="34000", deduction_1d="2000",
                      aged_65=True)
        self.assertEqual((r["5"], r["alternate"]), (D(172), True))
        self.assertEqual(tuition_credit(("3000", "1700")), D(925))

    def test_separate_proration(self):
        r = self.run_(filing_status="mfs", federal_agi="12000", federal_taxable_income="10000", deduction_1d="2000",
                      spouse_line4="5000", spouse_total="6000")
        # alternate 4.3% x (18,000 - 13,500) = 194; regular 380 + 190; share 66.7%
        self.assertEqual((r["5"], r["alternate"]), (D(129), True))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(surtax_percent="21"), dict(apply_to_estimates="1"), dict(age_blind_boxes=3),
                   dict(withholding="9999", estimate_penalty="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
