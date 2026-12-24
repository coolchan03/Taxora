"""Schedule E for 2018-2023, hand-checked against each year's f1040se PDF."""
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e

PROPERTIES = [
    # 24,000 rent - (8,000 + 3,000 + 9,000 + 2,000) = 2,000 income.
    {"3": "24000", "12": "8000", "16": "3000", "18": "9000", "14": "2000"},
    # 12,000 - 16,000 = (4,000) rental loss; Form 8582 allows 2,500 on line 22.
    {"3": "12000", "12": "10000", "18": "6000", "22": "2500"},
    # Royalty only: 1,000 - 1,500 = (500), which goes to line 25 straight from line 21.
    {"4": "1000", "19": "1500"},
]


class ScheduleE(unittest.TestCase):
    def test_all_parts_2023(self):
        r = e.schedule_e(2023, PROPERTIES, [{"h": "5000", "i": "1200", "j": "300"}], [{"d": "700", "e": "200"}],
                         [{"d": "-100", "e": "50"}], line40="400")
        # 24 = 2,000; 25 = (500) + (2,500) = (3,000); 26 = (1,000). 30 = 5,000; 31 = (1,500); 32 = 3,500.
        # 35 = 700; 36 = (200); 37 = 500. 39 = (100) + 50 = (50). 41 = (1,000) + 3,500 + 500 - 50 + 400 = 3,350.
        self.assertEqual([r[k] for k in ("23a", "23b", "23c", "23d", "23e", "24", "25", "26", "32", "37", "39", "41")],
                         [D("36000.00"), D("1000.00"), D("18000.00"), D("15000.00"), D("39500.00"), D("2000.00"),
                          D("-3000.00"), D("-1000.00"), D("3500.00"), D("500.00"), D("-50.00"), D("3350.00")])
        self.assertEqual((r["properties"][1]["20"], r["properties"][1]["21"]), (D("16000.00"), D("-4000.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(e.PriorYearError, "enter line 22"):
            e.schedule_e(2022, [{"3": "100", "5": "200"}])
        with self.assertRaisesRegex(e.PriorYearError, "more than the loss"):
            e.schedule_e(2022, [{"3": "100", "5": "200", "22": "101"}])
        with self.assertRaisesRegex(e.PriorYearError, "only for a rental"):
            e.schedule_e(2022, [{"3": "300", "5": "200", "22": "1"}])
        with self.assertRaisesRegex(e.PriorYearError, "takes columns"):
            e.schedule_e(2022, partnerships=[{"a": "1"}])
        with self.assertRaisesRegex(e.PriorYearError, "not built"):
            e.schedule_e(2017, [])

    def test_into_form_1040(self):
        r = e.schedule_e(2023, PROPERTIES)
        f = e.form1040(2023, "single", lines={"1a": "50000"}, schedule_e_result=r)
        self.assertEqual((f["schedules"][1]["5"], f["lines"]["8"], f["lines"]["9"]),
                         (D("-1000.00"), D("-1000.00"), D("49000.00")))
        r18 = e.schedule_e(2018, partnerships=[{"k": "7000"}])
        f18 = e.form1040(2018, "single", lines={"1": "50000"}, schedule_e_result=r18)
        self.assertEqual(f18["schedules"][1]["17"], D("7000.00"))
        with self.assertRaisesRegex(e.PriorYearError, "another year"):
            e.form1040(2022, "single", lines={"1a": "1"}, schedule_e_result=r)
        with self.assertRaisesRegex(e.PriorYearError, "do not also enter"):
            e.form1040(2023, "single", lines={"1a": "1"}, schedules={1: {"5": "3"}}, schedule_e_result=r)


if __name__ == "__main__":
    unittest.main()
