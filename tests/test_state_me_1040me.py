import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_me_1040me import compute_1040me, tax_on_income
from taxora.state_registry import jurisdiction_status


class UnverifiedTests(unittest.TestCase):
    def test_not_pinned_and_registry_unsupported(self):
        self.assertFalse((Path(__file__).resolve().parent.parent / "data" / "me-2025-sources-sha256.json").exists())
        self.assertEqual(jurisdiction_status("ME", 2025)["status"], "unsupported")

    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_1040me(filing_status="single", federal_agi="0", exemptions=1)
            with self.assertRaisesRegex(ValueError, "not active"):
                tax_on_income("single", "0")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MeTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="55150", exemptions=1, use_tax="0", reviewed=True)
        base.update(kw)
        return compute_1040me(**base)

    def test_printed_table_rows_and_schedule(self):
        for st, x, want in (("single", 60, 3), ("single", 7050, 409), ("mfj", 33950, 1969), ("hoh", 46250, 2740),
                            ("single", 46250, 2867), ("single", 63450, 4028), ("mfj", 53600, 3109)):
            self.assertEqual(tax_on_income(st, str(x)), D(want), (st, x))

    def test_single_and_label(self):
        r = self.run_(withholding="2500", use_tax="10")
        self.assertEqual((r["19"], r["20"], r["28"], r["33"], r["34b"]), (D(35000), D(2111), D(389), D(379), D(379)))
        self.assertTrue(r["verification"].startswith("UNVERIFIED"))

    def test_phaseouts(self):
        r = self.run_(federal_agi="137500")
        self.assertEqual((r["17"], r["18"]), (D(7500), D(5150)))
        r = self.run_(federal_agi="458450")
        self.assertEqual((r["17"], r["18"]), (D(0), D(0)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(nonresident_or_part_year=True),
                   dict(amended=True), dict(claimed_as_dependent=True), dict(filing_status="x"),
                   dict(exemptions=2), dict(age_blind_count=3), dict(credit_forward="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
