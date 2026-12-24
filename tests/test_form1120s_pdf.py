"""Form 1120-S official-PDF set tests using the pinned templates when present."""
import copy
import io
import unittest
from pathlib import Path

from pypdf import PdfReader

from test_form1120s_return import ats5, schedule_b_no
from taxora.form1120s_pdf import (build_1120s_pdf, default_template_dir, form_values, header_values,
                                  k2k3_values, required_from_inputs, schedule_b_values)
from taxora.print_set import PrintSetError, build_return_set
from taxora.field_map_generated import pdf_sha256

TEMPLATES = default_template_dir()


class RequiredTests(unittest.TestCase):
    def test_build_return_set_refuses_missing_required_attachment(self):
        with self.assertRaises(PrintSetError):
            build_return_set("1120s", {"1120s": {(1, "22"): "1.00"}}, "/nonexistent", required=["4797"])

    def test_bad_required_type_is_refused(self):
        with self.assertRaises(PrintSetError):
            build_return_set("1120s", {"1120s": {(1, "22"): "1.00"}}, "/nonexistent", required="4797")

    def test_required_derived_from_entered_return(self):
        q = ats5()
        required = required_from_inputs(q, {"sources": {"form_4562": {"12": "0.00"}}})
        self.assertIn("4797", required)
        self.assertIn("4562", required)


