"""Louisiana credit schedules C, F, I, J roll-up (state item 3 draft). Source: IT540WEB-BC-2025-F.pdf printed totals."""
import unittest
from taxora.state_la_schedules import rollup, LaScheduleError


class LaSchedules(unittest.TestCase):
    def test_each_total_feeds_its_it540_line(self):
        r = rollup(schedule_c={"1B": "100.00", "2": "50.00"},
                   schedule_f={"1": "10.00", "8": "5.00"},
                   schedule_i={"1": "20.00", "5": "3.00"},
                   schedule_j={"2": "7.00", "15": "1.00"})
        self.assertEqual((r["it540_line12"], r["it540_line17"], r["it540_line26"], r["it540_line21"]),
                         ("150.00", "15.00", "23.00", "8.00"))

    def test_schedule_c_line6_excludes_line6_and_up(self):
        with self.assertRaises(LaScheduleError):
            rollup(schedule_c={"6": "1.00"})

    def test_schedule_j_range_enforced(self):
        with self.assertRaises(LaScheduleError):
            rollup(schedule_j={"16": "1.00"})

    def test_negative_refused(self):
        with self.assertRaises(LaScheduleError):
            rollup(schedule_f={"1": "-1.00"})


if __name__ == "__main__":
    unittest.main()
