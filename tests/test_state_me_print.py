"""Maine official-PDF printing: pins, maps and the filled form text."""
import io
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import print_states, release_scope
from taxora.reference_files import reference_path
from taxora.state_me_1040me import compute_1040me

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
REF = reference_path("state-local", "US-ME", "2025")
NEEDED = ("25_1040ME_fillable.pdf", "25_1040me_sch_1a_fillable_0.pdf", "25_1040me_sch_1s_fillable.pdf",
          "25_1040me_sch_nr_fillable.pdf", "25_1040me_sch_ptfc_fillable.pdf")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MainePrintTests(unittest.TestCase):
    def setUp(self):
        self.files = [REF / name for name in NEEDED]
        if not all(path.exists() for path in self.files):
            self.skipTest("official Maine PDFs are not in this checkout (references/ is gitignored)")

    def _pins(self):
        data = json.loads((ROOT / "data" / "me-2025-sources-sha256.json").read_text(encoding="utf-8"))
        return {row["sha256"] for row in data["files"]}

    def test_maps_are_pinned_and_printable(self):
        pins = self._pins()
        for key in ("ME", "ME-S1A", "ME-S1S", "ME-NR", "ME-PTFC"):
            data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
            self.assertEqual(data["form"], "ME Form 1040ME")
            self.assertIn(data["sha256"], pins)
            self.assertTrue(data["lines"])
        self.assertEqual(len(json.loads((ROOT / "data" / "state_print_maps" / "ME-2025.json").read_text())["lines"]), 30)
        self.assertNotIn("5a", json.loads((ROOT / "data" / "state_print_maps" / "ME-NR-2025.json").read_text())["lines"])

    def test_fill_set_prints_main_and_schedules(self):
        with ON:
            result = compute_1040me(filing_status="single", federal_agi="55150", exemptions=1, use_tax="10", withholding="2500",
                                    reviewed=True, schedule_1a={"1": "500"}, schedule_1s={"1": "200", "2": "300"},
                                    property_tax_fairness=dict(total_income="30000", property_tax="1500"))
            pdf, printed, missing = print_states.fill_set("ME Form 1040ME", self.files, result)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"25_1040ME_fillable.pdf", "Schedule 1A", "Schedule 1S", "Schedule PTFC/STFC"})
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text)
        self.assertIn("35000", text)                     # line 19 taxable income
        self.assertIn("2111", text)                      # line 20 tax
        self.assertIn("679", text)                       # line 34b refund
        self.assertIn("1500", text)                      # Schedule PTFC/STFC line 4
        self.assertEqual((result["19"], result["20"], result["25d"], result["34b"]), (35000, 2111, 300, 679))

    def test_nonresident_prints_schedule_nr(self):
        with ON:
            result = compute_1040me(filing_status="single", federal_agi="50000", exemptions=1, use_tax="0", residency="nonresident",
                                    schedule_nr=dict(maine="13000", non_maine="39000", adjustments="2000"), reviewed=True)
            pdf, printed, missing = print_states.fill_set("ME Form 1040ME", self.files, result)
        self.assertEqual(missing, [])
        self.assertIn("Schedule NR", printed)
        self.assertNotIn("Schedule 1A", printed)
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("37500", text)                     # Schedule NR line 6
        self.assertIn("1320", text)                      # Schedule NR line 9 and 1040ME line 21


if __name__ == "__main__":
    unittest.main()
