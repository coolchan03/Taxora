import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_registry import jurisdiction_status
from taxora.state_vt_in111 import compute_in111, tax_on_income


class UnverifiedTests(unittest.TestCase):
    def test_not_pinned_and_registry_unsupported(self):
        self.assertFalse((Path(__file__).resolve().parent.parent / "data" / "vt-2025-sources-sha256.json").exists())
        self.assertEqual(jurisdiction_status("VT", 2025)["status"], "unsupported")

    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_in111(filing_status="single", federal_agi="0")
            with self.assertRaisesRegex(ValueError, "not active"):
                tax_on_income("single", "0")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class VtTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="50000", use_tax="0", reviewed=True)
        base.update(kw)
        return compute_in111(**base)

    def test_printed_table_rows_and_schedule_example(self):
        for st, x, want in (("single", 99, 0), ("single", 150, 5), ("mfj", 5050, 169), ("hoh", 29850, 1000),
                            ("mfj", 85000, 2929), ("single", 75000, 3345)):
            self.assertEqual(tax_on_income(st, str(x)), D(want), (st, x))

    def test_single_and_label(self):
        r = self.run_(withholding="1500", charitable_contributions="30000")
        self.assertEqual((r["7"], r["8"], r["13"], r["29"], r["30"]), (D(37050), D(1241), D(1000), D(1259), D(0)))
        self.assertTrue(r["verification"].startswith("UNVERIFIED"))

    def test_minimum_tax_over_150000(self):
        r = self.run_(filing_status="mfj", federal_agi="200000", spouse_exemption=True, modifications="-150000")
        self.assertEqual(r["8"], D(6000))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(part_year_or_nonresident=True),
                   dict(amended=True), dict(filing_status="x"), dict(age_blind_boxes=3),
                   dict(spouse_exemption=True), dict(credit_to_estimated="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
