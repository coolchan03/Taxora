"""Mapped 2025 Form 1065 official-PDF set: full return, K-1s, attachments and order."""
import copy
import io
import re
import unittest

from pypdf import PdfReader

from taxora.field_map_generated import pdf_sha256
from taxora.form1065_pdf import (SET_FORMS, build_1065_pdf, default_template_dir,
                                 form_values, required_from_inputs)
from taxora.form1065_return import build
from taxora.print_set import PrintSetError
from tests.test_form1065_return import k1_parts, return_input

TEMPLATES = default_template_dir()


def pages_text(pdf):
    return [re.sub(r"\s+", " ", page.extract_text() or "") for page in PdfReader(io.BytesIO(pdf)).pages]


def q_with_parts():
    q = return_input()
    q["k1_parts"] = k1_parts()
    return q


class RequiredFromInputs(unittest.TestCase):
    def test_k1s_always_required(self):
        self.assertEqual(required_from_inputs({}, {}), {"1065sk1"})

    def test_derived_attachments(self):
        q = {"form8825": {}, "schedule_d": {},
             "depreciation": {"form4562_required": True, "form4562": {}},
             "page1": {"form4797_inputs": {}}}
        self.assertEqual(required_from_inputs(q, {}),
                         {"1065sk1", "8825", "1065sd", "4562", "4797"})
        q["depreciation"] = {"form4562_required": False}
        q["page1"] = {"form4797_inputs": None}
        self.assertEqual(required_from_inputs(q, {}), {"1065sk1", "8825", "1065sd"})

    def test_mapped_form_keys(self):
        self.assertEqual(set(SET_FORMS), {"1065sk1", "1065sd", "4562", "4797", "8825"})


