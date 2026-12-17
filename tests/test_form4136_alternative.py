"""2025 Form 4136 line 11 alternative-fuel credit coverage."""
from decimal import Decimal
from io import BytesIO
import unittest

from pypdf import PdfReader

from taxora.form4136 import compute
from taxora.hoa_pdf import review_pdf
from tests.test_hoa_4136 import fuel_sample


FUELS = ("lpg", "p_series", "cng", "liquefied_hydrogen", "coal_liquid",
         "biomass_liquid", "lng", "biomass_gas")


def add_claims(data, use_type="2"):
    activity = data["form_4136"]["activities"][0]
    activity["alternative_fuel_use_type"] = use_type
    for fuel in FUELS:
        unit = {"lpg": "gallons", "p_series": "gallons", "cng": "cubic_feet",
                "liquefied_hydrogen": "gallons", "coal_liquid": "gallons",
                "biomass_liquid": "gallons", "lng": "gallons", "biomass_gas": "gallons"}[fuel]
        activity[f"alternative_{fuel}_quantity"] = "100"
        activity[f"alternative_{fuel}_unit"] = unit
        activity[f"alternative_{fuel}_cost"] = "200.00"
    data["form_4136"]["alternative_fuel_use_reviewed"] = True


class AlternativeFuelTests(unittest.TestCase):
    def test_rates_and_gge_dge_conversions_follow_2025_instructions(self):
        data = fuel_sample()
        add_claims(data)
        main, activities = compute(data["form_4136"])
        claims = activities[0]["alternative_fuel_claims"]
        self.assertEqual(claims["11a"]["gallons"], Decimal("74"))  # 100 LPG gal / 1.353, nearest GGE
        self.assertEqual(claims["11c"]["gallons"], Decimal("1"))  # 100 cubic feet / 123.57, nearest GGE
        self.assertEqual(claims["11g"]["gallons"], Decimal("58"))  # 100 LNG gal / 1.71, nearest DGE
        self.assertEqual([claims[f"11{letter}"]["credit"] for letter in "abcdefgh"],
                         [Decimal("13.54"), Decimal("18.30"), Decimal("0.18"), Decimal("18.30"),
                          Decimal("24.30"), Decimal("24.30"), Decimal("14.09"), Decimal("18.30")])
        self.assertEqual(main["total"], sum((a["total"] for a in activities), Decimal("0.00")))

    def test_each_fuel_line_can_use_its_own_eligible_use_type(self):
        data = fuel_sample()
        add_claims(data, "2")
        data["form_4136"]["activities"][0]["alternative_cng_use_type"] = "5"
        _, activities = compute(data["form_4136"])
        claims = activities[0]["alternative_fuel_claims"]
        self.assertEqual(claims["11a"]["rate"], Decimal("0.183"))
        self.assertEqual(claims["11c"]["rate"], Decimal("0.109"))
        self.assertEqual(claims["11c"]["use_type"], "5")

    def test_mixed_activity_use_types_create_main_form_continuation(self):
        data = fuel_sample()
        first, second = data["form_4136"]["activities"]
        first.update(alternative_lpg_quantity="100", alternative_lpg_unit="gallons",
                     alternative_lpg_cost="100.00", alternative_lpg_use_type="2")
        second.update(alternative_lpg_quantity="100", alternative_lpg_unit="gallons",
                      alternative_lpg_cost="100.00", alternative_lpg_use_type="5")
        data["form_4136"]["alternative_fuel_use_reviewed"] = True
        main, _ = compute(data["form_4136"])
        self.assertIsNone(main["alternative_fuel_claims"]["11a"]["use_type"])
        self.assertEqual(len(main["alternative_fuel_statement"]), 2)
        self.assertIn("Activity 1; line 11a; type of use 2", main["alternative_fuel_statement"][0])
        data["inputs"]["fuel_credit"] = str(main["total"])
        data["overpayment"] = {"credit": "0", "refund": str(main["total"] - Decimal("40.00"))}
        pdf = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): field.get("/V")
                  for key, field in pdf.get_fields().items()}
        self.assertEqual(fields["Form4136", "f3_79[0]"], "See stmt")
        self.assertIn("Form 4136 line 11 alternative-fuel use statement",
                      " ".join(page.extract_text() or "" for page in pdf.pages))

    def test_type5_bus_rates_and_schedule_output(self):
        data = fuel_sample()
        add_claims(data, "5")
        main, activities = compute(data["form_4136"])
        claims = activities[0]["alternative_fuel_claims"]
        self.assertEqual([claims[f"11{letter}"]["rate"] for letter in "abcdefgh"],
                         [Decimal("0.109"), Decimal("0.110"), Decimal("0.109"), Decimal("0.110"),
                          Decimal("0.170"), Decimal("0.170"), Decimal("0.169"), Decimal("0.110")])
        data["inputs"]["fuel_credit"] = str(main["total"])
        data["overpayment"] = {"credit": "0", "refund": str(main["total"] - Decimal("40.00"))}
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): field.get("/V")
                  for key, field in reader.get_fields().items()}
        for form, start in (("Form4136", 79), ("Form4136A1", 29)):
            self.assertEqual(fields[form, f"f3_{start}[0]"], "5")
            self.assertEqual(fields[form, f"f3_{start + 3}[0]"], "200")
            self.assertEqual(fields[form, f"f3_{start + 5}[0]"], "8")
            self.assertEqual(fields[form, f"f3_{start + 6}[0]"], "07")
        self.assertIn("Bus", reader.pages[3].extract_text())

    def test_line11_requires_review_valid_fuel_units_and_supported_use(self):
        data = fuel_sample()
        add_claims(data)
        data["form_4136"]["alternative_fuel_use_reviewed"] = False
        with self.assertRaisesRegex(ValueError, "ultimate-purchaser status"):
            compute(data["form_4136"])
        data["form_4136"]["alternative_fuel_use_reviewed"] = True
        data["form_4136"]["activities"][0]["alternative_fuel_use_type"] = "3"
        with self.assertRaisesRegex(ValueError, "permitted alternative-fuel type"):
            compute(data["form_4136"])
        data["form_4136"]["activities"][0]["alternative_fuel_use_type"] = "2"
        data["form_4136"]["activities"][0]["alternative_lpg_unit"] = "liters"
        with self.assertRaisesRegex(ValueError, "supported measurement unit"):
            compute(data["form_4136"])


if __name__ == "__main__":
    unittest.main()
