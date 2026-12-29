"""Vermont official-PDF printing: pins, maps and filled form text for IN-111 and its schedules."""
import io
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import print_states, release_scope
from taxora.reference_files import reference_path
from taxora.state_vt_in111 import compute_in111

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
REF = reference_path("state-local", "US-VT", "2025")
NEEDED = ("IN-111-2025.pdf", "IN-112-2025.pdf", "IN-113-2025.pdf")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class VermontPrintTests(unittest.TestCase):
    def setUp(self):
        self.files = [REF / name for name in NEEDED]
        if not all(path.exists() for path in self.files):
            self.skipTest("official Vermont PDFs are not in this checkout (references/ is gitignored)")

    def _pins(self):
        data = json.loads((ROOT / "data" / "vt-2025-sources-sha256.json").read_text(encoding="utf-8"))
        return {row["sha256"] for row in data["files"]}

    def test_maps_are_pinned_and_printable(self):
        pins = self._pins()
        for key, count in (("VT", 41), ("VT-IN112", 19), ("VT-IN112P2", 17), ("VT-IN113", 43)):
            data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
            self.assertEqual(data["form"], "VT IN-111")
            self.assertIn(data["sha256"], pins)
            self.assertEqual(len(data["lines"]), count, key)
            boxes = [json.dumps(box) for box in data["lines"].values()]
            self.assertEqual(len(boxes), len(set(boxes)), f"{key} shares a box")

    def test_full_year_prints_main_and_schedule_112(self):
        with ON:
            result = compute_in111(filing_status="single", federal_agi="50000", use_tax="0", withholding="1500",
                                   in112_subtractions={"7": "1000"}, in112_credits={"care_credit": "500"}, reviewed=True)
            pdf, printed, missing = print_states.fill_set("VT IN-111", self.files, result)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"IN-111-2025.pdf", "Schedule IN-112 Part I", "Schedule IN-112 Part II"})
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text)
        self.assertIn("36050", text)                 # line 7 taxable income
        self.assertIn("1208", text)                  # line 8 tax and line 20 after credits
        self.assertIn("360", text)                   # line 26c refundable credit
        self.assertIn("1500", text)                  # line 26a withholding
        self.assertEqual((result["7"], result["8"], result["26c"]), (36050, 1208, 360))

    def test_part_year_prints_main_schedule_112_part_2_and_schedule_113(self):
        with ON:
            result = compute_in111(filing_status="single", federal_agi="50000", use_tax="0", withholding="1500",
                                   residency="part-year", in113={"1": {"federal": "50000", "vermont": "20000"}},
                                   in112_credits={"care_credit": "500"}, reviewed=True)
            pdf, printed, missing = print_states.fill_set("VT IN-111", self.files, result)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"IN-111-2025.pdf", "Schedule IN-112 Part II", "Schedule IN-113"})
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text)
        self.assertIn("496", text)                   # line 16 adjusted Vermont income tax
        self.assertIn("144", text)                   # line 26c and IN-112 Part II line 17
        self.assertIn("20000", text)                 # IN-113 Vermont income and Part II line 14
        self.assertIn("50000", text)                 # IN-113 total income and Part II line 15
        self.assertIn("40", text)                    # line 15 and line 35 percent whole part
        self.assertIn("0000", text)                  # the four percent decimals
        self.assertEqual((result["14"], result["15"], result["16"], result["26c"]), (1241, result["15"], 496, 144))
        self.assertEqual(result["in112_credits"]["14"], 20000)
        self.assertEqual(result["in112_credits"]["15"], 50000)

    def test_print_refuses_when_states_are_off(self):
        with ON:
            result = compute_in111(filing_status="single", federal_agi="50000", use_tax="0", reviewed=True)
        with mock.patch.dict(os.environ, {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                print_states.fill_set("VT IN-111", self.files, result)


if __name__ == "__main__":
    unittest.main()
