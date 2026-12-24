import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_nm_pit1 import compute_pit1, tax


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "nm-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: tax("1", "0"), lambda: compute_pit1(
                    filing_status="1", federal_agi="0", federal_deduction="0", exemptions=1)):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NmTests(unittest.TestCase):
    def test_printed_rows(self):
        self.assertEqual([tax(s, "25350") for s in "1234"], [D(815), D(679), D(886), D(679)])
        self.assertEqual([tax(s, "12100") for s in "1234"], [D(292), D(250), D(318), D(250)])
        self.assertEqual(tax("1", "60"), D(0))
        self.assertEqual(tax("1", "100100"), D(4361))  # 4356 + 100 x .049 = 4360.9
        self.assertEqual(tax("1", "300000"), D(15056))  # 9746 + 90000 x .059
        self.assertEqual(tax("2", "200000"), D(8987))  # 4087 + 100000 x .049

    def test_low_income(self):
        r = compute_pit1(filing_status="1", federal_agi="30000", federal_deduction="15750", exemptions=1,
                         withholding="500", reviewed=True)
        # line 14 = 2500 - .15 x 10000 = 1000; 17 = 13250; row 13200-13300
        self.assertEqual((r["14"], r["17"]), (D(1000), D(13250)))
        self.assertEqual(r["18"], tax("1", "13250"))
        self.assertEqual(r["42"], D(500) - r["18"])

    def test_dependents(self):
        r = compute_pit1(filing_status="4", federal_agi="80000", federal_deduction="23625", exemptions=3,
                         qualified_dependents=2, reviewed=True)
        self.assertEqual((r["13"], r["14"], r["17"]), (D(4000), D(0), D(52375)))
        self.assertEqual(r["33"], r["22"])

    def test_refusals(self):
        base = dict(filing_status="1", federal_agi="1000", federal_deduction="0", exemptions=1, reviewed=True)
        for kw in (dict(reviewed=False), dict(filing_status="6"), dict(part_year_or_nonresident=True),
                   dict(claimed_as_dependent=True), dict(contributions="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_pit1(**dict(base, **kw))
