"""2024 required print maps: 8889, 7206, 8824, 4684 and Schedule F through the ordinary 1040 path."""
import hashlib
import json
import shutil
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest import mock
from pypdf import PdfReader

from taxora import field_map_generated as g
from taxora.field_map import FieldMapError
from taxora.form1040_pdf import build_1040_pdf
from taxora.form1040_print_2024 import ATTACHMENT_SOURCES, ATTACHMENT_TITLES, UnknownAttachmentError
from taxora.individual_payroll import WorkpaperError
from taxora.pdf_fill import fill_form
from taxora.print_set import PrintSetError
from tests.test_year_2024_form1040_pdf import values_2024

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "data" / "pdf_field_maps"
REFS = ROOT / "references" / "federal" / "irs" / "2024"

SAMPLES = {
    "Schedule F": ({"1a": "100.00", "34": "50.00"}, "1040sf", 2, 14),
    "Form 8889": ({"cb1": "X", "2": "100.00", "14a": "50.00"}, "8889", 1, 52),
    "Form 7206": ({"1": "200.00", "2": "50.00", "3": "250.00", "14": "200.00"}, "7206", 1, 206),
    "Form 8824": ({"3": "01/01/2020", "12": "100.00", "23": "50.00"}, "8824", 2, 109),
    "Form 4684": ({"2": "100.00", "3": "20.00", "12": "80.00"}, "4684", 4, 26),
}


def _base_schedules():
    return {"1040s1": {"8a": "1000.00", "10": "1000.00"}}


class Required2024MapTests(unittest.TestCase):
    def test_maps_are_visually_checked_and_match_pinned_pdfs(self):
        for name, (_values, key, pages, seq) in SAMPLES.items():
            with self.subTest(name=name):
                path = MAPS / f"{key}-2024.json"
                data = json.loads(path.read_text())
                self.assertEqual(data["form"], key)
                self.assertEqual(data["year"], 2024)
                self.assertEqual(data["review"]["status"], "visually_checked")
                self.assertEqual(data["review"]["pages"], list(range(1, pages + 1)))
                self.assertEqual(ATTACHMENT_SOURCES[name], f"f{key}--2024.pdf")
                self.assertEqual(ATTACHMENT_TITLES[name][0], str(seq))
                ref = REFS / f"f{key}--2024.pdf"
                self.assertEqual(hashlib.sha256(ref.read_bytes()).hexdigest(), data["sha256"])
                inventory = {i["field"] for i in data["inventory"]}
                fields = list(data["mapped"].values())
                self.assertEqual(len(data["mapped"]), len(data["inventory"]))
                self.assertTrue(set(fields) <= inventory)
                self.assertEqual(len(fields), len(set(fields)))
                self.assertEqual(data["refused"], [])

    def test_each_form_fills_its_pinned_2024_pdf(self):
        for name, (values, key, pages, _seq) in SAMPLES.items():
            with self.subTest(name=name):
                line_pages = {}
                for mapped_key in g.mapped_lines(key, 2024):
                    page_text, _, line = mapped_key.partition(":")
                    line_pages[line] = int(page_text[1:])
                out = fill_form(key, 2024, REFS / f"f{key}--2024.pdf",
                                {(line_pages[line], line): text for line, text in values.items()})
                self.assertIsInstance(out, bytes)
                self.assertEqual(len(PdfReader(BytesIO(out)).pages), pages)

    def test_ordinary_2024_print_path_prints_each_form(self):
        for name, (values, key, _pages, _seq) in SAMPLES.items():
            with self.subTest(name=name):
                pdf, manifest = build_1040_pdf(values_2024(), REFS, schedules={**_base_schedules(), name: values}, year=2024)
                self.assertGreater(len(pdf), 100000)
                forms = [entry["form"] for entry in manifest["forms"]]
                self.assertEqual(forms, ["1040", "1040s1", key])

    def test_all_five_attach_in_printed_sequence_order(self):
        schedules = _base_schedules()
        for name, (values, _key, _pages, _seq) in SAMPLES.items():
            schedules[name] = values
        _pdf, manifest = build_1040_pdf(values_2024(), REFS, schedules=schedules, year=2024)
        self.assertEqual([f["form"] for f in manifest["forms"]],
                         ["1040", "1040s1", "1040sf", "4684", "8889", "8824", "7206"])

    def test_geometry_only_map_is_refused_for_print(self):
        with tempfile.TemporaryDirectory() as tmp:
            for f in ("1040", "1040s1"):
                shutil.copyfile(MAPS / f"{f}-2024.json", Path(tmp) / f"{f}-2024.json")
            target = Path(tmp) / "8889-2024.json"
            shutil.copyfile(MAPS / "8889-2024.json", target)
            data = json.loads(target.read_text())
            data["review"]["status"] = "geometry_only"
            target.write_text(json.dumps(data))
            with mock.patch.object(g, "_DIR", Path(tmp)):
                with self.assertRaises(FieldMapError):
                    g.field_for("8889", 2024, 1, "2")
                with self.assertRaises(WorkpaperError):
                    fill_form("8889", 2024, REFS / "f8889--2024.pdf", {(1, "2"): "100.00"})
                with self.assertRaises(PrintSetError):
                    build_1040_pdf(values_2024(), REFS, schedules={**_base_schedules(), "Form 8889": {"2": "100.00"}}, year=2024)

    def test_unknown_or_missing_attachment_is_refused(self):
        with self.assertRaises(UnknownAttachmentError):
            build_1040_pdf(values_2024(), REFS, extra_attachments=["Form 8888"], year=2024)
        with self.assertRaises(PrintSetError):
            build_1040_pdf(values_2024(), REFS, schedules={"Form 8889": {"99": "1.00"}}, year=2024)


if __name__ == "__main__":
    unittest.main()
