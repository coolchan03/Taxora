"""Form 1118 Schedules C and D (taxora/form1118_deemed_paid.py), from the i1118 (Rev. 12-2025) Example 1
and hand-worked Schedule D figures."""
import unittest
from decimal import Decimal as D

from taxora.form1118_deemed_paid import schedule_c, schedule_d


class DeemedPaidTests(unittest.TestCase):
    def test_schedule_c_instructions_example_1(self):
        r = schedule_c([
            {"reference_id": "100011", "column6": "1000000", "column7": "50000", "column8a": "800000"},
            {"reference_id": "100011", "column6": "1000000", "column7": "200000", "column8a": "800000"},
            {"reference_id": "100012", "column6": "2400000", "column7": "240000", "column8a": "1920000"}])
        self.assertEqual([(l["9"], l["10"]) for l in r["lines"]],
                         [(D("0.800000"), D("40000.00")), (D("0.800000"), D("160000.00")),
                          (D("0.800000"), D("192000.00"))])
        self.assertEqual(r["total"], D("392000.00"))

    def test_schedule_d(self):
        # CFC1: 300,000 / 1,000,000 x 100,000 = 30,000; CFC2: 200,000 / 400,000 x 60,000 = 30,000. Column 5
        # total 500,000; GILTI 400,000 -> 80%; column 3 = 60,000 x 0.80 = 48,000; column 4 = 38,400.
        r = schedule_d(part1=[{"reference_id": "1", "column5": "300000", "column6": "1000000", "column8": "100000"},
                              {"reference_id": "2", "column5": "200000", "column6": "400000", "column8": "60000"}],
                       gilti="400000")
        self.assertEqual((r["column9_total"], r["part2"]["2"], r["part2"]["3"], r["part2"]["4"]),
                         (D("60000.00"), D("0.800000"), D("48000.00"), D("38400.00")))

    def test_refusals(self):
        with self.assertRaises(ValueError):
            schedule_c([{"reference_id": "x", "column6": "1", "column7": "1", "column8a": "2"}])
        with self.assertRaises(ValueError):
            schedule_d(part1=[{"reference_id": "x", "column5": "1", "column6": "1", "column8": "1"}], gilti="2")


if __name__ == "__main__":
    unittest.main()


class ScheduleEGTests(unittest.TestCase):
    def test_schedule_e_and_g(self):
        from taxora.form1118_deemed_paid import schedule_e, schedule_g
        # PTEP group 500,000 with 100,000 of taxes; 200,000 distributed: 0.4 -> 40,000 deemed paid; 2,000
        # disallowed under 965(g) (col 12) and 1,000 withholding disallowed (col 15). Lower tier: 300,000 PTEP,
        # 60,000 taxes, 150,000 distributed -> 30,000.
        e = schedule_e(part1=[{"reference_id": "1", "column7": "500000", "column8": "100000", "column9": "200000",
                               "column12": "2000", "column13": "0", "column14": "5000", "column15": "1000",
                               "column16": "0"}],
                       part2=[{"reference_id": "2", "column10": "300000", "column11": "60000", "column12": "150000"}])
        self.assertEqual((e["part1"][0]["11"], e["totals"]["14"], e["part2"][0]["14"]),
                         (D("40000.00"), D("5000.00"), D("30000.00")))
        g = schedule_g({"A": "500", "F": "100"}, schedule_e_result=e)
        self.assertEqual((g["F"], g["total"]), (D("3100.00"), D("3600.00")))
