"""2025 references/federal/irs/2025/f1120h--2025.pdf, items A-E and lines 1-25."""
from io import BytesIO
import unittest

from pypdf import PdfReader
from taxora.hoa_pdf import review_pdf
from tests.test_form1120h_2025 import inputs


def sample():
    return dict(inputs=inputs(interest="1000", repairs="100", estimated_payments="200"),
                items=[dict(label="Dues", category="assessment_residential", amount="9000"),
                       dict(label="Other", category="nonmember_payment", amount="1000")],
                expenditures="1000", qualifying_expenditures="900", tax_exempt_interest="0",
                identity=dict(name="Synthetic HOA", street="1 Test St", suite="", city="Austin",
                              state="TX", country="US", zip="78701", ein="00-0000000", formed="01/01/2000"))


class ReviewTests(unittest.TestCase):
    def test_official_fields(self):
        reader = PdfReader(BytesIO(review_pdf(**sample())))
        fields = {k.split(".")[-1]: v.get("/V") for k, v in reader.get_fields().items()}
        self.assertEqual(fields["c1_5[1]"], "/2")
        self.assertIn("DRAFT", fields["f1_04[0]"])
        # (1000 - 100 - 100) x 30% = 240, less 200 paid = 40 due.
        for i, value in {13:9000, 14:900, 15:1000, 18:1000, 24:1000, 26:100,
                         35:800, 36:240, 38:240, 40:200, 45:200, 46:40, 47:0}.items():
            self.assertEqual(fields[f"f1_{i:02}[0]"], f"{value}.00")

    def test_mismatched_income(self):
        data = sample()
        data["inputs"]["interest"] = "999"
        with self.assertRaisesRegex(ValueError, "line 8"):
            review_pdf(**data)
