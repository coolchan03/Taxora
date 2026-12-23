import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_dc_d40 import compute_d40, tax


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "dc-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 1)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: tax("0"), lambda: compute_d40(filing_status="single", federal_agi="0")):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class DcTests(unittest.TestCase):
    def test_printed_rows(self):
        self.assertEqual([tax(x) for x in ("49", "50", "2500", "10000", "40000", "60000", "99999")],
                         [D(0), D(3), D(101), D(402), D(2202), D(3501), D(6897)])
        self.assertEqual(tax("250000"), D(19650))  # schedule: 3500 + 190000 x .085
        self.assertEqual(tax("-5"), D(0))

    def test_return(self):
        r = compute_d40(filing_status="single", federal_agi="55000", age_or_blind_boxes=1,
                        federal_child_care_credit="600", withholding="2000", reviewed=True)
        # 55000 - 17000 = 38000; row 38000-38049 mid 38025: 400 + 28025 x .06 = 2081.5 -> 2082; 21 = 192
        self.assertEqual((r["18"], r["20"], r["24"], r["38"]), (D(17000), D(2082), D(1890), D(110)))

    def test_refusals(self):
        base = dict(filing_status="single", federal_agi="1000", reviewed=True)
        for kw in (dict(reviewed=False), dict(filing_status="x"), dict(part_year_or_nonresident=True),
                   dict(age_or_blind_boxes=3), dict(federal_eic_with_child="1", eic_without_child="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_d40(**dict(base, **kw))
