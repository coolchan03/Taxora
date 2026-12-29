"""Rhode Island official-PDF printing: pins, maps and the filled form text."""
import io
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import print_states, release_scope
from taxora import state_ri_schedules as sch
from taxora.reference_files import reference_path
from taxora.state_ri_1040 import compute_ri1040

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
REF = reference_path("state-local", "US-RI", "2025")
NEEDED = ("2025_1040WE_w.pdf", "2025_1040NRWE_w.pdf", "2025 1040H_w.pdf")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class RhodeIslandPrintTests(unittest.TestCase):
    def setUp(self):
        self.files = [REF / name for name in NEEDED]
        if not all(path.exists() for path in self.files):
            self.skipTest("official Rhode Island PDFs are not in this checkout (references/ is gitignored)")

    def _pins(self):
        data = json.loads((ROOT / "data" / "ri-2025-sources-sha256.json").read_text(encoding="utf-8"))
        return {row["sha256"] for row in data["files"]}

    def test_maps_are_pinned_and_complete(self):
        pins = self._pins()
        expected = {"RI": 34, "RI-NR": 33, "RI-H": 33}
        for key, count in expected.items():
            data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
            self.assertIn(data["sha256"], pins)
            self.assertEqual(len(data["lines"]), count, key)

    def test_resident_return_prints(self):
        with ON:
            result = compute_ri1040(filing_status="single", federal_agi="41300", exemptions=1, use_tax="0", mandate_penalty="0",
                                    withholding="1500", federal_care_credit="400", reviewed=True)
            pdf, printed, missing = print_states.fill_set("RI RI-1040", self.files, result)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"2025_1040WE_w.pdf"})
        self.assertTrue({"1", "7", "8", "13a", "13b", "14a", "17"} <= set(printed["2025_1040WE_w.pdf"]))
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text)
        self.assertIn("25300", text)                     # line 7 taxable income
        self.assertIn("650", text)                       # line 17 refund
        self.assertEqual((result["7"], result["8"], result["17"]), (25300, 950, 650))

    def test_nonresident_return_prints(self):
        with ON:
            result = sch.compute_ri1040nr(filing_status="single", federal_agi="41300", exemptions=1, use_tax="0", mandate_penalty="0",
                                          reviewed=True, schedule_2={"1": {"rhode_island": "20650", "federal": "40000"},
                                                                     "2": {"federal": "1800"}, "9": {"federal": "500"}},
                                          federal_eitc="1000", withholding="600")
            pdf, printed, missing = print_states.fill_set("RI RI-1040NR", self.files, result)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"2025_1040NRWE_w.pdf"})
        self.assertTrue({"1", "9", "11", "17f", "17h", "19"} <= set(printed["2025_1040NRWE_w.pdf"]))
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("475", text)                       # line 11 allocated Rhode Island income tax
        self.assertIn("205", text)                       # line 19 overpayment
        self.assertEqual((result["11"], result["19"]), (475, 205))

    def test_property_tax_relief_prints(self):
        with ON:
            result = sch.compute_ri1040h(household={"24": "15000"}, persons=1, property_tax="1200", eligible=True, reviewed=True)
            pdf, printed, missing = print_states.fill_set("RI RI-1040H", self.files, result)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"2025 1040H_w.pdf"})
        self.assertTrue({"1b", "2", "5", "6", "13", "32"} <= set(printed["2025 1040H_w.pdf"]))
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("15000", text)                     # line 1b household income
        self.assertIn("1200", text)                      # line 2 property tax
        self.assertEqual(result["13"], 300)
        self.assertEqual((result["2"], result["5"], result["6"], result["13"]), (1200, 300, 300, 300))


if __name__ == "__main__":
    unittest.main()
