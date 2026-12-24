"""Form 1065 return filled on the pinned official 2025 IRS PDFs."""
import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

from pypdf import PdfReader

from decimal import Decimal
from types import SimpleNamespace as NS

from taxora.form1065_pdf import (FORM, K1_FORM, k1_fields, page1_fields, return_pdf, review_pdf,
                                 whole_dollar_k1s)
from taxora.form1065_return import build
from taxora.individual_payroll import WorkpaperError, digest
from tests.test_form1065_return import k1_parts, qbi_workpaper, return_input

HAVE_FORMS = FORM.is_file() and K1_FORM.is_file()


def text(pdf):
    return [re.sub(r"\s+", " ", page.extract_text()) for page in PdfReader(io.BytesIO(pdf)).pages]


def _fake_forms():
    return {"header": {"items": {}}, "page1": NS(rows=[])}


def header_print_inputs():
    return {"tax_year_begin": "07-01", "tax_year_end": "06-30", "tax_year_end_year": "26",
            "address": {"street": "10 Market St", "suite": "Suite 200", "city": "Springfield",
                        "state": "IL", "country": "US", "zip": "62701"},
            "item_k": ["1", "2"],
            "direct_deposit": {"routing_number": "123456789", "account_number": "987654321",
                               "account_type": "savings"}}


class HeaderPrintInputs(unittest.TestCase):
    """Optional reviewed page 1 header print inputs (2025 form; no PDF template needed)."""

    def test_leaf_fields_from_reviewed_inputs(self):
        fields = page1_fields(_fake_forms(), "Example Partners LLC", "", header_print=header_print_inputs())
        for field, value in {"f1_01[0]": "07-01", "f1_02[0]": "06-30", "f1_03[0]": "26",
                             "f1_05[0]": "10 Market St", "f1_06[0]": "Suite 200", "f1_07[0]": "Springfield",
                             "f1_08[0]": "IL", "f1_09[0]": "US", "f1_10[0]": "62701",
                             "c1_8[0]": "/1", "c1_9[0]": "/1", "f1_55[0]": "123456789",
                             "f1_56[0]": "987654321", "c1_10[1]": "/1"}.items():
            self.assertEqual(fields.get(field), value, field)
        self.assertNotIn("c1_10[0]", fields)   # checking is not marked for a savings account
        # Address parts alone leave the single-line address in the street box.
        fields = page1_fields(_fake_forms(), "Example", "1 Main St",
                              header_print={"address": {"city": "Springfield"}})
        self.assertEqual(fields["f1_05[0]"], "1 Main St")
        self.assertEqual(fields["f1_07[0]"], "Springfield")
        # No header_print (or an empty mapping) leaves the header as it was.
        self.assertEqual(page1_fields(_fake_forms(), "Example", "1 Main St"),
                         page1_fields(_fake_forms(), "Example", "1 Main St", header_print={}))

    def test_bad_header_print_inputs_are_refused(self):
        bad = [
            "x",
            {"unknown": 1},
            {"tax_year_begin": "07-01"},
            {"tax_year_begin": "07-01", "tax_year_end": "06-30", "tax_year_end_year": "26", "extra": 1},
            {"tax_year_begin": "7-1", "tax_year_end": "06-30", "tax_year_end_year": "26"},
            {"tax_year_begin": "13-01", "tax_year_end": "06-30", "tax_year_end_year": "26"},
            {"tax_year_begin": "02-29", "tax_year_end": "06-30", "tax_year_end_year": "26"},
            {"tax_year_begin": "07-01", "tax_year_end": "06-30", "tax_year_end_year": 26},
            {"tax_year_begin": "07-01", "tax_year_end": "06-30", "tax_year_end_year": "2026"},
            {"tax_year_begin": "07-01", "tax_year_end": "06-30", "tax_year_end_year": "25"},
            {"tax_year_begin": "07-01", "tax_year_end": "06-30", "tax_year_end_year": "27"},
            {"address": []},
            {"address": {"street": 1}},
            {"address": {"street": "  "}},
            {"address": {"street": "x" * 61}},
            {"address": {"zip": "1\n2"}},
            {"address": {"town": "Springfield"}},
            {"item_k": "1"},
            {"item_k": ["3"]},
            {"item_k": ["1", "1"]},
            {"item_k": [1]},
            {"direct_deposit": {"routing_number": "123456789"}},
            {"direct_deposit": {"routing_number": "12345678", "account_number": "1", "account_type": "checking"}},
            {"direct_deposit": {"routing_number": "12345678a", "account_number": "1", "account_type": "checking"}},
            {"direct_deposit": {"routing_number": "123456789", "account_number": "", "account_type": "checking"}},
            {"direct_deposit": {"routing_number": "123456789", "account_number": "1" * 18,
                                "account_type": "checking"}},
            {"direct_deposit": {"routing_number": "123456789", "account_number": "12a", "account_type": "checking"}},
            {"direct_deposit": {"routing_number": "123456789", "account_number": "1", "account_type": "ira"}},
        ]
        for value in bad:
            with self.subTest(value=value):
                with self.assertRaises(WorkpaperError):
                    page1_fields(_fake_forms(), "Example", "", header_print=value)
        with self.assertRaises(WorkpaperError):
            page1_fields(_fake_forms(), "Example", "1 Main St",
                         header_print={"address": {"street": "10 Market St"}})

    def test_mapped_values_use_the_verified_header_keys(self):
        from taxora.form1065_pdf import form_values
        q = return_input()
        q["k1_parts"] = k1_parts()
        result = build(q)
        hp = header_print_inputs()
        hp["address"].pop("street")   # the single-line address from k1_parts fills w8
        values = form_values(result, q, header_print=hp)["1065"]
        expected = {(1, "w1"): "07-01", (1, "w2"): "06-30", (1, "w3"): "26",
                    (1, "w8"): "1 Main St", (1, "w9"): "Suite 200", (1, "w12"): "Springfield",
                    (1, "w13"): "IL", (1, "w14"): "US", (1, "w15"): "62701",
                    (1, "cb10"): "X", (1, "cb11"): "X", (1, "w21"): "123456789",
                    (1, "w22"): "987654321", (1, "cb13"): "X"}
        for key, value in expected.items():
            self.assertEqual(values.get(key), value, key)
        self.assertNotIn((1, "cb12"), values)
        plain = form_values(result, q)["1065"]
        for key in ((1, "w1"), (1, "w2"), (1, "w3"), (1, "w9"), (1, "w12"), (1, "w13"), (1, "w14"),
                    (1, "w15"), (1, "cb10"), (1, "cb11"), (1, "w21"), (1, "w22"), (1, "cb13")):
            self.assertNotIn(key, plain)


