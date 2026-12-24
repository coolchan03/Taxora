"""2024 Form 1040 field maps, captions and official PDF set."""
import hashlib
import json
import re
import unittest
from decimal import Decimal
from io import BytesIO
from pathlib import Path

from taxora import field_map_generated as g
from taxora.field_map import FieldMapError

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "data" / "pdf_field_maps"
REFS = ROOT / "references" / "federal" / "irs" / "2024"
FORMS = ("1040", "1040s1", "1040s2", "1040s3", "1040sa", "1040sb", "1040sd", "1040sse", "1040s8")


def values_2024():
    return {
        "1a": "50000.00", "8": "1000.00", "9": "51000.00", "10": "0.00", "11": "51000.00",
        "12": "0.00", "13": "0.00", "14": "0.00", "15": "51000.00", "16": "0.00", "17": "0.00",
        "18": "0.00", "19": "0.00", "20": "0.00", "21": "0.00", "22": "0.00", "23": "0.00", "24": "0.00",
        "25a": "0.00", "25b": "0.00", "25c": "0.00", "25d": "0.00", "26": "0.00", "27": "0.00",
        "28": "0.00", "29": "0.00", "31": "0.00", "32": "0.00", "33": "0.00", "34": "0.00",
        "35a": "0.00", "36": "0.00", "37": "0.00",
    }