class HeaderAndScheduleBKeyTests(unittest.TestCase):
    """Verified 2025 page 1 identity and Schedule B keys (no PDF template needed)."""

    def test_verified_keys_point_to_printed_widgets(self):
        from taxora import field_map_generated as maps
        prefix = "topmostSubform[0]."
        expected = [
            (1, "w5", "Page1[0].Date_Name_ReadOrder[0].f1_4[0]"), (1, "w6", "Page1[0].f1_13[0]"),
            (2, "cb1", "Page2[0].c2_1[0]"), (2, "cb2", "Page2[0].c2_1[1]"), (2, "cb3", "Page2[0].c2_1[2]"),
            (2, "w1", "Page2[0].f2_1[0]"), (2, "cb4", "Page2[0].c2_2[0]"), (2, "cb5", "Page2[0].c2_2[1]"),
            (2, "cb6", "Page2[0].c2_3[0]"), (2, "cb7", "Page2[0].c2_3[1]"), (2, "cb17", "Page2[0].c2_9[0]"),
            (2, "cb18", "Page2[0].c2_9[1]"), (2, "cb19", "Page2[0].c2_10[0]"), (2, "cb20", "Page2[0].c2_10[1]"),
            (2, "cb21", "Page2[0].c2_11[0]"), (2, "cb22", "Page2[0].c2_11[1]"), (2, "w48", "Page2[0].f2_48[0]"),
            (3, "cb1", "Page3[0].c3_1[0]"), (3, "cb2", "Page3[0].c3_1[1]"), (3, "cb6", "Page3[0].c3_3[1]"),
            (3, "cb7", "Page3[0].c3_4[0]"), (3, "cb8", "Page3[0].c3_4[1]"), (3, "cb12", "Page3[0].c3_6[1]"),
            (3, "w1", "Page3[0].f3_1[0]"), (3, "w2", "Page3[0].f3_2[0]"),
        ]
        for page, line, widget in expected:
            self.assertEqual(maps.field_for("1120s", 2025, page, line), prefix + widget, (page, line))

    def test_header_values_only_when_map_has_them(self):
        header = {"name": "Example Corp", "ein": "00-0000006"}
        self.assertEqual(header_values(header, 2025), {(1, "w5"): "Example Corp", (1, "w6"): "00-0000006"})
        self.assertEqual(header_values(header, 2024), {})
        self.assertEqual(header_values(None, 2025), {})

    def test_schedule_b_values_for_ats5(self):
        from taxora.form1120s_return import build
        self.assertEqual(
            schedule_b_values(build(ats5())["schedule_b"]),
            {(2, "cb3"): "X", (2, "w1"): "Hybrid", (2, "w2"): "Construction", (2, "w3"): "Pyrotechnics",
             (2, "cb5"): "X", (2, "cb7"): "X", (2, "cb9"): "X", (2, "cb11"): "X", (2, "cb13"): "X",
             (2, "cb15"): "X", (2, "cb18"): "X", (2, "cb20"): "X", (2, "cb22"): "X",
             (3, "cb2"): "X", (3, "cb4"): "X", (3, "cb6"): "X", (3, "cb10"): "X", (3, "cb12"): "X"})
        self.assertEqual(schedule_b_values(build(ats5())["schedule_b"], 2024), {})
        self.assertEqual(schedule_b_values(None), {})

    def rich_answers(self):
        return schedule_b_no(**{
            "1": {"other": "Hybrid"}, "2a": "Construction", "2b": "Pyrotechnics",
            "4a": [{"name": "Sub One", "ein": "00-0000111", "country": "US", "percent": "100",
                    "qsub_date": "2025-03-01"}],
            "4b": [{"name": "Partners LP", "ein": None, "entity_type": "Partnership", "country": "US",
                    "max_percent": "40.5"}],
            "5a": {"restricted": 100, "non_restricted": 900},
            "5b": {"outstanding": 100, "if_executed": 120},
            "6": True, "7": True, "8": "1234.5", "9": True,
            "10": {"a": True, "b": False, "c": False}, "12": "500", "13": True,
            "14a": True, "14b": False, "15": "0", "16": True,
        })

    def test_schedule_b_values_print_yes_no_rows_and_amounts(self):
        from taxora.form1120s_return import build
        q = copy.deepcopy(ats5())
        q["schedule_b"] = self.rich_answers()
        values = form_values(build(q), q)["1120s"]
        expected = {
            (2, "cb3"): "X", (2, "cb6"): "X", (2, "cb8"): "X", (2, "cb10"): "X", (2, "cb12"): "X",
            (2, "cb14"): "X", (2, "cb16"): "X", (2, "cb17"): "X", (2, "cb19"): "X", (2, "cb22"): "X",
            (2, "w4"): "Sub One", (2, "w5"): "00-0000111", (2, "w6"): "US", (2, "w7"): "100",
            (2, "w8"): "2025-03-01", (2, "w24"): "Partners LP", (2, "w26"): "Partnership",
            (2, "w27"): "US", (2, "w28"): "40.5", (2, "w44"): "100", (2, "w45"): "900",
            (2, "w46"): "100", (2, "w47"): "120", (2, "w48"): "1234.50",
            (3, "cb1"): "X", (3, "cb3"): "X", (3, "cb5"): "X", (3, "cb8"): "X", (3, "cb9"): "X",
            (3, "cb11"): "X", (3, "w1"): "500.00", (3, "w2"): "0.00",
        }
        for key, value in expected.items():
            self.assertEqual(values.get(key), value, key)
        self.assertNotIn((2, "w25"), values)        # blank EIN stays blank
        self.assertNotIn((3, "cb7"), values)        # 14b Yes box stays blank when 14b is No (cb8 is set).
        self.assertNotIn((3, "cb13"), values)       # reserved question 17 box stays blank
        self.assertNotIn((3, "cb15"), values)       # Schedule K K-2 box is not Schedule B output

    def test_more_than_four_rows_is_refused(self):
        from taxora.print_set import PrintSetError
        row = {"name": "Sub", "ein": None, "country": "US", "percent": "10", "qsub_date": None}
        model = {"1": "cash", "2a": "Retail", "2b": "Goods", "3": False, "4a": True,
                 "4a_rows": [dict(row) for _ in range(5)], "4b": False, "4b_rows": [],
                 "5a": False, "5b": False, "6": False, "7": False, "8": None, "9": False,
                 "10": False, "11": False, "12": False, "13": False, "14a": False, "15": False,
                 "16": False}
        with self.assertRaisesRegex(PrintSetError, "question 4a has 5 rows"):
            schedule_b_values(model)


