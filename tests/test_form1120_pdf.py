"""Form 1120 official-PDF set tests using the pinned templates when present."""
import io
import unittest

from pypdf import PdfReader

from test_form1120_return import scenario1, tiny
from taxora.form1120_pdf import (build_1120_pdf, default_template_dir, form_values, header_values,
                                 required_from_inputs, schedule_c_values)
from taxora.form1120_return import build
from taxora.print_set import PrintSetError
from taxora.field_map_generated import pdf_sha256
from taxora.pdf_fill import fill_form

TEMPLATES = default_template_dir()


def schedule_k_question():
    from tests.test_form1120_schedule_k import with_k
    return with_k(**{
        "1": "other", "1_other": "Synthetic method", "3": True,
        "3_parent": {"name": "Parent Inc.", "ein": "00-0000123"}, "4a": True,
        "5a":[{"name": "Sub One", "ein": "00-0000111", "country": "US", "percent": "30"},
               {"name": "Sub Two", "ein": None, "country": "CA", "percent": "25"}],
        "5b":[{"name": "Partners LP", "ein": "00-0000222", "country": "US", "percent": "40"}],
        "6": True, "7": {"percent": "30", "country": "CA", "forms_5472": 1},
        "8": True, "9": "150", "10": 3, "11": True, "12": "0", "15a": True, "15b": False,
        "16": True, "21": "25", "24b": True, "25": "30", "26": {"vote": "60", "value": "55"},
        "27": True, "28": True, "29a": False, "29c": True, "30a": True, "31": False,
    })


