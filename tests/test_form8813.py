"""Form 8813 (Rev. December 2026) voucher, map, pin and PDF tests (synthetic values)."""
import hashlib
import json
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from taxora import field_map_generated as maps
from taxora import form8813
from taxora.form1446_installments import calculate
from taxora.individual_payroll import digest
from taxora.reference_files import reference_path

ROOT = Path(__file__).resolve().parent.parent
PDF = reference_path("federal", "irs", "2026", "f8813--2026.pdf")
Z = {"ordinary": "0", "gain_28_rate": "0", "unrecaptured_1250": "0", "adjusted_net_capital_gain": "0"}
IDENTITY = {"ein": "00-0000001", "name": "Example Partners LP",
            "address": "1 Example Way\nAustin, TX 78701"}


def installments(*, start_month=1, ordinary=("25", "25", "50", "75")):
    q = {"tax_year": 2026, "year_start_month": start_month, "full_twelve_month_year": True,
         "publicly_traded_partnership": False, "method": "annualized", "annualization_option": "standard",
         "form_8842_filed": False,
         "partners": [{"partner_id": "F1", "corporate": False,
                       "cumulative_ecti": [dict(Z, ordinary=o) for o in ordinary],
                       "payments": ["0"] * 4}],
         "prior_year": None, "source_id": "src-1446", "reviewed": True}
    return calculate(q, digest(q))


def voucher(**kw):
    args = {"result": installments(), "identity": dict(IDENTITY), "installment": 3, "reviewed": True}
    args.update(kw)
    return form8813.voucher(**args)


class PinAndMapTests(unittest.TestCase):
    def test_source_is_pinned_as_2026_revision_only(self):
        data = json.loads((ROOT / "data" / "irs-2026-pdf-sha256.json").read_text(encoding="utf-8"))
        names = [row["file"] for row in data["files"]]
        self.assertEqual(names, sorted(names))
        rows = {row["file"]: row for row in data["files"]}
        self.assertEqual(rows["f8813--2026.pdf"]["sha256"],
                         "efaa1b4260998452bdebfe395be7dfceef2831b9ed0169599c197a7f6bd0f5ad")
        self.assertEqual(rows["f8813--2026.pdf"]["bytes"], 47822)
        self.assertEqual(rows["f8813--2026.pdf"]["revision_year"], 2026)
        self.assertEqual(rows["f8813--2026.pdf"]["url"], "https://www.irs.gov/pub/irs-pdf/f8813.pdf")
        self.assertEqual(rows["i8804--2026.pdf"]["sha256"],
                         "5401638f333031f7f4680969a57e0f939022ff608fa7a1d0352629447c6e4211")
        self.assertFalse(any("8813" in n and ("2025" in n or "2024" in n) for n in names))

    def test_map_and_captions_match_the_eight_official_widgets(self):
        field_map = json.loads((ROOT / "data" / "pdf_field_maps" / "8813-2026.json").read_text(encoding="utf-8"))
        captions = json.loads((ROOT / "data" / "pdf_captions" / "8813-2026.captions.json").read_text(encoding="utf-8"))
        expected = {
            "p1:tax_year": "topmostSubform[0].Page1[0].f1_01[0]",
            "p1:begin_date": "topmostSubform[0].Page1[0].f1_02[0]",
            "p1:begin_yy": "topmostSubform[0].Page1[0].f1_03[0]",
            "p1:end_date": "topmostSubform[0].Page1[0].f1_04[0]",
            "p1:end_yy": "topmostSubform[0].Page1[0].f1_05[0]",
            "p1:1": "topmostSubform[0].Page1[0].Line1[0].f1_06[0]",
            "p1:2": "topmostSubform[0].Page1[0].f1_07[0]",
            "p1:3": "topmostSubform[0].Page1[0].f1_08[0]",
        }
        self.assertEqual(field_map["mapped"], expected)
        self.assertEqual(len(field_map["inventory"]), 8)
        self.assertEqual({row["field"] for row in field_map["inventory"]}, set(expected.values()))
        self.assertEqual(field_map["review"]["status"], "visually_checked")
        self.assertEqual(field_map["sha256"], form8813.SOURCES["f8813--2026.pdf"])
        self.assertEqual(set(captions["captions"]), set(expected))
        for key, text in captions["captions"].items():
            self.assertTrue(text.strip(), key)
        for key in expected:
            self.assertEqual(maps.field_for("8813", 2026, 1, key.split(":", 1)[1]), expected[key])
        self.assertEqual(maps.pdf_sha256("8813", 2026), form8813.SOURCES["f8813--2026.pdf"])

    def test_2025_has_no_2026_map_or_pin(self):
        with self.assertRaises(Exception):
            maps.pdf_sha256("8813", 2025)


