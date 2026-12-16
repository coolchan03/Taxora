"""Official Schedule A PDF field mappings and continuation behavior."""
import unittest
from io import BytesIO
from unittest.mock import patch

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

    def test_schedule_h_column14_prints_on_category_totals_row(self):
        from taxora.form1118_schedule_h_assets import compute as compute_h
        from tests.test_form1118_schedule_h_assets import request as h_request

        rows = []
        for code, country in (("PAS", "CA"), ("GEN", "GB")):
            item = row(category=code, country_code=country, apportioned_deductions="40")
            item["income"]["sales"] = "30000"
            rows.append(item)
        calculation = self._calculation(rows)
        h = compute_h(h_request())
        captured = []
        update = PdfWriter.update_page_form_field_values

        def record_fields(writer, page, fields, **kwargs):
            captured.append(dict(fields))
            return update(writer, page, fields, **kwargs)

        writer = PdfWriter()
        with patch.object(PdfWriter, "update_page_form_field_values", record_fields):
            append_pdf(writer, {"name": "Sample HOA", "ein": "12-3456789"}, calculation, h)
        self.assertEqual(captured[0]["f1_96[0]"], "")  # no column 14 on row A
        self.assertEqual(captured[0]["f1_120[0]"], "40.00")  # column 14 on Totals
        self.assertEqual(captured[0]["f1_122[0]"], "40.00")
        self.assertEqual(captured[0]["f1_123[0]"], "29960.00")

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

    def test_schedule_h_specific_interest_flows_to_schedule_a_column_13j(self):
        from taxora.form1118_schedule_h_assets import compute as compute_h
        from tests.test_form1118_schedule_h_assets import group, request as h_request
        h_data = h_request()
        h_data["nonfinancial_asset_total"] = "1200"
        h_data["nonfinancial_related_party_assets"] = "100"
        h_data["nonfinancial_specific_assets"] = "100"
        h_data["interest_nonfinancial_total"] = "50"
        h_data["interest_nonfinancial_related_party"] = "50"
        h_data["stewardship_deductions"] = "0"
        h_data["industrial_investor_damages"] = "0"
        h_data["other_asset_based_deductions"] = "0"
        h_data["groups"] = [group("PAS", "100", "200"), group("GEN", "0", "200"),
                            group("US", "100", "400")]
        h_data["groups"][0]["assets_nonfinancial_related_party_245a"] = "50"
        h_data["groups"][1]["assets_nonfinancial_related_party_other"] = "50"
        h_data["groups"][1]["assets_nonfinancial_specific_other"] = "100"
        h = compute_h(h_data)
        rows = []
        for category, country, sales in (("PAS", "CA", "30000"), ("GEN", "GB", "30025")):
            item = row(category=category, country_code=country, apportioned_deductions="0")
            item["income"]["sales"] = sales
            rows.append(item)
        calculation = self._calculation(rows)
        captured = []
        update = PdfWriter.update_page_form_field_values

        def record_fields(writer, page, fields, **kwargs):
            captured.append(dict(fields))
            return update(writer, page, fields, **kwargs)

        writer = PdfWriter()
        with patch.object(PdfWriter, "update_page_form_field_values", record_fields):
            append_pdf(writer, {"name": "Sample HOA", "ein": "12-3456789"}, calculation, h)
        self.assertEqual(captured[0]["f1_118[0]"], "25.00")
        self.assertEqual(captured[0]["f1_119[0]"], "25.00")
        self.assertEqual(captured[0]["f1_123[0]"], "30000.00")
        self.assertEqual(captured[1]["f1_118[0]"], "")
        output = BytesIO()
        writer.write(output)
        packet = PdfReader(BytesIO(output.getvalue()))
        self.assertTrue(any("Schedule H Part II line 1b interest assigned to" in
                            (page.extract_text() or "") for page in packet.pages))
        self.assertTrue(any("source=assets-gen-2025" in (page.extract_text() or "")
                            for page in packet.pages))


if __name__ == "__main__":
    unittest.main()
