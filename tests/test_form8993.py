"""2025 Form 8993 reviewed-input calculations, hand-checked from IRS instructions."""
from decimal import Decimal
from hashlib import sha256
from urllib.parse import urlsplit
import unittest

from taxora.form8993 import FORM_SOURCE, INSTRUCTIONS_SOURCE, compute
from taxora.reference_files import reference_path


def workpaper(**updates):
    data = {
        "exclusions": {key: ("100000.00" if key == "2a" else "0.00")
                       for key in ("2a", "2b", "2c", "2d", "2e", "2f", "2g", "2h")},
        "dei_allocable_deductions": "100000.00",
        "qbai": "2000000.00", "partnership_qbai": "0.00",
        "foreign_receipts": {"general": "400000.00", "intangible": "100000.00", "services": "100000.00"},
        "partnership_foreign_receipts": {"general": "0.00", "intangible": "0.00", "services": "0.00"},
        "foreign_cogs": {"general": "200000.00", "intangible": "0.00", "services": "0.00"},
        "partnership_foreign_cogs": {"general": "0.00", "intangible": "0.00", "services": "0.00"},
        "foreign_allocable_deductions": {"general": "40000.00", "intangible": "0.00", "services": "0.00"},
        "partnership_foreign_allocable_deductions": {"general": "0.00", "intangible": "0.00", "services": "0.00"},
        "interest_deductions": "30000.00", "research_deductions": "10000.00",
        "other_apportioned_deductions": "20000.00", "partnership_other_apportioned_deductions": "0.00",
        "gilti_inclusion": "100000.00", "section78_gilti_grossup": "10000.00", "reviewed": True,
    }
    data.update(updates)
    return data


class Form8993Tests(unittest.TestCase):
    def test_2025_source_pins_and_full_hand_calculated_deduction(self):
        for source in (FORM_SOURCE, INSTRUCTIONS_SOURCE):
            name = urlsplit(source.url).path.rsplit("/", 1)[-1]
            self.assertEqual(sha256(reference_path("federal", "irs", "2025", name).read_bytes()).hexdigest(),
                             source.sha256)
        result = compute(workpaper=workpaper(), form1120_line11="1000000.00",
                         taxable_income_without_section250="500000.00")
        lines = result["lines"]
        self.assertEqual((lines[3], lines[4], lines[5], lines[6], lines["7a"], lines[8]),
                         (100000, 900000, 100000, 800000, 200000, 600000))
        self.assertEqual((lines["9c"], lines["10c"], lines[11], lines[18], lines[19]),
                         (600000, 200000, 400000, 100000, 300000))
        self.assertEqual((lines[20], lines[21], lines[22], lines[23]),
                         (Decimal("0.375"), 225000, 100000, 325000))
        self.assertEqual((lines[24], lines[25], lines[26], lines[27], lines[28], lines[29]),
                         (500000, 0, 0, 0, 84375, 55000))
        self.assertEqual(result["section250_deduction"], 139375)

    def test_taxable_income_limitation_allocates_reduction_between_fdii_and_gilti(self):
        result = compute(workpaper=workpaper(), form1120_line11="1000000.00",
                         taxable_income_without_section250="250000.00")
        lines = result["lines"]
        self.assertEqual((lines[25], lines[26], lines[27]), (75000, Decimal("51923.08"), Decimal("23076.92")))
        self.assertEqual((lines[28], lines[29], result["section250_deduction"]),
                         (Decimal("64903.85"), Decimal("43461.54"), Decimal("108365.39")))

    def test_zero_dei_and_zero_gilti_yield_no_section250_deduction(self):
        data = workpaper()
        data.update({"exclusions": {key: "0.00" for key in ("2a", "2b", "2c", "2d", "2e", "2f", "2g", "2h")},
                     "dei_allocable_deductions": "1000000.00", "foreign_receipts": {
            "general": "0", "intangible": "0", "services": "0"}, "gilti_inclusion": "0",
                     "foreign_cogs": {"general": "0", "intangible": "0", "services": "0"},
                     "foreign_allocable_deductions": {"general": "0", "intangible": "0", "services": "0"},
                     "interest_deductions": "0", "research_deductions": "0",
                     "other_apportioned_deductions": "0", "section78_gilti_grossup": "0"})
        result = compute(workpaper=data, form1120_line11="100.00",
                         taxable_income_without_section250="0.00")
        self.assertEqual((result["lines"][6], result["lines"][20], result["lines"][28], result["lines"][29]),
                         (0, 0, 0, 0))

    def test_refuses_inconsistent_exclusions_allocations_and_unreviewed_inputs(self):
        data = workpaper()
        data["exclusions"]["2a"] = "1000001"
        with self.assertRaisesRegex(ValueError, "exclusions exceed"):
            compute(workpaper=data, form1120_line11="1000000", taxable_income_without_section250="1")
        data = workpaper()
        data["foreign_cogs"]["general"] = "500000"
        with self.assertRaisesRegex(ValueError, "COGS exceeds"):
            compute(workpaper=data, form1120_line11="1000000", taxable_income_without_section250="1")
        data = workpaper(reviewed=False)
        with self.assertRaisesRegex(ValueError, "reviewed"):
            compute(workpaper=data, form1120_line11="1000000", taxable_income_without_section250="1")

    def test_computed_form_8993_populates_official_pinned_pdf(self):
        from io import BytesIO
        from pypdf import PdfReader, PdfWriter
        from taxora.form8993 import append_pdf
        result = compute(workpaper=workpaper(), form1120_line11="1000000.00",
                         taxable_income_without_section250="500000.00")
        writer = PdfWriter()
        append_pdf(writer, {"name": "SYNTHETIC CORP", "ein": "00-0000000"}, result)
        stream = BytesIO()
        writer.write(stream)
        reader = PdfReader(BytesIO(stream.getvalue()))
        fields = {key.rsplit(".", 1)[-1]: value.get("/V")
                  for key, value in reader.get_fields().items() if key.startswith("Form8993.")}
        self.assertEqual(len(reader.pages), 1)
        self.assertEqual(fields["f1_1[0]"], "SYNTHETIC CORP")
        self.assertEqual(fields["f1_3[0]"], "1000000.00")
        self.assertEqual(fields["f1_23[0]"], "600000.00")
        self.assertEqual(fields["f1_48[0]"], "40000.00")
        self.assertEqual(fields["f1_70[0]"], "84375.00")
        self.assertEqual(fields["f1_71[0]"], "55000.00")


if __name__ == "__main__":
    unittest.main()
