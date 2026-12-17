"""Schedule OI (Form 1040-NR) (taxora/form1040nr_schedule_oi.py). Synthetic values, hand-checked.
Source: f1040nro--2025.pdf."""
import unittest
from datetime import date
from decimal import Decimal as D

from taxora.form1040nr_schedule_oi import schedule_oi

ANS = {"A": "India", "B": "India", "E": "F-1", "C": False, "D1": False, "D2": False, "F": False,
       "I": False, "J": False, "K": False, "L2": False, "L3": False}
STAYS = [(date(2025, 1, 10), date(2025, 6, 30)), (date(2025, 8, 20), date(2025, 12, 31))]
DAYS = {2023: 100, 2024: 183, 2025: 280}


def run(**kw):
    a = dict(answers=ANS, stays=STAYS, days_present=DAYS, treaty_rows=[], reviewed=True)
    a.update(kw)
    return schedule_oi(**a)


class ScheduleOITests(unittest.TestCase):
    def test_basic_and_treaty_total(self):
        r = run(treaty_rows=[{"country": "India", "article": "21(2)", "months": 12,
                              "amount": "5000.00"},
                             {"country": "India", "article": "21(1)", "months": 0,
                              "amount": "1250.50"}])
        self.assertEqual((r["G"], r["H"][2025], r["L1_total"], r["line_1k"]),
                         (2, 280, D("6250.50"), D("6250.50")))

    def test_commuter_and_m_election(self):
        r = run(stays="canada", m2=True)
        self.assertEqual((r["G"], r["M"]), ("canada", "M2"))

    def test_follow_up_questions_required(self):
        with self.assertRaisesRegex(ValueError, "F"):
            run(answers={**ANS, "F": True})
        with self.assertRaisesRegex(ValueError, "I"):
            run(answers={**ANS, "I": True})
        with self.assertRaisesRegex(ValueError, "J"):
            run(answers={**ANS, "J": True})
        with self.assertRaisesRegex(ValueError, "K"):
            run(answers={**ANS, "K": True})
        r = run(answers={**ANS, "F": True, "F_detail": "F-1 to H-1B, 2025-10-01", "K": True,
                         "K_alt_method": False})
        self.assertTrue(r["F"])

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "Yes or No"):
            run(answers={**ANS, "C": None})
        with self.assertRaisesRegex(ValueError, "must be answered"):
            run(answers={**ANS, "A": ""})
        with self.assertRaisesRegex(ValueError, "M1 and M2"):
            run(m1=True, m2=True)
        with self.assertRaisesRegex(ValueError, "overlap"):
            run(stays=[(date(2025, 1, 1), date(2025, 3, 1)), (date(2025, 2, 1), date(2025, 4, 1))])
        with self.assertRaisesRegex(ValueError, "before its entry"):
            run(stays=[(date(2025, 3, 1), date(2025, 2, 1))])
        with self.assertRaisesRegex(ValueError, "0 to 366"):
            run(days_present={2023: 0, 2024: 0, 2025: 400})
        with self.assertRaisesRegex(ValueError, "2023, 2024 and 2025"):
            run(days_present={2025: 10})
        with self.assertRaises(ValueError):
            run(treaty_rows=[{"country": "", "article": "1", "months": 0, "amount": "1.00"}])
        with self.assertRaises(ValueError):
            run(treaty_rows=[{"country": "X", "article": "1", "months": 0, "amount": "-1.00"}])
        with self.assertRaises(ValueError):
            run(reviewed=False)


if __name__ == "__main__":
    unittest.main()
