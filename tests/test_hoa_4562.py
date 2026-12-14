"""references/federal/irs/2025/ i4562--2025.pdf pp. 5–6, 11, f4562--2025.pdf,
p946--2025.pdf tables A-1, A-2 and A-5, i1120h--2025.pdf p. 7 line 14.
"""
from io import BytesIO
import unittest

from pypdf import PdfReader
from taxora.corporate_4562 import compute
from taxora.hoa_pdf import review_pdf
from tests.test_hoa_pdf import sample


def inventory():
    return dict(reviewed=True, assets=[
        dict(id="Pump", placed="2025-03-01", years=5, basis="1000", treatment="2025-01-19"),
        dict(id="Desk", placed="2024-01-01", years=5, basis="100", treatment="HY"),
    ])


class DepreciationTests(unittest.TestCase):
    def test_review_pdf(self):
        # 400 bonus + 600 * 20% + 100 * 32% = 552.
        data = sample()
        data["form_4562"] = inventory()
        with self.assertRaisesRegex(ValueError, "552.00"):
            review_pdf(**data)
        data["inputs"].update(depreciation="552", estimated_payments="0")
        pdf = PdfReader(BytesIO(review_pdf(**data)))
        fields = {k.split(".")[-1]: v.get("/V") for k, v in pdf.get_fields().items()
                  if k.startswith("Form4562.")}
        for key, value in {"f1_22":"400.00", "f1_25":"32.00", "f1_33":"600.00",
                           "f1_34":"5", "f1_35":"HY", "f1_36":"200 DB",
                           "f1_37":"120.00", "f2_2":"552.00"}.items():
            self.assertEqual(fields[key + "[0]"], value)

    def test_convention_before_bonus(self):
        data = inventory()
        first, last = data["assets"]
        first.update(basis="600", treatment="ineligible")
        last.update(placed="2025-11-01", treatment="2025-01-20", basis="400")
        # Exactly 40% keeps HY. 400 fully expensed + 600 * 20%.
        fields, total = compute(data)
        self.assertEqual((fields[35], total), ("HY", 520))
        last["basis"] = "401"
        # 401 fully expensed + 600 * Q1 rate of 35%.
        fields, total = compute(data)
        self.assertEqual((fields[35], total), ("MQ", 611))
        last.update(treatment="ineligible", basis="500")
        # Q1 and Q4 in same class, 210 + 500 * 5%.
        fields, total = compute(data)
        self.assertEqual((fields[33], fields[37], total), (1100, 235, 235))

    def test_invalid_inventory(self):
        for changes in (dict(id="desk"), dict(placed="2026-01-01"), dict(years=4),
                        dict(basis="-1"), dict(treatment="2025-05-01"), dict(treatment="HY")):
            data = inventory()
            data["assets"][0].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                compute(data)
