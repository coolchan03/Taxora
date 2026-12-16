"""Official Schedule A PDF field mappings and continuation behavior."""
import unittest
from io import BytesIO

from pypdf import PdfReader, PdfWriter

from taxora.form1118_schedule_a import DEDUCTION_COLUMNS, INCOME_COLUMNS, compute
from taxora.form1118_schedule_a_pdf import append_pdf
from tests.test_form1118_schedule_a import row


class Form1118ScheduleAPdfTests(unittest.TestCase):
    def _calculation(self, rows):
        return compute(rows)

    def test_official_page_maps_income_deductions_codes_and_totals(self):
        income = dict.fromkeys(INCOME_COLUMNS, "0")
        income.update(section_951_inclusions="1000", section_78_gross_up="100", dividends="200",
                      interest="100", rents_royalties_licenses="500", sales="2000",
                      services="600", currency_gain="50", other_income="150")
        deductions = dict.fromkeys(DEDUCTION_COLUMNS, "0")
        deductions.update(dividends_received="20", section_250_fdii="30", section_250_gilti="40",
                          rental_depreciation_depletion_amortization="40", rental_other_expenses="10",
                          sales_expenses="500", services_expenses="150", currency_loss="5",
                          other_allocable_deductions="25")
        calculation = self._calculation([row(income=income, deductions=deductions,
                                             currency_gain_code="988", currency_loss_code="986c",
                                             apportioned_deductions="300", net_operating_loss_deduction="80")])
        writer = PdfWriter()
        append_pdf(writer, {"name": "Sample HOA", "ein": "12-3456789"}, calculation)
        output = BytesIO()
        writer.write(output)
        reader = PdfReader(BytesIO(output.getvalue()))
        self.assertEqual(len(reader.pages), 2)
        self.assertIsNone(reader.get_fields())
        texts = [page.extract_text() or "" for page in reader.pages]
        form_text = texts[0]
        for expected in ("DRAFT - NOT FOR FILING", "Sample HOA", "12-3456789", "Unrelated code",
                         "CA", "1000.00", "100.00", "200.00", "100.00", "500.00",
                         "2000.00", "600.00", "50.00", "988", "150.00", "4700.00",
                         "20.00", "30.00", "40.00", "10.00", "500.00", "150.00",
                         "5.00", "986c", "25.00", "820.00", "300.00", "80.00",
                         "1200.00", "3500.00"):
            self.assertIn(expected, form_text)
        self.assertIn("foreign-ledger-2025", texts[1])
        self.assertIn("rental_other_expenses=10.00", texts[1])

    def test_more_than_three_rows_get_separate_official_pages(self):
        rows = []
        for index, country in enumerate(("CA", "GB", "FR", "DE")):
            item = row(foreign_taxpayer_id=f"Source{index}", country_code=country,
                       source_id=f"ledger-{country}")
            item["income"]["sales"] = str((index + 1) * 100)
            rows.append(item)
        calculation = self._calculation(rows)
        writer = PdfWriter()
        append_pdf(writer, {"name": "Sample HOA", "ein": "12-3456789"}, calculation)
        output = BytesIO()
        writer.write(output)
        reader = PdfReader(BytesIO(output.getvalue()))
        self.assertEqual(len(reader.pages), 3)  # Two official pages, one detail ledger.
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        self.assertIn("ledger-DE", text)
        self.assertIn("ledger-CA", text)
        self.assertIn("400.00", text)


if __name__ == "__main__":
    unittest.main()
