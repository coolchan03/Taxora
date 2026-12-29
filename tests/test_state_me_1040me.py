import hashlib
import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.reference_files import reference_path
from taxora.state_me_1040me import compute_1040me, tax_on_income
from taxora.state_registry import jurisdiction_status

ROOT = Path(__file__).resolve().parent.parent


class PinnedSourceTests(unittest.TestCase):
    def test_official_pins_and_registry_built(self):
        pins = json.loads((ROOT / "data" / "me-2025-sources-sha256.json").read_text(encoding="utf-8"))["files"]
        by_name = {row["file"]: row for row in pins}
        for name in ("25_1040ME_fillable.pdf", "25_1040me_gen_instr_w_cover_pg.pdf", "25_tax_tables.pdf",
                     "ind_tax_rate_sched_2025.pdf", "25_1040me_sch_ptfc_fillable.pdf",
                     "25_dependent_exemption_tx_cr_fillable.pdf", "25_child_care_tx_cr_fillable.pdf"):
            self.assertIn(name, by_name)
            self.assertTrue(by_name[name]["url"].startswith("https://www.maine.gov/revenue/"))
        form = reference_path("state-local", "US-ME", "2025", "25_1040ME_fillable.pdf")
        if form.exists():
            self.assertEqual(hashlib.sha256(form.read_bytes()).hexdigest(), by_name["25_1040ME_fillable.pdf"]["sha256"])
        self.assertEqual(jurisdiction_status("ME", 2025)["status"], "built")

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
        for st, x, want in (("single", 0, 3), ("single", 49, 3), ("single", 60, 3), ("single", 99, 3),
                            ("single", 100, 9), ("single", 7050, 409), ("mfj", 33950, 1969), ("hoh", 46250, 2740),
                            ("single", 46250, 2867), ("single", 63450, 4028), ("mfj", 53600, 3109)):
            self.assertEqual(tax_on_income(st, str(x)), D(want), (st, x))

    def test_single_and_label(self):
        r = self.run_(withholding="2500", use_tax="10")
        self.assertEqual((r["19"], r["20"], r["28"], r["33"], r["34b"]), (D(35000), D(2111), D(389), D(379), D(379)))
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Maine"))

    def test_schedule_a_line_23_is_capped_at_line_22(self):
        r = self.run_(nonrefundable_credits="5000")
        self.assertEqual((r["22"], r["23"], r["24"]), (D(2111), D(2111), D(0)))
        r = self.run_(other_jurisdictions=[{"place": "MA", "income": "60000", "tax": "4000"}])
        self.assertEqual((r["23"], r["24"]), (D(2111), D(0)))

    def test_phaseouts(self):
        r = self.run_(federal_agi="137500")
        self.assertEqual((r["17"], r["18"]), (D(7500), D(5150)))
        r = self.run_(federal_agi="458450")
        self.assertEqual((r["17"], r["18"]), (D(0), D(0)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(residency="part-year"),
                   dict(amended=True), dict(claimed_as_dependent=True), dict(filing_status="x"),
                   dict(exemptions=2), dict(age_blind_count=3), dict(credit_forward="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
