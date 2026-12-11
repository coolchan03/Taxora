"""Form 8990 Schedule A, Schedule B and Part III (S corporation) lines. Synthetic amounts only.

Source: references/federal/irs/2025/f8990--2025.pdf (Schedule A lines 43-44, Schedule B lines 45-46,
Part III lines 38-42).
"""
import unittest
from decimal import Decimal

from taxora.business_interest_8990_schedules import part3_s_corp, schedule_a, schedule_b


class Schedule8990Tests(unittest.TestCase):
    def test_schedule_a_columns_and_line44_totals(self):
        out = schedule_a([
            {"c": "100", "d": "50", "f": "400", "g": "20", "h": "120"},
            {"c": "30", "d": "0", "f": "0", "g": "0", "h": "0"},
        ])
        self.assertEqual(out["rows"][0]["e"], Decimal("150.00"))
        self.assertEqual(out["rows"][0]["i"], Decimal("30.00"))
        self.assertEqual(out["line44"]["c"], Decimal("130.00"))
        self.assertEqual(out["line44"]["i"], Decimal("30.00") + Decimal("30.00"))

    def test_schedule_a_carryforward_is_computed_per_partnership(self):
        rows = [
            {"name": "Alpha LP", "ein": "11-1111111", "c": "100", "d": "0", "f": "0", "g": "0", "h": "150"},
            {"name": "Beta LP", "ein": "22-2222222", "c": "100", "d": "0", "f": "0", "g": "0", "h": "0"},
        ]
        out = schedule_a(rows)
        self.assertEqual(out["rows"][0]["i"], Decimal("0.00"))
        self.assertEqual(out["rows"][1]["i"], Decimal("100.00"))
        self.assertEqual(out["line44"]["i"], Decimal("100.00"))
        self.assertEqual(out["rows"][0]["name"], "Alpha LP")

    def test_schedule_a_identity_fields_must_be_complete_and_unique(self):
        row = {"name": "Alpha LP", "ein": "11-1111111", "c": "1", "d": "0", "f": "0", "g": "0", "h": "0"}
        with self.assertRaises(ValueError):
            schedule_a([dict(row, ein="")])
        with self.assertRaises(ValueError):
            schedule_a([row, dict(row)])

    def test_schedule_b_line46_totals(self):
        out = schedule_b([{"c": "10", "d": "5"}, {"c": "2", "d": "1"}])
        self.assertEqual(out["line46"], {"c": Decimal("12.00"), "d": Decimal("6.00")})

    def test_part3_s_corp_lines_38_to_42(self):
        out = part3_s_corp(line1="10", line2="0", line3="0", line4="0", line5="1000",
                           line22="5000", line25="100", line26="2000")
        self.assertEqual(out["38"], Decimal("900.00"))
        self.assertEqual(out["39"], Decimal("1100.00"))
        self.assertEqual(out["40"], Decimal("0.5500"))
        self.assertEqual(out["41"], Decimal("2750.00"))
        self.assertEqual(out["42"], Decimal("90.00"))

    def test_negative_input_refused(self):
        with self.assertRaises(ValueError):
            schedule_b([{"c": "-1", "d": "0"}])


if __name__ == "__main__":
    unittest.main()