class K2K3CheckBoxTests(unittest.TestCase):
    """Schedule K lines 14a/14b check boxes (page 3 keys cb15/cb16) from the K-2/K-3 result."""

    def test_verified_keys_point_to_printed_widgets(self):
        from taxora import field_map_generated as maps
        prefix = "topmostSubform[0].Page3[0]."
        self.assertEqual(maps.field_for("1120s", 2025, 3, "cb15"), prefix + "c3_7[2]")
        self.assertEqual(maps.field_for("1120s", 2025, 3, "cb16"), prefix + "c3_8[0]")

    def test_values_follow_the_computed_exception_result(self):
        from taxora.form1120s_return import build
        result = build(ats5())
        self.assertFalse(result["k2k3"]["file_k2_k3"])   # domestic filing exception met
        self.assertEqual(k2k3_values(result), {(3, "cb16"): "X"})
        self.assertEqual(k2k3_values(result, 2024), {})
        q = copy.deepcopy(ats5())
        q["k2k3"]["notified"]["SH1"] = False
        result = build(q)
        self.assertTrue(result["k2k3"]["file_k2_k3"])
        self.assertEqual(k2k3_values(result), {(3, "cb15"): "X"})
        q = copy.deepcopy(ats5())
        del q["k2k3"]
        result = build(q)
        self.assertIsNone(result["k2k3"])
        self.assertEqual(k2k3_values(result), {})
        self.assertEqual(k2k3_values({"k2k3": None}), {})
        self.assertEqual(k2k3_values({}), {})

    def test_form_values_carries_one_box_only(self):
        from taxora.form1120s_return import build
        q = ats5()
        values = form_values(build(q), q)["1120s"]
        self.assertEqual(values.get((3, "cb16")), "X")
        self.assertNotIn((3, "cb15"), values)
        q["k2k3"]["notified"]["SH1"] = False
        values = form_values(build(q), q)["1120s"]
        self.assertEqual(values.get((3, "cb15")), "X")
        self.assertNotIn((3, "cb16"), values)