@unittest.skipUnless(HAVE_FORMS, "The official 2025 Form 1065 and Schedule K-1 PDFs are not in the reference folder.")
class FilledReturn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        q = return_input()
        q["k1_parts"] = k1_parts()
        cls.result, cls.pdf = return_pdf(q)
        cls.pages = text(cls.pdf)

    def test_pages(self):
        # Form 1065 pages 1-6, one K-1 for each of the two partners, then the line 21 statement;
        # no form fields left.
        reader = PdfReader(io.BytesIO(self.pdf))
        self.assertEqual(len(reader.pages), 9)
        self.assertFalse(any(p.get("/Annots") and any(a.get_object().get("/FT") for a in p["/Annots"])
                             for p in reader.pages))

    def test_item_h_other_method_text_prints_on_page_1(self):
        q = return_input()
        q["k1_parts"] = k1_parts()
        q["header"]["H"] = "3"
        q["header"]["H_other"] = "Hybrid cash method"
        _, pdf = return_pdf(q)
        self.assertIn("Hybrid cash method", text(pdf)[0])

    def test_page_1(self):
        page = self.pages[0]
        self.assertIn("DRAFT - NOT FOR FILING - Example Partners LLC", page)
        self.assertIn("1 Main St", page)
        for amount in ("150000.00", "40000.00", "30000.00", "70000.00", "80000.00", "541600", "00-0000001"):
            self.assertIn(amount, page)
        for entry in ("Sam Preparer", "P00000001", "Example Tax Firm", "00-0000003", "555-555-0101"):
            self.assertIn(entry, page)

    def test_header_print_inputs_print_on_page_1(self):
        q = return_input()
        q["k1_parts"] = k1_parts()
        hp = header_print_inputs()
        hp["address"].pop("street")
        _, pdf = return_pdf(q, header_print=hp)
        raw = re.sub(r"\s+", " ", PdfReader(io.BytesIO(pdf)).pages[0].extract_text())
        digits = raw.replace(" ", "")
        for value in ("07-01", "06-30", "Suite 200", "Springfield", "62701", "1 Main St"):
            self.assertIn(value, raw)
        for value in ("123456789", "987654321"):
            self.assertIn(value, digits)

    def test_schedule_k_and_balance_sheet(self):
        self.assertRegex(self.pages[4], r"Ordinary business income \(loss\) \(page 1, line 23\).*80000\.00")
        self.assertRegex(self.pages[4], r"Distributions of cash and marketable securities.*50000\.00")
        self.assertRegex(self.pages[4], r"Investment income.*1000\.00")
        page6 = self.pages[5]
        self.assertIn("81000.00", page6)  # analysis line 1, M-1 lines 1, 5 and 9, M-2 line 3
        self.assertIn("101000.00", page6)  # M-2 line 5
        self.assertIn("51000.00", page6)  # Schedule L line 14(d), M-2 line 9

    def test_schedule_b(self):
        # Every Yes/No question in the fixture is No, question 1 is box c, and question 33 is No,
        # so the partnership representative prints on page 4.
        self.assertIn("Pat Example 100 Sample Road Springfield IL 62701 555-555-0100", self.pages[3])
        self.assertEqual(self.pages[1].count("\u2714"), 13)  # 1c, then 2a-9, 10a, 10b
        self.assertEqual(self.pages[2].count("\u2714"), 13)  # 10c, 10d, 12, 14, 16a, 19-25, 27
        self.assertEqual(self.pages[3].count("\u2714"), 5)

    def test_line21_statement_page(self):
        page = self.pages[8]
        self.assertIn("DRAFT - NOT FOR FILING", page)
        self.assertIn("Example Partners LLC EIN 00-0000001", page)
        self.assertRegex(page, r"Office supplies +12000\.00")
        self.assertRegex(page, r"Professional fees +18000\.00")
        self.assertRegex(page, r"Total \(Form 1065, page 1, line 21\) +30000\.00")

    def test_k1s(self):
        for page in self.pages[6:8]:
            self.assertIn("40000.00", page)
            self.assertIn("25500.00", page)  # item L ending capital
            self.assertIn("DRAFT - NOT FOR FILING", page)
        self.assertIn("Individual", self.pages[6])  # item I1
        self.assertIn("Example Partners LLC, 1 Main St", self.pages[6])  # item B
        self.assertIn("000-00-0001", self.pages[6])
        self.assertIn("000-00-0002", self.pages[7])

    def test_cli_writes_the_pdf(self):
        from taxora.__main__ import main
        q = return_input()
        with tempfile.TemporaryDirectory() as d:
            src, dest = Path(d) / "return.json", Path(d) / "return.pdf"
            src.write_text(json.dumps(q))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--form1065-pdf", str(src), str(dest), "--review-digest", digest(q)]), 0)
            self.assertTrue(dest.read_bytes().startswith(b"%PDF"))
            self.assertIn("not for filing", out.getvalue())
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertNotEqual(main(["--form1065-pdf", str(src), str(Path(d) / "x.pdf"),
                                          "--review-digest", "0" * 64]), 0)


