"""Document intake: extraction, missing/ambiguous values, identity/year/duplicate flags, no-OCR refusal.

All fixtures are synthetic. Identifiers are obviously fake (900-00-000x, EIN 98-7654321).
PDFs are generated at test time from the text fixtures, so no binary files are committed.
"""
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import pymupdf

from taxora.document_intake import ReturnContext, run_intake
from taxora.document_intake.checks import duplicate_issue
from taxora.document_intake.extractor import (
    extract_document, extract_page, parse_amount, page_kinds,
)
from taxora.document_intake.llm_hook import DisabledLlmHook
from taxora.document_intake.pipeline import NO_MAPPED_LINE, target_for
from taxora.document_intake.text_source import PageText, read_pages, sha256_file

FIX = Path(__file__).resolve().parent / "fixtures" / "document_intake"
CTX = ReturnContext(tax_year=2025, taxpayer_tins=frozenset({"900000001"}),
                    payer_tins=frozenset({"987654321"}))


class FakeBackend:
    def __init__(self, text="", available=True):
        self.name = "fake"
        self._available = available
        self._text = text
        self.calls = 0

    def available(self):
        return self._available

    def recognize(self, png_bytes):
        self.calls += 1
        assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
        return self._text


def make_pdf(path, page_texts):
    doc = pymupdf.open()
    for text in page_texts:
        page = doc.new_page()
        y = 72
        for line in text.splitlines():
            page.insert_text((50, y), line, fontsize=10)
            y += 14
    doc.save(str(path))
    doc.close()
    return path