class Map2024Tests(unittest.TestCase):
    def test_every_2024_map_is_consistent(self):
        for form in FORMS:
            path = MAPS / f"{form}-2024.json"
            data = json.loads(path.read_text())
            self.assertEqual(path.name, f"{data['form']}-{data['year']}.json")
            self.assertEqual(data["year"], 2024)
            self.assertRegex(data["sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(data["review"]["status"], "visually_checked")
            inventory = {i["field"] for i in data["inventory"]}
            fields = list(data["mapped"].values())
            self.assertTrue(set(fields) <= inventory, form)
            self.assertEqual(len(fields), len(set(fields)), form)
            for key in data["mapped"]:
                self.assertRegex(key, r"^p\d+:(\d{1,2}[a-z]{0,2}|name|ein|ssn|box\.[A-F]|r\d+\.[a-f]|cb\d{1,3}|w\d{1,4})(\.[A-Za-z0-9_]+){0,2}$")
            ref = REFS / f"f{form}--2024.pdf"
            if ref.is_file():
                self.assertEqual(hashlib.sha256(ref.read_bytes()).hexdigest(), data["sha256"])

    def test_reserved_lines_are_not_mapped(self):
        self.assertNotIn("p2:30", g.mapped_lines("1040", 2024))
        self.assertNotIn("p2:22", g.mapped_lines("1040s1", 2024))
        self.assertNotIn("p1:6e", g.mapped_lines("1040s3", 2024))
        self.assertNotIn("p1:8d", g.mapped_lines("1040sa", 2024))
        self.assertEqual(sorted(g.mapped_lines("1040sb", 2024)),
                         ["p1:2", "p1:3", "p1:4", "p1:6"])

    def test_2024_lines_are_served_and_unknowns_refused(self):
        self.assertEqual(g.field_for("1040", 2024, 1, "1a"), "topmostSubform[0].Page1[0].f1_32[0]")
        self.assertEqual(g.field_for("1040", 2024, 2, "33"), "topmostSubform[0].Page2[0].f2_22[0]")
        self.assertEqual(g.field_for("1040sa", 2024, 1, "2"), "topmostSubform[0].Page1[0].f1_4[0]")
        for page, line in ((2, "30"), (1, "11b"), (1, "30")):
            with self.assertRaises(FieldMapError):
                g.field_for("1040", 2024, page, line)
        # Schedule F (2024) map is geometry_only: refused for print until a person visually checks it.
        with self.assertRaises(FieldMapError):
            g.field_for("1040sf", 2024, 1, "1a")
        self.assertEqual(g.field_for("1040sf", 2024, 1, "1a", allow_unreviewed=True),
                         "topmostSubform[0].Page1[0].f1_06[0]")
        with self.assertRaises(FieldMapError):
            g.field_for("1040sf", 2024, 1, "99", allow_unreviewed=True)


class Caption2024Tests(unittest.TestCase):
    def test_2024_caption_table_and_2025_lines_refused(self):
        from taxora.form1040_print_2024 import render_lines, UnknownLineError
        rows = render_lines({"1a": "50000.00", "11": "50000.00", "12": "14600.00",
                             "13": "0.00", "14": "14600.00", "27": "0.00"})
        self.assertEqual([r.line for r in rows], ["1a", "11", "12", "13", "14", "27"])
        self.assertIn("2024 estimated tax payments", dict(
            (line, caption) for line, caption in __import__("taxora.form1040_print_2024",
                                                            fromlist=["LINE_CAPTIONS"]).LINE_CAPTIONS)["26"])
        for line in ("11b", "12e", "13a", "13b", "27a", "30"):
            with self.assertRaises(UnknownLineError):
                render_lines({line: "1.00"})

    def test_2024_reconciliations(self):
        from taxora.form1040_print_2024 import render_lines, MissingAmountError
        bad = values_2024()
        bad["14"] = "1.00"
        with self.assertRaises(MissingAmountError):
            render_lines(bad)
        bad2 = values_2024()
        bad2["34"] = "100.00"
        bad2["33"] = "60000.00"
        bad2["24"] = "0.00"
        bad2["35a"] = "60.00"
        bad2["36"] = "60.00"
        with self.assertRaises(MissingAmountError):
            render_lines(bad2)

    def test_2024_required_attachments(self):
        from taxora.form1040_print_2024 import required_attachments, UnknownAttachmentError
        self.assertEqual(required_attachments(values_2024()), ["Schedule 1"])
        self.assertEqual(required_attachments(values_2024(), extra=["Schedule 2"]),
                         ["Schedule 1", "Schedule 2"])
        with self.assertRaises(UnknownAttachmentError):
            required_attachments(values_2024(), extra=["Schedule 1-A"])

    def test_2024_sequence_ordering_and_2025_unchanged(self):
        from taxora.print_set import order_forms
        self.assertEqual(order_forms("1040", ["1040s2", "1040s1", "1040s3"], year=2024),
                         ["1040", "1040s1", "1040s2", "1040s3"])
        self.assertEqual(order_forms("1040", ["1040s2", "1040s1"]),
                         ["1040", "1040s1", "1040s2"])
        with self.assertRaises(Exception):
            order_forms("1040", ["1040s1"], year=2023)


@unittest.skipUnless((REFS / "f1040--2024.pdf").is_file() and (REFS / "f1040s1--2024.pdf").is_file(),
                     "needs the pinned 2024 IRS templates")
class Pdf2024Tests(unittest.TestCase):
    def test_2024_pdf_set_fills_fields_and_refuses_2025_attachment(self):
        from pypdf import PdfReader
        from taxora.form1040_pdf import build_1040_pdf, required_from_1040
        from taxora.print_set import PrintSetError
        values = values_2024()
        self.assertEqual(required_from_1040(values, year=2024), ["1040s1"])
        pdf, manifest = build_1040_pdf(
            values, REFS,
            schedules={"Schedule 1": {"1": Decimal("1000.00")}},
            year=2024,
        )
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual(manifest["year"], 2024)
        self.assertEqual([f["form"] for f in manifest["forms"]], ["1040", "1040s1"])
        self.assertEqual(manifest["required_forms"], ["1040s1"])
        reader = PdfReader(BytesIO(pdf))
        self.assertIn("50000.00", reader.pages[0].extract_text())
        self.assertIn("1000.00", reader.pages[2].extract_text())
        with self.assertRaises(PrintSetError) as caught:
            build_1040_pdf(values, REFS, schedules={"Schedule 1-A": {"1": "1.00"}}, year=2024)
        self.assertIn("Schedule 1-A", str(caught.exception))
        with self.assertRaises(Exception):
            build_1040_pdf({**values, "11b": "1.00"}, REFS, year=2024)


if __name__ == "__main__":
    unittest.main()
