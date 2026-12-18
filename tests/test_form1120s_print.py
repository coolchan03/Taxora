import unittest
import contextlib
import io
import json
import tempfile
from pathlib import Path
from taxora.__main__ import main
from tests.test_form1120s_chain import BASE as CHAIN_BASE

from taxora import form1120s_print as p
from tests.test_scorp_allocation import fixture as scorp_fixture, run as run_scorp


class Page1CaptionTests(unittest.TestCase):
    def test_captions_are_printed_2025_text(self):
        caps = dict(p.PAGE1_LINES)
        self.assertEqual(caps["1a"], "Gross receipts or sales")
        self.assertEqual(caps["22"], "Ordinary business income (loss). Subtract line 21 from line 6")
        self.assertEqual(caps["26"], "Amount owed. If line 24z is smaller than the total of lines 23c and 25, enter amount owed")

    def test_no_invented_keys(self):
        keys = [k for k, _ in p.PAGE1_LINES]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertNotIn("28b", keys)  # refund routing lines are not in scope


class RenderPage1Tests(unittest.TestCase):
    def test_renders_caption_and_value(self):
        text = p.render_page1({"22": "1234.5"}, tax_year=2025, entity_name="Synthetic Co", ein="00-0000000", fileable=True)
        self.assertIn("Ordinary business income (loss). Subtract line 21 from line 6", text)
        self.assertIn("1234.50", text)
        self.assertIn("MISSING", text)
        self.assertIn("incomplete", text)

    def test_draft_banner_when_not_fileable(self):
        text = p.render_page1({}, tax_year=2025, entity_name="Synthetic Co", ein="00-0000000", fileable=False)
        self.assertTrue(text.startswith("DRAFT"))

    def test_unknown_line_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_page1({"99": "1"}, tax_year=2025, entity_name="X", ein="00-0000000", fileable=True)

    def test_chain_bridge_recomputes_and_renders_page1_draft(self):
        text = p.render_chain_page1(CHAIN_BASE, entity_name="Synthetic S Corp", ein="00-0000000",
                                    attachments=["Schedule D (Form 1120-S)"])
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("23a  Excess net passive income", text)
        self.assertIn("23b  Tax from Schedule D (Form 1120-S)", text)
        self.assertIn("132500.00", text)
        self.assertIn("Schedule D (Form 1120-S)", text)

    def test_chain_bridge_includes_passive_and_builtin_gains_tax(self):
        inputs = {**CHAIN_BASE,
                  "excess_net_passive_inputs": {
                      "accumulated_e_and_p_at_year_end": True, "gross_receipts": "1000000",
                      "passive_investment_income": "400000", "directly_connected_deductions": "40000",
                      "taxable_income": "120000"},
                  "schedule_d_builtin_gains_inputs": {
                      "line16": "100000", "line17": "80000", "schedule_b_line8": "90000",
                      "line19": "0", "line22": "0"}}
        text = p.render_chain_page1(inputs, entity_name="Synthetic S Corp", ein="00-0000000")
        self.assertIn("25200.00", text)
        self.assertIn("16800.00", text)
        self.assertIn("42000.00", text)

    def test_chain_page1_cli_preview(self):
        data = {"mode": "page1", "inputs": CHAIN_BASE, "tax_year": 2025,
                "entity_name": "Synthetic S Corp", "ein": "00-0000000"}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "1120s-page1.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = main(["--form1120s-print", str(path)])
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertIn("Form 1120-S (2025 instructions applied)", stdout.getvalue())
        self.assertIn("Ordinary business income (loss)", stdout.getvalue())
        self.assertNotIn("MISSING", stdout.getvalue())

    def test_missing_caption_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_page1({"22": "1"}, tax_year=2025, entity_name="X", ein="00-0000000",
                           fileable=True, captions={"1a": "Gross receipts or sales"})


