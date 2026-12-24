import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_mn_m1 import compute_m1, dependent_exemptions, standard_deduction, tax


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "mn-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: tax("single", "0"), lambda: standard_deduction("single", "0"),
                         lambda: dependent_exemptions("single", "0", 0),
                         lambda: compute_m1(filing_status="single", federal_agi="0")):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MnTests(unittest.TestCase):
    def test_printed_table_rows(self):
        self.assertEqual((tax("single", "0"), tax("single", "20"), tax("single", "1000"), tax("mfs", "25150")),
                         (D(0), D(3), D(56), D(1365)))
        self.assertEqual(tax("mfj", "38950"), D(2084))

    def test_rate_schedules(self):
        self.assertEqual(tax("single", "106990"), D(6803))  # 6,803.06
        self.assertEqual(tax("hoh", "264050"), D(18455))  # 18,454.61

    def test_deduction_and_exemption_limits(self):
        self.assertEqual(standard_deduction("mfj", "100000", 2), D(33000))
        self.assertEqual(standard_deduction("single", "248950"), D(14650))  # 3% x 10,000 = 300
        self.assertEqual(standard_deduction("single", "2000000"), D(2990))  # 80% removed
        self.assertEqual(dependent_exemptions("single", "239050", 2), D(10400))
        self.assertEqual(dependent_exemptions("single", "239051", 2), D(10192))  # one step: 2%
        self.assertEqual(dependent_exemptions("single", "400000", 2), D(0))

    def test_return(self):
        r = compute_m1(filing_status="single", federal_agi="50000", withholding="2000", reviewed=True)
        # 50000 - 14950 = 35050; row 35000-35100 mid 35050: 1742.50 + (35050-32570) x .068 = 1911.14 -> 1911
        self.assertEqual((r["9"], r["10"], r["24"]), (D(35050), D(1911), D(89)))

    def test_refusals(self):
        base = dict(filing_status="single", federal_agi="1000", reviewed=True)
        for kw in (dict(reviewed=False), dict(claimed_as_dependent=True), dict(part_year_or_nonresident=True),
                   dict(filing_status="x"), dict(age_or_blind_boxes=3), dict(withholding="-1"),
                   dict(filing_status="mfs", spouse_itemizes=True)):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_m1(**dict(base, **kw))
