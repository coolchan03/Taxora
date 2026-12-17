"""Schedule A (Form 1040-NR) 2025 lines 1a-8 (taxora/form1040nr_schedule_a.py). Synthetic values,
checked by hand.

Sources: f1040nra--2025.pdf; i1040nr--2025.pdf "Instructions for Schedule A (Form 1040-NR)"
(line 1b $40,000 / $20,000 MFS; the $500,000 phase-down threshold).
"""
import unittest
from decimal import Decimal as D

from taxora.form1040nr_schedule_a import schedule_a

BASE = {"1a": "0", "2": "0", "3": "0", "4": "0", "6": "0"}


def run(**kw):
    args = {"filing_status": "single", "line11b": "100000.00", "entries": dict(BASE),
            "reviewed": True}
    args.update(kw)
    return schedule_a(**args)


class ScheduleA1040NRTests(unittest.TestCase):
    def test_state_tax_under_cap_plus_gift(self):
        # 1b = min(30,000, 40,000) = 30,000; line 5 = 1,000 gift; line 8 = 31,000.
        r = run(entries={**BASE, "1a": "30000.00", "2": "1000.00"})
        self.assertEqual(r["1b"], D("30000.00"))
        self.assertEqual(r["5"], D("1000.00"))
        self.assertEqual(r["8"], D("31000.00"))

    def test_state_tax_capped_at_40000(self):
        # 1b = min(50,000, 40,000) = 40,000; gifts 2,000; line 8 = 42,000.
        r = run(entries={**BASE, "1a": "50000.00", "2": "2000.00"})
        self.assertEqual(r["1b"], D("40000.00"))
        self.assertEqual(r["8"], D("42000.00"))

    def test_mfs_cap_is_20000(self):
        r = run(filing_status="mfs", entries={**BASE, "1a": "50000.00"})
        self.assertEqual(r["1b"], D("20000.00"))

    def test_casualty_and_line_7_items_flow_to_line_8(self):
        # 1b 10,000 + gifts on line 3 of 500 + casualty 6 of 1,200 + line 7 of 750 = 12,450.
        r = run(entries={**BASE, "1a": "10000.00", "2": "0", "3": "500.00", "6": "1200.00"},
                other_items=[("Gambling losses to extent of winnings", "750.00")])
        self.assertEqual(r["7"], D("750.00"))
        self.assertEqual(r["8"], D("12450.00"))  # 10,000 + 500 + 1,200 + 750
        self.assertEqual(r["7_items"][0]["label"], "Gambling losses to extent of winnings")

    def test_threshold_equal_to_500000_is_allowed(self):
        r = run(line11b="500000.00", entries={**BASE, "1a": "1000.00"})
        self.assertEqual(r["1b"], D("1000.00"))

    def test_refuses_phase_down(self):
        with self.assertRaisesRegex(ValueError, "phase-down"):
            run(line11b="500000.01", entries={**BASE, "1a": "1000.00"})

    def test_refuses_unreviewed(self):
        with self.assertRaises(ValueError):
            run(reviewed=False)

    def test_refuses_missing_entry(self):
        e = dict(BASE)
        del e["6"]
        with self.assertRaisesRegex(ValueError, "6"):
            run(entries=e)

    def test_refuses_negative_entry(self):
        with self.assertRaises(ValueError):
            run(entries={**BASE, "2": "-1.00"})

    def test_refuses_unlabeled_line_7_item(self):
        with self.assertRaisesRegex(ValueError, "label"):
            run(other_items=[("", "100.00")])

    def test_refuses_unsupported_filing_status(self):
        with self.assertRaises(ValueError):
            run(filing_status="hoh")


if __name__ == "__main__":
    unittest.main()



class ScheduleAJoinedToLine12Tests(unittest.TestCase):
    def test_schedule_a_line_8_feeds_form_1040nr_line_12(self):
        from taxora.form1040nr_return import INPUTS, tax_lines
        sa = run(entries={**BASE, "1a": "30000.00", "2": "1000.00"})
        self.assertEqual(sa["8"], D("31000.00"))
        lines = {k: "0" for k in INPUTS if k != "12"}
        r = tax_lines(income={"11a": D("100000.00")}, filing_status="single",
                      lines=lines, schedule_a=sa)
        self.assertEqual(r["12"], D("31000.00"))
        self.assertEqual(r["14"], D("31000.00"))
        self.assertEqual(r["15"], D("69000.00"))

    def test_refuses_line_12_entered_with_schedule_a(self):
        from taxora.form1040nr_return import tax_lines
        sa = run(entries={**BASE, "1a": "30000.00"})
        with self.assertRaisesRegex(ValueError, "not both"):
            tax_lines(income={"11a": D("100000.00")}, filing_status="single",
                      lines={"12": "1.00"}, schedule_a=sa)


if __name__ == "__main__":
    unittest.main()
