"""Form 1118 Schedule H Part II official PDF mapping."""
import unittest
from io import BytesIO
from unittest.mock import patch

from pypdf import PdfReader, PdfWriter

from taxora.form1118_schedule_h_assets import compute
from taxora.form1118_schedule_h_assets_pdf import append_pdf
from tests.test_form1118_schedule_h_assets import request


class Form1118ScheduleHAssetsPdfTests(unittest.TestCase):
    def test_official_schedule_h_page_maps_supported_expenses_and_totals(self):
        result = compute(request())
        captured = []
        update = PdfWriter.update_page_form_field_values

        def record_fields(writer, page, fields, **kwargs):
            captured.append(dict(fields))
            return update(writer, page, fields, **kwargs)

        writer = PdfWriter()
        with patch.object(PdfWriter, "update_page_form_field_values", record_fields):
            append_pdf(writer, {"name": "Sample HOA", "ein": "12-3456789"}, result)
        self.assertEqual(captured[0]["c11_1[0]"], "/1")
        self.assertEqual(captured[0]["f11_5[0]"], "100.00")
        self.assertEqual(captured[0]["f11_8[0]"], "200.00")
        self.assertEqual(captured[0]["f11_41[0]"], "PAS")
        self.assertEqual(captured[0]["f11_46[0]"], "10.00")
        self.assertEqual(captured[0]["f11_49[0]"], "20.00")
        self.assertEqual(captured[0]["f11_54[0]"], "20.00")
        self.assertEqual(captured[0]["f11_57[0]"], "40.00")
        self.assertEqual(captured[0]["f11_191[0]"], "40.00")
        self.assertEqual(captured[0]["f11_182[0]"], "80.00")  # U.S. residual, non-245A deductions
        self.assertEqual(captured[0]["f11_190[0]"], "100.00")

        output = BytesIO()
        writer.write(output)
        reader = PdfReader(BytesIO(output.getvalue()))
        self.assertEqual(len(reader.pages), 1)
        self.assertIsNone(reader.get_fields())
        text = reader.pages[0].extract_text()
        self.assertIn("DRAFT - NOT FOR FILING - SCHEDULE H PART II", text)
        self.assertIn("Apportionment of Certain Deductions", text)

    def test_official_page_prints_separate_interest_bases_and_apportionments(self):
        data = request()
        data["financial_asset_total"] = "1000"
        data["interest_nonfinancial_total"] = "1000"
        data["interest_financial_total"] = "500"
        data["stewardship_deductions"] = "0"
        data["industrial_investor_damages"] = "0"
        data["other_asset_based_deductions"] = "0"
        from tests.test_form1118_schedule_h_assets import group
        data["groups"] = [group("PAS", "100", "300", "0", "100"),
                          group("GEN", "0", "200", "0", "300"),
                          group("US", "100", "300", "0", "600")]
        calculation = compute(data)
        captured = []
        update = PdfWriter.update_page_form_field_values

        def record_fields(writer, page, fields, **kwargs):
            captured.append(dict(fields))
            return update(writer, page, fields, **kwargs)

        writer = PdfWriter()
        with patch.object(PdfWriter, "update_page_form_field_values", record_fields):
            append_pdf(writer, {"name": "Sample HOA", "ein": "12-3456789"}, calculation)
        values = captured[0]
        self.assertEqual(values["f11_3[0]"], "1000.00")
        self.assertEqual(values["f11_4[0]"], "500.00")
        self.assertEqual(values["f11_44[0]"], "100.00")  # PAS 245A, nonfinancial interest
        self.assertEqual(values["f11_49[0]"], "100.00")  # PAS 245A total interest
        self.assertEqual(values["f11_52[0]"], "300.00")  # PAS other, nonfinancial interest
        self.assertEqual(values["f11_53[0]"], "50.00")  # PAS other, financial interest
        self.assertEqual(values["f11_57[0]"], "350.00")  # PAS other total interest
        self.assertEqual(values["f11_60[0]"], "400.00")  # PAS total nonfinancial interest
        self.assertEqual(values["f11_61[0]"], "50.00")
        self.assertEqual(values["f11_65[0]"], "450.00")
        self.assertEqual(values["f11_191[0]"], "200.00")

    def test_official_page_reports_specific_interest_and_net_fungible_line_two(self):
        data = request()
        data["nonfinancial_asset_total"] = "1200"
        data["nonfinancial_related_party_assets"] = "100"
        data["nonfinancial_specific_assets"] = "100"
        data["interest_nonfinancial_total"] = "50"
        data["interest_nonfinancial_related_party"] = "50"
        from tests.test_form1118_schedule_h_assets import group
        data["groups"] = [group("PAS", "100", "200"), group("GEN", "0", "200"),
                          group("US", "100", "400")]
        data["groups"][0]["assets_nonfinancial_related_party_245a"] = "50"
        data["groups"][1]["assets_nonfinancial_related_party_other"] = "50"
        data["groups"][1]["assets_nonfinancial_specific_other"] = "100"
        result = compute(data)
        captured = []
        update = PdfWriter.update_page_form_field_values

        def record_fields(writer, page, fields, **kwargs):
            captured.append(dict(fields))
            return update(writer, page, fields, **kwargs)

        writer = PdfWriter()
        with patch.object(PdfWriter, "update_page_form_field_values", record_fields):
            append_pdf(writer, {"name": "Sample HOA", "ein": "12-3456789"}, result)
        self.assertEqual(captured[0]["f11_3[0]"], "50.00")
        self.assertEqual(captured[0]["f11_11[0]"], "50.00")
        self.assertEqual(captured[0]["f11_19[0]"], "")
        self.assertEqual(captured[0]["f11_35[0]"], "")


if __name__ == "__main__":
    unittest.main()
