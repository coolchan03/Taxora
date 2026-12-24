import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_mo_1040 import compute_mo1040, federal_tax_deduction, tax


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "mo-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: tax("0"), lambda: federal_tax_deduction("single", "0", "0"),
                         lambda: compute_mo1040(filing_status="single", federal_agi="0")):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MoTests(unittest.TestCase):
    def test_instruction_examples(self):
        self.assertEqual((tax("3090"), tax("12000"), tax("1313")), (D(38), D(388), D(0)))  # page 21 examples A, B

    def test_federal_deduction_limits(self):
        self.assertEqual(federal_tax_deduction("single", "25000", "1000"), D(350))
        self.assertEqual(federal_tax_deduction("single", "25001", "1000"), D(250))
        self.assertEqual(federal_tax_deduction("single", "50000", "40000"), D(5000))
        self.assertEqual(federal_tax_deduction("mfj", "125001", "9000"), D(0))

    def test_combined_columns(self):
        r = compute_mo1040(filing_status="mfj", federal_agi="60000", spouse_federal_agi="20000", federal_tax="6000",
                           age_or_blind_boxes=1, withholding="2000", reviewed=True)
        # 7Y 75%; 13 = 15% x 6000 = 900; 14 = 31500 + 1600; 26 = 80000 - 34000 = 46000; columns 34500 / 11500
        self.assertEqual((r["7Y"], r["25"], r["26"], r["29Y"], r["29S"]), (D(75), D(34000), D(46000), D(34500), D(11500)))
        # tax: 256 + 25309 x .047 = 1445.52 -> 1446; 256 + 2309 x .047 = 364.52 -> 365
        self.assertEqual((r["36"], r["49"], r["54"]), (D(1811), D(189), D(0)))

    def test_hoh(self):
        r = compute_mo1040(filing_status="hoh", federal_agi="30000", reviewed=True)
        self.assertEqual((r["14"], r["15"], r["26"]), (D(23625), D(1400), D(4975)))
        self.assertEqual(r["36"], D(90))  # 59 + 1036 x .03 = 90.08

    def test_refusals(self):
        base = dict(filing_status="single", federal_agi="1000", reviewed=True)
        for kw in (dict(reviewed=False), dict(claimed_as_dependent=True), dict(part_year_or_nonresident=True),
                   dict(filing_status="x"), dict(spouse_federal_agi="1"), dict(federal_agi="-1"),
                   dict(age_or_blind_boxes=3)):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_mo1040(**dict(base, **kw))
