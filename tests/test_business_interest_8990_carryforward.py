"""Form 8990 carryforward roll and Section III lines 23-25. Synthetic amounts only.

Sources: references/federal/irs/2025/f8990--2025.pdf Section I lines 1-5, Section III lines 23-25,
Section IV lines 30-31.
"""
import unittest
from decimal import Decimal

from taxora.business_interest_8990_carryforward import (
    roll_years, roll_partner_schedule_a, section3_lines_23_25,
)


class CarryforwardTests(unittest.TestCase):
    def test_partner_schedule_a_carryforward_tracks_same_partnership_between_years(self):
        result = roll_partner_schedule_a([
            {"tax_year": 2024, "partnerships": [
                {"partnership_id": "P1", "current_ebie": "1000", "eti": "200", "ebii": "50"}]},
            {"tax_year": 2025, "partnerships": [
                {"partnership_id": "P1", "current_ebie": "300", "eti": "100", "ebii": "200",
                 "basis_reduction": "25"}]},
        ])
        self.assertEqual(result[0]["rows"]["P1"], {
            "c": Decimal("1000.00"), "d": Decimal("0.00"), "e": Decimal("1000.00"),
            "f": Decimal("200.00"), "g": Decimal("50.00"), "h": Decimal("250.00"),
            "i": Decimal("750.00"),
        })
        # 2025 carries the same partnership's prior $750; min($1,050, $300) releases $300,
        # and a reviewed $25 basis adjustment leaves $725 for the next year.
        self.assertEqual(result[1]["rows"]["P1"]["d"], Decimal("750.00"))
        self.assertEqual(result[1]["rows"]["P1"]["h"], Decimal("300.00"))
        self.assertEqual(result[1]["rows"]["P1"]["i"], Decimal("725.00"))

    def test_partner_schedule_a_carryforward_preserves_absent_partnership_and_refuses_invalid_roll(self):
        result = roll_partner_schedule_a([
            {"tax_year": 2025, "partnerships": []},
        ], opening_carryforwards={"P1": "40.00"})
        self.assertEqual(result[0]["rows"]["P1"]["i"], Decimal("40.00"))
        bad = [{"tax_year": 2025, "partnerships": [
            {"partnership_id": "P1", "current_ebie": "1", "eti": "0", "ebii": "0",
             "basis_reduction": "2"}]}]
        with self.assertRaises(ValueError):
            roll_partner_schedule_a(bad)
        with self.assertRaisesRegex(ValueError, "trimmed"):
            roll_partner_schedule_a([{"tax_year": 2025, "partnerships": [
                {"partnership_id": " P1", "current_ebie": "0", "eti": "0", "ebii": "0"}]}])

    def test_lines_23_to_25(self):
        out = section3_lines_23_25("100", "25")
        self.assertEqual(out["25"], Decimal("125.00"))

    def test_disallowed_rolls_to_next_year_line2(self):
        years = [
            {"line1": "1000", "line3": "0", "line4": "0", "line29": "600"},
            {"line1": "500", "line3": "0", "line4": "0", "line29": "900"},
        ]
        out = roll_years(years)
        self.assertEqual(out[0]["line31"], Decimal("400.00"))
        self.assertEqual(out[1]["line2"], Decimal("400.00"))
        self.assertEqual(out[1]["line5"], Decimal("900.00"))
        self.assertEqual(out[1]["line31"], Decimal("0.00"))

    def test_line30_is_capped_at_line5_when_line29_is_larger(self):
        # Form 8990 line30 is the smaller of line29 and line5.
        out=roll_years([{"line1":"100","line3":"0","line4":"0","line29":"200"}])
        self.assertEqual(out[0]["line30"],Decimal("100.00"))
        self.assertEqual(out[0]["line31"],Decimal("0.00"))

    def test_partnership_line31_is_part_ii_line32_and_does_not_roll(self):
        # Form 8990 p. 2: partnership line31 goes to current Part II line32, never next-year line2.
        out=roll_years([
            {"line1":"1000","line3":"0","line4":"0","line29":"600"},
            {"line1":"1000","line3":"0","line4":"0","line29":"900"},
        ],entity_type="partnership")
        self.assertEqual(out[0]["line32"],Decimal("400.00"))
        self.assertEqual(out[1]["line2"],Decimal("0.00"))
        self.assertEqual(out[1]["line32"],Decimal("100.00"))

    def test_unknown_entity_type_refused(self):
        with self.assertRaises(ValueError):
            roll_years([{"line1": "100", "line3": "0", "line4": "0", "line29": "200"}],entity_type="trustee")

    def test_negative_input_refused(self):
        with self.assertRaises(ValueError):
            section3_lines_23_25("-1", "0")
        with self.assertRaises(ValueError):
            roll_years([{"line1": "-1", "line3": "0", "line4": "0", "line29": "0"}])

    def test_partnership_line31_routes_to_same_year_part_ii_not_next_year_line2(self):
        # Form 8990 (Rev. 12-2025), page 2: line 31 carries to Part II line 32 for a partnership.
        # Hand trace: 1,000 interest - 600 allowed = 400 line 31; line 2 stays zero next year.
        result=roll_years([
            {"line1":"1000.00","line3":"0.00","line4":"0.00","line29":"600.00"},
            {"line1":"1000.00","line3":"0.00","line4":"0.00","line29":"900.00"},
        ],entity_type="partnership")
        self.assertEqual(result[0]["line31"],Decimal("400.00"))
        self.assertEqual(result[0]["line32"],Decimal("400.00"))
        self.assertEqual(result[1]["line2"],Decimal("0.00"))

    def test_nonpartnership_line31_carries_to_next_year_line2(self):
        # Form 8990 instructions, page 12: only a partnership routes line 31 to Part II.
        result=roll_years([
            {"line1":"1000.00","line3":"0.00","line4":"0.00","line29":"600.00"},
            {"line1":"1000.00","line3":"0.00","line4":"0.00","line29":"900.00"},
        ],entity_type="nonpartnership")
        self.assertEqual(result[0]["line2"],Decimal("0.00"))
        self.assertEqual(result[1]["line2"],Decimal("400.00"))
        self.assertEqual(result[1]["line31"],Decimal("500.00"))


if __name__ == "__main__":
    unittest.main()
