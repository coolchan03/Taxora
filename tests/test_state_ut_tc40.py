import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_registry import jurisdiction_status
from taxora.state_ut_tc40 import compute_tc40


class UnverifiedTests(unittest.TestCase):
    def test_not_pinned_and_registry_unsupported(self):
        self.assertFalse((Path(__file__).resolve().parent.parent / "data" / "ut-2025-sources-sha256.json").exists())
        self.assertEqual(jurisdiction_status("UT", 2025)["status"], "unsupported")

    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_tc40(filing_status="single", federal_agi="0", federal_deduction="0")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class UtTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="50000", federal_deduction="15750", use_tax="0",
                    reviewed=True)
        base.update(kw)
        return compute_tc40(**base)

    def test_single_and_label(self):
        r = self.run_(withholding="2000")
        self.assertEqual((r["10"], r["16"], r["19"], r["20"], r["22"], r["42"]),
                         (D(2250), D(945), D(413), D(532), D(1718), D(282)))
        self.assertFalse(r["21"])
        self.assertTrue(r["verification"].startswith("UNVERIFIED"))

    def test_exempt_and_dependents(self):
        r = self.run_(federal_agi="15750")
        self.assertEqual((r["21"], r["22"]), (True, D(0)))
        self.assertFalse(self.run_(federal_agi="15751")["21"])
        self.assertEqual(self.run_(filing_status="hoh", dependents=2)["11"], D(4222))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(part_year_or_nonresident=True),
                   dict(amended=True), dict(filing_status="x"), dict(dependents=-1),
                   dict(state_income_tax_deducted="20000"), dict(refund_subtractions="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