@unittest.skipUnless(TEMPLATES, "needs pinned 2025 Form 1065 and K-1 templates")
class BuildSet(unittest.TestCase):
    def test_full_set_pages_k1s_and_readback(self):
        q = q_with_parts()
        result, pdf, manifest = build_1065_pdf(q, TEMPLATES)
        self.assertTrue(pdf.startswith(b"%PDF"))
        entries = manifest["forms"]
        self.assertEqual([e["form"] for e in entries], ["1065", "1065sk1", "1065sk1"])
        self.assertEqual([e["instance"] for e in entries if e["form"] == "1065sk1"], [1, 2])
        self.assertEqual(manifest["required_forms"], ["1065sk1"])
        self.assertEqual(entries[0]["first_page"], 1)
        self.assertEqual(entries[0]["last_page"], 6)
        self.assertEqual(entries[-1]["last_page"], 8)
        self.assertEqual(manifest["pages"], 9)
        self.assertEqual(entries[0]["template_sha256"], pdf_sha256("1065", 2025))
        self.assertEqual(entries[1]["template_sha256"], pdf_sha256("1065sk1", 2025))
        self.assertEqual(len(entries), len(result["forms"]["k1s"]) + 1)
        pages = pages_text(pdf)
        self.assertIn("DRAFT - NOT FOR FILING - Example Partners LLC", pages[0])
        for value in ("150000.00", "541600", "Sam Preparer"):
            self.assertIn(value, pages[0])
        self.assertIn("Individual", pages[6])
        self.assertIn("Example Partners LLC, 1 Main St", pages[6])
        self.assertIn("000-00-0001", pages[6])
        self.assertIn("000-00-0002", pages[7])
        for page in pages[6:8]:
            self.assertIn("40000.00", page)
            self.assertIn("25500.00", page)
            self.assertIn("DRAFT", page)
        for value in ("81000.00", "101000.00", "51000.00"):
            self.assertIn(value, pages[5])
        # Flattened copies keep no interactive form fields.
        reader = PdfReader(io.BytesIO(pdf))
        self.assertFalse(any(page.get("/Annots") and any(a.get_object().get("/FT") for a in page["/Annots"])
                             for page in reader.pages))
        # Statement pages follow the mapped pages and are listed in the manifest.
        self.assertIn("Form 1065, page 1, line 21 - Other deductions", manifest["statement_titles"])
        self.assertEqual(len(pages), manifest["pages"])
        self.assertTrue(any("Form 1065, page 1, line 21 - Other deductions" in p for p in pages[8:]))
        self.assertIn("Other deductions", pages[-1])

    def test_check_boxes_are_carried_into_the_map(self):
        values = form_values(build(q_with_parts()), q_with_parts())
        self.assertTrue(any(line.startswith("cb") for page, line in values["1065"] if page == 1))
        self.assertTrue(any(line.startswith("cb") for page, line in values["1065"] if page == 2))
        self.assertTrue(all(text == "X" for (page, line), text in values["1065"].items()
                            if line.startswith("cb")))

    def test_attachments_follow_sequence_and_required(self):
        q = q_with_parts()
        result, pdf, manifest = build_1065_pdf(
            q, TEMPLATES,
            attachments={"4562": {(1, "17"): "11463.00"}, "4797": {(1, "17"): "5179.00"}},
            required_attachments=["4562"], copy="government")
        self.assertEqual([e["form"] for e in manifest["forms"]],
                         ["1065", "4797", "4562", "1065sk1", "1065sk1"])
        self.assertEqual(manifest["required_forms"], ["1065sk1", "4562"])
        self.assertEqual(manifest["copy"], "government")
        self.assertEqual(manifest["forms"][1]["template_sha256"], pdf_sha256("4797", 2025))
        self.assertEqual(manifest["forms"][2]["template_sha256"], pdf_sha256("4562", 2025))
        pages = pages_text(pdf)
        # Form 1065 pages 1-6, Form 4797 pages 7-8 (line 17 on its page 1), then Form 4562 from page 9.
        self.assertIn("5179.00", pages[6])
        self.assertIn("11463.00", pages[8])

    def test_missing_or_empty_required_attachment_refused(self):
        q = q_with_parts()
        with self.assertRaises(PrintSetError) as caught:
            build_1065_pdf(q, TEMPLATES, required_attachments=["4562"])
        self.assertIn("4562", str(caught.exception))
        with self.assertRaises(PrintSetError) as caught:
            build_1065_pdf(q, TEMPLATES, attachments={"4562": {}}, required_attachments=["4562"])
        self.assertIn("4562", str(caught.exception))

    def test_primary_or_unknown_attachment_refused(self):
        q = q_with_parts()
        with self.assertRaises(PrintSetError):
            build_1065_pdf(q, TEMPLATES, attachments={"1065": {(1, "1a"): "1.00"}})
        with self.assertRaises(PrintSetError):
            build_1065_pdf(q, TEMPLATES, attachments={"1040": {(1, "1a"): "1.00"}})
        with self.assertRaises(PrintSetError):
            build_1065_pdf(q, TEMPLATES, required_attachments=["no_such_form"])

    def test_unmapped_schedule_b_attachments_are_flagged(self):
        q = q_with_parts()
        q["schedule_b"]["answers"].update({"2b": True, "33": True, "33_schedule_b2_total": 2})
        del q["schedule_b"]["partnership_representative"]
        q["schedule_b1"] = {"entities": [], "individuals_or_estates": [
            {"name": "A", "owner_type": "individual", "identifying_number": None,
             "country_of_citizenship": "United States", "max_percent": "50"}]}
        q["schedule_b2"] = {"partners": [{"name": "A", "tin": "000-00-0001", "type": "I"},
                                         {"name": "B", "tin": "000-00-0002", "type": "I"}],
                            "s_corporation_shareholders": {}, "return_filed_on": "2026-03-16"}
        result, pdf, manifest = build_1065_pdf(q, TEMPLATES)
        self.assertEqual(manifest["unprinted_attachments"], ["schedule_b1", "schedule_b2"])
        self.assertNotIn("schedule_b1", [e["form"] for e in manifest["forms"]])

    def test_item_h_other_method_text_is_printed_on_page_1(self):
        # Printed page 1 item H: (3) Other (specify): ____  (map key p1:w17, widget f1_17[0]).
        q = q_with_parts()
        q["header"]["H"] = "3"
        q["header"]["H_other"] = "Hybrid cash method"
        values = form_values(build(q), q)
        self.assertEqual(values["1065"][(1, "w17")], "Hybrid cash method")
        self.assertEqual(values["1065"][(1, "cb8")], "X")  # item H box (3)
        _, pdf, _ = build_1065_pdf(q, TEMPLATES)
        self.assertIn("Hybrid cash method", pages_text(pdf)[0])

    def test_whole_dollars_prints_whole_amounts(self):
        q = q_with_parts()
        q["whole_dollars"] = True
        result, pdf, manifest = build_1065_pdf(q, TEMPLATES)
        pages = pages_text(pdf)
        self.assertIn("150000", pages[0])
        self.assertNotIn("150000.00", pages[0])
        for page in pages[6:8]:
            self.assertIn("40000", page)
            self.assertNotIn("40000.00", page)

    def test_rejects_invalid_attachments_argument(self):
        with self.assertRaises(PrintSetError):
            build_1065_pdf(q_with_parts(), TEMPLATES, attachments=["4562"])
        with self.assertRaises(PrintSetError):
            build_1065_pdf(copy.deepcopy(return_input()), TEMPLATES, required_attachments="4562")


if __name__ == "__main__":
    unittest.main()
