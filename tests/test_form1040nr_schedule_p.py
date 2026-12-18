"""Schedule P (Form 1040-NR) Part II (taxora/form1040nr_schedule_p.py). Synthetic values, hand-checked.
Source: f1040nrp--2025.pdf; i1040nr--2025.pdf Schedule P instructions."""
import unittest
from decimal import Decimal as D

from taxora.form1040nr_schedule_p import part2


def run(*interests, **kw):
    return part2(interests=list(interests), reviewed=kw.pop("reviewed", True))


def it(**kw):
    return {str(k).lstrip("_"): v for k, v in kw.items()}


class ScheduleP(unittest.TestCase):
    def test_hand_case_gain_limited_by_effectively_connected_amounts(self):
        # Proceeds 500,000, basis 200,000 -> 3 = 300,000. Ordinary (751) outside 80,000 -> 5 = 220,000.
        # EC ordinary 50,000 -> 8 = smaller(80,000, 50,000) = 50,000.
        # EC capital 300,000 -> 9 = smaller(220,000, 300,000) = 220,000 (from line 5).
        r = run(it(_1="500000.00", _2="200000.00", _4="80000.00", _6="50000.00", _7="300000.00"))
        c = r["interests"][0]
        self.assertEqual((c["3"], c["5"], c["8"], c["9"]),
                         (D("300000.00"), D("220000.00"), D("50000.00"), D("220000.00")))
        self.assertEqual((r["part1_number_of_transfers"], r["part1_total_proceeds"]),
                         (1, D("500000.00")))

    def test_opposite_signs_enter_zero(self):
        # line 4 = -10,000 (loss) and line 6 = 5,000 (gain): -0- on line 8.
        c = run(it(_1="100.00", _2="0", _4="-10000.00", _6="5000.00", _7="0"))["interests"][0]
        self.assertEqual(c["8"], D("0.00"))
        # line 5 > 0 and line 7 = 0 (zero or less): line 9 = 0.
        c = run(it(_1="1000.00", _2="0", _4="0", _6="0", _7="0"))["interests"][0]
        self.assertEqual(c["9"], D("0.00"))

    def test_loss_uses_smaller_magnitude(self):
        # 3 = -30,000 and line 4 = 0 -> line 5 = -30,000; line 7 = -20,000 -> line 9 = -20,000.
        c = run(it(_1="0", _2="30000.00", _4="0", _6="0", _7="-20000.00"))["interests"][0]
        self.assertEqual((c["5"], c["9"]), (D("-30000.00"), D("-20000.00")))

    def test_look_through_lines_16_and_17(self):
        # 5 = 220,000, 7 = 300,000: line 9 from line 5 -> line 16 = line 12 (10 + 11 = 40,000 + 10,000);
        # line 17 = 220,000 - 50,000 = 170,000. 13 + 14 = 15 isn't used.
        c = run(it(_1="500000.00", _2="200000.00", _4="80000.00", _6="50000.00", _7="300000.00",
                   _10="40000.00", _11="10000.00", _13="60000.00", _14="5000.00"))["interests"][0]
        self.assertEqual((c["12"], c["15"], c["16"], c["17"]),
                         (D("50000.00"), D("65000.00"), D("50000.00"), D("170000.00")))
        # line 9 from line 7 (7 smaller): line 16 = line 15.
        c = run(it(_1="500000.00", _2="200000.00", _4="80000.00", _6="50000.00", _7="100000.00",
                   _10="40000.00", _11="10000.00", _13="60000.00", _14="5000.00"))["interests"][0]
        self.assertEqual((c["9"], c["16"], c["17"]), (D("100000.00"), D("65000.00"), D("35000.00")))

    def test_line_18_path(self):
        c = run(it(_1="900000.00", _2="400000.00", _18="450000.00"))["interests"][0]
        self.assertEqual((c["3"], c["18"]), (D("500000.00"), D("450000.00")))

    def test_totals_across_interests(self):
        r = run(it(_1="100.00", _2="0", _4="0", _6="0", _7="0"),
                it(_1="250.00", _2="0", _4="0", _6="0", _7="0"))
        self.assertEqual((r["part1_number_of_transfers"], r["part1_total_proceeds"]),
                         (2, D("350.00")))

    def test_refusals(self):
        base = dict(_1="1.00", _2="0", _4="0", _6="0", _7="0")
        with self.assertRaisesRegex(ValueError, "one to four"):
            run(*[it(**base)] * 5)
        with self.assertRaisesRegex(ValueError, "together"):
            run(it(**base, _10="1.00"))
        with self.assertRaisesRegex(ValueError, "line 18"):
            run(it(**base, _18="1.00"))
        with self.assertRaises(ValueError):
            run(it(_1="1.00", _2=None, _4="0", _6="0", _7="0"))
        with self.assertRaises(ValueError):
            run(it(**base), reviewed=False)


if __name__ == "__main__":
    unittest.main()
