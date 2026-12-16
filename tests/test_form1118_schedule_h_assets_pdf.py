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

        output = BytesIO()
        writer.write(output)
        reader = PdfReader(BytesIO(output.getvalue()))
        self.assertEqual(len(reader.pages), 1)
        self.assertIsNone(reader.get_fields())
        text = reader.pages[0].extract_text()
        self.assertIn("DRAFT - NOT FOR FILING - SCHEDULE H PART II", text)
        self.assertIn("Apportionment of Certain Deductions", text)


if __name__ == "__main__":
    unittest.main()