class K1PrintTests(unittest.TestCase):
    def test_k1_values_refused_with_empty_caption_table(self):
        with self.assertRaises(p.PrintError):
            p.render_k1({"1": "100"}, shareholder="Synthetic Holder", tax_year=2025,
                        entity_name="X", ein="00-0000000", captions={})

    def test_k1_renders_with_verified_printed_captions(self):
        text = p.render_k1({"1": "100"}, shareholder="Synthetic Holder", tax_year=2025,
                           entity_name="X", ein="00-0000000")
        self.assertIn("Ordinary business income (loss)", text)
        self.assertIn("100.00", text)

    def test_k1_verified_table_covers_boxes_1_to_13_and_codes_15_16(self):
        keys = [k for k, _ in p.K1_LINES]
        self.assertEqual(keys[:16], ["1", "2", "3", "4", "5a", "5b", "6", "7", "8a", "8b", "8c",
                                     "9", "10", "11", "12", "13"])
        self.assertEqual(len(keys), 61)

    def test_k1_box17_codes_have_printed_captions(self):
        caps = dict(p.K1_LINES)
        self.assertEqual(caps["17A"], "Investment income")
        self.assertEqual(caps["17V"], "Section 199A information")
        self.assertEqual(caps["17BA"], "Domestic research or experimental expenditures")
        self.assertEqual(caps["17ZZ"], "Other")

    def test_k1_box17_codes_exclude_reserved_letters(self):
        keys = [k for k, _ in p.K1_LINES if k.startswith("17")]
        for reserved in ("17S", "17T", "17W", "17X", "17Y", "17Z", "17AD", "17AE", "17AF", "17AG",
                         "17AH", "17AI", "17AK", "17AL", "17AM", "17AO", "17AQ", "17AR", "17AX",
                         "17AY", "17AZ", "17BB", "17BC", "17BD"):
            self.assertNotIn(reserved, keys)
        self.assertEqual(len(keys), 33)

    def test_k1_box17_code_renders_with_amount(self):
        text = p.render_k1({"17ZZ": "7.5"}, shareholder="S", tax_year=2025,
                           entity_name="X", ein="00-0000000")
        self.assertIn("Other", text)
        self.assertIn("7.50", text)

    def test_k1_box15_and_16_code_rows_render_with_printed_captions(self):
        text = p.render_k1({"15A": "10", "16E": "2"}, shareholder="S", tax_year=2025,
                           entity_name="X", ein="00-0000000")
        self.assertIn("Post-1986 depreciation adjustment", text)
        self.assertIn("Repayment of loans from shareholders", text)
        self.assertIn("10.00", text)

    def test_k1_box15_and_16_codes_are_exactly_a_to_f(self):
        keys = [k for k, _ in p.K1_LINES]
        self.assertEqual([k for k in keys if k.startswith("15")], [f"15{c}" for c in "ABCDEF"])
        self.assertEqual([k for k in keys if k.startswith("16")], [f"16{c}" for c in "ABCDEF"])

    def test_k1_code_or_checkbox_box_refused(self):
        # Boxes 14 through 19 need codes, checkboxes or statements; not built, so refused.
        with self.assertRaises(p.PrintError):
            p.render_k1({"15": "5"}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000")

    def test_k1_missing_caption_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_k1({"2": "5"}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000",
                        captions={"1": "Ordinary business income (loss)"})

    def test_allocated_k1_renders_reviewed_owner_candidates_and_diagnostics(self):
        result = run_scorp()
        text = p.render_allocated_k1(result, "A", shareholder="Synthetic Owner A", tax_year=2025,
                                     entity_name="Synthetic S Corp", ein="00-0000000")
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("Ordinary business income (loss)", text)
        self.assertIn("108600.00", text)
        self.assertIn("SCORP.UNHANDLED_ITEMS", text)
        self.assertIn("RETURN_INCOMPLETE", text)
        self.assertNotIn("16d  Distributions", text)  # amount 16d uses captioned box 16D
        self.assertIn("16D  Distributions", text)

    def test_allocated_k1_refuses_missing_owner_and_year_mismatch(self):
        result = run_scorp()
        with self.assertRaisesRegex(p.PrintError, "shareholder is absent"):
            p.render_allocated_k1(result, "missing", shareholder="X", tax_year=2025,
                                  entity_name="X", ein="00-0000000")
        with self.assertRaisesRegex(p.PrintError, "matching reviewed"):
            p.render_allocated_k1(result, "A", shareholder="X", tax_year=2024,
                                  entity_name="X", ein="00-0000000")

    def test_allocated_k1_cli_prints_owner_preview(self):
        result = run_scorp()
        data = {"mode": "allocated-k1", "allocation": result, "owner_id": "A",
                "shareholder": "Synthetic Owner A", "tax_year": 2025,
                "entity_name": "Synthetic S Corp", "ein": "00-0000000"}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "allocated-k1.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = main(["--form1120s-print", str(path)])
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertIn("108600.00", stdout.getvalue())
        self.assertIn("Schedule K-1 (Form 1120-S)", stdout.getvalue())


class ScheduleKPrintTests(unittest.TestCase):
    def test_schedule_k_computes_line3c_and_line18_with_printed_captions(self):
        items = {k: "0" for k in ("1", "2", "3a", "3b", "4", "5a", "6", "7", "8a", "9", "10",
                                  "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        items.update({"1": "100000", "3a": "500", "3b": "100", "4": "500",
                      "5a": "200", "8a": "1000", "11": "3000", "12a": "700", "16f": "50"})
        text = p.render_schedule_k_1120s(items, tax_year=2025, entity_name="Synthetic S Corp", ein="00-0000000")
        self.assertIn("3c  Other net rental income (loss)", text)
        self.assertIn("400.00", text)
        self.assertIn("98350.00", text.replace(",", ""))

    def test_schedule_k_keeps_uncomputed_lines_missing(self):
        items = {k: "0" for k in ("1", "2", "3a", "3b", "4", "5a", "6", "7", "8a", "9", "10",
                                  "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        text = p.render_schedule_k_1120s(items, tax_year=2025, entity_name="X", ein="00-0000000")
        self.assertIn("5b  Qualified dividends", text)
        self.assertIn("MISSING", text)
        self.assertIn("schedule is incomplete", text)

    def test_schedule_k_cli_prints_review_preview(self):
        items = {k: "0" for k in ("1", "2", "3a", "3b", "4", "5a", "6", "7", "8a", "9", "10",
                                  "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        items.update({"1": "100", "3a": "20", "3b": "5"})
        data = {"mode": "schedule-k", "items": items, "tax_year": 2025,
                "entity_name": "Synthetic S Corp", "ein": "00-0000000"}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "schedule-k.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = main(["--form1120s-print", str(path)])
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertIn("Schedule K (Form 1120-S)", stdout.getvalue())
        self.assertIn("15.00", stdout.getvalue())
        self.assertIn("115.00", stdout.getvalue())
        self.assertIn("schedule is incomplete", stdout.getvalue())


class ScheduleM1PrintTests(unittest.TestCase):
    def test_schedule_m1_prints_detail_and_computed_totals(self):
        inputs = {
            "net_income_per_books": "100", "income_k_not_books": "10",
            "income_books_not_k": "4",
            "deductions_k_not_books": "20", "depreciation_books_not_k": "7",
            "travel_entertainment_books_not_k": "2",
        }
        text = p.render_schedule_m1_1120s(inputs, tax_year=2025, entity_name="X", ein="00-0000000")
        self.assertIn("3a  Expenses recorded on books not included on Schedule K: Depreciation", text)
        self.assertIn("3b  Expenses recorded on books not included on Schedule K: Travel", text)
        self.assertIn("119.00", text)
        self.assertIn("24.00", text)
        self.assertIn("95.00", text)

    def test_schedule_m1_print_refuses_aggregate_only_line3(self):
        inputs = {"net_income_per_books": "10", "income_k_not_books": "0",
                  "guaranteed_payments": "0", "expenses_books_not_k": "3",
                  "income_books_not_k": "0", "deductions_k_not_books": "0"}
        with self.assertRaisesRegex(p.PrintError, "separate reviewed line 3a and 3b"):
            p.render_schedule_m1_1120s(inputs, tax_year=2025, entity_name="X", ein="00-0000000")


class ScheduleM2PrintTests(unittest.TestCase):
    def test_schedule_m2_prints_all_four_columns_and_worked_totals(self):
        zero = {"1": "0", "2": "0", "3": "0", "4": "0", "5": "0", "7": "0"}
        accounts = {
            "a": {"1": "0", "2": "10000", "3": "20000", "4": "0", "5": "36000", "7": "0"},
            "b": zero,
            "c": zero,
            "d": {"1": "0", "2": "0", "3": "5000", "4": "0", "5": "0", "7": "5000"},
        }
        text = p.render_schedule_m2_1120s(accounts, tax_year=2025, entity_name="X", ein="00-0000000")
        self.assertIn("Schedule M-2 (Form 1120-S)", text)
        self.assertIn("-6000.00", text)
        self.assertIn("Accumulated adjustments account", text)
        self.assertIn("Other adjustments account", text)

    def test_schedule_m2_requires_all_four_columns(self):
        zero = {"1": "0", "2": "0", "3": "0", "4": "0", "5": "0", "7": "0"}
        accounts = {"a": zero, "b": zero, "c": zero}
        with self.assertRaisesRegex(ValueError, r"column \(d\)"):
            p.render_schedule_m2_1120s(accounts, tax_year=2025, entity_name="X", ein="00-0000000")

    def test_schedule_m2_cli_prints_four_column_preview(self):
        zero = {"1": "0", "2": "0", "3": "0", "4": "0", "5": "0", "7": "0"}
        data = {"mode": "schedule-m2", "accounts": {"a": zero, "b": zero, "c": zero, "d": zero},
                "tax_year": 2025, "entity_name": "X", "ein": "00-0000000"}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "schedule-m2.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = main(["--form1120s-print", str(path)])
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertIn("(a) Accumulated adjustments account", stdout.getvalue())
        self.assertIn("(d) Other adjustments account", stdout.getvalue())


class K1CheckboxTests(unittest.TestCase):
    def test_checkbox_captions_are_printed_2025_text(self):
        self.assertEqual(dict(p.K1_CHECKBOXES)["14"], "Schedule K-3 is attached if checked")
        self.assertEqual(dict(p.K1_CHECKBOXES)["18"], "More than one activity for at-risk purposes*")
        self.assertEqual(dict(p.K1_CHECKBOXES)["19"], "More than one activity for passive activity purposes*")

    def test_checkbox_states_render_x_or_blank(self):
        text = p.render_k1({}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000",
                           checkboxes={"14": True, "18": False, "19": None})
        self.assertIn("[X]", text)
        self.assertIn("[ ]", text)
        self.assertIn("MISSING", text)
        self.assertIn("* See attached statement", text)

    def test_unknown_checkbox_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_k1({}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000",
                        checkboxes={"20": True})

    def test_non_bool_checkbox_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_k1({}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000",
                        checkboxes={"14": "yes"})

    def test_box14_amount_still_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_k1({"14": "5"}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000")

    def test_no_checkbox_block_when_not_supplied(self):
        text = p.render_k1({"1": "1"}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000")
        self.assertNotIn("[X]", text)
        self.assertNotIn("* See attached", text)


class AttachmentTests(unittest.TestCase):
    def test_attachments_listed(self):
        text = p.render_page1({}, tax_year=2025, entity_name="X", ein="00-0000000", fileable=True,
                              attachments=["Form 1125-A", "Schedule K-1 (one per shareholder)"])
        self.assertIn("Attachments", text)
        self.assertIn("Form 1125-A", text)
        self.assertIn("Schedule K-1 (one per shareholder)", text)

    def test_blank_attachment_refused(self):
        with self.assertRaises(p.PrintError):
            p.render_page1({}, tax_year=2025, entity_name="X", ein="00-0000000", fileable=True, attachments=[""])


if __name__ == "__main__":
    unittest.main()