@unittest.skipUnless(HAVE_FORMS, "The official 2025 Form 1065 and Schedule K-1 PDFs are not in the reference folder.")
class PartnerStatements(unittest.TestCase):
    def test_199a_statement_follows_each_k1(self):
        q = return_input()
        q["k1_parts"] = k1_parts()
        q["section_199a"] = qbi_workpaper()
        _, pdf = return_pdf(q)
        pages = text(pdf)
        # Form 1065 pages 1-6, then K-1 A, its statement, K-1 B, its statement, then line 21.
        self.assertEqual(len(pages), 11)
        for index, partner in ((7, "A"), (9, "B")):
            self.assertIn(f"Section 199A information for partner {partner}", pages[index])
            self.assertIn("Consulting: SSTB Yes", pages[index])
            self.assertIn("DRAFT - NOT FOR FILING", pages[index])
        self.assertIn("000-00-0002", pages[8])
        self.assertIn("line 21 - Other deductions", pages[10])


class Fields(unittest.TestCase):
    def test_coded_boxes_overflow_to_statement(self):
        from taxora.form1065_print import PrintRow, PrintSet
        rows = tuple(PrintRow(line=f"19{c}", caption="", amount=__import__("decimal").Decimal("1"),
                              field_id=None, attachments=()) for c in "ADF")
        fields = k1_fields(PrintSet(form="Schedule K-1 (Form 1065)", rows=rows, attachments=()))
        self.assertEqual((fields["Line19[0]"], fields["f1_89[0]"]), ("A", "1.00"))
        self.assertEqual((fields["f1_90[0]"], fields["f1_91[0]"]), ("*", "STMT"))

    def test_schedule_b_fields(self):
        from taxora.form1065_pdf import schedule_b_fields
        q = return_input()
        a = q["schedule_b"]["answers"]
        a.update({"3b": True, "16a": True, "16b": False, "24b": True, "13a": 2,
                  "3b_rows": [{"name": f"Fund {i}", "ein": None, "entity_type": "Partnership",
                               "country": "US", "max_percent_profit_loss_capital": "25"} for i in range(7)]})
        from taxora.form1065_return import build
        pages = schedule_b_fields(build(q)["forms"])
        self.assertEqual(pages[2]["c3_7[0]"], "/1")   # 16a Yes
        self.assertEqual(pages[2]["c3_8[1]"], "/2")   # 16b No
        self.assertEqual(pages[2]["c3_14[0]"], "/1")  # 24 Yes when any of a-c applies
        self.assertEqual(pages[2]["f3_4[0]"], "2")    # 13a
        self.assertEqual(pages[1]["f2_22[0]"], "Fund 0")
        self.assertEqual(pages[1]["f2_25[0]"], "US")
        self.assertEqual(pages[1]["f2_42[0]"], "See attached statement")  # row 5 of 7
        self.assertEqual(pages[3]["f4_04[0]"], "Pat")
        self.assertNotIn("f4_11[0]", pages[3])  # no designated individual

    def test_overflow_statements(self):
        from decimal import Decimal
        from taxora.form1065_pdf import partner_statements, statements
        from taxora.form1065_print import PrintRow, PrintSet
        rows = tuple(PrintRow(line=f"19{c}", caption="", amount=Decimal(n), field_id=None, attachments=())
                     for c, n in (("A", "1"), ("D", "2"), ("F", "3")))
        forms = {"k1s": {"P1": PrintSet(form="Schedule K-1 (Form 1065)", rows=rows, attachments=())},
                 "schedule_b": {"answers": {"3a_rows": [], "3b_rows": [
                     {"name": f"Fund {i}", "ein": None, "entity_type": "Partnership", "country": "US",
                      "max_percent_profit_loss_capital": "25"} for i in range(6)]}}}
        got = dict(statements(forms))
        k1 = dict(partner_statements(forms, "P1"))["Schedule K-1 for partner P1, box 19 - codes not printed in the box"]
        self.assertEqual([l.split()[:3] for l in k1], [["Code", "D", "2.00"], ["Code", "F", "3.00"]])
        b = next(v for t, v in got.items() if t.startswith("Schedule B (Form 1065), question 3b"))
        self.assertEqual(b, ["Fund 4 |  | Partnership | US | 25", "Fund 5 |  | Partnership | US | 25"])

    def test_wrong_template_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "f1065.pdf"
            bad.write_bytes(b"%PDF-1.7 not the form")
            with self.assertRaisesRegex(WorkpaperError, "pinned"):
                review_pdf({}, template=bad)

