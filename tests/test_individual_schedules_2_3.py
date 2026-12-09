import unittest
from taxora.individual_schedules_2_3 import schedule2, schedule3, review_schedule_record, ScheduleError


class Schedule2Tests(unittest.TestCase):
    def test_line1z_sums_1a_through_1y_and_line3_adds_line2(self):
        r = schedule2({"1a": "100.00", "1y": "50.00", "2": "25.00"})
        self.assertEqual(r["1z"], "150.00")
        self.assertEqual(r["3"], "175.00")

    def test_line7_is_5_plus_6(self):
        r = schedule2({"5": "10.00", "6": "20.00"})
        self.assertEqual(r["7"], "30.00")

    def test_line18_sums_17a_through_17z(self):
        r = schedule2({"17a": "1.00", "17c": "2.00", "17z": "3.00"})
        self.assertEqual(r["18"], "6.00")

    def test_line21_total_other_taxes(self):
        # 21 = 4 + 7 + 8..16 + 18 + 19 (line 20 is not added)
        r = schedule2({"4": "1000.00", "5": "100.00", "6": "50.00", "8": "200.00",
                       "11": "300.00", "12": "400.00", "17a": "5.00", "19": "7.00", "20": "999.00"})
        self.assertEqual(r["21"], "2062.00")

    def test_unknown_line_refused(self):
        with self.assertRaises(ScheduleError):
            schedule2({"99": "1.00"})

    def test_negative_amount_refused(self):
        with self.assertRaises(ScheduleError):
            schedule2({"4": "-1.00"})

    def test_empty_schedule_is_zero(self):
        self.assertEqual(schedule2({})["21"], "0.00")


class Schedule3Tests(unittest.TestCase):
    def test_line7_sums_6_lines(self):
        r = schedule3({"6a": "100.00", "6d": "50.00", "6z": "1.00"})
        self.assertEqual(r["7"], "151.00")

    def test_line8_nonrefundable_total(self):
        # 8 = 1+2+3+4+5a+5b+7
        r = schedule3({"1": "10.00", "2": "20.00", "3": "30.00", "4": "40.00",
                       "5a": "5.00", "5b": "6.00", "6a": "7.00"})
        self.assertEqual(r["8"], "118.00")

    def test_line14_other_payments_total(self):
        r = schedule3({"13a": "1.00", "13c": "2.00", "13z": "3.00"})
        self.assertEqual(r["14"], "6.00")

    def test_line15_refundable_total(self):
        # 15 = 9+10+11+12+14
        r = schedule3({"9": "100.00", "10": "200.00", "11": "300.00", "12": "400.00",
                       "13a": "1.00"})
        self.assertEqual(r["15"], "1001.00")

    def test_unknown_line_refused(self):
        with self.assertRaises(ScheduleError):
            schedule3({"6x": "1.00"})

    def test_non_money_refused(self):
        with self.assertRaises(ValueError):
            schedule3({"1": "1e3"})


class ScheduleReviewTests(unittest.TestCase):
    def test_review_record_normalizes_both_schedules(self):
        result = review_schedule_record({"schedule2": {"4": "10.00"}, "schedule3": {"1": "5.00"}})
        self.assertEqual(result["schedule2"]["21"], "10.00")
        self.assertEqual(result["schedule3"]["8"], "5.00")

    def test_review_record_refuses_unknown_sections(self):
        with self.assertRaises(ScheduleError):
            review_schedule_record({"schedule4": {"1": "1.00"}})


if __name__ == "__main__":
    unittest.main()