class ValueTests(unittest.TestCase):
    def test_page1_and_schedule_j_values_cover_mapped_lines(self):
        result = build(scenario1())
        values = form_values(result, scenario1())
        p1 = values["1120"]
        self.assertEqual(p1[(1, "1a")], "684525.00")
        self.assertEqual(p1[(1, "w4")], "Help For All, Inc.")       # A Name line
        self.assertEqual(p1[(1, "w5")], "00-0000001")              # B Employer identification number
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

    def test_schedule_c_values_use_page2_verified_keys(self):
        from tests.test_form1120_schedule_c import workpaper
        from taxora.form1120_schedule_c import compute
        sched = compute(workpaper=workpaper(), line28="500000.00", line4_dividends="200000.00")
        values = schedule_c_values({"schedule_c": sched})
        # Line 1: 100,000 x 50%; line 2: 100,000 x 65%; line 9(c)/24 = 115,000.
        self.assertEqual(values[(2, "w2")], "100000.00")
        self.assertEqual(values[(2, "w77")], "50000.00")
        self.assertEqual(values[(2, "w4")], "100000.00")
        self.assertEqual(values[(2, "w6")], "65000.00")
        self.assertEqual(values[(2, "w26")], "200000.00")   # line 9(a) subtotal lines 1-8
        self.assertEqual(values[(2, "w27")], "115000.00")   # line 9(c)
        self.assertEqual(values[(2, "w72")], "0.00")        # line 22(c) section 250
        self.assertEqual(values[(2, "w75")], "200000.00")   # line 23(a)
        self.assertEqual(values[(2, "w76")], "115000.00")   # line 24(c)
        # Preprinted percentage boxes and shaded/Reserved boxes stay blank.
        for key in ("w1", "w5", "w7", "w11", "w14", "w25", "w40", "w41", "w43", "w44", "w45",
                    "w70", "w73", "w74"):
            self.assertNotIn((2, key), values)
        self.assertEqual(schedule_c_values({"schedule_c": None}), {})

    def test_schedule_c_lines_16a_to_21_land_in_their_rows(self):
        from tests.test_form1120_schedule_c import inclusion, workpaper
        from taxora.form1120_schedule_c import compute
        data = workpaper()
        data["dividends"] += [inclusion("16a", "section964e4_subpart_f_245a", "30000.00", holding=True),
                              inclusion("17", "section951a_gilti", "50000.00"),
                              inclusion("20", "other_dividend", "5000.00")]
        sched = compute(workpaper=data, line28="500000.00", line4_dividends="285000.00",
                        section247={"preferred_dividends_paid": "100000", "public_utility": True, "reviewed": True})
        filled = fill_form("1120", 2025, TEMPLATES / "f1120--2025.pdf", schedule_c_values({"schedule_c": sched}))
        fields = {k.rsplit(".", 2)[-2] + "." + k.rsplit(".", 1)[-1]: v.get("/V")
                  for k, v in PdfReader(io.BytesIO(filled)).get_fields().items() if "Table_ScheduleC" in k}
        self.assertEqual(fields["Line16a[0].f2_46[0]"], "30000.00")   # column (a)
        self.assertEqual(fields["Line16a[0].f2_48[0]"], "30000.00")   # column (c), 100%
        self.assertEqual(fields["Line17[0].f2_55[0]"], "50000.00")
        self.assertEqual(fields["Line20[0].f2_64[0]"], "5000.00")
        self.assertEqual(fields["Line21[0].f2_69[0]"], "40000.00")

    def test_schedule_k_values_fill_answers_and_question_13(self):
        q = schedule_k_question()
        result = build(q)
        values = form_values(result, q)["1120"]
        # Page 4: method, business code, parent, ownership rows, foreign owner, Q7-Q12.
        self.assertEqual(values[(4, "cb3")], "X")                   # 1(c) Other
        self.assertEqual(values[(4, "w1")], "Synthetic method")
        self.assertEqual(values[(4, "w2")], "541211")
        self.assertEqual(values[(4, "w3")], "Accounting")
        self.assertEqual(values[(4, "cb4")], "X")                   # 3 Yes
        self.assertEqual(values[(4, "w5")], "Parent Inc. (00-0000123)")
        self.assertEqual(values[(4, "cb6")], "X")                   # 4a Yes
        self.assertEqual(values[(4, "cb9")], "X")                   # 4b No
        self.assertEqual(values[(4, "cb10")], "X")                  # 5a Yes
        self.assertEqual((values[(4, "w6")], values[(4, "w7")], values[(4, "w8")],
                          values[(4, "w9")]), ("Sub One", "00-0000111", "US", "30.00"))
        self.assertEqual((values[(4, "w10")], values[(4, "w12")], values[(4, "w13")]),
                         ("Sub Two", "CA", "25.00"))
        self.assertNotIn((4, "w11"), values)                        # blank EIN stays blank
        self.assertEqual(values[(4, "cb12")], "X")                  # 5b Yes
        self.assertEqual(values[(4, "w18")], "Partners LP")
        self.assertEqual(values[(4, "cb14")], "X")                  # 6 Yes
        self.assertEqual(values[(4, "cb16")], "X")                  # 7 Yes
        self.assertEqual((values[(4, "w30")], values[(4, "w31")], values[(4, "w32")]),
                         ("30.00", "CA", "1"))
        self.assertEqual(values[(4, "cb18")], "X")                  # 8 checked
        self.assertEqual(values[(4, "w33")], "150.00")
        self.assertEqual(values[(4, "w34")], "3")
        self.assertEqual(values[(4, "cb19")], "X")                  # 11 checked
        self.assertEqual(values[(4, "w35")], "0.00")
        # Page 5: question 13 from tiny() is Yes with 7,000 distributions; other answers.
        self.assertEqual(values[(5, "cb1")], "X")
        self.assertEqual(values[(5, "w1")], "7000.00")
        self.assertEqual(values[(5, "cb4")], "X")                   # 14 No
        self.assertEqual(values[(5, "cb5")], "X")                   # 15a Yes
        self.assertEqual(values[(5, "cb8")], "X")                   # 15b No
        self.assertEqual(values[(5, "cb9")], "X")                   # 16 Yes
        self.assertEqual(values[(5, "cb19")], "X")                  # 21 Yes
        self.assertEqual(values[(5, "w2")], "25.00")
        self.assertEqual(values[(5, "cb22")], "X")                  # 22 No
        self.assertEqual(values[(5, "cb24")], "X")                  # 23 No
        self.assertEqual(values[(5, "cb25")], "X")                  # 24 any Yes
        self.assertEqual(values[(5, "cb27")], "X")                  # 25 Yes
        self.assertEqual(values[(5, "w3")], "30.00")
        self.assertEqual(values[(5, "cb29")], "X")                  # 26 Yes
        self.assertEqual((values[(5, "w4")], values[(5, "w5")]), ("60.00", "55.00"))
        self.assertEqual(values[(5, "cb31")], "X")                  # 27 Yes
        self.assertEqual(values[(5, "cb33")], "X")                  # 28 Yes
        self.assertEqual(values[(5, "cb36")], "X")                  # 29a No
        self.assertEqual(values[(5, "cb39")], "X")                  # 29c Yes
        self.assertEqual(values[(5, "cb41")], "X")                  # 30a Yes
        self.assertEqual(values[(5, "cb44")], "X")                  # 30b No
        self.assertEqual(values[(5, "cb46")], "X")                  # 30c No
        self.assertEqual(values[(5, "cb48")], "X")                  # 31 No
        # Question 32 is reserved and stays blank.
        self.assertNotIn((5, "cb49"), values)
        self.assertNotIn((5, "cb50"), values)

    def test_schedule_k_absent_and_question_13_no(self):
        q = scenario1()
        values = form_values(build(q), q)["1120"]
        self.assertEqual(values[(5, "cb2")], "X")                   # question 13 No
        self.assertNotIn((5, "w1"), values)
        self.assertFalse(any(page == 4 for page, _ in values))

    def test_unknown_attachment_conflicts_with_primary(self):
        with self.assertRaises(PrintSetError):
            build_1120_pdf(scenario1(), TEMPLATES or "/nonexistent", attachments={"1120": {(1, "1a"): "1.00"}})


