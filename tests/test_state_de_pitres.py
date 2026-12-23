import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_de_pitres import compute_pitres, tax


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "de-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 3)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: tax("0"), lambda: compute_pitres(filing_status="1", federal_agi="0")):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class DeTests(unittest.TestCase):
    def test_table_and_schedule(self):
        self.assertEqual((tax("1999"), tax("2000"), tax("5850"), tax("59999"), tax("60000")),
                         (D(0), D(1), D(100), D(2942), D(2944)))  # printed rows; 2,943.50 rounds up
        self.assertEqual(tax("67751"), D(3455))  # printed schedule example

    def test_return(self):
        r = compute_pitres(filing_status="2", federal_agi="40000", exemptions=3, age_60_boxes=1,
                           federal_child_care_credit="201", withholding="1500", reviewed=True)
        # 23 = 33500; row 33500-33550 mid 33525: 1001 + 8525 x .0555 = 1474.14
        self.assertEqual(r["23"], D(33500))
        self.assertEqual(r["24"], D(1474))
        self.assertEqual((r["27a"], r["27b"], r["31"], r["33"]), (D(330), D(110), D(101), D(933)))
        self.assertEqual((r["42"], r["47"], r["46"]), (D(567), D(567), D(0)))

    def test_refusals(self):
        base = dict(filing_status="1", federal_agi="1000", reviewed=True)
        for kw in (dict(reviewed=False), dict(filing_status="4"), dict(part_year_or_nonresident=True),
                   dict(age_65_or_blind_boxes=3), dict(claimed_as_dependent=True, exemptions=1),
                   dict(itemized_deductions="1", age_65_or_blind_boxes=1)):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_pitres(**dict(base, **kw))
