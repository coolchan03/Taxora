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
    def test_refund_instructions(self):
        from hashlib import sha256
        from taxora.hoa_pdf import FORM
        source = FORM.with_name("i1120h--2025.pdf")
        self.assertEqual(sha256(source.read_bytes()).hexdigest(),
                         "7d858eda25a2ffba81ebb9f2c1d03b101090bf3c215c8bf1359e6d9230d4428c")

    def test_refund_split(self):
        data = sample()
        data["inputs"]["estimated_payments"] = "500"
        # 500 paid less 240 tax leaves 260. Credit 60 and refund 200.
        with self.assertRaisesRegex(ValueError, "26"):
            review_pdf(**data)
        bank = dict(routing="011000015", account="00A-123", kind="savings",
                    domestic_institution=True, ein_received=True)
        split = dict(credit="60", refund="200", deposit=bank)
        def fields(direction):
            pdf = PdfReader(BytesIO(review_pdf(**data, overpayment=direction)))
            return {k.split(".")[-1]: v.get("/V") for k, v in pdf.get_fields().items()}
        result = fields(split)
        for field, expected in {"f1_47":"260.00", "f1_48":"60.00", "f1_49":"200.00",
                                "f1_51":"011000015", "c1_11":"/2", "f1_52":"00A-123"}.items():
            self.assertEqual(result[field + ("[1]" if field == "c1_11" else "[0]")], expected)
        self.assertEqual(fields(dict(credit="260", refund="0"))["f1_48[0]"], "260.00")
        self.assertEqual(fields(dict(credit="0", refund="260"))["f1_49[0]"], "260.00")
        for bad in (dict(split, credit="59.99"), dict(split, credit="-1", refund="261"),
                    dict(split, credit="260", refund="0")):
            with self.assertRaises(ValueError):
                fields(bad)
        for change in (dict(routing="130000000"), dict(account="1"*18), dict(kind="both"),
                       dict(ein_received=False), dict(domestic_institution=False), dict(account="----")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                fields(dict(split, deposit=dict(bank, **change)))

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
