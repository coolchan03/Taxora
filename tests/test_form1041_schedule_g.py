"""Form 1041 (2025) Schedule G Parts I-II, Form 8960 lines 18a-21 and page 1 lines 24-30
(taxora/form1041_schedule_g.py). Synthetic values only, checked by hand.

Sources: f1041--2025.pdf page 1 lines 24-30 and Schedule G lines 1a-19; i1041--2025.pdf
Schedule G instructions and 2025 Tax Rate Schedule; f8960--2025.pdf lines 18a-21;
i8960--2025.pdf lines 18a-21 and the QFT example ($216.60).
"""
import unittest
from decimal import Decimal as D

from taxora.form1041_schedule_g import compute, niit_esbt, niit_trust, page1_lines_24_30, schedule_g
from tests.test_form1041_chain import PAGE1_BASE

ZERO = "0.00"
PART1_ZERO = {k: ZERO for k in ("1a", "1b", "1c", "1d", "2a", "2b", "2c", "2d",
                                "5", "6a", "6b", "6c", "7", "8")}
PART2_ZERO = {k: ZERO for k in ("10", "11", "13", "14", "15", "16", "17", "18a", "18b", "18c")}


def part1(**kw):
    out = dict(PART1_ZERO)
    out.update({k.replace("l", "", 1): v for k, v in kw.items()})
    return out


def part2(**kw):
    out = dict(PART2_ZERO)
    out.update({k.replace("l", "", 1): v for k, v in kw.items()})
    return out


class Form8960TrustTests(unittest.TestCase):
    def test_irs_qft_example(self):
        # i8960 2025: two contracts, $37,000 NII, 19b $31,300, line 20 $5,700, NIIT $216.60.
        r = niit_trust(nii="37000", deductions_18b="0", agi="37000",
                       qft_contracts_over_threshold=2)
        self.assertEqual(r["19b"], D("31300.00"))
        self.assertEqual(r["20"], D("5700.00"))
        self.assertEqual(r["21"], D("216.60"))

    def test_complex_trust_smaller_of_18c_and_19c(self):
        # 18c = 30,000 - 10,000 = 20,000; 19c = 25,000 - 15,650 = 9,350; 3.8% = 355.30.
        r = niit_trust(nii="30000", deductions_18b="10000", agi="25000")
        self.assertEqual((r["18c"], r["19b"], r["19c"], r["20"], r["21"]),
                         (D("20000.00"), D("15650.00"), D("9350.00"), D("9350.00"),
                          D("355.30")))

    def test_distributions_above_nii_give_zero(self):
        r = niit_trust(nii="5000", deductions_18b="8000", agi="40000")
        self.assertEqual((r["18c"], r["21"]), (D("0.00"), D("0.00")))

    def test_agi_below_threshold_gives_zero(self):
        self.assertEqual(niit_trust(nii="9000", deductions_18b="0", agi="15650")["21"],
                         D("0.00"))

    def test_rounds_to_cents(self):
        # 15,663 - 15,650 = 13 x 3.8% = 0.494 -> 0.49.
        self.assertEqual(niit_trust(nii="20000", deductions_18b="0", agi="15663")["21"],
                         D("0.49"))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "ESBT"):
            niit_trust(nii="1", deductions_18b="0", agi="1", esbt=True)
        for bad in (0, -1, 1.5, True):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "QFT"):
                niit_trust(nii="1", deductions_18b="0", agi="1",
                           qft_contracts_over_threshold=bad)
        with self.assertRaisesRegex(ValueError, "negative"):
            niit_trust(nii="-1", deductions_18b="0", agi="1")
        with self.assertRaisesRegex(ValueError, "19a"):
            niit_trust(nii="1", deductions_18b="0", agi=None)


