"""IRS 2025 Form 1120-H MeF assurance testing (ATS) scenario 10, Lurker Oaks HOA.

Figures come from the IRS test return ty2025-form-1120-h-scenario-10.pdf (irs.gov/pub/irs-efile).
It is IRS test data, not a real taxpayer. The scenario leaves items B, C and D (exempt function
income and expenditures) blank, so it would not pass the 60% gross income test; the line
arithmetic is checked here, and the review path is checked to refuse it on qualification.
"""
import unittest
from decimal import Decimal

from taxora.hoa_pdf import review_text
from taxora.rules import calculate
from tests.test_form1120h_2025 import inputs
from tests.test_hoa_pdf import sample

# Residential real estate association; amounts as printed on the scenario.
SCENARIO = dict(dividends="1000100", rents="9000000", wages="1000000", repairs="1000000",
                rent_expense="1000000")
EXPECTED = {"line8": "10000100", "line16": "3000000", "line17": "7000100", "line18": "100",
            "line19": "7000000", "line20": "2100000", "line22": "2100000", "line23g": "0",
            "line24": "2100000", "line25": "0"}


class AtsScenario10(unittest.TestCase):
    def test_lines_match_the_scenario(self):
        lines = calculate(2025, "1120-H", inputs(**SCENARIO)).lines
        for key, value in EXPECTED.items():
            self.assertEqual(Decimal(lines[key]), Decimal(value), key)

    def test_review_refuses_without_exempt_function_income(self):
        data = sample()
        data["inputs"] = inputs(**SCENARIO)
        data["items"] = [dict(label="Dividends", category="nonmember_payment", amount="1000100"),
                         dict(label="Rents", category="nonmember_payment", amount="9000000")]
        data["expenditures"] = "3000000"
        data["qualifying_expenditures"] = "0"
        with self.assertRaisesRegex(ValueError, "qualification"):
            review_text(**data)


if __name__ == "__main__":
    unittest.main()
