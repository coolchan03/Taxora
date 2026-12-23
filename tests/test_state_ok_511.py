"""Oklahoma 2025 Form 511, 511-NR and schedules. Figures worked by hand from the form lines; tax from the packet's tax table."""
import unittest
from decimal import Decimal

from taxora.state_ok_511 import compute_511, compute_511_schedules, compute_511nr, compute_511nr_1, compute_511nr_schedules
from taxora.state_ok_form511 import tax_2025
from test_state_mo_schedules import keys


class OklahomaReturns(unittest.TestCase):
    def test_resident(self):
        r = keys(compute_511, filing_status="single", line_1="41000", line_2="1500", line_6="500", line_f1="100", line_f3="2000", line_g1="1000",
                 line_21="2000", line_35="10")
        self.assertEqual((r["7"], r["9"], r["12"], r["13"]), (40000, 40000, 7350, 32650))
        self.assertEqual(r["14a"], tax_2025("single", "32650"))
        # 5% of 2,000 = 100 beats 20 and is prorated 40,000/41,000 = 97.56%: 98. Earned income credit 50 x 97.56% = 49.
        self.assertEqual((r["f6"], r["15"], r["28"], r["31"]), (Decimal("97.56"), 98, 49, 2049))
        self.assertEqual((r["18"], r["38"]), (r["14"] - 98, r["33"] - r["20"] - 10))
        self.assertEqual(keys(compute_511, filing_status="mfj", line_1="100001", line_f3="4000")["15"], 0)

    def test_out_of_state_income(self):
        # 60,000 less 15,000 out of state: 75% of 12,700 + 2,000.
        r = keys(compute_511, filing_status="mfj", line_1="60000", line_4="15000", exemptions=2)
        self.assertEqual((r["e3"], r["e4"], r["12"], r["13"]), (14700, 75, 11025, 33975))
        self.assertNotIn("10", r)

    def test_itemized(self):
        r = keys(compute_511, filing_status="mfj", line_1="90000", itemize=True, line_d1="40000", line_d2="5000", line_d4="3000", line_d5="4000")
        self.assertEqual((r["d3"], r["d6"], r["d11"], r["10"]), (35000, 28000, 24000, 24000))
        r = keys(compute_511, filing_status="mfj", line_1="90000", itemize=True, line_d1="24000", line_d2="5000", line_d5="4000")
        self.assertEqual((r["d6"], r["10"]), (15000, 19000))

    def test_schedules(self):
        r = keys(compute_511_schedules, line_a1="100", line_a5="6000", line_a6="4000", line_b1="50", line_b9="5", line_c3="10000")
        self.assertEqual((r["a18"], r["b10"], r["c7"]), (10100, 55, 10000))
        for kw, words in ((dict(line_a5="6000", line_a6="4001"), "10,000 for each"), (dict(line_c3="10001"), "529"),
                          (dict(people_with_retirement_income_count=3), "retirement income")):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                keys(compute_511_schedules, **kw)

    def test_nonresident(self):
        one = keys(compute_511nr_1, line_1a="50000", line_1b="20000", line_2a="1000", line_17a="400", line_17b="100")
        self.assertEqual((one["18"], one["19"]), (19900, 50600))
        s = keys(compute_511nr_schedules, line_1aa="10", line_1ab="4", line_2sa="700", line_2sb="7", line_12sa="3", line_c1="9")
        self.assertEqual((s["9aa"], s["9ab"], s["19sa"], s["19sb"], s["c7"]), (10, 4, 703, 7, 9))
        r = keys(compute_511nr, filing_status="single", line_1="20000", line_2="50000", line_24="1000")
        self.assertEqual((r["13"], r["17"], r["16"]), (42650, 40, tax_2025("single", "42650")))
        self.assertEqual(r["18"], (r["16"] * Decimal("0.4")).quantize(Decimal(1), rounding="ROUND_HALF_UP"))
        self.assertEqual(r["39"], max(0, r["18"] - 1000))
        r = keys(compute_511nr, filing_status="single", residency="part_year", line_1="20000", line_2="50000", line_g1="1000")
        self.assertEqual(r["28"], 20)

    def test_refusals(self):
        for f, kw, words in ((compute_511, dict(filing_status="x"), "status must"), (compute_511, dict(line_d1="5"), "Mark itemize"),
                             (compute_511, dict(line_35="1"), "lines 35 and 36"), (compute_511, dict(line_32="1"), "line 32"),
                             (compute_511nr, dict(filing_status="x"), "status must"), (compute_511nr, dict(residency="resident"), "Form 511"),
                             (compute_511nr, dict(line_19="1"), "nonresident cannot"), (compute_511nr, dict(line_f3="1"), "military")):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                keys(f, **{"filing_status": "single", **kw})


if __name__ == "__main__":
    unittest.main()