class EsbtNiitTests(unittest.TestCase):
    def esbt(self, **kw):
        args = dict(non_s_line8="80000", s_portion_nii="20000", deductions_line11="5000",
                    non_s_agi="60000", s_portion_net_income="25000", deductions_18b="10000",
                    reviewed=True)
        args.update(kw)
        return niit_esbt(**args)

    def test_esbt_combines_non_s_and_s_portion(self):
        # i8960 2025 ESBT steps: line 8 = 80,000 + 20,000; line 12 = 100,000 - 5,000;
        # 18c = 95,000 - 10,000; 19a = 60,000 + 25,000; 19c = 85,000 - 15,650 = 69,350;
        # line 20 = 69,350; 3.8% = 2,635.30.
        r = self.esbt()
        self.assertEqual((r["8"], r["11"], r["12"], r["18a"], r["18b"], r["18c"]),
                         (D("100000.00"), D("5000.00"), D("95000.00"), D("95000.00"),
                          D("10000.00"), D("85000.00")))
        self.assertEqual((r["19a"], r["19b"], r["19c"], r["20"], r["21"]),
                         (D("85000.00"), D("15650.00"), D("69350.00"), D("69350.00"),
                          D("2635.30")))

    def test_s_portion_loss_and_zero_floor(self):
        # S portion loss of 10,000 takes AGI to 10,000, below the 15,650 threshold: no NIIT.
        r = self.esbt(non_s_line8="10000", s_portion_nii="-2000", deductions_line11="500",
                      non_s_agi="20000", s_portion_net_income="-10000")
        self.assertEqual((r["12"], r["19a"], r["19c"], r["21"]),
                         (D("7500.00"), D("10000.00"), D("0.00"), D("0.00")))
        # A negative combined line 8 floors line 12 and line 20 at zero.
        r = self.esbt(non_s_line8="1000", s_portion_nii="-5000", deductions_line11="0",
                      non_s_agi="50000", s_portion_net_income="25000")
        self.assertEqual((r["8"], r["12"], r["18a"], r["18c"], r["21"]),
                         (D("-4000.00"), D("0.00"), D("0.00"), D("0.00"), D("0.00")))

    def test_refusals_and_schedule_g_route(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            self.esbt(reviewed=False)
        for kw in (dict(non_s_line8="-1"), dict(deductions_line11="-1"),
                   dict(deductions_18b="-1"), dict(s_portion_nii=None)):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.esbt(**kw)
        p1 = part1()
        del p1["5"]
        g = schedule_g(part1=p1, part2=part2(),
                       form8960_esbt=dict(non_s_line8="80000", s_portion_nii="20000",
                                          deductions_line11="5000", non_s_agi="60000",
                                          s_portion_net_income="25000", deductions_18b="10000",
                                          reviewed=True))
        self.assertEqual((g["5"], g["9"], g["form8960"]["21"]),
                         (D("2635.30"), D("2635.30"), D("2635.30")))
        with self.assertRaisesRegex(ValueError, "not both"):
            schedule_g(part1=part1(), part2=part2(), form8960=dict(nii="1", deductions_18b="0", agi="1"),
                       form8960_esbt=dict(non_s_line8="1", s_portion_nii="0", deductions_line11="0",
                                          non_s_agi="1", s_portion_net_income="0",
                                          deductions_18b="0", reviewed=True))


class ScheduleGTests(unittest.TestCase):
    def test_part1_and_part2_hand_check(self):
        p1 = part1(l1a="3777", l1c="100", l2a="50", l7="200")
        del p1["5"]
        g = schedule_g(part1=p1, part2=part2(l10="5000", l11="1000", l14="300"),
                       form8960=dict(nii="30000", deductions_18b="10000", agi="25000"))
        # 1e 3,877; 2e 50; 3 3,827; 5 355.30; 9 = 3,827 + 355.30 + 200 = 4,382.30.
        self.assertEqual((g["1e"], g["2e"], g["3"], g["5"], g["9"]),
                         (D("3877.00"), D("50.00"), D("3827.00"), D("355.30"), D("4382.30")))
        # 12 = 5,000 - 1,000; 19 = 4,000 + 300.
        self.assertEqual((g["12"], g["19"]), (D("4000.00"), D("4300.00")))
        lines = page1_lines_24_30(schedule_g_result=g, penalty="10")
        # 24 + 27 = 4,392.30 against 4,300 paid.
        self.assertEqual((lines["28"], lines["29"]), (D("92.30"), D("0.00")))

    def test_overpayment_and_line_30(self):
        p1 = part1(l1a="3777", l1c="100", l2a="50", l5="355.30", l7="200")
        g = schedule_g(part1=p1, part2=part2(l10="6000", l11="1000", l14="300"))
        lines = page1_lines_24_30(schedule_g_result=g, credited_to_next_year="500")
        # 19 = 5,300; 29 = 5,300 - 4,382.30 = 917.70; 30b = 417.70.
        self.assertEqual((lines["28"], lines["29"], lines["30a"], lines["30b"]),
                         (D("0.00"), D("917.70"), D("500.00"), D("417.70")))
        with self.assertRaisesRegex(ValueError, "30a"):
            page1_lines_24_30(schedule_g_result=g, credited_to_next_year="917.71")

    def test_lines_25a_25b_and_1062_payment(self):
        g = schedule_g(part1=part1(l1a="1000"), part2=part2(l10="900", l18c="300"))
        lines = page1_lines_24_30(schedule_g_result=g, line25a="50", line25b="100")
        # owed 1,000 + 50 + 100 = 1,150; paid 900 + 300 = 1,200; overpaid 50.
        self.assertEqual((lines["26"], lines["29"]), (D("1200.00"), D("50.00")))

    def test_credits_floor_line_3_at_zero(self):
        g = schedule_g(part1=part1(l1a="100", l2b="500", l8="25"), part2=part2())
        self.assertEqual((g["3"], g["9"]), (D("0.00"), D("25.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "ESBT"):
            schedule_g(part1={**part1(), "4": "1"}, part2=part2())
        with self.assertRaisesRegex(ValueError, "line 11"):
            schedule_g(part1=part1(), part2=part2(l10="100", l11="101"))
        with self.assertRaisesRegex(ValueError, "not both"):
            schedule_g(part1=part1(), part2=part2(),
                       form8960=dict(nii="1", deductions_18b="0", agi="1"))
        p1 = part1()
        del p1["5"]
        with self.assertRaisesRegex(ValueError, "line 5"):
            schedule_g(part1=p1, part2=part2())
        with self.assertRaisesRegex(ValueError, "negative"):
            schedule_g(part1=part1(l6b="-1"), part2=part2())
        with self.assertRaisesRegex(ValueError, "Unknown"):
            schedule_g(part1={**part1(), "9": "1"}, part2=part2())
        with self.assertRaisesRegex(ValueError, "Unknown"):
            schedule_g(part1=part1(), part2={**part2(), "12": "1"})


class EndToEndTests(unittest.TestCase):
    def page1(self, **kw):
        return {**PAGE1_BASE, "interest": "20000.00", "fiduciary_fees": "2000.00", **kw}

    def test_complex_trust_tax_niit_and_balance_due(self):
        p1 = part1()
        del p1["1a"], p1["5"]
        r = compute(page1=self.page1(), part1=p1, part2=part2(l10="4000"),
                    form8960=dict(nii="18000", deductions_18b="0", agi="17900"))
        page, g = r["page1"], r["schedule_g"]
        # Line 17 18,000 - exemption 100 = 17,900; tax 3,777 + 37% x 2,250 = 4,609.50.
        self.assertEqual((page["23"], g["1a"]), (D("17900.00"), D("4609.50")))
        # NIIT: 19c = 17,900 - 15,650 = 2,250 = line 20; 3.8% = 85.50.
        self.assertEqual(g["5"], D("85.50"))
        self.assertEqual((page["24"], page["26"], page["28"]),
                         (D("4695.00"), D("4000.00"), D("695.00")))

    def test_compute_refusals(self):
        p1 = part1()
        del p1["5"]
        with self.assertRaisesRegex(ValueError, "1a"):
            compute(page1=self.page1(), part1=p1, part2=part2())
        del p1["1a"]
        with self.assertRaisesRegex(ValueError, "line 8"):
            compute(page1=self.page1(other_schedule_g_taxes="5"), part1=p1, part2=part2(),
                    form8960=dict(nii="0", deductions_18b="0", agi="0"))


if __name__ == "__main__":
    unittest.main()
