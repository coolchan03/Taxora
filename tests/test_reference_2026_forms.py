"""Unverified 2026 reference copies of Forms 8867, 5472, 8858 and 8938 for tax year 2025."""
import copy
import hashlib
import json
import shutil
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from taxora import field_map_generated as maps
from taxora import form_screens
from taxora.field_map import FieldMapError
from taxora.print_set import PrintSetError, build_print_set, order_forms
from taxora.reference_2026_forms import (
    MAPS_DIR,
    ReferenceFormError,
    reference_map,
    resolve_reference_pdf,
)
from taxora.unsupported_forms import HEADER_WARNING, REFERENCE_SHA256, UNVERIFIED_2025

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "references" / "federal" / "irs" / "2025"
FORMS = ("8867", "5472", "8858", "8938")


def _reference_pdf(form):
    for path in (TEMPLATES / f"f{form}.pdf", TEMPLATES / f"f{form}--2025.pdf",
                 ROOT / "references" / "federal" / "irs" / "2026-reference" / f"f{form}.pdf"):
        if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == REFERENCE_SHA256[form]:
            return path
    return None


def _text(pdf_bytes):
    return "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(pdf_bytes)).pages)


class ReferenceMapTests(unittest.TestCase):
    def test_four_maps_are_unverified_2026_reference_copies(self):
        for form in FORMS:
            data = reference_map(form)
            self.assertEqual(data["sha256"], REFERENCE_SHA256[form])
            self.assertEqual(data["reference_revision"], 2026)
            self.assertIs(data["usable_for_2025"], False)
            self.assertEqual(data["review"]["status"], "geometry_only")
            self.assertIn(HEADER_WARNING, data["review"]["note"])
            self.assertTrue(data["mapped"])
            self.assertTrue((MAPS_DIR / f"{form}-2025.json").is_file())

    def test_reference_maps_are_separate_from_verified_2025_maps(self):
        for form in FORMS:
            self.assertFalse((ROOT / "data" / "pdf_field_maps" / f"{form}-2025.json").exists())
            self.assertNotIn(form, form_screens.available_forms())
            with self.assertRaises(FieldMapError):
                maps.field_for(form, 2025, 1, "cb1")
            self.assertTrue(maps.field_for(form, 2025, 1, "cb1", allow_unreviewed=True))

    def test_reference_map_sha_matches_pdf_pin(self):
        for form in FORMS:
            self.assertEqual(maps.pdf_sha256(form, 2025), REFERENCE_SHA256[form])

    def test_unknown_or_verified_form_is_not_a_reference(self):
        with self.assertRaises(ReferenceFormError):
            reference_map("1040")
        with self.assertRaises(ReferenceFormError):
            reference_map("8867", 2026)


class ReferenceResolutionTests(unittest.TestCase):
    def test_order_uses_printed_sequence_and_5472_is_unnumbered(self):
        self.assertEqual(order_forms("1040", ["5472", "8938", "8858", "8867"]),
                         ["1040", "8867", "8858", "8938", "5472"])

    def test_pinned_reference_pdf_resolves_from_a_2025_template_folder(self):
        pdf = _reference_pdf("8867")
        if pdf is None:
            self.skipTest("pinned 2026 reference PDFs are absent")
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "f8867--2025.pdf"
            shutil.copyfile(pdf, target)
            self.assertEqual(resolve_reference_pdf("8867", tmp), target)

    def test_a_different_file_with_a_2025_name_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "f8867--2025.pdf").write_bytes(b"not the pinned reference")
            with self.assertRaises(ReferenceFormError) as ctx:
                resolve_reference_pdf("8867", tmp)
            self.assertIn("SHA-256", str(ctx.exception))

    def test_missing_reference_pdf_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ReferenceFormError) as ctx:
                resolve_reference_pdf("5472", tmp)
            self.assertIn("f5472.pdf", str(ctx.exception))

    def test_unknown_unverified_form_is_refused(self):
        with self.assertRaises(PrintSetError):
            build_print_set("1040", {"1040": {(1, "1a"): "50000.00"}}, TEMPLATES,
                            unverified=[{"form": "9999"}])


class ReferencePrintSetTests(unittest.TestCase):
    def setUp(self):
        if not (TEMPLATES / "f1040--2025.pdf").is_file():
            self.skipTest("pinned 2025 templates absent from references/federal/irs/2025")
        if any(_reference_pdf(form) is None for form in FORMS):
            self.skipTest("pinned 2026 reference PDFs are absent")

    @staticmethod
    def _one_value(form):
        data = reference_map(form)
        key = next(k for k in data["mapped"] if k.startswith("p1:cb") or k.startswith("p1:w"))
        page, line = key.split(":")
        return {(int(page[1:]), line): ("X" if ":cb" in key else "reference")}

    def test_all_four_print_from_reference_copies_with_one_warning_cover(self):
        values = {"1040": {(1, "1a"): "50000.00"}}
        for form in FORMS:
            values[form] = self._one_value(form)
        pdf, manifest = build_print_set("1040", values, TEMPLATES)
        self.assertEqual(manifest["unverified_forms"], sorted(FORMS))
        self.assertEqual(manifest["reference_2026_forms"], sorted(FORMS))
        self.assertEqual(manifest["warning"], HEADER_WARNING)
        self.assertEqual(manifest["forms"][0]["form"], "1040")
        self.assertEqual(manifest["forms"][0]["first_page"], 2)
        by_form = {entry["form"]: entry for entry in manifest["forms"]}
        for form in FORMS:
            entry = by_form[form]
            self.assertEqual(entry["template_year"], 2026)
            self.assertEqual(entry["reference_revision"], 2026)
            self.assertIs(entry["unverified"], True)
            self.assertEqual(entry["template_sha256"], REFERENCE_SHA256[form])
        cover_text = _text(pdf).replace("\u2019", "'")
        self.assertIn(HEADER_WARNING, cover_text)
        self.assertTrue(all(message in cover_text for message in UNVERIFIED_2025.values()))
        self.assertEqual(manifest["pages"], len(PdfReader(BytesIO(pdf)).pages))

    def test_reference_form_auto_flags_the_warning_without_an_unverified_argument(self):
        pdf, manifest = build_print_set("1040", {"1040": {(1, "1a"): "50000.00"},
                                                 "5472": self._one_value("5472")}, TEMPLATES)
        self.assertEqual(manifest["unverified_forms"], ["5472"])
        self.assertEqual(manifest["reference_2026_forms"], ["5472"])
        self.assertEqual(manifest["forms"][0]["first_page"], 2)
        self.assertIn(HEADER_WARNING, _text(pdf))

    def test_reference_file_hash_mismatch_refuses_the_print_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copyfile(TEMPLATES / "f1040--2025.pdf", Path(tmp) / "f1040--2025.pdf")
            (Path(tmp) / "f8867.pdf").write_bytes(b"wrong bytes")
            with self.assertRaises(PrintSetError) as ctx:
                build_print_set("1040", {"1040": {(1, "1a"): "50000.00"},
                                         "8867": self._one_value("8867")}, tmp)
            self.assertIn("8867", str(ctx.exception))
            self.assertIn("SHA-256", str(ctx.exception))

    def test_reference_form_without_a_map_line_is_refused(self):
        with self.assertRaises(PrintSetError):
            build_print_set("1040", {"1040": {(1, "1a"): "50000.00"},
                                     "8858": {(1, "99z"): "x"}}, TEMPLATES)


if __name__ == "__main__":
    unittest.main()
