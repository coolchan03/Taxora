import hashlib
import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.reference_files import reference_path
from taxora.state_registry import jurisdiction_status
from taxora.state_ri_1040 import compute_ri1040, tax_on_income

ROOT = Path(__file__).resolve().parent.parent


class PinnedSourceTests(unittest.TestCase):
    def test_official_pins_and_registry_built(self):
        pins = json.loads((ROOT / "data" / "ri-2025-sources-sha256.json").read_text(encoding="utf-8"))["files"]
        by_name = {row["file"]: row for row in pins}
        for name in ("2025_1040WE_w.pdf", "2025 1040R Instructions 122025.pdf", "2025 Tax Rate and Worksheets.pdf",
                     "2025 RI Tax Tables_Full.pdf", "2025 1040H_w.pdf", "2025 RI-1040NR Schedule II_w.pdf"):
            self.assertIn(name, by_name)
            self.assertTrue(by_name[name]["url"].startswith("https://tax.ri.gov/"))
        form = reference_path("state-local", "US-RI", "2025", "2025_1040WE_w.pdf")
        if form.exists():
            self.assertEqual(hashlib.sha256(form.read_bytes()).hexdigest(), by_name["2025_1040WE_w.pdf"]["sha256"])
        self.assertEqual(jurisdiction_status("RI", 2025)["status"], "built")

    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_ri1040(filing_status="single", federal_agi="0", exemptions=1)
            with self.assertRaisesRegex(ValueError, "not active"):
                tax_on_income("0")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class RiTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", federal_agi="41300", exemptions=1, use_tax="0", mandate_penalty="0",
                    reviewed=True)
        base.update(kw)
        return compute_ri1040(**base)

    def test_printed_table_rows_and_worksheet(self):
        # Rows from the official 2025 RI Tax Tables: 25,200-25,250 -> 946; 30,000-30,050 -> 1,126;
        # 50,000-50,050 -> 1,876; 75,000-75,050 -> 2,813; and the computation worksheet at 100,000+.
        for x, want in (("49", 0), ("60", 3), ("25225", 946), ("30025", 1126), ("50025", 1876), ("75025", 2813),
                        ("25300", 950), ("79900", 2997), ("99999", 3950), ("100000", 3951), ("200000", 8929)):
            self.assertEqual(tax_on_income(x), D(want), x)

    def test_single_and_label(self):
        r = self.run_(withholding="1500", federal_care_credit="400")
        self.assertEqual((r["7"], r["8"], r["9a"], r["17"]), (D(25300), D(950), D(100), D(650)))
        self.assertEqual((r["14h"], r["14i"]), (D(0), D(1500)))
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Rhode Island"))

    def test_phaseout_steps(self):
        for agi, std in (("254250", 10900), ("254251", 8720), ("261500", 8720), ("261501", 6540),
                         ("283250", 2180), ("283251", 0)):
            self.assertEqual(self.run_(federal_agi=agi)["4"], D(std), agi)

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(mandate_penalty=None),
                   dict(part_year_or_nonresident=True), dict(amended=True), dict(filing_status="x"),
                   dict(exemptions=-1), dict(claimed_as_dependent=True), dict(credit_to_estimated="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
