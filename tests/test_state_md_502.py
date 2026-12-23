import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_md_502 import compute_502, exemption_amount, local_tax, state_tax


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "md-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: state_tax("single", "0"), lambda: local_tax("howard", "single", "0"),
                         lambda: exemption_amount("single", "0", 1),
                         lambda: compute_502(filing_status="single", federal_agi="0", county="howard", exemptions=1)):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MdTests(unittest.TestCase):
    def test_printed_rows(self):
        self.assertEqual([state_tax("single", x) for x in ("49", "50", "100", "3000", "20000", "50000")],
                         [D(0), D(1), D(3), D(91), D(899), D(2324)])
        self.assertEqual(local_tax("anne_arundel", "single", "20000"), D(541))
        self.assertEqual(local_tax("anne_arundel", "single", "50000"), D(1351))

    def test_schedules_and_frederick(self):
        self.assertEqual(state_tax("single", "125000"), D(5948))  # 5,947.50
        self.assertEqual(state_tax("mfj", "150000"), D(7073))  # 7,072.50
        self.assertEqual(local_tax("frederick", "single", "25000"), D(563))
        self.assertEqual(local_tax("frederick", "single", "25001"), D(688))

    def test_exemptions(self):
        self.assertEqual([exemption_amount("single", x, 1) for x in ("100000", "100001", "150001")],
                         [D(3200), D(1600), D(0)])
        self.assertEqual(exemption_amount("mfj", "200000", 3, 1), D(3400))  # 3 x 800 + 1000

    def test_return(self):
        r = compute_502(filing_status="single", federal_agi="56525", county="howard", exemptions=1,
                        withholding="4000", reviewed=True)
        # 56525 - 3350 - 3200 = 49975; row 49950-50000 mid 49975: 90 + 46975 x .0475 = 2321.31; local x .032 = 1599.20
        self.assertEqual((r["20"], r["21"], r["28"], r["48"]), (D(49975), D(2321), D(1599), D(80)))

    def test_itemized_phaseout(self):
        r = compute_502(filing_status="mfj", federal_agi="300000", county="talbot", exemptions=2,
                        itemized_total="40000", itemized_income_taxes="10000", reviewed=True)
        self.assertEqual((r["17c"], r["17"]), (D(7500), D(22500)))

    def test_refusals(self):
        base = dict(filing_status="single", federal_agi="1000", county="howard", exemptions=1, reviewed=True)
        for kw in (dict(reviewed=False), dict(county="x"), dict(filing_status="x"), dict(part_year_or_nonresident=True),
                   dict(capital_gain_surtax_base="1"), dict(filing_status="dependent")):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_502(**dict(base, **kw))
