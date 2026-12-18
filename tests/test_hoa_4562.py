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
    def test_section179_carryover_without_current_assets(self):
        # i4562--2025.pdf p. 5 lines 10–13. 75 prior less 30 allowed leaves 45.
        election = dict(confirmed=True, eligible={}, active_income="30", carryover="75")
        data = dict(reviewed=True, assets=[], section179=election)
        fields, total = compute(data)
        self.assertEqual((fields[5], fields[18], fields[20], fields[21], total), (0, 75, 30, 45, 30))
        election["active_income"] = "-100"
        fields, total = compute(data)
        self.assertEqual((fields[19], fields[21], total), (0, 75, 0))
        election["carryover"] = "0"
        with self.assertRaisesRegex(ValueError, "carryover"):
            compute(data)

    def test_section179_carryover_and_basis(self):
        # references/federal/irs/2025/i4562--2025.pdf pp. 4–5, lines 6–13.
        data = inventory()
        data["section179"] = dict(confirmed=True, eligible={"Pump": "200"},
                                  active_income="150", carryover="25")
        fields, total = compute(data)
        # 225 available, 150 allowed, 75 carried. Remaining 800 gives 320 bonus + 96 HY.
        self.assertEqual((fields[5], fields[11], fields[20], fields[21]), (1000, 200, 150, 75))
        self.assertEqual((fields[22], fields[37], total), (320, 96, 598))
        draft = sample()
        draft["inputs"].update(depreciation="598", estimated_payments="0")
        pdf = PdfReader(BytesIO(review_pdf(**draft, form_4562=data)))
        printed = {k.split(".")[-1]: v.get("/V") for k, v in pdf.get_fields().items()
                   if k.startswith("Form4562.")}
        self.assertEqual(printed["f1_9[0]"], "Pump")
        self.assertEqual(printed["f1_21[0]"], "75.00")
        self.assertEqual(printed["f2_2[0]"], "598.00")

    def test_section179_phaseout_includes_unelected_cost(self):
        data = inventory()
        data["assets"][1].update(placed="2025-01-02", treatment="ineligible", basis="6498900")
        election = dict(confirmed=True, eligible={"Pump": "100", "Desk": "0"},
                        active_income="1000", carryover="0")
        data["section179"] = election
        fields, _ = compute(data)
        self.assertEqual(fields[8], 100)
        election["eligible"]["Pump"] = "101"
        with self.assertRaisesRegex(ValueError, "line 5"):
            compute(data)

    def test_section179_continuation(self):
        # f4562--2025.pdf Part I line 6. 45 assets at 10 each fully expensed.
        assets = [dict(inventory()["assets"][0], id=f"Pump{i:02}", basis="10") for i in range(45)]
        election = dict(confirmed=True, eligible={a["id"]: "10" for a in assets},
                        active_income="500", carryover="0")
        draft = sample()
        draft["inputs"].update(depreciation="450", estimated_payments="0")
        draft["form_4562"] = dict(reviewed=True, assets=assets, section179=election)
        pdf = PdfReader(BytesIO(review_pdf(**draft)))
        pages = [p.extract_text() for p in pdf.pages[-2:]]
        for page in pages:
            self.assertIn("Form 4562 line 6", page)
            self.assertIn("Synthetic HOA", page)
        self.assertIn("Total 450.00 450.00", " ".join(pages[-1].split()))
        for asset in assets:
            self.assertEqual("".join(pages).count(asset["id"]), 1)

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
