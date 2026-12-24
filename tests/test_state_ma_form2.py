"""Hand-checked tests for Massachusetts 2025 Form 2 (taxora/state_ma_form2.py).

Sources (data/ma-2025-sources-sha256.json): 2025 Form 2, its instructions (tax table rows quoted below, the line 30
worksheet) and 2025 Schedule 4% Surtax ($1,083,150 threshold).
"""
import unittest

from taxora import release_scope
from taxora.state_ma_form2 import compute_form2


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form2Tests(unittest.TestCase):
    def test_trust_all_parts(self):
        # 13 = 3,000 bank interest; Part A 10,000 less 4,000 distributed = 6,000; 21 = 9,000 -> printed row
        # 8,950-9,000 = 449. Part A gains 2,000 x 8.5% = 170. Part C 20,000 less 5,000 distributed = 15,000 x 5% = 750.
        # 41 = 1,369; 1,500 estimated -> 131 overpaid, refunded.
        r = compute_form2(lines={"5": "3000", "14": "10000", "17": "4000", "23": "2000", "31": "20000", "34": "5000",
                                 "52": "1500"}, reviewed=True)
        self.assertEqual((r["13"], r["20"], r["21"], r["22"], r["30"], r["37"], r["38"], r["41"], r["58"], r["60"]),
                         (3000, 6000, 9000, 449, 170, 15000, 750, 1369, 131, 131))

    def test_table_rows(self):
        # Printed rows: $9-50 -> 1; 100-150 -> 6; under $10 -> 0; above $24,000, 5%.
        got = [compute_form2(lines={"5": v}, reviewed=True)["22"] for v in ("30", "130", "5", "25000")]
        self.assertEqual(got, [1, 6, 0, 1250])

    def test_surtax_and_collectibles(self):
        # Part C 1,200,000: 5% = 60,000; surtax 4% x (1,200,000 - 1,083,150) = 4,674.
        r = compute_form2(lines={"31": "1200000"}, reviewed=True)
        self.assertEqual((r["38"], r["41b"], r["41"], r["61"]), (60000, 4674, 64674, 64674))
        # Line 30 worksheet: 4,000 of 10,000 at 12% = 480, 6,000 at 8.5% = 510 -> 990.
        r = compute_form2(lines={"23": "10000"}, part_a_12_percent_net="4000", reviewed=True)
        self.assertEqual(r["30"], 990)

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(optional_rate=True), dict(part_a_12_percent_net="1"),
                   dict(lines={"42": "1", "45": "2"}), dict(lines={"59": "1"}), dict(lines={"7": "1"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_form2(**dict(dict(reviewed=True), **kw))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleBTests(unittest.TestCase):
    def test_gains_feed_form2(self):
        # 12,000 interest and dividends less 1,000 U.S. interest = 11,000 (line 11); short-term 3,000 - 500 = 2,500
        # (30); 36 = 13,500; 500 expense deduction -> 38 = 13,000; 39 = 11,000 to Form 2 line 14, 40 = 2,000 to line 23.
        # Form 2: 21 = 11,000 -> printed row 10,950-11,000 = 549; 2,000 x 8.5% = 170; 41 = 719.
        r = compute_form2(schedule_b_lines={"1": "8000", "2": "4000", "5": "1000", "12": "3000", "18": "500",
                                            "37a": "500"}, reviewed=True)
        self.assertEqual((r["B11"], r["B30"], r["B36"], r["B38"], r["14"], r["23"], r["22"], r["30"], r["41"]),
                         (11000, 2500, 13500, 13000, 11000, 2000, 549, 170, 719))

    def test_short_term_loss(self):
        # A 3,500 short-term loss: 2,000 applied against interest (22), 1,500 carried to 2026 (25 and 41).
        from taxora.state_ma_form2 import schedule_b
        b = schedule_b(lines={"1": "5000", "18": "3500"})
        self.assertEqual((b["21c"], b["22"], b["25"], b["41"], b["33"], b["39"], b["40"]),
                         (-3500, 2000, -1500, 1500, 3000, 3000, 0))

    def test_schedule_b_refusals(self):
        from taxora.state_ma_form2 import schedule_b
        for lines in ({"34": "2001"}, {"1": "100", "18": "50", "24": "60"}, {"29": "5"}, {"42": "1"}):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                schedule_b(lines=lines)
        with self.assertRaises(ValueError):
            compute_form2(lines={"14": "1"}, schedule_b_lines={}, reviewed=True)
