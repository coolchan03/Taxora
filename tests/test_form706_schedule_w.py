"""Form 706 Schedule W total (taxora/form706_schedule_w.py)."""
import unittest
from decimal import Decimal as D

from taxora.form706_schedule_w import schedule_w_total


class WTests(unittest.TestCase):
    def test_totals(self):
        self.assertEqual(schedule_w_total(schedule="B", rows=[{"value": "1000.50"}, {"value": "250"}], reviewed=True),
                         (D("1250.50"), None))
        self.assertEqual(schedule_w_total(schedule="F", rows=[{"value": "100", "alt": "90"},
                                                              {"value": "50", "alt": "55.25"}], reviewed=True),
                         (D("150.00"), D("145.25")))

    def test_refusals(self):
        with self.assertRaises(ValueError):
            schedule_w_total(schedule="N", rows=[{"value": "1"}], reviewed=True)
        with self.assertRaisesRegex(ValueError, "every row or on none"):
            schedule_w_total(schedule="A", rows=[{"value": "1", "alt": "1"}, {"value": "2"}], reviewed=True)
        with self.assertRaisesRegex(ValueError, "negative"):
            schedule_w_total(schedule="A", rows=[{"value": "-1"}], reviewed=True)
        with self.assertRaises(ValueError):
            schedule_w_total(schedule="A", rows=[], reviewed=True)
        with self.assertRaises(ValueError):
            schedule_w_total(schedule="A", rows=[{"value": "1"}], reviewed=False)


if __name__ == "__main__":
    unittest.main()
