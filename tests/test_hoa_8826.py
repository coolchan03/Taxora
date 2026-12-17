"""references/federal/irs/2025/f8826--2017-09.pdf pp. 1–2, f3800--2025.pdf p. 3 line 1e."""
from io import BytesIO
import unittest
from pypdf import PdfReader
from taxora.form8826 import compute
from taxora.hoa_pdf import review_pdf, review_text
from tests.test_hoa_pdf import sample


def access_sample():
    data = sample()
    data["inputs"].update(tax_credits="100.25", estimated_payments="0")
    data["credit_rows"] = [dict(form="3800", amount="100.25", source_id="Access", reviewed=True)]
    data["form_3800"] = [dict(line="1e", amount="100.25", applied="100.25", reviewed=True)]
    data["form_8826"] = dict(receipts="1000000", employees=31, reviewed=True, expenses=[
        dict(kind="barrier", amount="300", facility_date="1990-11-05"),
        dict(kind="visual", amount="150.50")])
    return data


class AccessTests(unittest.TestCase):
    def test_single_credit_limited_to_tax(self):
        data = access_sample()
        del data["credit_rows"], data["form_3800"]
        data["form_8826"]["expenses"] = [dict(kind="audio", amount="1250")]
        data["inputs"]["tax_credits"] = "240"
        data["inputs"]["estimated_payments"] = "0"
        # 500 generated less 240 allowed leaves 260.
        text = review_text(**data)["text"]
        self.assertIn("carryforward: 260.00", text)
        data["inputs"]["tax_credits"] = "200"
        with self.assertRaisesRegex(ValueError, "line 21"):
            review_text(**data)
    def test_limits(self):
        data = access_sample()["form_8826"]
        self.assertEqual(str(compute(data)[8]), "100.25")
        data["receipts"] = "1000000.01"
        with self.assertRaisesRegex(ValueError, "small business"):
            compute(data)
        data["employees"] = 30
        for amount, expected in (("250", "0.00"), ("250.01", "0.01"), ("11000", "5000.00")):
            data["expenses"] = [dict(kind="equipment", amount=amount)]
            self.assertEqual(str(compute(data)[6]), expected)

    def test_review_blocks(self):
        data = access_sample()
        data["form_8826"]["expenses"][0]["facility_date"] = "1990-11-06"
        with self.assertRaisesRegex(ValueError, "Barrier"):
            review_text(**data)
        data = access_sample()
        data["form_8826"]["expenses"][0]["amount"] = "301"
        with self.assertRaisesRegex(ValueError, "line 1e"):
            review_text(**data)
        data["form_8826"]["reviewed"] = False
        with self.assertRaisesRegex(ValueError, "double benefit"):
            review_text(**data)

    def test_attachment(self):
        # (450.50 - 250) / 2 = 100.25. Tax 240 - 100.25 = 139.75.
        data = access_sample()
        result = review_text(**data)
        self.assertEqual(result["lines"]["24"], "139.75")
        self.assertEqual(result["open_items"], [])
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = {k.split(".")[-1]: v.get("/V") for k, v in reader.get_fields().items()
                  if k.startswith("Form8826.")}
        for index, expected in ((3, "450"), (4, "50"), (9, "100"), (10, "25"), (13, "100"), (14, "25")):
            self.assertEqual(fields[f"f1_{index}[0]"], expected)
