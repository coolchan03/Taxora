import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.print_preview import (
    WIDTH,
    PrintLine,
    PrintModel,
    print_model,
    render_preview,
    write_to_scratch,
)
from taxora.diagnostics import DiagnosticError


def _model(n: int, title: str = "Schedule X") -> PrintModel:
    return PrintModel(
        title=title,
        lines=tuple(
            PrintLine(line=str(i), caption=f"Caption number {i}", amount=Decimal(i * 100))
            for i in range(1, n + 1)
        ),
    )


class PaginationTests(unittest.TestCase):
    def test_scratch_filename_cannot_escape_scratch_directory(self):
        with self.assertRaises(DiagnosticError):
            write_to_scratch(["preview"], Path(tempfile.gettempdir()), name="..\\outside")

    def test_scratch_pages_must_be_strings(self):
        with self.assertRaises(DiagnosticError):
            write_to_scratch([b"not text"], Path(tempfile.gettempdir()))

    def test_splits_lines_into_pages_of_page_size(self):
        pages = render_preview(_model(25), page_size=10)
        self.assertEqual(len(pages), 3)

    def test_every_page_repeats_the_title_and_reads_page_x_of_y(self):
        pages = render_preview(_model(25), page_size=10)
        for number, page in enumerate(pages, start=1):
            self.assertIn("Schedule X", page)
            self.assertIn(f"Page {number} of 3", page)

    def test_no_page_holds_more_item_rows_than_page_size(self):
        pages = render_preview(_model(25), page_size=10)
        for page in pages:
            item_rows = [row for row in page.splitlines() if "Caption number" in row]
            self.assertLessEqual(len(item_rows), 10)

    def test_every_item_appears_exactly_once_across_pages(self):
        pages = render_preview(_model(25), page_size=10)
        text = "\n".join(pages)
        for i in range(1, 26):
            self.assertEqual(text.count(f"Caption number {i}\n") + text.count(f"Caption number {i} "), 1, i)

    def test_single_page_when_model_fits(self):
        pages = render_preview(_model(3), page_size=10)
        self.assertEqual(len(pages), 1)
        self.assertIn("Page 1 of 1", pages[0])

    def test_empty_model_still_produces_one_page(self):
        pages = render_preview(PrintModel(title="Empty", lines=()), page_size=10)
        self.assertEqual(len(pages), 1)
        self.assertIn("Empty", pages[0])


