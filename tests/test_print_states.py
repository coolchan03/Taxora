"""Official state PDF printing: maps match their pins, the switch holds, and stamped text lands on the copy."""
import json
import os
import tempfile
import unittest
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from unittest import mock

from pypdf import PdfReader, PdfWriter

from taxora import entry_states
from taxora import print_states

ROOT = Path(__file__).resolve().parent.parent


class StatePrintTests(unittest.TestCase):
    def test_every_map_is_pinned_and_names_a_screen(self):
        paths = sorted((ROOT / "data" / "state_print_maps").glob("*-2025.json"))
        self.assertGreater(len(paths), 10)
        for path in paths:
            with self.subTest(path=path.name):
                data = json.loads(path.read_text(encoding="utf-8"))
                code = path.name[:2]
                self.assertEqual(entry_states.FORMS[data["form"]].code, code)
                pins = json.loads((ROOT / "data" / f"{code.lower()}-2025-sources-sha256.json").read_text("utf-8"))
                self.assertIn(data["sha256"], [f.get("sha256") for f in pins.get("files", pins.get("sources", []))])
                boxes = [json.dumps(box) for box in data["lines"].values()]
                self.assertEqual(len(boxes), len(set(boxes)), "two lines share a box")

    def test_line_values_keep_amounts_only(self):
        result = {"line7": Decimal("50000.00"), "12a": "3.50", "method": "standard", "flag": True, "s1": {"1": 1}}
        self.assertEqual(print_states.line_values(result), {"7": "50000", "12a": "3.50"})

    def test_render_stamps_the_amount_and_review_notice(self):
        writer = PdfWriter()
        writer.add_blank_page(612, 792)
        blank = BytesIO()
        writer.write(blank)
        out = print_states.render(blank.getvalue(), {"1": [1, 100, 100, 260, 114, 0], "2": [1, 100, 80, 210, 94, 11]},
                                 {"1": "4321", "2": "50000"}, grouped=True)
        text = PdfReader(BytesIO(out)).pages[0].extract_text()
        self.assertIn("4321", text)
        self.assertIn("not for filing", text)
        with self.assertRaisesRegex(ValueError, "does not fit"):
            print_states.render(blank.getvalue(), {"2": [1, 100, 80, 210, 94, 3]}, {"2": "50000"})

    def test_render_digit_cells_and_kept_pages(self):
        writer = PdfWriter()
        for _ in range(3):
            writer.add_blank_page(612, 792)
        blank = BytesIO()
        writer.write(blank)
        lines = {"1": [2, 100, 100, 160, 114, [110, 130, 150]]}
        out = print_states.render(blank.getvalue(), lines, {"1": "42"}, keep=[2])
        pages = PdfReader(BytesIO(out)).pages
        self.assertEqual(len(pages), 1)
        self.assertIn("4", pages[0].extract_text())
        with self.assertRaisesRegex(ValueError, "does not fit"):
            print_states.render(blank.getvalue(), lines, {"1": "4200"}, keep=[2])

    def test_wrong_pdf_and_switch_off_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            other = Path(tmp, "other.pdf")
            other.write_bytes(b"%PDF-1.4 not the form")
            with mock.patch.dict(os.environ, {"TAXORA_STATES": "1"}):
                with self.assertRaisesRegex(ValueError, "pinned official PDF"):
                    print_states.fill("PA PA-40", other, {"12": 1})
            with mock.patch.dict(os.environ, {"TAXORA_STATES": ""}):
                with self.assertRaisesRegex(ValueError, "not active"):
                    print_states.fill("PA PA-40", other, {"12": 1})


if __name__ == "__main__":
    unittest.main()
