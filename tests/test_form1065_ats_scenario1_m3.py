"""IRS 2025 Form 1065 MeF ATS scenario 1 (Sam Starling LLP): Schedule M-3 Parts I-III and Form 8825.

Figures from TY25 Form 1065 ATS scenario 1 (irs.gov/pub/irs-wi/ty25-f1065-ats-scenario01.pdf, read
2026-12-24); IRS test data, not client data. The scenario leaves Part II line 21a columns (b) and (c)
and line 21g columns (b) and (c) blank, with 10,000 in line 21a column (a) and line 21g column (d).
The Schedule M-3 instructions say to "Reverse the amount reported in column (a) in column (b) or (c)"
and report the tax amount on lines 21b-21g, so the test enters the reversal (-10,000 on line 21a and
+10,000 on line 21g, both column (c)); the totals on lines 23 and 26 are the scenario's.
"""
import unittest
from decimal import Decimal as D

from taxora.form1065_m3_part23 import PART2_INPUT_ROWS, PART3_INPUT_ROWS
from taxora.form1065_m3_return import build

Z = {"a": "0", "b": "0", "c": "0", "d": "0"}


def raw():
    part2 = {k: dict(Z) for k in PART2_INPUT_ROWS}
    part2["21a"] = {"a": "10000", "b": "0", "c": "-10000", "d": "0"}
    part2["21g"] = {"a": "0", "b": "0", "c": "10000", "d": "10000"}
    part2["25"] = {"a": "134385259", "b": "0", "c": "0", "d": "134385259"}
    part3 = {k: dict(Z) for k in PART3_INPUT_ROWS}
    part3["6"] = {"a": "1550256", "b": "0", "c": "-775128", "d": "775128"}
    part3["9"] = {"a": "0", "b": "0", "c": "22675031", "d": "22675031"}
    part3["25"] = {"a": "11409606", "b": "-4116715", "c": "0", "d": "7292891"}
    part1 = {"line4a_worldwide_income": "121435397", "line5a_foreign_entity_income": "0",
             "line5b_foreign_entity_loss": "0", "line6a_us_entity_income": "0", "line6b_us_entity_loss": "0",
             "line7a_other_foreign_disregarded_income_loss": "0", "line7b_other_us_disregarded_income_loss": "0",
             "line8_consolidation_adjustments": "0", "line9_period_adjustment": "0",
             "line10_other_adjustments": "0", "reported_line11": "121435397"}
    return {"part1": part1, "part2": part2, "part3": part3}


class AtsScenario1M3(unittest.TestCase):
    def test_parts_2_and_3_match_the_scenario(self):
        r = build(raw(), analysis_line1="103652209", schedule_m1_line1=None, total_assets_end="108367919")
        self.assertEqual(r["part1"]["line11"], D("121435397.00"))
        p3 = r["part3"]["31"]
        self.assertEqual((p3["a"], p3["b"], p3["c"], p3["d"]),
                         (D("12959862"), D("-4116715"), D("21899903"), D("30743050")))
        p2 = r["part2"]
        self.assertEqual((p2["23"]["a"], p2["23"]["d"]), (D("10000"), D("10000")))
        self.assertEqual((p2["24"]["a"], p2["24"]["b"], p2["24"]["c"], p2["24"]["d"]),
                         (D("-12959862"), D("4116715"), D("-21899903"), D("-30743050")))
        self.assertEqual((p2["26"]["a"], p2["26"]["b"], p2["26"]["c"], p2["26"]["d"]),
                         (D("121435397"), D("4116715"), D("-21899903"), D("103652209")))

    def test_analysis_line_1_must_match(self):
        with self.assertRaises(ValueError):
            build(raw(), analysis_line1="103652210", schedule_m1_line1=None, total_assets_end="108367919")



class AtsScenario1Form8825(unittest.TestCase):
    """Form 8825: one property (125 Modernized Street, type 8, 365 fair rental days), gross rents 1,234,900,
    utilities 1,013,500, depreciation 18,275; line 23 = Schedule K line 2 = 203,125. The scenario gives type
    code 8 (Other) with no description; the form asks for one, so the test enters a placeholder."""
    def test_line_23(self):
        from taxora.form8825 import calculate
        from taxora.individual_payroll import digest
        amounts = {k: "0" for k in ("2b", "3", "4", "5", "6", "7", "8", "9", "10", "11", "13", "15", "16", "17")}
        amounts.update({"2a": "1234900", "12": "1013500", "14": "18275"})
        x = {"tax_year": 2025, "filer": "partnership", "schedule_m3_required": True, "properties": [
                {"property_id": "A", "activity_id": "ACT1", "address": "125 Modernized Street, Newton NV 89510",
                 "type_code": 8, "type_description": "Other rental real estate", "other_information_code": None,
                 "fair_rental_days": 365, "personal_use_days": 0, "amounts": amounts, "schedule_a": []}],
             "form_4797_gains": [], "pass_through_items": [], "source_id": "ats-1", "reviewed": True}
        m = calculate(x, digest(x))
        self.assertEqual(m["properties"][0]["lines"]["18"], "1031775.00")
        self.assertEqual(m["summary"]["20a"], "1234900.00")
        self.assertEqual(m["summary"]["20b"], "1031775.00")
        self.assertEqual(m["schedule_k_line_2"], "203125.00")


if __name__ == "__main__":
    unittest.main()
