"""Form 1120 official-PDF set tests using the pinned templates when present."""
import io
import unittest

from pypdf import PdfReader

from test_form1120_return import scenario1, tiny
from taxora.form1120_pdf import build_1120_pdf, default_template_dir, form_values
from taxora.form1120_return import build
from taxora.print_set import PrintSetError
from taxora.field_map_generated import pdf_sha256

TEMPLATES = default_template_dir()


class ValueTests(unittest.TestCase):
    def test_page1_and_schedule_j_values_cover_mapped_lines(self):
        result = build(scenario1())
        values = form_values(result, scenario1())
        p1 = values["1120"]
        self.assertEqual(p1[(1, "1a")], "684525.00")
        self.assertEqual(p1[(1, "31")], f"{result['page1']['31']:.2f}")
        self.assertEqual(p1[(3, "12")], f"{result['schedule_j']['12']:.2f}")
        self.assertIn((6, "L15.d"), p1)

    def test_schedule_m1_and_m2_totals_page6(self):
        q = tiny()
        result = build(q)
        p6 = form_values(result, q)["1120"]
        # M-1: 15,800 + 4,200 = 20,000 line 6 and line 10 (page 1 line 28).
        self.assertEqual(p6[(6, "m1_1")], "15800.00")
        self.assertEqual(p6[(6, "m1_2")], "4200.00")
        self.assertEqual(p6[(6, "m1_20")], "0.00")
        self.assertEqual(p6[(6, "m1_22")], "20000.00")
        self.assertEqual(p6[(6, "m1_8")], "0.00")
        self.assertEqual(p6[(6, "m1_18")], "0.00")
        self.assertEqual(p6[(6, "m1_23")], "20000.00")
        # M-2: 20,000 + 15,800 - 5,000 - 2,000 = 28,800 line 8.
        self.assertEqual(p6[(6, "m2_1")], "20000.00")
        self.assertEqual(p6[(6, "m2_2")], "5000.00")
        self.assertEqual(p6[(6, "m2_4")], "0.00")
        self.assertEqual(p6[(6, "m2_6")], "2000.00")
        self.assertEqual(p6[(6, "m2_12")], "7000.00")
        self.assertEqual(p6[(6, "m2_14")], "28800.00")

    def test_m3_scenario1_leaves_m1_blank_and_fills_m2(self):
        q = scenario1()
        p6 = form_values(build(q), q)["1120"]
        self.assertFalse(any(k[0] == 6 and k[1].startswith("m1_") for k in p6))
        self.assertEqual(p6[(6, "m2_14")], f"{build(q)['schedule_m2']['8']:.2f}")

    def test_m3_values_cover_page1_part2_part3_and_header(self):
        q = scenario1()
        values = form_values(build(q), q)["1120sm3"]
        self.assertEqual(values[(1, "name")], "Help For All, Inc.")
        self.assertEqual(values[(1, "ein")], "00-0000001")
        self.assertEqual(values[(1, "4a")], "67250945.00")
        self.assertEqual(values[(1, "11")], "67250945.00")
        self.assertEqual(values[(2, "9.a")], "313415757.00")
        self.assertEqual(values[(2, "30.d")], "138938859.00")
        self.assertEqual(values[(3, "39.a")], "149583207.00")
        self.assertIn((2, "name"), values)
        self.assertIn((3, "ein"), values)

    def test_small_corporation_without_m3_has_no_m3_values(self):
        q = tiny()
        self.assertNotIn("1120sm3", form_values(build(q), q))

    def test_small_corporation_without_schedules_has_no_m1_m2(self):
        q = tiny()
        q.update(schedule_l=None, schedule_m1=None, schedule_m2=None,
                 small_corporation={"total_assets_end": "38800", "distributions": "7000"})
        p6 = form_values(build(q), q)["1120"]
        self.assertFalse(any(k[0] == 6 and (k[1].startswith("m1_") or k[1].startswith("m2_")) for k in p6))

    def test_unknown_attachment_conflicts_with_primary(self):
        with self.assertRaises(PrintSetError):
            build_1120_pdf(scenario1(), TEMPLATES or "/nonexistent", attachments={"1120": {(1, "1a"): "1.00"}})


@unittest.skipUnless(TEMPLATES, "needs the pinned 2025 Form 1120 template")
class BuildTests(unittest.TestCase):
    def test_1120_pdf_set_and_attachment_order(self):
        result, pdf, manifest = build_1120_pdf(
            scenario1(), TEMPLATES, attachments={"8990": {(1, "7"): "0.00"}}, copy="client")
        forms = [entry["form"] for entry in manifest["forms"]]
        self.assertEqual(forms, ["1120", "8990", "1120sm3"])
        self.assertEqual(manifest["forms"][0]["template_sha256"], pdf_sha256("1120", 2025))
        self.assertEqual(manifest["forms"][2]["template_sha256"], pdf_sha256("1120sm3", 2025))
        self.assertTrue(pdf.startswith(b"%PDF"))
        reader = PdfReader(io.BytesIO(pdf))
        self.assertEqual(len(reader.pages), 6 + len(PdfReader(TEMPLATES / "f8990--2025.pdf").pages) + 3)
        m3_text = " ".join((page.extract_text() or "") for page in reader.pages[-3:])
        self.assertIn("Help For All, Inc.", m3_text)
        self.assertIn("67250945.00", m3_text)
        self.assertIn("138938859.00", m3_text)

    def test_m3_template_present_in_reference_folder(self):
        self.assertTrue((TEMPLATES / "f1120sm3-2025.pdf").is_file())

    def test_missing_required_attachment_refused(self):
        with self.assertRaises(PrintSetError):
            build_1120_pdf(scenario1(), TEMPLATES, required_attachments=["8990"])


if __name__ == "__main__":
    unittest.main()
