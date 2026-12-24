"""West Virginia 2025 Schedules M, A, E, HEPTC-1, UT and the credit recap. Figures worked by hand from the form lines."""
import unittest

from taxora.state_wv_it140 import compute_it140
from taxora.state_wv_schedules import (compute_heptc1, compute_recap, compute_schedule_a, compute_schedule_a_part_2, compute_schedule_e,
                                       compute_schedule_m, compute_schedule_ut)
from test_state_mo_schedules import keys


class WestVirginiaSchedules(unittest.TestCase):
    def test_schedule_m_instruction_example(self):
        # John: police retirement 7,000 and 500 of savings bond interest, 13,000 in all: 8,000 - 7,500 = 500. Mary: 8,000 - 500 = 7,500.
        r = keys(compute_schedule_m, filing_status=3, line_29y="500", line_29s="500", line_31y="7000", line_47cy="13000", line_47cs="13000",
                 you_are_65_or_disabled=True, spouse_is_65_or_disabled=True)
        self.assertEqual((r["47y"], r["47s"], r["50"]), (500, 7500, 16000))

    def test_schedule_m(self):
        r = keys(compute_schedule_m, filing_status=1, federal_agi="60000", line_33ay="1500", line_33by="1500", line_34ay="20000", line_34by="4000",
                 line_45ay="900", line_45by="300", line_51="10", line_58="5")
        self.assertEqual((r["33y"], r["34cy"], r["34y"], r["45y"], r["49y"], r["59"]), (2000, 16000, 10400, 600, 13000, 15))
        self.assertEqual(keys(compute_schedule_m, filing_status=3, federal_agi="60000", line_34ay="100")["34y"], 100)
        self.assertEqual(keys(compute_schedule_m, filing_status=1, line_32y="3000", line_48y="5000")["50"], 8000)
        for kw, words in ((dict(line_29s="1"), "joint"), (dict(line_34by="1"), r"34\(a\)"), (dict(line_44y="25001"), "25,000"),
                          (dict(line_47cy="5"), "65 or older"), (dict(line_32y="3000", line_48y="5001"), "8,000"), (dict(filing_status=6), "status")):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                keys(compute_schedule_m, **{"filing_status": 1, **kw})

    def test_schedule_a_and_return(self):
        # Rate schedule on 60,000: 1,165.50 + 20,000 x 4.44% = 2,053.50 -> 2,054; 25,000 / 62,000 = 0.4032 -> 828.17.
        r = keys(compute_schedule_a, filing_status=1, line_1a="62000", line_1c="25000", line_t7="60000", line_t3="62000")
        self.assertEqual((r["23a"], r["26"], r["p1"], r["p4"]), (62000, 25000, 2054, 828))
        r = keys(compute_schedule_a, filing_status=1, residency="part_year", line_1b="500", line_1c="600", line_16b="100", line_25="7", line_t3="9")
        self.assertEqual((r["23b"], r["24"], r["26"]), (400, 1000, 1007))
        base = dict(filing_status=1, federal_agi="62000", total_exemptions=1, reviewed=True)
        out = compute_it140(**base, part_year_or_nonresident=True, schedule_a_tax="828")
        self.assertEqual((out["line7"], out["line8"]), (60000, 828))
        for f, kw, words in ((compute_it140, dict(part_year_or_nonresident=True), "Fill Schedule A"), (compute_it140, dict(schedule_a_tax="1"), "only for a part-year")):
            with self.assertRaisesRegex(ValueError, words):
                f(**base, **kw)
        for kw, words in ((dict(line_1b="1"), "column B"), (dict(residency="resident"), "only for a nonresident"), (dict(filing_status=0), "status")):
            with self.assertRaisesRegex(ValueError, words):
                keys(compute_schedule_a, **{"filing_status": 1, **kw})

    def test_part_2(self):
        self.assertEqual(keys(compute_schedule_a_part_2, line_6y="100", line_6s="50", only_wages_and_reciprocal_state_or_military=True)["7"], 150)
        with self.assertRaisesRegex(ValueError, "Part II is only"):
            keys(compute_schedule_a_part_2, line_6y="1")

    def test_schedule_e(self):
        # Tax 2,054 on 60,000; 15,000 of 62,000 taxed elsewhere: 496.94. Without it 45,000: 1,387.50 -> 1,388, saving 666.
        kw = dict(filing_status=1, line_1="900", line_2="2054", line_3="15000", line_4="62000", line_t7="60000")
        r = keys(compute_schedule_e, **kw)
        self.assertEqual((r["5"], r["6"], r["7"], r["8"], r["9"], r["10"]), (497, 45000, 1388, 666, 2054, 497))
        self.assertEqual(keys(compute_schedule_e, **kw, line_9r="1900")["10"], 154)
        self.assertEqual(keys(compute_schedule_e, **kw, part_year_resident=True)["6"], 47000)

    def test_heptc_recap_and_use_tax(self):
        r = keys(compute_heptc1, line_1="2500", line_2="100", line_4="30000", line_4d="5000")
        self.assertEqual((r["6"], r["7"], r["9"]), (35000, 1400, 1000))
        self.assertEqual(keys(compute_heptc1, line_1="1500", line_4="30000")["9"], 300)
        self.assertEqual(keys(compute_heptc1, line_4="63450", people_in_home_count=2)["9"], 0)
        for kw, words in ((dict(line_4="46951"), "over"), (dict(people_in_home_count=0), "at least 1"),
                          (dict(claims_disabled_veteran_credit=True), "not available with")):
            with self.assertRaisesRegex(ValueError, words):
                keys(compute_heptc1, **kw)
        r = keys(compute_recap, line_1="10", line_2="5", line_18f="101", line_26="1")
        self.assertEqual((r["18"], r["27"]), (51, 67))
        # The instruction example: 3,333.34 at 6% is 200; 5,000 at 1% is 50.
        r = keys(compute_schedule_ut, line_1="3333.34", line_4b="5000", line_4c="1")
        self.assertEqual((r["3"], r["4d"], r["11"]), (200, 50, 250))
        with self.assertRaisesRegex(ValueError, "percent"):
            keys(compute_schedule_ut, line_4c="6")


if __name__ == "__main__":
    unittest.main()
