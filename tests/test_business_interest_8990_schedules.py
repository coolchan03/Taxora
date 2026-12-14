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
            {"c": "100", "d": "50", "f": "400", "g": "20"},
            {"c": "30", "d": "0", "f": "0", "g": "0"},
        ])
        self.assertEqual(out["rows"][0]["e"], Decimal("150.00"))
        # Form 8990 instructions, p. 12: col (h) is lesser of col (e) or cols (f)+(g).
        # Hand trace: min(150, 400+20)=150; second row min(30,0)=0.
        self.assertEqual(out["rows"][0]["h"], Decimal("150.00"))
        self.assertEqual(out["rows"][0]["i"], Decimal("0.00"))
        self.assertEqual(out["line44"]["c"], Decimal("130.00"))
        self.assertEqual(out["line44"]["e"], Decimal("180.00"))
        self.assertEqual(out["line44"]["h"], Decimal("150.00"))
        self.assertEqual(out["line44"]["i"], Decimal("30.00"))

    def test_schedule_a_carryforward_is_computed_per_partnership(self):
        rows = [
            {"name": "Alpha LP", "ein": "11-1111111", "c": "100", "d": "0", "f": "150", "g": "0"},
            {"name": "Beta LP", "ein": "22-2222222", "c": "100", "d": "0", "f": "0", "g": "0"},
        ]
        out = schedule_a(rows)
        self.assertEqual(out["rows"][0]["i"], Decimal("0.00"))
        self.assertEqual(out["rows"][1]["i"], Decimal("100.00"))
        self.assertEqual(out["line44"]["i"], Decimal("100.00"))
        self.assertEqual(out["rows"][0]["name"], "Alpha LP")

    def test_schedule_a_identity_fields_must_be_complete_and_unique(self):
        row = {"name": "Alpha LP", "ein": "11-1111111", "c": "1", "d": "0", "f": "0", "g": "0"}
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
        self.assertEqual(out["40"], Decimal("0.55"))
        self.assertEqual(out["41"], Decimal("2750.00"))
        self.assertEqual(out["42"], Decimal("90.00"))

    def test_part3_ratio_keeps_full_precision_before_line41_rounding(self):
        out = part3_s_corp(line1="0", line2="0", line3="0", line4="1", line5="3",
                           line22="10000", line25="0", line26="3")
        self.assertEqual(out["39"], Decimal("1.00"))
        self.assertEqual(out["40"], Decimal("0.33333333333333333333333333333333333333"))
        self.assertEqual(out["41"], Decimal("3333.33"))

    def test_part3_ratio_is_independent_of_global_decimal_precision(self):
        from decimal import getcontext
        original = getcontext().prec
        try:
            getcontext().prec = 6
            out = part3_s_corp(line1="0", line2="0", line3="0", line4="1", line5="3",
                               line22="10000", line25="0", line26="3")
        finally:
            getcontext().prec = original
        self.assertEqual(out["41"], Decimal("3333.33"))

    def test_negative_input_refused(self):
        with self.assertRaises(ValueError):
            schedule_b([{"c": "-1", "d": "0"}])

    def test_schedule_a_exception_and_basis_reduction_apply_to_carryforward(self):
        # Instructions p. 12: permitted treated-as-paid additions increase h; prior basis reduction lowers i.
        out=schedule_a([{"c":"100.00","d":"50.00","f":"20.00","g":"10.00",
                         "h_additional":"5.00","basis_reduction":"10.00"}])
        row=out["rows"][0]
        self.assertEqual(row["h"],Decimal("35.00"))
        self.assertEqual(row["i"],Decimal("105.00"))

    def test_schedule_a_refuses_unrecognized_column(self):
        with self.assertRaises(ValueError):
            schedule_a([{"c":"0","d":"0","f":"0","g":"0","h":"0"}])

    def test_schedule_b_refuses_unknown_columns(self):
        with self.assertRaises(ValueError):
            schedule_b([{"c":"1","d":"2","extra":"3"}])


if __name__ == "__main__":
    unittest.main()
