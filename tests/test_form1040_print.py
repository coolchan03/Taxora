"""Printable Form 1040 (2025) model: captions, ordering, refusals, attachments. Synthetic values only."""
import unittest

from taxora import form1040_print as p
from taxora.diagnostics import DiagnosticError


class CaptionTests(unittest.TestCase):
    def test_print_caption_source_is_verified(self):
        self.assertEqual(p.FORM_SOURCE.sha256,
            "3d31c226df0d189ced80e039d01cf0f8820c1019681a0f0ca6264de277b7e982")

    def test_captions_are_the_printed_2025_text(self):
        table = dict(p.LINE_CAPTIONS)
        self.assertEqual(table["1z"], "Add lines 1a through 1h")
        self.assertEqual(table["9"], "Add lines 1z, 2b, 3b, 4b, 5b, 6b, 7a, and 8. This is your total income")
        self.assertEqual(table["24"], "Add lines 22 and 23. This is your total tax")
        self.assertEqual(table["37"], "Subtract line 33 from line 24. This is the amount you owe.")

    def test_no_duplicate_line_ids(self):
        ids = [line for line, _ in p.LINE_CAPTIONS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_caption_is_nonempty(self):
        for line, caption in p.LINE_CAPTIONS:
            self.assertTrue(caption.strip(), line)


class RenderLinesTests(unittest.TestCase):
    def test_lines_come_out_in_printed_order_with_cents(self):
        rows = p.render_lines({"24": "1234", "11a": 5000, "1z": "0.5"})
        self.assertEqual([r.line for r in rows], ["1z", "11a", "24"])
        self.assertEqual(rows[0].amount, "0.50")
        self.assertEqual(rows[1].amount, "5000.00")
        self.assertEqual(rows[2].caption, "Add lines 22 and 23. This is your total tax")

    def test_unknown_line_is_refused(self):
        with self.assertRaises(p.UnknownLineError):
            p.render_lines({"11c": "1.00"})

    def test_print_refusal_has_form_diagnostic(self):
        with self.assertRaises(DiagnosticError) as ctx:
            p.render_lines({"11c": "1.00"})
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1040")
        self.assertEqual(ctx.exception.diagnostic.line, "11c")

    def test_missing_amount_is_refused_not_zeroed(self):
        with self.assertRaises(p.MissingAmountError):
            p.render_lines({"24": None})

    def test_missing_caption_is_refused_not_invented(self):
        table = tuple(x for x in p.LINE_CAPTIONS if x[0] != "24")
        with self.assertRaises(p.MissingCaptionError):
            p.render_lines({"24": "10.00"}, captions=table)

    def test_bad_amount_string_is_refused(self):
        with self.assertRaises(ValueError):
            p.render_lines({"8": "1.234"})

    def test_line_1z_reconciles_when_all_components_are_present(self):
        values = {line: "0.00" for line in ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h")}
        values.update({"1z": "1.00"})
        with self.assertRaises(DiagnosticError) as ctx:
            p.render_lines(values)
        self.assertEqual(ctx.exception.diagnostic.line, "1z")

    def test_line_9_reconciles_when_all_components_are_present(self):
        values = {line: "0.00" for line in ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8")}
        values["9"] = "1.00"
        with self.assertRaises(DiagnosticError) as ctx:
            p.render_lines(values)
        self.assertEqual(ctx.exception.diagnostic.line, "9")

    def test_agi_and_taxable_income_lines_reconcile(self):
        values = {"9": "100.00", "10": "20.00", "11a": "80.00", "11b": "80.00",
                  "12e": "10.00", "13a": "5.00", "13b": "5.00", "14": "20.00",
                  "15": "60.00"}
        values["15"] = "61.00"
        with self.assertRaises(DiagnosticError) as ctx:
            p.render_lines(values)
        self.assertEqual(ctx.exception.diagnostic.line, "15")

    def test_tax_and_payment_lines_reconcile(self):
        values = {"16": "100.00", "17": "20.00", "18": "120.00",
                  "19": "10.00", "20": "5.00", "21": "15.00", "22": "105.00",
                  "23": "5.00", "24": "110.00", "25a": "20.00", "25b": "5.00",
                  "25c": "0.00", "25d": "25.00", "26": "10.00", "27a": "2.00",
                  "28": "3.00", "29": "0.00", "30": "0.00", "31": "0.00",
                  "32": "5.00", "33": "41.00"}
        with self.assertRaises(DiagnosticError) as ctx:
            p.render_lines(values)
        self.assertEqual(ctx.exception.diagnostic.line, "33")

    def test_settlement_lines_reconcile(self):
        values = {"24": "100.00", "33": "125.00", "34": "24.00"}
        with self.assertRaises(DiagnosticError) as ctx:
            p.render_lines(values)
        self.assertEqual(ctx.exception.diagnostic.line, "34")

    def test_refund_and_application_cannot_exceed_overpayment(self):
        values = {"24": "100.00", "33": "125.00", "34": "25.00",
                  "35a": "20.00", "36": "6.00"}
        with self.assertRaises(DiagnosticError) as ctx:
            p.render_lines(values)
        self.assertEqual(ctx.exception.diagnostic.line, "35a/36")


class AttachmentTests(unittest.TestCase):
    def test_no_nonzero_trigger_means_no_attachments(self):
        self.assertEqual(p.required_attachments({"8": "0.00", "24": "100"}), [])

    def test_line_triggers(self):
        cases = {
            "8": "Schedule 1",
            "10": "Schedule 1",
            "13b": "Schedule 1-A",
            "17": "Schedule 2",
            "23": "Schedule 2",
            "20": "Schedule 3",
            "31": "Schedule 3",
            "19": "Schedule 8812",
            "28": "Schedule 8812",
        }
        for line, form in cases.items():
            self.assertIn(form, p.required_attachments({line: "1.00"}), line)

    def test_extra_attachments_are_listed_in_printed_sequence(self):
        got = p.required_attachments({"8": "1.00"}, extra=("Form 8995", "Schedule A", "Form 8949"))
        self.assertEqual(got, ["Schedule 1", "Schedule A", "Form 8949", "Form 8995"])

    def test_unknown_attachment_is_refused(self):
        with self.assertRaises(p.UnknownAttachmentError):
            p.required_attachments({}, extra=("Schedule Z",))

    def test_form8960_is_listed_at_printed_sequence_72(self):
        # Sequence No. 72 and title read from references/federal/irs/2025/f8960--2025.pdf.
        self.assertEqual(p.ATTACHMENT_TITLES["Form 8960"][0], "72")
        self.assertEqual(p.required_attachments({}, extra=("Form 8960",)), ["Form 8960"])

    def test_catalog_titles_and_sources_match(self):
        self.assertEqual(set(p.ATTACHMENT_TITLES), set(p.ATTACHMENT_SOURCES))
        self.assertTrue(p.validate_attachment_catalog())

    def test_catalog_rejects_duplicate_sequence_or_missing_source(self):
        titles = dict(p.ATTACHMENT_TITLES)
        titles["Schedule B"] = (titles["Schedule A"][0], titles["Schedule B"][1])
        with self.assertRaises(ValueError):
            p.validate_attachment_catalog(titles, p.ATTACHMENT_SOURCES)
        sources = dict(p.ATTACHMENT_SOURCES)
        sources["Schedule B"] = ""
        with self.assertRaises(ValueError):
            p.validate_attachment_catalog(p.ATTACHMENT_TITLES, sources)

    def test_attachment_titles_are_printed_titles(self):
        self.assertEqual(p.ATTACHMENT_TITLES["Schedule 1"][1], "Additional Income and Adjustments to Income")
        self.assertEqual(p.ATTACHMENT_TITLES["Form 8949"][1], "Sales and Other Dispositions of Capital Assets")

    def test_missing_attachment_title_is_refused(self):
        with self.assertRaises(p.MissingCaptionError):
            p.required_attachments({"8": "1.00"}, titles={})


class RenderTextTests(unittest.TestCase):
    def test_text_has_lines_attachments_and_draft_banner(self):
        text = p.render({"1z": "100.00", "9": "100.00", "24": "0.00"}, extra=("Schedule B",), fileable=False)
        self.assertIn("DRAFT", text.splitlines()[0])
        self.assertIn("1z", text)
        self.assertIn("Schedule B", text)
        self.assertIn("Interest and Ordinary Dividends", text)

    def test_fileable_has_no_draft_banner(self):
        text = p.render({"24": "0.00"}, fileable=True)
        self.assertNotIn("DRAFT", text)


if __name__ == "__main__":
    unittest.main()