class VoucherTests(unittest.TestCase):
    def test_uses_calculated_installment_amount(self):
        result = installments()
        first = voucher(result=result, installment=1)
        self.assertEqual(first["amount_text"], "9.25")
        self.assertEqual(first["due_date"], "2026-04-15")
        third = voucher(result=result, installment=3)
        self.assertEqual(third["amount_text"], "27.75")
        self.assertEqual(third["lines"]["1"], "000000001")
        self.assertEqual(third["lines"]["2"], "27.75")
        self.assertEqual(third["lines"]["tax_year"], "2026")
        self.assertEqual(third["lines"]["begin_date"], "")
        self.assertEqual(third["tax_year_begin"], "2026-01-01")
        self.assertEqual(third["tax_year_end"], "2026-12-31")
        self.assertIn("Installment 3 is due 2026-09-15", " ".join(third["review"]))

    def test_explicit_payment_and_difference_review(self):
        explicit = voucher(installment=None, payment_amount="12.30")
        self.assertEqual(explicit["amount_text"], "12.30")
        self.assertIsNone(explicit["due_date"])
        self.assertIn("Explicit reviewed payment", " ".join(explicit["review"]))
        with self.assertRaisesRegex(ValueError, "differs from the calculated installment"):
            voucher(installment=1, payment_amount="10.00")
        changed = voucher(installment=1, payment_amount="10.00", payment_amount_reviewed=True)
        self.assertEqual(changed["amount_text"], "10.00")
        self.assertIn("confirmed the difference", " ".join(changed["review"]))
        same = voucher(installment=1, payment_amount="9.25")
        self.assertEqual(same["amount_text"], "9.25")

    def test_fiscal_year_fields_and_due_date_tie(self):
        result = installments(start_month=7)
        made = voucher(result=result, installment=1, tax_year=2026, year_start_month=7)
        self.assertEqual(made["lines"]["tax_year"], "")
        self.assertEqual(made["lines"]["begin_date"], "07/01")
        self.assertEqual(made["lines"]["begin_yy"], "26")
        self.assertEqual(made["lines"]["end_date"], "06/30")
        self.assertEqual(made["lines"]["end_yy"], "27")
        self.assertEqual((made["tax_year_begin"], made["tax_year_end"]), ("2026-07-01", "2027-06-30"))
        self.assertFalse(made["calendar_year"])
        with self.assertRaisesRegex(ValueError, "due dates do not match"):
            voucher(result=installments(start_month=1), tax_year=2026, year_start_month=7)

    def test_zero_payment_only_when_required_amount_is_zero(self):
        zero = installments(ordinary=("0", "0", "0", "0"))
        made = voucher(result=zero, installment=1)
        self.assertEqual(made["amount_text"], "0.00")
        self.assertTrue(any("zero-payment" in note.lower() for note in made["review"]))
        with self.assertRaisesRegex(ValueError, "more than zero"):
            voucher(installment=1, payment_amount="0")
        with self.assertRaisesRegex(ValueError, "more than zero"):
            voucher(installment=None, payment_amount="0")

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            voucher(reviewed=False)
        with self.assertRaisesRegex(ValueError, "2025 is blocked"):
            voucher(tax_year=2025)
        with self.assertRaisesRegex(ValueError, "built for tax year 2026"):
            voucher(tax_year=2024)
        with self.assertRaisesRegex(ValueError, "start month"):
            voucher(year_start_month=13)
        with self.assertRaisesRegex(ValueError, "Installment must be"):
            voucher(installment=5)
        with self.assertRaisesRegex(ValueError, "nine digits"):
            voucher(identity={**IDENTITY, "ein": "123"})
        with self.assertRaisesRegex(ValueError, "Unknown Form 8813 identity"):
            voucher(identity={**IDENTITY, "extra": "x"})
        with self.assertRaisesRegex(ValueError, "partnership's name"):
            voucher(identity={**IDENTITY, "name": " "})
        with self.assertRaisesRegex(ValueError, "partnership's address"):
            voucher(identity={**IDENTITY, "address": ""})
        with self.assertRaisesRegex(ValueError, "six lines"):
            voucher(identity={**IDENTITY, "address": "\n".join(str(i) for i in range(7))})
        with self.assertRaisesRegex(ValueError, "payment amount"):
            voucher(installment=None, payment_amount=-1)
        with self.assertRaisesRegex(ValueError, "payment amount"):
            voucher(installment=None, payment_amount="not-an-amount")
        with self.assertRaisesRegex(ValueError, "needs the payment amount"):
            voucher(installment=None)
        with self.assertRaisesRegex(ValueError, "four section 1446 installments"):
            voucher(result={"installments": []})
        with self.assertRaisesRegex(ValueError, "Pass the result"):
            voucher(result=[])


