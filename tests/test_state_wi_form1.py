import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_wi_form1 import compute_form1, standard_deduction, tax

DATA = Path(__file__).resolve().parent.parent / "data"


class SourceTests(unittest.TestCase):
    def test_pins_and_table(self):
        self.assertGreaterEqual(len(json.loads((DATA / "wi-2025-sources-sha256.json").read_text())["files"]), 2)
        rows = json.loads((DATA / "wi-2025-standard-deduction.json").read_text())["rows"]
        self.assertTrue(all(a[1] == b[0] for a, b in zip(rows, rows[1:])))


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: tax("single", "0"), lambda: standard_deduction("single", "0"),
                         lambda: compute_form1(filing_status="single", federal_agi="0", exemptions=1)):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class WiTests(unittest.TestCase):
    def test_printed_rows(self):
        self.assertEqual((tax("mfj", "28653"), tax("single", "3000"), tax("single", "99999"), tax("single", "0")),
                         (D(1084), D(107), D(4711), D(0)))  # booklet example and rows
        self.assertEqual(tax("single", "100000"), D(4714))  # 5300.00 - 586.44
        self.assertEqual(tax("mfs", "215530"), D(11032))  # .053 x 215530 - 390.96
        self.assertEqual(standard_deduction("single", "19550"), D(13536))
        self.assertEqual(standard_deduction("mfj", "200000"), D(0))

    def test_return(self):
        r = compute_form1(filing_status="mfj", federal_agi="60000", exemptions=2, age_65_filers=1,
                          spouse_earned_income=("40000", "20000"), use_tax="0", withholding="2000",
                          retirement_penalty="100", reviewed=True)
        # line 8: 60,000 row of the table; then 2 x 700 + 250 = 1650
        self.assertEqual(r["10c"], D(1650))
        self.assertEqual(r["18"], D(480))
        self.assertEqual(r["25"], D(33))
        self.assertEqual(r["11"], D(60000) - r["8"] - D(1650))
        self.assertEqual(r["12"], tax("mfj", str(r["11"])))

    def test_refusals(self):
        base = dict(filing_status="single", federal_agi="1000", exemptions=1, use_tax="0", reviewed=True)
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(claimed_as_dependent=True), dict(age_65_filers=2),
                   dict(spouse_earned_income=("1", "2")), dict(filing_status="x"), dict(part_year_or_nonresident=True)):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_form1(**dict(base, **kw))
