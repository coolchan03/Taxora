"""Utah official-PDF printing: pins, maps and filled form text for TC-40, TC-40B, TC-40S and TC-40W."""
import io
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import print_states, release_scope
from taxora.reference_files import reference_path
from taxora.state_ut_tc40 import compute_tc40
from taxora.state_ut_tc40w import compute_tc40w

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
REF = reference_path("state-local", "US-UT", "2025")
NEEDED = ("tc-40.pdf", "tc-40b.pdf", "tc-40s.pdf", "tc-40w.pdf")
W2 = {"kind": "W-2", "ein": "87-1234567", "utah_id": "12345678002WTH", "ssn": "567-89-0123",
      "wages": "32519.85", "withholding": "767.99"}


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class UtahPrintTests(unittest.TestCase):
    def setUp(self):
        self.files = [REF / name for name in NEEDED]
        if not all(path.exists() for path in self.files):
            self.skipTest("official Utah PDFs are not in this checkout (references/ is gitignored)")

    def _pins(self):
        data = json.loads((ROOT / "data" / "ut-2025-sources-sha256.json").read_text(encoding="utf-8"))
        return {row["sha256"] for row in data["files"]}

    def test_maps_are_pinned_and_printable(self):
        pins = self._pins()
        for key, form, count in (("UT", "UT TC-40", 39), ("UT-TC40B", "UT TC-40", 71), ("UT-TC40S", "UT TC-40", 21),
                                 ("UT-TC40W", "UT TC-40W", 9)):
            data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
            self.assertEqual(data["form"], form)
            self.assertIn(data["sha256"], pins)
            self.assertEqual(len(data["lines"]), count, key)
            boxes = [json.dumps(box) for box in data["lines"].values()]
            self.assertEqual(len(boxes), len(set(boxes)), f"{key} shares a box")

    def test_full_year_prints_main_with_tc40w_withholding(self):
        with ON:
            result = compute_tc40(filing_status="single", federal_agi="50000", federal_deduction="15750",
                                  use_tax="0", tc40w_rows=[W2], reviewed=True)
            pdf, printed, missing = print_states.fill_set("UT TC-40", self.files, result)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"tc-40.pdf"})
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text)
        self.assertIn("2250", text)                  # line 10 Utah tax
        self.assertIn("1718", text)                  # line 22 and line 23
        self.assertIn("768", text)                   # line 33 from TC-40W
        self.assertEqual((result["10"], result["22"], result["33"], result["42"]), (2250, 1718, 768, 0))

    def test_nonresident_prints_tc40b(self):
        with ON:
            result = compute_tc40(filing_status="single", federal_agi="50000", federal_deduction="15750", use_tax="0",
                                  residency="nonresident", tc40b={"1": {"utah": "20000", "total": "48000"},
                                                                  "2": {"total": "2000"}}, reviewed=True)
            pdf, printed, missing = print_states.fill_set("UT TC-40", self.files, result)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"tc-40.pdf", "TC-40B Non and Part-year Resident Schedule"})
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text)
        self.assertIn("0.4000", text)                # TC-40B line 39 ratio
        self.assertIn("20000", text)                 # column A
        self.assertIn("48000", text)                 # column B
        self.assertIn("687", text)                   # TC-40 line 25 and TC-40B line 41
        self.assertEqual((result["tc40b"]["39"], result["25"]), (result["tc40b"]["39"], 687))

    def test_other_state_credit_prints_tc40s(self):
        with ON:
            result = compute_tc40(filing_status="single", federal_agi="60000", federal_deduction="15750", use_tax="0",
                                  other_states=[{"state": "ID", "income": "15000", "tax": "500"}], reviewed=True)
            pdf, printed, missing = print_states.fill_set("UT TC-40", self.files, result)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"tc-40.pdf", "TC-40S Credit for Tax Paid to Another State"})
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text)
        self.assertIn("15000", text)                 # TC-40S line 1
        self.assertIn("60000", text)                 # TC-40S line 2, federal AGI
        self.assertIn("0.2500", text)                # TC-40S line 3 ratio

    def test_tc40w_prints_its_own_screen(self):
        with ON:
            result = compute_tc40w(rows=[W2], reviewed=True)
            pdf, printed, missing = print_states.fill_set("UT TC-40W", self.files, result)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"tc-40w.pdf"})
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text)
        self.assertIn("32520", text)                 # line 6 wages
        self.assertIn("768", text)                   # line 7 and total
        self.assertEqual(result["total"], 768)

    def test_print_refuses_when_states_are_off(self):
        with ON:
            result = compute_tc40(filing_status="single", federal_agi="50000", federal_deduction="15750", use_tax="0",
                                  reviewed=True)
        with mock.patch.dict(os.environ, {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                print_states.fill_set("UT TC-40", self.files, result)


if __name__ == "__main__":
    unittest.main()
