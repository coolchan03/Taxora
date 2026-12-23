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

    def test_line_values_print_codes(self):
        self.assertEqual(print_states.line_values({"1a": "code:07", "2a": "code:AZ", "3a": "code:", "4a": "code:(x)", "5a": "AZ"}), {"1a": "07", "2a": "AZ"})

    def test_line_values_keep_the_decimals_of_a_ratio(self):
        self.assertEqual(print_states.line_values({"19": Decimal("1.000"), "27": Decimal("0.500000"), "7": Decimal("5.00"), "8": Decimal("2.0"), "9": Decimal("1E+3")}),
                         {"19": "1.000", "27": "0.500000", "7": "5", "8": "2", "9": "1000"})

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

    def test_a_schedule_prints_after_the_main_form(self):
        from hashlib import sha256
        with tempfile.TemporaryDirectory() as tmp:
            pins = []
            for name in ("main.pdf", "sched.pdf"):
                writer = PdfWriter()
                writer.add_blank_page(612, 792 if name == "main.pdf" else 700)
                writer.write(Path(tmp, name))
                pins.append(sha256(Path(tmp, name).read_bytes()).hexdigest())
            box = [1, 100, 100, 260, 114, 0]
            maps = {"PA PA-40": [{"file": "main.pdf", "url": "u", "sha256": pins[0], "lines": {"1": box}},
                                 {"file": "sched.pdf", "url": "u", "sha256": pins[1], "section": "s", "lines": {"1z_a": box}}]}
            result = {"1": 11, "s": {"1z_A": 77}}
            with mock.patch.dict(os.environ, {"TAXORA_STATES": "1"}), mock.patch.object(print_states, "_maps", lambda: maps):
                out, printed, missing = print_states.fill_set("PA PA-40", Path(tmp).glob("*.pdf"), result)
                self.assertEqual((printed, missing), ({"main.pdf": ["1"], "sched.pdf": ["1z_a"]}, []))
                pages = PdfReader(BytesIO(out)).pages
                self.assertIn("11", pages[0].extract_text())
                self.assertIn("77", pages[1].extract_text())
                _out, _printed, missing = print_states.fill_set("PA PA-40", [Path(tmp, "main.pdf")], result)
                self.assertEqual(missing, ["sched.pdf"])
                self.assertEqual(len(print_states.needed("PA PA-40", {"1": 11, "s": {"1z_A": 0}})), 1)
                with self.assertRaisesRegex(ValueError, "None of the pinned"):
                    print_states.fill_set("PA PA-40", [], result)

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