@unittest.skipUnless(TEMPLATES, "needs pinned 2025 1120-S and K-1 templates")
class BuildTests(unittest.TestCase):
    def test_filled_pdf_page3_checks_the_k2k3_box_from_the_exception_result(self):
        try:
            import pymupdf
        except ImportError:
            self.skipTest("needs pymupdf to measure the drawn check boxes")
        # Printed page 3: line 14a box c3_7[2] (cb15) and line 14b box c3_8[0] (cb16).
        rects = {"cb15": (460.0, 578.0, 468.0, 586.0), "cb16": (460.0, 590.0, 468.0, 598.0)}

        def dark(pdf, rect, dpi=150):
            doc = pymupdf.open(stream=pdf, filetype="pdf")
            pix = doc[2].get_pixmap(dpi=dpi)
            s = dpi / 72
            x0, y0, x1, y1 = rect
            return sum(1 for y in range(int(y0 * s), int(y1 * s)) for x in range(int(x0 * s), int(x1 * s))
                       if pix.pixel(x, y)[0] < 100)

        attachment = {"4562": {(1, "17"): "11463.00"}, "4797": {(1, "17"): "5179.00"}}
        _, pdf, _ = build_1120s_pdf(ats5(), TEMPLATES, attachments=attachment)
        self.assertGreater(dark(pdf, rects["cb16"]), 2 * dark(pdf, rects["cb15"]))   # 14b checked
        q = copy.deepcopy(ats5())
        q["k2k3"]["notified"]["SH1"] = False
        _, pdf, _ = build_1120s_pdf(q, TEMPLATES, attachments=attachment)
        self.assertGreater(dark(pdf, rects["cb15"]), 2 * dark(pdf, rects["cb16"]))   # 14a checked

    def test_full_1120s_set_fills_page1_k_k1_and_orders_attachments(self):
        result, pdf, manifest = build_1120s_pdf(
            ats5(), TEMPLATES,
            attachments={"4562": {(1, "17"): "11463.00"}, "4797": {(1, "17"): "5179.00"}},
            copy="client")
        forms = [entry["form"] for entry in manifest["forms"]]
        self.assertEqual(forms, ["1120s", "4797", "4562", "1120ssk", "1120ssk", "1125a", "1125e"])
        self.assertEqual(manifest["required_forms"], ["1125a", "1125e", "4797"])
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual(manifest["forms"][0]["template_sha256"], pdf_sha256("1120s", 2025))
        self.assertTrue(all(entry["template_sha256"] == pdf_sha256("1120ssk", 2025)
                            for entry in manifest["forms"] if entry["form"] == "1120ssk"))
        reader = PdfReader(io.BytesIO(pdf))
        self.assertGreater(len(reader.pages), 5)
        # pdf_fill flattens widgets, so check the filled page 1 text with the return's values.
        page1_text = reader.pages[0].extract_text() or ""
        self.assertIn("1124560", page1_text.replace(",", "").replace(" ", ""))

    def test_missing_required_attachment_is_refused(self):
        with self.assertRaises(PrintSetError):
            build_1120s_pdf(ats5(), TEMPLATES, required_attachments=["4797"])

    def test_unknown_attachment_conflicts_with_primary(self):
        with self.assertRaises(PrintSetError):
            build_1120s_pdf(ats5(), TEMPLATES, attachments={"1120s": {(1, "22"): "1.00"}})

    def test_k1_count_matches_shareholders(self):
        result, pdf, manifest = build_1120s_pdf(
            ats5(), TEMPLATES,
            attachments={"4562": {(1, "17"): "11463.00"}, "4797": {(1, "17"): "5179.00"}})
        k1_entries = [entry for entry in manifest["forms"] if entry["form"] == "1120ssk"]
        self.assertEqual(len(k1_entries), len(result["k1s"]))
        self.assertEqual([entry["instance"] for entry in k1_entries], [1, 2])

    def test_filled_pdf_page1_carries_name_and_ein(self):
        result, pdf, manifest = build_1120s_pdf(
            ats5(), TEMPLATES,
            attachments={"4562": {(1, "17"): "11463.00"}, "4797": {(1, "17"): "5179.00"}})
        reader = PdfReader(io.BytesIO(pdf))
        page1 = reader.pages[0].extract_text() or ""
        self.assertIn("Great Atomic Pyrotechnics", page1)
        self.assertIn("00-0000006", page1)

    def test_filled_pdf_pages2_and_3_carry_schedule_b(self):
        q = copy.deepcopy(ats5())
        q["schedule_b"] = {
            "1": {"other": "Hybrid"}, "2a": "Construction", "2b": "Pyrotechnics",
            "4a": [{"name": "Sub One", "ein": "00-0000111", "country": "US", "percent": "100",
                    "qsub_date": "2025-03-01"}],
            "4b": [{"name": "Partners LP", "ein": None, "entity_type": "Partnership", "country": "US",
                    "max_percent": "40.5"}],
            "5a": {"restricted": 100, "non_restricted": 900},
            "5b": {"outstanding": 100, "if_executed": 120},
            "6": True, "7": True, "8": "1234.5", "9": True,
            "10": {"a": True, "b": False, "c": False}, "12": "500", "13": True,
            "14a": True, "14b": False, "15": "0", "16": True,
        }
        result, pdf, manifest = build_1120s_pdf(
            q, TEMPLATES,
            attachments={"4562": {(1, "17"): "11463.00"}, "4797": {(1, "17"): "5179.00"}})
        reader = PdfReader(io.BytesIO(pdf))
        page2 = reader.pages[1].extract_text() or ""
        page3 = reader.pages[2].extract_text() or ""
        for text in ("Hybrid", "Construction", "Pyrotechnics", "Sub One", "2025-03-01", "Partners LP",
                     "40.5", "1234.50"):
            self.assertIn(text, page2)
        for text in ("500.00", "0.00"):
            self.assertIn(text, page3)