class OtherAmtItems(unittest.TestCase):
    def test_code_f_star_and_statements(self):
        from tests.test_form1065_return import amt_items
        q = return_input()
        q["k1_parts"] = k1_parts()
        q["amt_items"] = amt_items(f="-5", kind="Pre-1987 real property depreciation")
        r, pdf = return_pdf(q)
        fields = k1_fields(r["forms"]["k1s"]["A"])
        self.assertIn("F*", fields.values())
        pages = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("box 17 code F* - other AMT items", pages)
        self.assertIn("Schedule K, line 17f - Other AMT items", pages)
        self.assertIn("Pre-1987 real property depreciation", pages)


class WholeDollars(unittest.TestCase):
    def test_k1_lines_still_add_up(self):
        k1s = {p: NS(rows=[NS(line="1", amount=Decimal(a)), NS(line="13", amount=Decimal(b)),
                           NS(line="20", amount="STMT")])
               for p, a, b in (("A", "100.50", "-10.50"), ("B", "100.50", "-10.50"), ("C", "100.00", "-0.40"))}
        out = whole_dollar_k1s(k1s)
        box1 = {p: next(r.amount for r in k.rows if r.line == "1") for p, k in out.items()}
        box13 = {p: next(r.amount for r in k.rows if r.line == "13") for p, k in out.items()}
        # 301.00 total: floors 100+100+100, one dollar missing; A and B tie at 50 cents, A is first.
        self.assertEqual(box1, {"A": 101, "B": 100, "C": 100})
        # -21.40 rounds to -21: floors -11, -11, -1 = -23, two dollars to the largest dropped
        # fractions (C 0.60, then A 0.50, first of the tie).
        self.assertEqual(sum(box13.values()), -21)
        self.assertEqual(box13, {"A": -10, "B": -11, "C": 0})
        self.assertEqual(out["A"].rows[2].amount, "STMT")
        self.assertEqual(k1s["A"].rows[0].amount, Decimal("100.50"))

    def test_return_prints_whole_dollars(self):
        q = return_input()
        q["k1_parts"] = k1_parts()
        q["whole_dollars"] = True
        _, pdf = return_pdf(q)
        pages = [p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages]
        self.assertFalse(any(re.search(r"\d\.\d\d\b", t) for t in pages[:6] if t),
                         "an amount with cents was printed")

    def test_flag_must_be_boolean(self):
        q = return_input()
        q["whole_dollars"] = "yes"
        with self.assertRaises(WorkpaperError):
            return_pdf(q)


if __name__ == "__main__":
    unittest.main()
