"""references/federal/irs/2025/ f4136--2025.pdf pp. 1, 4, f4136sa--2025.pdf,
i4136--2025.pdf pp. 1–4 and i1120h--2025.pdf p. 7 line 23e.
"""
from io import BytesIO
import unittest
from pypdf import PdfReader
from taxora.form4136 import compute
from taxora.hoa_pdf import review_pdf, review_text
from tests.test_hoa_pdf import sample


def fuel_sample():
    data = sample()
    first = dict(code="561730", make="Alpha", model="A1", equipment="Mower",
                 gas_gallons="100", gas_cost="312.50", diesel_gallons="0", diesel_cost="0")
    second = dict(code="238910", make="Beta", model="B2", equipment="Loader",
                  gas_gallons="0", gas_cost="0", diesel_gallons="200", diesel_cost="690.15")
    data["form_4136"] = dict(reviewed=True, activities=[first, second])
    data["inputs"]["fuel_credit"] = "66.90"
    data["overpayment"] = dict(credit="0", refund="26.90")
    return data


class FuelTests(unittest.TestCase):
    def test_multiple_activities(self):
        # 100 x .183 + 200 x .243 = 66.90. Payments 266.90 less 240 tax = 26.90.
        data = fuel_sample()
        review = review_text(**data)
        self.assertEqual(review["lines"]["25"], "26.90")
        reader = PdfReader(BytesIO(review_pdf(**data)))
        self.assertEqual(len(reader.pages), 13)
        fields = {(k.split(".")[0], k.split(".")[-1]): v.get("/V") for k, v in reader.get_fields().items()}
        for key, value in {"f1_3":"2", "f1_6":"238910", "f1_7":"Beta", "f1_12":"100",
                           "f1_21":"50", "f1_64":"2", "f1_66":"200", "f1_71":"15",
                           "f4_124":"66", "f4_125":"90"}.items():
            self.assertEqual(fields["Form4136", key + "[0]"], value)
        self.assertEqual(fields["Form4136A1", "f4_39[0]"], "18")
        self.assertEqual(fields["Form4136A2", "f4_40[0]"], "60")
        self.assertEqual(fields["topmostSubform[0]", "f1_43[0]"], "66.90")

    def test_single_and_rounding(self):
        data = fuel_sample()
        data["form_4136"]["activities"].pop()
        data["form_4136"]["activities"][0]["gas_gallons"] = "5"
        data["inputs"]["fuel_credit"] = "0.92"
        del data["overpayment"]
        self.assertEqual(len(PdfReader(BytesIO(review_pdf(**data))).pages), 5)

    def test_invalid_claim(self):
        data = fuel_sample()
        data["inputs"]["fuel_credit"] = "67"
        with self.assertRaisesRegex(ValueError, "23e"):
            review_text(**data)
        for changes in (dict(code="ABC123"), dict(gas_cost="0"), dict(gas_gallons="-1"),
                        dict(diesel_cost="1"), dict(equipment=""), dict(gas_gallons="NaN")):
            claim = fuel_sample()["form_4136"]
            claim["activities"][0].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                compute(claim)
        with self.assertRaises(ValueError):
            compute(dict(fuel_sample()["form_4136"], reviewed=False))
