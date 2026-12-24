"""Form 1120 Schedule J lines 5c (Form 3800 Part II) and 5d (Form 8827), 2025.

Sources: f3800--2025.pdf Part II lines 7-38 with the corporate rules (line 13 on line 11,
line 14 -0-), i3800--2025.pdf Line 7 (Schedule J line 2 without lines 1c, 1e, 1f) and
Line 10b (line 5b plus a Form 8978 line 5f amount); f8827--2025.pdf (Rev. 12-2025) lines 1-12;
i1120--2025.pdf Schedule J lines 5c and 5d. Synthetic amounts, hand-checked in comments.
"""
import unittest
from decimal import Decimal as D

from taxora.form1120_chain import schedule_j
from taxora.form1120_credits import CorporateCreditError


def sj(income="1000000.00", **kw):
    return schedule_j(taxable_income=income, **kw)


class Form3800CorporateTests(unittest.TestCase):
    def test_limit_with_foreign_tax_credit(self):
        # 1a = 21% x 1,000,000 = 210,000 = line 7; FTC 10,000 -> line 11 = 200,000.
        # Line 13 = 25% x (200,000 - 25,000) = 43,750; line 16 = 156,250.
        # Part I line 6 = 180,000 -> line 17 = 156,250; line 27 = 156,250; line 29 = 0;
        # specified credits 30,000 get nothing; line 38 = 156,250 = Schedule J 5c.
        r = sj(credit_lines={"5a": "10000.00"},
               form_3800={"part1_line6": "180000.00", "line30": "30000.00"})
        f = r["form_3800"]
        self.assertEqual((f["7"], f["9"], f["10c"], f["11"], f["12"]),
                         (D("210000.00"), D("210000.00"), D("10000.00"), D("200000.00"), D("200000.00")))
        self.assertEqual((f["13"], f["14"], f["15"], f["16"], f["17"]),
                         (D("43750.00"), D("0.00"), D("43750.00"), D("156250.00"), D("156250.00")))
        self.assertEqual((f["27"], f["29"], f["37"], f["38"]),
                         (D("156250.00"), D("0.00"), D("0.00"), D("156250.00")))
        self.assertEqual((r["5c"], r["6"], r["7"]), (D("156250.00"), D("166250.00"), D("43750.00")))

    def test_specified_credits_use_room_left_on_line_29(self):
        # Same tax; line 6 = 100,000 -> line 17 = 100,000; line 29 = 156,250 - 100,000 = 56,250;
        # specified 30,000 fits: line 37 = 30,000; line 38 = 130,000.
        r = sj(credit_lines={"5a": "10000.00"},
               form_3800={"part1_line6": "100000.00", "line30": "30000.00"})
        f = r["form_3800"]
        self.assertEqual((f["17"], f["21"], f["29"], f["36"], f["37"], f["38"]),
                         (D("100000.00"), D("56250.00"), D("56250.00"), D("30000.00"),
                          D("30000.00"), D("130000.00")))
        self.assertEqual(r["5c"], D("130000.00"))

    def test_corporations_figure_line_13_on_line_11_with_camt(self):
        # Line 2 = 21% x 500,000 = 105,000; CAMT 40,000 -> line 11 = 145,000, line 12 = 105,000.
        # Corporate line 13 = 25% x (145,000 - 25,000) = 30,000 (not 20,000 from line 12).
        # Line 16 = 115,000; line 6 = 200,000 -> line 17 = 115,000 = line 38; line 7 = 30,000.
        r = sj("500000.00", camt="40000.00", form_3800={"part1_line6": "200000.00"})
        f = r["form_3800"]
        self.assertEqual((f["8"], f["11"], f["12"], f["13"], f["16"], f["38"]),
                         (D("40000.00"), D("145000.00"), D("105000.00"), D("30000.00"),
                          D("115000.00"), D("115000.00")))
        self.assertEqual((r["4"], r["7"]), (D("145000.00"), D("30000.00")))

    def test_line_7_leaves_out_lines_1c_1e_1f_and_10b_takes_5b_and_5f(self):
        # Line 2 = 210,000 + 5,000 (1c) + 1,000 (1e) + 2,000 (1f) + 3,000 (1d) = 221,000.
        # Line 7 = 221,000 - 8,000 = 213,000; 10b = 5b 4,000 + 5f 6,000 = 10,000;
        # line 11 = 203,000; line 13 = 25% x 178,000 = 44,500; line 16 = 158,500 = 38.
        r = sj(tax_lines={"1c": "5000.00", "1d": "3000.00", "1e": "1000.00", "1f": "2000.00"},
               credit_lines={"5b": "4000.00", "5f": "6000.00"},
               form_3800={"part1_line6": "500000.00"})
        f = r["form_3800"]
        self.assertEqual((f["7"], f["10b"], f["11"], f["13"], f["38"]),
                         (D("213000.00"), D("10000.00"), D("203000.00"), D("44500.00"), D("158500.00")))

    def test_zero_line_11_skips_12_to_15(self):
        r = sj("100000.00", credit_lines={"5a": "21000.00"}, form_3800={"part1_line6": "5000.00"})
        f = r["form_3800"]
        self.assertEqual((f["11"], f["16"], f["17"], f["38"]), (D("0.00"),) * 4)
        self.assertNotIn("13", f)
        self.assertEqual(r["5c"], D("0.00"))

    def test_controlled_group_share(self):
        # Share 12,500: line 13 = 25% x (200,000 - 12,500) = 46,875; line 16 = 153,125.
        r = sj(credit_lines={"5a": "10000.00"},
               form_3800={"part1_line6": "180000.00", "controlled_group_member": True,
                          "controlled_group_share": "12500.00"})
        self.assertEqual((r["form_3800"]["13"], r["5c"]), (D("46875.00"), D("153125.00")))
        for bad, msg in (({"controlled_group_member": True}, "share of \\$25,000"),
                         ({"controlled_group_member": True, "controlled_group_share": "25000.01"},
                          "cannot exceed"),
                         ({"controlled_group_share": "1.00"}, "only for a controlled group"),
                         ({"section_383_384": True}, "383 or 384"),
                         ({"line31": "1.00"}, "not supported")):
            with self.subTest(bad=bad), self.assertRaisesRegex(CorporateCreditError, msg):
                sj(form_3800={"part1_line6": "1.00", **bad})

    def test_form_8810_allowed_passive_credit_on_line_3(self):
        # Tax 21,000 (under $25,000, so line 13 is 0). Form 8810 for a personal service corporation with
        # 40,000 net passive income allows 8,400 of a 10,000 passive credit (line 3); with the 3,000
        # nonpassive credit, line 6 = 11,400 = line 17 = 5c.
        from taxora.form1120_8810 import form8810
        passive = form8810(corporation_type="personal_service", schedule_j_line2="21000", taxable_income="100000",
                           line1d="40000", reviewed=True,
                           credits=[{"activity": "Rental", "form3800_line": "2", "current": "10000", "prior": "0"}])
        r = sj("100000.00", form_3800={"credits": {"current": [{"line": "1c", "amount": "3000"}]},
                                       "passive_8810": passive})
        f = r["form_3800"]
        self.assertEqual((f["part_i"]["2"], f["part_i"]["3"], f["6"], f["17"], r["5c"]),
                         (D("10000.00"), D("8400.00"), D("11400.00"), D("11400.00"), D("11400.00")))
        self.assertEqual(f["credit_use"]["allowed"], D("11400.00"))
        with self.assertRaises(Exception):
            sj("100000.00", form_3800={"part1_line6": "3000", "passive_8810": passive})

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "don't enter it too"):
            sj(credit_lines={"5c": "1.00"}, form_3800={"part1_line6": "1.00"})
        with self.assertRaisesRegex(CorporateCreditError, "Part I line 6"):
            sj(form_3800={})
        with self.assertRaisesRegex(CorporateCreditError, "negative"):
            sj(form_3800={"part1_line6": "-1.00"})

    def test_whole_dollars_rounds_line_13(self):
        # Line 30 = 200,002 -> 1a = 42,000.42 -> 42,000 whole; line 11 = 42,000 - 0;
        # line 13 = 25% x 17,000 = 4,250; with share 24,999: 25% x 17,001 = 4,250.25 -> 4,250.
        r = sj("200002.00", whole_dollars=True,
               form_3800={"part1_line6": "100000", "controlled_group_member": True,
                          "controlled_group_share": "24999"})
        self.assertEqual((r["form_3800"]["13"], r["5c"]), (D("4250"), D("37750.00")))