class ScheduleM1M2KeyTests(unittest.TestCase):
    """Page 5 Schedule M-1/M-2 verified field keys (no PDF template needed)."""

    def test_verified_keys_point_to_printed_widgets(self):
        from taxora import field_map_generated as maps
        prefix = "topmostSubform[0].Page5[0]."
        expected = {
            ("M1.1", "SchM-1_Left[0].f5_1[0]"), ("M1.2", "SchM-1_Left[0].f5_4[0]"),
            ("M1.3", "SchM-1_Left[0].f5_9[0]"), ("M1.3a", "SchM-1_Left[0].f5_5[0]"),
            ("M1.3b", "SchM-1_Left[0].f5_7[0]"), ("M1.4", "SchM-1_Left[0].f5_10[0]"),
            ("M1.5", "SchM-1_Right[0].f5_13[0]"), ("M1.5a", "SchM-1_Right[0].f5_11[0]"),
            ("M1.6", "SchM-1_Right[0].f5_16[0]"), ("M1.6a", "SchM-1_Right[0].f5_14[0]"),
            ("M1.7", "SchM-1_Right[0].f5_17[0]"), ("M1.8", "SchM-1_Right[0].f5_18[0]"),
        }
        for line, widget in expected:
            self.assertEqual(maps.field_for("1120s", 2025, 5, line), prefix + widget)
        n = 19
        for line in range(1, 9):
            for ci, col in enumerate("abcd"):
                widget = f"Table_SchM-2[0].Line{line}[0].f5_{n + 4 * (line - 1) + ci}[0]"
                self.assertEqual(maps.field_for("1120s", 2025, 5, f"M2.{col}.{line}"), prefix + widget)

    def test_values_from_built_return(self):
        from taxora.form1120s_pdf import schedule_m1_values, schedule_m2_values
        q = ats5()
        from taxora.form1120s_return import build
        result = build(q)
        m1 = schedule_m1_values(result, q["schedule_m1"])
        self.assertEqual(m1[(5, "M1.1")], "89997.00")
        self.assertEqual(m1[(5, "M1.3")], "486.00")
        self.assertEqual(m1[(5, "M1.8")], "80032.00")
        self.assertEqual(m1[(5, "M1.3a")], "0.00")
        self.assertEqual(m1[(5, "M1.3b")], "486.00")
        # Aggregate line 3 input without printed detail rows leaves them blank.
        aggregate = dict(q["schedule_m1"])
        aggregate.pop("depreciation_books_not_k")
        aggregate.pop("travel_entertainment_books_not_k")
        aggregate["expenses_books_not_k"] = "486"
        self.assertNotIn((5, "M1.3a"), schedule_m1_values(result, aggregate))
        m2 = schedule_m2_values(result)
        self.assertEqual(m2[(5, "M2.a.1")], "30238.00")
        self.assertEqual(m2[(5, "M2.a.8")], "76597.00")
        self.assertEqual(m2[(5, "M2.d.3")], "486.00")
        self.assertEqual(m2[(5, "M2.d.8")], "486.00")
        self.assertEqual(len([k for k in m2 if k[1].startswith("M2.")]), 32)


@unittest.skipUnless(TEMPLATES, "needs pinned 2025 1120-S and K-1 templates")
class ScheduleM1M2PdfTests(unittest.TestCase):
    def test_filled_pdf_page5_carries_m1_and_m2_amounts(self):
        result, pdf, manifest = build_1120s_pdf(
            ats5(), TEMPLATES,
            attachments={"4562": {(1, "17"): "11463.00"}, "4797": {(1, "17"): "5179.00"}})
        reader = PdfReader(io.BytesIO(pdf))
        text = (reader.pages[4].extract_text() or "").replace(",", "")
        for value in ("89997.00", "93368.00", "80032.00", "30238.00", "87920.00",
                      "76597.00", "486.00"):
            self.assertIn(value, text)
        self.assertEqual(reader.pages[4].get("/Annots"), None)  # flattened, not interactive


if __name__ == "__main__":
    unittest.main()