class AlignmentTests(unittest.TestCase):
    def test_malformed_attachment_names_are_refused(self):
        for attachments in (("",), (7,), ["Form 1040"]):
            with self.subTest(attachments=attachments), self.assertRaises(DiagnosticError):
                render_preview(PrintModel("Return", (PrintLine("1", "Caption", "1.00", attachments),)))

    def test_duplicate_attachment_names_are_refused(self):
        with self.assertRaises(DiagnosticError):
            render_preview(PrintModel("Return", (PrintLine("1", "Caption", "1.00", ("Form 1040", "Form 1040")),)))

    def test_no_row_exceeds_fixed_width(self):
        pages = render_preview(_model(12), page_size=50)
        for row in pages[0].splitlines():
            self.assertLessEqual(len(row), WIDTH)

    def test_amounts_are_right_aligned_to_the_same_column(self):
        pages = render_preview(_model(5), page_size=50)
        rows = [r for r in pages[0].splitlines() if "Caption number" in r]
        self.assertEqual(len(rows), 5)
        self.assertEqual(len({len(r) for r in rows}), 1)
        for i, row in enumerate(rows, start=1):
            self.assertEqual(row, row.rstrip())
            self.assertTrue(row.endswith(f"{i * 100:,.2f}"), row)

    def test_captions_start_at_the_same_column(self):
        pages = render_preview(_model(5), page_size=50)
        rows = [r for r in pages[0].splitlines() if "Caption number" in r]
        starts = {r.index("Caption number") for r in rows}
        self.assertEqual(len(starts), 1)

    def test_amount_is_formatted_with_grouping_and_two_decimals(self):
        model = PrintModel(
            title="T",
            lines=(PrintLine(line="1", caption="Wages", amount=Decimal("1234567.5")),),
        )
        page = render_preview(model, page_size=10)[0]
        self.assertIn("1,234,567.50", page)

    def test_long_caption_wraps_and_amount_only_on_first_row(self):
        long_caption = "word " * 40
        model = PrintModel(
            title="T",
            lines=(PrintLine(line="1", caption=long_caption.strip(), amount=Decimal("5")),),
        )
        page = render_preview(model, page_size=10)[0]
        rows = [r for r in page.splitlines() if r.strip()]
        amount_rows = [r for r in rows if "5.00" in r]
        self.assertEqual(len(amount_rows), 1)
        self.assertGreater(len([r for r in rows if "word" in r]), 1)
        for row in rows:
            self.assertLessEqual(len(row), WIDTH)

    def test_missing_amount_prints_MISSING_never_zero(self):
        model = PrintModel(
            title="T",
            lines=(PrintLine(line="1", caption="Unknown", amount=None),),
        )
        page = render_preview(model, page_size=10)[0]
        self.assertIn("MISSING", page)
        self.assertNotIn("0.00", page)

    def test_attachments_are_listed_under_their_line(self):
        model = PrintModel(
            title="T",
            lines=(
                PrintLine(line="1", caption="Other", amount=Decimal("1"), attachments=("Statement A",)),
                PrintLine(line="2", caption="Next", amount=Decimal("2")),
            ),
        )
        page = render_preview(model, page_size=10)[0]
        rows = page.splitlines()
        idx = next(i for i, r in enumerate(rows) if "Other" in r)
        self.assertIn("Statement A", rows[idx + 1])
        self.assertNotIn("Statement A", "\n".join(rows[idx + 2:]))


class RefusalTests(unittest.TestCase):
    def test_refuses_line_with_missing_caption(self):
        model = PrintModel(title="T", lines=(PrintLine(line="1", caption=None, amount=Decimal("1")),))
        with self.assertRaises(DiagnosticError) as ctx:
            render_preview(model, page_size=10)
        self.assertEqual(ctx.exception.diagnostic.form, "Print Preview")

    def test_refuses_blank_caption(self):
        model = PrintModel(title="T", lines=(PrintLine(line="1", caption="   ", amount=Decimal("1")),))
        with self.assertRaises(DiagnosticError):
            render_preview(model, page_size=10)

    def test_refuses_model_without_title(self):
        with self.assertRaises(DiagnosticError):
            render_preview(PrintModel(title="", lines=()), page_size=10)

    def test_refusal_happens_before_any_output_is_written(self):
        bad = PrintModel(title="T", lines=(PrintLine(line="1", caption="", amount=Decimal("1")),))
        calls = []
        with self.assertRaises(DiagnosticError):
            print_model(bad, sender=lambda pages: calls.append(pages))
        self.assertEqual(calls, [])


class PrintTests(unittest.TestCase):
    def test_print_sends_the_same_pages_as_preview_to_injected_sender(self):
        model = _model(25)
        received = []
        print_model(model, sender=lambda pages: received.append(pages), page_size=10)
        self.assertEqual(received, [render_preview(model, page_size=10)])

    def test_default_sender_writes_pages_to_scratch_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = print_model(_model(3), scratch_dir=Path(tmp), page_size=10)
            self.assertTrue(path.exists())
            self.assertEqual(path.parent, Path(tmp))
            text = path.read_text(encoding="utf-8")
            self.assertIn("Caption number 3", text)

    def test_write_to_scratch_returns_path_inside_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_to_scratch(["page one", "page two"], Path(tmp), name="sched_x")
            self.assertEqual(path.parent, Path(tmp))
            self.assertIn("page two", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