class Form8827Tests(unittest.TestCase):
    def test_prior_year_minimum_tax_credit(self):
        # Line 3 = 30,000 + 5,000 = 35,000; line 4 = 210,000; line 7 = 5a 10,000 + 5c 156,250
        # = 166,250; line 8 = 43,750; TMT 20,000 -> line 10 = 23,750 = line 11; line 12 = 11,250.
        # Schedule J line 6 = 10,000 + 156,250 + 23,750 = 190,000; line 7 = 20,000.
        r = sj(credit_lines={"5a": "10000.00"},
               form_3800={"part1_line6": "180000.00"},
               form_8827={"prior_year_camt": "30000.00", "prior_year_carryforward": "5000.00",
                          "tentative_minimum_tax": "20000.00"})
        f = r["form_8827"]
        self.assertEqual((f["3"], f["4"], f["6"], f["7"], f["8"], f["10"], f["11"], f["12"]),
                         (D("35000.00"), D("210000.00"), D("210000.00"), D("166250.00"),
                          D("43750.00"), D("23750.00"), D("23750.00"), D("11250.00")))
        self.assertEqual((r["5d"], r["6"], r["7"]), (D("23750.00"), D("190000.00"), D("20000.00")))

    def test_bem_tax_on_line_5_and_credit_capped_by_line_3(self):
        # 1c 5,000 and 1e 1,000 stay out of line 4; 1f 2,000 is line 5.
        # Line 4 = 218,000 - 8,000 = 210,000; line 6 = 212,000; entered 5c 12,000 -> line 8
        # 200,000; TMT 0 -> line 10 = 200,000; line 3 = 7,000 -> line 11 = 7,000; line 12 = 0.
        r = sj(tax_lines={"1c": "5000.00", "1e": "1000.00", "1f": "2000.00"},
               credit_lines={"5c": "12000.00"},
               form_8827={"prior_year_camt": "7000.00", "prior_year_carryforward": "0.00",
                          "tentative_minimum_tax": "0.00"})
        f = r["form_8827"]
        self.assertEqual((f["4"], f["5"], f["6"], f["8"], f["11"], f["12"]),
                         (D("210000.00"), D("2000.00"), D("212000.00"), D("200000.00"),
                          D("7000.00"), D("0.00")))
        self.assertEqual(r["5d"], D("7000.00"))

    def test_not_an_applicable_corporation_has_zero_tmt(self):
        # i4626--2025.pdf "Calculating CAMT": TMT is zero for a corporation that isn't an
        # applicable corporation. Line 4 = 210,000 = line 8; line 10 = 210,000; line 3 = 12,000
        # -> line 11 = 12,000 = 5d; line 12 = 0.
        r = sj(form_8827={"prior_year_camt": "12000.00", "prior_year_carryforward": "0.00",
                          "applicable_corporation": False})
        self.assertEqual((r["form_8827"]["9"], r["form_8827"]["11"], r["5d"]),
                         (D("0.00"), D("12000.00"), D("12000.00")))
        base = {"prior_year_camt": "1", "prior_year_carryforward": "0", "applicable_corporation": False}
        for bad, kw in ((dict(base, tentative_minimum_tax="0"), {}), (base, {"camt": "100.00"}),
                        (dict(base, applicable_corporation="no"), {})):
            with self.subTest(bad=bad), self.assertRaises(CorporateCreditError):
                sj(form_8827=bad, **kw)

    def test_refusals(self):
        good = {"prior_year_camt": "1.00", "prior_year_carryforward": "0.00",
                "tentative_minimum_tax": "0.00"}
        with self.assertRaisesRegex(ValueError, "don't enter it too"):
            sj(credit_lines={"5d": "1.00"}, form_8827=good)
        with self.assertRaisesRegex(CorporateCreditError, "line 9 tentative"):
            sj(form_8827={"prior_year_camt": "1.00", "prior_year_carryforward": "0.00"})
        with self.assertRaisesRegex(CorporateCreditError, "383 or 384"):
            sj(form_8827=dict(good, section_383_384=True))



