"""Official 2025 Form 1118 Schedule H Part III PDF mapping."""
import unittest
from io import BytesIO
from unittest.mock import patch

from pypdf import PdfReader, PdfWriter

from taxora.form1118_schedule_h_part_iii import compute
from taxora.form1118_schedule_h_part_iii_pdf import append_pdf
from tests.test_form1118_schedule_h_part_iii import request


class Form1118ScheduleHPartIIIPdfTests(unittest.TestCase):
    def test_official_page_maps_product_damages_by_category_and_residual(self):
        calculation = compute(request(), statutory_categories={"PAS", "GEN"})
        captured = []
        update = PdfWriter.update_page_form_field_values

        def record_fields(writer, page, fields, **kwargs):
            captured.append(dict(fields))
            return update(writer, page, fields, **kwargs)

        writer = PdfWriter()
        with patch.object(PdfWriter, "update_page_form_field_values", record_fields):
            append_pdf(writer, calculation)
        values = captured[0]
        self.assertEqual(values["f12_4[0]"], "1000.00")
        self.assertEqual(values["f12_7[0]"], "1000.00")
        self.assertEqual(values["f12_8[0]"], "GEN")
        self.assertEqual(values["f12_19[0]"], "125.00")
        self.assertEqual(values["f12_22[0]"], "125.00")
        self.assertEqual(values["f12_26[0]"], "125.00")
        self.assertEqual(values["f12_29[0]"], "")
        self.assertEqual(values["f12_30[0]"], "PAS")
        self.assertEqual(values["f12_41[0]"], "250.00")
        self.assertEqual(values["f12_44[0]"], "250.00")
        self.assertEqual(values["f12_128[0]"], "625.00")
        self.assertEqual(values["f12_131[0]"], "625.00")
        self.assertEqual(values["f12_139[0]"], "")

        output = BytesIO()
        writer.write(output)
        reader = PdfReader(BytesIO(output.getvalue()))
        self.assertEqual(len(reader.pages), 1)
        self.assertIsNone(reader.get_fields())
        text = reader.pages[0].extract_text()
        self.assertIn("DRAFT - NOT FOR FILING - SCHEDULE H PART III", text)

    def test_officer_compensation_and_245a_split_map_to_official_columns(self):
        data = request()
        data["claims"] = [{
            "claim_id": "officer-comp-1", "claim_type": "officers_compensation",
            "income_class": "all gross income supported by officer services",
            "expense": "1000", "gross_income_by_group": {
                "PAS": "2000", "GEN": "1000", "US": "5000"},
            "section_245a_gross_income_by_group": {"PAS": "500", "GEN": "0", "US": "2500"},
            "reasonable_method_reviewed": True, "source_id": "payroll-1",
            "gross_income_source_id": "income-1", "reviewed": True,
        }]
        calculation = compute(data, statutory_categories={"PAS", "GEN"})
        captured = []
        update = PdfWriter.update_page_form_field_values

        def record_fields(writer, page, fields, **kwargs):
            captured.append(dict(fields))
            return update(writer, page, fields, **kwargs)

        writer = PdfWriter()
        with patch.object(PdfWriter, "update_page_form_field_values", record_fields):
            append_pdf(writer, calculation)
        values = captured[0]
        self.assertEqual(values["f12_1[0]"], "1000.00")
        self.assertEqual(values["f12_7[0]"], "1000.00")
        self.assertEqual(values["f12_16[0]"], "125.00")
        self.assertEqual(values["f12_22[0]"], "125.00")
        self.assertEqual(values["f12_36[0]"], "62.50")
        self.assertEqual(values["f12_38[0]"], "187.50")
        self.assertEqual(values["f12_44[0]"], "187.50")
        self.assertEqual(values["f12_123[0]"], "312.50")
        self.assertEqual(values["f12_125[0]"], "312.50")
        self.assertEqual(values["f12_131[0]"], "312.50")
        self.assertEqual(values["f12_139[0]"], "375.00")


if __name__ == "__main__":
    unittest.main()