class Form4562AttachmentTests(unittest.TestCase):
    """Form 4562 Part VI/Section C fills the attached 2025 Form 4562 in the 1120 set."""

    def test_part_vi_amortization_adds_4562_values_and_requirement(self):
        from test_form1120_return import amortization_row, without_schedules
        q = without_schedules(tiny())
        q["form4562_amortization"] = {"part_vi": {"current_year": [amortization_row()]}}
        result = build(q)
        values = form_values(result, q)
        self.assertEqual(values["4562"], {
            (3, "w1"): "Startup costs", (3, "w2"): "2025-07-01", (3, "w3"): "18000.00",
            (3, "w4"): "195", (3, "w5"): "180 months", (3, "w6"): "600.00", (3, "44"): "600.00"})
        self.assertIn("4562", required_from_inputs(q, result))
        plain = tiny()
        plain_result = build(plain)
        self.assertNotIn("4562", form_values(plain_result, plain))
        self.assertNotIn("4562", required_from_inputs(plain, plain_result))

    def test_section_c_answers_add_check_boxes_to_the_set(self):
        q = tiny()
        q["form4562_amortization"] = {"section_c": {"answers": {
            "37": "No", "38": "Yes", "39": "No", "40": "No", "41": "No"}}}
        result = build(q)
        self.assertEqual(form_values(result, q)["4562"], {
            (3, "cb2"): "X", (3, "cb3"): "X", (3, "cb6"): "X", (3, "cb8"): "X", (3, "cb10"): "X"})
        self.assertIn("4562", required_from_inputs(q, result))

    def test_2024_result_has_no_form_4562_values(self):
        q = tiny()
        result = build(q, tax_year=2024)
        self.assertIsNone(result.get("form4562_amortization"))
        self.assertNotIn("4562", form_values(result, q, year=2024))
        self.assertNotIn("4562", required_from_inputs(q, result, 2024))

    def test_explicit_4562_attachment_conflicts_with_computed_values(self):
        from test_form1120_return import amortization_row, without_schedules
        q = without_schedules(tiny())
        q["form4562_amortization"] = {"part_vi": {"current_year": [amortization_row()]}}
        with self.assertRaisesRegex(PrintSetError, "already part of the 1120 set"):
            build_1120_pdf(q, TEMPLATES or "/nonexistent", attachments={"4562": {(3, "44"): "600.00"}})

    def test_2024_explicit_4562_attachment_is_refused(self):
        with self.assertRaisesRegex(PrintSetError, "2025 only"):
            build_1120_pdf(tiny(), "/nonexistent", tax_year=2024, attachments={"4562": {(3, "44"): "600.00"}})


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

    def test_schedule_k_and_c_pages_fill_actual_pdf(self):
        q = schedule_k_question()
        result, pdf, manifest = build_1120_pdf(q, TEMPLATES)
        reader = PdfReader(io.BytesIO(pdf))
        self.assertEqual(len(reader.pages), 6)
        self.assertIn("Synthetic method", reader.pages[3].extract_text())
        self.assertIn("541211", reader.pages[3].extract_text())
        self.assertIn("7000.00", reader.pages[4].extract_text())
        # Schedule C fill through the real template and verified page-2 widget keys.
        from tests.test_form1120_schedule_c import workpaper
        from taxora.form1120_schedule_c import compute
        sched = compute(workpaper=workpaper(), line28="500000.00", line4_dividends="200000.00")
        filled = fill_form("1120", 2025, TEMPLATES / "f1120--2025.pdf", schedule_c_values({"schedule_c": sched}))
        page2 = PdfReader(io.BytesIO(filled)).pages[1].extract_text()
        for text in ("100000.00", "50000.00", "65000.00", "200000.00", "115000.00"):
            self.assertIn(text, page2)

    def test_m3_template_present_in_reference_folder(self):
        self.assertTrue((TEMPLATES / "f1120sm3-2025.pdf").is_file())

    def test_filled_1120_page1_carries_name_and_ein(self):
        q = scenario1()
        result, pdf, manifest = build_1120_pdf(q, TEMPLATES)
        reader = PdfReader(io.BytesIO(pdf))
        page1 = reader.pages[0].extract_text() or ""
        self.assertIn("Help For All, Inc.", page1)
        self.assertIn("00-0000001", page1)
        self.assertEqual(header_values(q["header"], 2024), {})
        self.assertEqual(header_values(None, 2025), {})

    def test_missing_required_attachment_refused(self):
        with self.assertRaises(PrintSetError):
            build_1120_pdf(scenario1(), TEMPLATES, required_attachments=["8990"])

    @unittest.skipUnless(TEMPLATES and (TEMPLATES / "f4562--2025.pdf").is_file(), "needs the pinned 2025 Form 4562 template")
    def test_1120_pdf_set_attaches_filled_form_4562_after_the_return(self):
        from test_form1120_return import amortization_row, without_schedules
        q = without_schedules(tiny())
        q["form4562_amortization"] = {"part_vi": {"current_year": [amortization_row()]}}
        result, pdf, manifest = build_1120_pdf(q, TEMPLATES)
        self.assertEqual([entry["form"] for entry in manifest["forms"]], ["1120", "4562"])
        self.assertEqual(manifest["required_forms"], ["4562"])
        self.assertEqual(manifest["pages"], 9)
        self.assertEqual(manifest["forms"][1]["template_sha256"], pdf_sha256("4562", 2025))
        self.assertEqual((manifest["forms"][1]["first_page"], manifest["forms"][1]["last_page"]), (7, 9))
        reader = PdfReader(io.BytesIO(pdf))
        self.assertEqual(len(reader.pages), 9)
        page3 = reader.pages[8].extract_text() or ""
        for expected in ("Startup costs", "2025-07-01", "18000.00", "180 months", "600.00"):
            self.assertIn(expected, page3)


if __name__ == "__main__":
    unittest.main()