class SpecifiedCreditsTests(unittest.TestCase):
    """Form 3800 Part II lines 30, 34 and 37 from specified credits (f3800--2025.pdf Part II;
    i3800--2025.pdf Credit Ordering Rule), through Schedule J line 5c."""

    def test_specified_credits_use_line_37(self):
        from taxora.form1120_chain import schedule_j
        # Line 1a 210,000 = line 11. Line 13 = 25% x (210,000 - 25,000) = 46,250; line 16 163,750;
        # line 17 = general credit 50,000. Line 27 = 210,000 - 46,250 = 163,750; line 29 = 163,750 -
        # 50,000 = 113,750; line 36 = 100,000 + 20,000 = 120,000; line 37 = 113,750; line 38 =
        # 163,750 = Schedule J line 5c. The 2023 carryforward is used first, then 93,750 of the 2025
        # specified credit; 6,250 is left.
        r = schedule_j(taxable_income="1000000.00", form_3800={
            "credits": {"current": [{"line": "1a", "amount": "50000"}]},
            "specified_credits": {"current": [{"line": "4a", "amount": "100000"}],
                                  "carryforwards": [{"origin_year": 2023, "amount": "20000"}]}})
        f = r["form_3800"]
        self.assertEqual((f["30"], f["34"], f["37"], f["38"], r["5c"]),
                         (D("100000.00"), D("20000.00"), D("113750.00"), D("163750.00"),
                          D("163750.00")))
        use = f["specified_credit_use"]
        self.assertEqual((use["carryforward_used"], use["current_used"], use["unused_2025_credit"]),
                         (D("20000.00"), D("93750.00"), D("6250.00")))

    def test_empowerment_zone_credit_lines_22_to_26(self):
        from taxora.form1120_chain import schedule_j
        # Line 19 = greater of line 13 (46,250) or 75% of line 14 (0); line 20 = 210,000 - 46,250
        # = 163,750; line 21 = 163,750 - 50,000 = 113,750. Line 22 = Part III line 3 30,000 + the
        # 2022 carryforward 10,000 = 40,000 = line 25 = line 26 (smaller of 21 and 25); line 28 =
        # 50,000 + 40,000 = 90,000 = line 38. The carryforward is used first.
        r = schedule_j(taxable_income="1000000.00", form_3800={
            "credits": {"current": [{"line": "1a", "amount": "50000"}]},
            "empowerment_zone": {"current": [{"line": "3", "amount": "30000"}],
                                 "carryforwards": [{"origin_year": 2022, "amount": "10000"}]}})
        f = r["form_3800"]
        self.assertEqual((f["21"], f["22"], f["25"], f["26"], f["28"], f["38"]),
                         (D("113750.00"), D("40000.00"), D("40000.00"), D("40000.00"),
                          D("90000.00"), D("90000.00")))
        self.assertEqual(f["empowerment_zone_credit_use"]["carryforward_used"], D("10000.00"))
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="1000000.00", form_3800={
                "part1_line6": "0", "line25": "1",
                "empowerment_zone": {"current": [{"line": "3", "amount": "1"}]}})

    def test_specified_refusals(self):
        from taxora.form1120_chain import schedule_j
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="1000000.00", form_3800={
                "part1_line6": "0", "line30": "1",
                "specified_credits": {"current": [{"line": "4a", "amount": "1"}]}})
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="1000000.00", form_3800={
                "part1_line6": "0", "specified_credits": {"current": [{"line": "1a", "amount": "1"}]}})
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="1000000.00", form_3800={
                "part1_line6": "0", "line35": "5000",
                "specified_credits": {"current": [{"line": "4a", "amount": "100"}]}})


if __name__ == "__main__":
    unittest.main()