def make_blank_scan_pdf(path):
    """A page with a drawn shape and no text layer, like an unrecognized scan."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.draw_rect(pymupdf.Rect(50, 50, 300, 300), fill=(0.8, 0.8, 0.8))
    doc.save(str(path))
    doc.close()
    return path


def fixture_text(name):
    return (FIX / name).read_text(encoding="utf-8")


class ExtractionTests(unittest.TestCase):
    def test_w2_boxes_1_and_2_extracted_as_decimal_strings(self):
        page = PageText(1, fixture_text("w2_clean.txt"), "text_layer")
        cands, issues = extract_page(page, "W-2")
        by_box = {c.box: c for c in cands}
        self.assertEqual(issues, [])
        self.assertEqual(by_box["1"].value, "52310.45")
        self.assertEqual(by_box["2"].value, "6120.00")
        for c in cands:
            self.assertEqual(c.status, "needs_review")
            self.assertEqual(c.page, 1)
            self.assertEqual(c.confidence, "high")
            self.assertIn(f"Box {c.box} ", c.source_line)
            self.assertIsInstance(c.value, str)

    def test_1099_int_div_nec_fields(self):
        int_text = "Form 1099-INT Interest Income\nBox 1 Interest income 1204.18\n"
        cands, _ = extract_page(PageText(1, int_text, "text_layer"), "1099-INT")
        self.assertEqual([(c.box, c.value) for c in cands], [("1", "1204.18")])
        cands, _ = extract_page(PageText(1, fixture_text("div_clean.txt"), "text_layer"), "1099-DIV")
        self.assertEqual([(c.box, c.value) for c in cands], [("1a", "874.00")])
        cands, _ = extract_page(PageText(1, fixture_text("nec_clean.txt"), "text_layer"), "1099-NEC")
        self.assertEqual([(c.box, c.value) for c in cands], [("1", "12500.00")])

    def test_parse_amount_forms(self):
        self.assertEqual(parse_amount("52,310.45"), Decimal("52310.45"))
        self.assertEqual(parse_amount("$1,000.00"), Decimal("1000.00"))
        self.assertEqual(parse_amount("(1,234.50)"), Decimal("-1234.50"))
        self.assertEqual(parse_amount("-7.00"), Decimal("-7.00"))

    def test_page_kinds_only_supported_forms(self):
        self.assertEqual(page_kinds("Form W-2 and Form 1099-R"), ["W-2"])
        self.assertEqual(page_kinds("Form 1099-NEC then form 1099-INT"), ["1099-NEC", "1099-INT"])


class MissingAndAmbiguousTests(unittest.TestCase):
    def test_missing_box_gives_no_value(self):
        cands, issues = extract_page(PageText(1, fixture_text("int_missing_box1.txt"), "text_layer"), "1099-INT")
        self.assertEqual(cands, [])
        self.assertEqual([i.code for i in issues], ["field_missing"])
        self.assertEqual(issues[0].box, "1")

    def test_ambiguous_box_gives_no_value_but_other_box_still_reads(self):
        cands, issues = extract_page(PageText(1, fixture_text("w2_ambiguous.txt"), "text_layer"), "W-2")
        self.assertEqual([(c.box, c.value) for c in cands], [("2", "6120.00")])
        self.assertEqual([(i.code, i.box) for i in issues], [("field_ambiguous", "1")])

    def test_two_amounts_on_one_box_line_is_ambiguous(self):
        text = "Form W-2 Wage and Tax Statement\nBox 1 Wages 100.00 200.00\n"
        cands, issues = extract_page(PageText(1, text, "text_layer"), "W-2")
        self.assertEqual(cands, [])
        self.assertEqual(issues[0].code, "field_ambiguous")

    def test_amount_without_box_label_gives_no_value(self):
        text = "Form W-2 Wage and Tax Statement\nBox 1 52310.45\n"
        cands, issues = extract_page(PageText(1, text, "text_layer"), "W-2")
        self.assertEqual(cands, [])
        self.assertEqual(issues[0].code, "field_missing")

    def test_label_on_previous_line_is_medium_confidence(self):
        text = "Form W-2 Wage and Tax Statement\nWages, tips, other compensation\nBox 1 52310.45\n"
        cands, _ = extract_page(PageText(1, text, "text_layer"), "W-2")
        self.assertEqual(len(cands), 1)
        self.assertEqual(cands[0].confidence, "medium")

    def test_ocr_source_caps_confidence_at_medium(self):
        cands, _ = extract_page(PageText(1, fixture_text("w2_clean.txt"), "ocr"), "W-2")
        self.assertTrue(cands)
        self.assertTrue(all(c.confidence == "medium" for c in cands))

    def test_mixed_form_types_in_one_file_refused(self):
        pages = [PageText(1, fixture_text("w2_clean.txt"), "text_layer"),
                 PageText(2, fixture_text("nec_clean.txt"), "text_layer")]
        result = extract_document(pages)
        self.assertEqual(result.candidates, [])
        self.assertIn("multiple_form_types", [i.code for i in result.issues])


class IdentityAndDuplicateTests(unittest.TestCase):
    def _run(self, name, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = make_pdf(Path(tmp) / "doc.pdf", [fixture_text(name)])
            return run_intake(pdf, ctx=kw.pop("ctx", CTX), **kw)

    def test_clean_document_has_no_flags(self):
        report = self._run("w2_clean.txt", backends=())
        codes = {i.code for i in report.issues}
        self.assertFalse(codes & {"tax_year_mismatch", "identity_mismatch", "duplicate_document"})
        self.assertTrue(all(p.flags == () for p in report.proposals))

    def test_wrong_year_and_other_taxpayer_flagged(self):
        report = self._run("w2_wrong_year_other_taxpayer.txt", backends=())
        codes = {i.code for i in report.issues}
        self.assertIn("tax_year_mismatch", codes)
        self.assertIn("identity_mismatch", codes)
        self.assertTrue(report.proposals)
        for p in report.proposals:
            self.assertIn("tax_year_mismatch", p.flags)
            self.assertIn("identity_mismatch", p.flags)
            self.assertEqual(p.status, "needs_review")

    def test_payer_mismatch_flagged_when_payer_list_given(self):
        ctx = ReturnContext(2025, frozenset({"900000001"}), frozenset({"111111111"}))
        report = self._run("nec_clean.txt", backends=(), ctx=ctx)
        self.assertIn("payer_mismatch", {i.code for i in report.issues})

    def test_missing_tax_year_flagged(self):
        text = fixture_text("nec_clean.txt").replace("Tax Year: 2025\n", "")
        with tempfile.TemporaryDirectory() as tmp:
            pdf = make_pdf(Path(tmp) / "d.pdf", [text])
            report = run_intake(pdf, ctx=CTX, backends=())
        self.assertIn("tax_year_missing", {i.code for i in report.issues})

    def test_duplicate_hash_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = make_pdf(Path(tmp) / "d.pdf", [fixture_text("div_clean.txt")])
            digest = sha256_file(pdf)
            report = run_intake(pdf, ctx=CTX, backends=(), known_sha256=[digest])
        self.assertIn("duplicate_document", {i.code for i in report.issues})
        self.assertIn("duplicate_document", report.proposals[0].flags)

    def test_duplicate_check_direct(self):
        self.assertIsNone(duplicate_issue("ab" * 32, ["cd" * 32]))
        self.assertEqual(duplicate_issue("ab" * 32, ["ab" * 32]).code, "duplicate_document")


class OcrRefusalTests(unittest.TestCase):
    def test_no_text_layer_and_no_backend_is_refused_not_guessed(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = make_blank_scan_pdf(Path(tmp) / "scan.pdf")
            report = run_intake(pdf, ctx=CTX, backends=())
        self.assertEqual(report.candidates, [])
        self.assertEqual(report.proposals, [])
        status = report.page_status[0]
        self.assertEqual(status["source"], "refused")
        self.assertIn("OCR backend unavailable", status["refusal"])
        self.assertIn("ocr_backend_unavailable", {i.code for i in report.issues})

    def test_unavailable_backend_refuses(self):
        pages = read_pages_from_blank(backends=[FakeBackend(available=False)])
        self.assertEqual(pages[0].source, "refused")
        self.assertIn("OCR backend unavailable", pages[0].refusal)

    def test_available_backend_text_is_used_for_scanned_page(self):
        backend = FakeBackend(text=fixture_text("nec_clean.txt"))
        pages = read_pages_from_blank(backends=[backend])
        self.assertEqual(pages[0].source, "ocr")
        self.assertEqual(backend.calls, 1)

    def test_text_layer_page_never_calls_ocr(self):
        backend = FakeBackend(text="should not be used")
        with tempfile.TemporaryDirectory() as tmp:
            pdf = make_pdf(Path(tmp) / "t.pdf", [fixture_text("w2_clean.txt")])
            pages = read_pages(pdf, [backend])
        self.assertEqual(pages[0].source, "text_layer")
        self.assertEqual(backend.calls, 0)

    def test_default_backends_report_availability_without_error(self):
        from taxora.document_intake.text_source import DEFAULT_BACKENDS
        for backend in DEFAULT_BACKENDS:
            self.assertIsInstance(backend.available(), bool)


def read_pages_from_blank(backends):
    with tempfile.TemporaryDirectory() as tmp:
        pdf = make_blank_scan_pdf(Path(tmp) / "scan.pdf")
        return read_pages(pdf, backends)


class ProposalTests(unittest.TestCase):
    def test_mapped_lines_use_existing_taxora_keys(self):
        self.assertEqual(target_for("W-2", "1"), ("1040:1a", "form 1040 line 1a"))
        self.assertEqual(target_for("W-2", "2")[0], "1040:25a")
        self.assertEqual(target_for("1099-INT", "1")[0], "1040:2b")
        self.assertEqual(target_for("1099-DIV", "1a")[0], "1040:3b")
        self.assertEqual(target_for("1099-NEC", "1")[0], "1040sc:1")

    def test_unmapped_line_says_no_mapped_line_yet(self):
        self.assertEqual(target_for("W-2", "12"), (None, NO_MAPPED_LINE))

    def test_proposals_never_written_and_need_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = make_pdf(Path(tmp) / "w.pdf", [fixture_text("w2_clean.txt")])
            report = run_intake(pdf, ctx=CTX, backends=())
        self.assertFalse(report.written)
        self.assertEqual({p.target for p in report.proposals}, {"1040:1a", "1040:25a"})
        self.assertTrue(all(p.status == "needs_review" for p in report.proposals))
        self.assertEqual(report.llm_status, "disabled")
        self.assertIn("proposals", report.to_dict())

    def test_disabled_llm_hook(self):
        hook = DisabledLlmHook()
        self.assertFalse(hook.available())
        with self.assertRaises(RuntimeError):
            hook.propose("text", "W-2")


if __name__ == "__main__":
    unittest.main()