class PdfTests(unittest.TestCase):
    @unittest.skipUnless(PDF.is_file(), "official 2026 Form 8813 PDF not in reference folder")
    def test_reference_file_hash_and_filled_calendar_voucher(self):
        self.assertEqual(hashlib.sha256(PDF.read_bytes()).hexdigest(), form8813.SOURCES["f8813--2026.pdf"])
        reader = PdfReader(PDF)
        self.assertEqual(len(reader.pages), 1)
        expected_widgets = {row["field"] for row in json.loads(
            (ROOT / "data" / "pdf_field_maps" / "8813-2026.json").read_text(encoding="utf-8"))["inventory"]}
        actual = set(reader.get_fields() or {})
        self.assertTrue(expected_widgets <= actual)
        made = voucher(installment=3)
        pdf = form8813.voucher_pdf(made, folder=PDF.parent)
        self.assertTrue(pdf.startswith(b"%PDF"))
        filled = PdfReader(BytesIO(pdf))
        self.assertEqual(len(filled.pages), 1)
        text = filled.pages[0].extract_text()
        for piece in ("Form 8813", "Rev. December 2026", "2026", "27.75", "Example Partners LP",
                      "1 Example Way", "Austin, TX 78701"):
            self.assertIn(piece, text)
        fields = filled.get_fields()
        self.assertEqual(fields["topmostSubform[0].Page1[0].f1_01[0]"]["/V"], "2026")
        self.assertEqual(fields["topmostSubform[0].Page1[0].Line1[0].f1_06[0]"]["/V"], "000000001")
        self.assertEqual(fields["topmostSubform[0].Page1[0].f1_07[0]"]["/V"], "27.75")
        self.assertIn("Austin, TX 78701", fields["topmostSubform[0].Page1[0].f1_08[0]"]["/V"])

    @unittest.skipUnless(PDF.is_file(), "official 2026 Form 8813 PDF not in reference folder")
    def test_filled_fiscal_year_and_review_cover(self):
        made = voucher(result=installments(start_month=7), installment=1, tax_year=2026, year_start_month=7)
        pdf = form8813.voucher_pdf(made, folder=PDF.parent, cover=True)
        reader = PdfReader(BytesIO(pdf))
        self.assertEqual(len(reader.pages), 2)
        self.assertIn("REVIEW COPY", reader.pages[0].extract_text())
        text = reader.pages[1].extract_text()
        for piece in ("07/01", "26", "06/30", "27", "9.25", "0 0 0 0 0 0 0 0 1", "Example Partners LP"):
            self.assertIn(piece, text)

    def test_wrong_voucher_or_template_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "f8813--2026.pdf"
            path.write_bytes(b"not the official form")
            made = voucher()
            with self.assertRaisesRegex(ValueError, "does not match the pinned SHA-256"):
                form8813.voucher_pdf(made, template=path)
        with self.assertRaisesRegex(ValueError, "Pass the result"):
            form8813.voucher_pdf({"form": "Form 8813"})
        with self.assertRaisesRegex(ValueError, "Pass the result"):
            form8813.voucher_values({"form": "Schedule R-1"})

    def test_voucher_values_omit_blank_fiscal_year_boxes(self):
        calendar = form8813.voucher_values(voucher(installment=1))
        self.assertEqual(set(calendar), {(1, "tax_year"), (1, "1"), (1, "2"), (1, "3")})
        fiscal = form8813.voucher_values(voucher(result=installments(start_month=7), installment=1,
                                                 tax_year=2026, year_start_month=7))
        self.assertEqual(set(fiscal), {(1, "begin_date"), (1, "begin_yy"), (1, "end_date"), (1, "end_yy"),
                                       (1, "1"), (1, "2"), (1, "3")})


if __name__ == "__main__":
    unittest.main()
