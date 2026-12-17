"""Form 1040 (2025) line arithmetic from 1z through 37, given line inputs. Synthetic values only."""
import unittest

from taxora.form1040_chain import chain, ChainError


class ChainTests(unittest.TestCase):
    def base(self, **over):
        v = {"1z": "100000.00", "2b": "1000.00", "3b": "500.00", "4b": "0", "5b": "0",
             "6b": "0", "7a": "2000.00", "8": "0", "10": "3000.00", "12e": "15750.00",
             "13a": "0", "13b": "0", "16": "10000.00", "17": "0", "19": "0", "20": "0",
             "23": "0", "25d": "12000.00", "26": "0", "27a": "0", "28": "0", "29": "0",
             "30": "0", "31": "0"}
        v.update(over)
        return v

    def test_total_income_and_agi(self):
        r = chain(self.base())
        self.assertEqual(r["9"], "103500.00")   # 100000+1000+500+2000
        self.assertEqual(r["11a"], "100500.00")  # 103500-3000

    def test_taxable_income_floors_at_zero(self):
        r = chain(self.base(**{"1z": "1000.00", "2b": "0", "3b": "0", "7a": "0",
                               "10": "0", "12e": "15750.00"}))
        self.assertEqual(r["15"], "0.00")

    def test_tax_and_total_tax(self):
        r = chain(self.base())
        # 14 = 12e + 13a + 13b; 15 = 11a - 14; 16 = tax; 18 = 16 + 17; 22 = 18 - 21 floored; 24 = 22 + 23
        self.assertEqual(r["14"], "15750.00")
        self.assertEqual(r["15"], "84750.00")
        self.assertEqual(r["18"], "10000.00")
        self.assertEqual(r["24"], "10000.00")

    def test_refund_when_payments_exceed_tax(self):
        r = chain(self.base())
        # 33 = 25d + 26 + 32 = 12000; 34 = 33 - 24 = 2000 overpaid; 35a is the refund
        self.assertEqual(r["33"], "12000.00")
        self.assertEqual(r["34"], "2000.00")
        self.assertEqual(r["37"], "0.00")

    def test_amount_owed_when_tax_exceeds_payments(self):
        r = chain(self.base(**{"25d": "4000.00"}))
        self.assertEqual(r["37"], "6000.00")
        self.assertEqual(r["34"], "0.00")

    def test_line32_sums_refundable_credits(self):
        r = chain(self.base(**{"27a": "100.00", "28": "200.00", "29": "300.00", "30": "400.00", "31": "500.00"}))
        self.assertEqual(r["32"], "1500.00")

    def test_line19_plus_20_and_line21(self):
        r = chain(self.base(**{"19": "2000.00", "20": "300.00"}))
        self.assertEqual(r["21"], "2300.00")
        self.assertEqual(r["22"], "7700.00")

    def test_missing_input_is_refused_not_zeroed(self):
        v = self.base()
        del v["16"]
        with self.assertRaises(ChainError):
            chain(v)

    def test_negative_input_refused(self):
        with self.assertRaises(ChainError):
            chain(self.base(**{"2b": "-1.00"}))

    def test_unknown_line_refused(self):
        with self.assertRaises(ChainError):
            chain(self.base(**{"99": "1.00"}))


class ScheduleWiringTests(unittest.TestCase):
    """Form 1040 (2025): line 8 = Schedule 1 line 10, line 10 = Schedule 1 line 26,
    line 17 = Schedule 2 line 3, line 20 = Schedule 3 line 8, line 31 = Schedule 3 line 15."""
    def base(self, **kw):
        d = {k: "0.00" for k in ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8", "10", "12e", "13a",
                                 "13b", "16", "17", "19", "20", "23", "25d", "26", "27a", "28", "29",
                                 "30", "31")}
        d.update(kw)
        return d

    def test_schedules_1_2_3_feed_the_chain(self):
        from taxora.schedule1_1040 import schedule1
        from taxora.individual_schedules_2_3 import schedule2, schedule3
        s1 = schedule1("single", {"3": "-4000", "7": "1000"}, {"18": "100"})
        s2 = schedule2({"1a": "250", "4": "800"})
        s3 = schedule3({"2": "600", "10": "300"})
        lines = self.base(**{"1z": "60000", "7a": "-3000", "12e": "15750", "16": "4000", "25d": "5000"})
        for k in ("8", "10", "17", "20", "23", "31"):
            del lines[k]
        r = chain(lines, schedule2=s2, schedule1=s1, schedule3=s3)
        # 9 = 60,000 - 3,000 - 3,000 = 54,000; 11a = 53,900; 15 = 38,150.
        self.assertEqual((r["9"], r["11a"], r["15"]), ("54000.00", "53900.00", "38150.00"))
        # 18 = 4,000 + Schedule 2 line 3 (250); 22 = 4,250 - 600 = 3,650; 23 = Schedule 2
        # line 21 (line 4 only, 800); 24 = 4,450.
        self.assertEqual((r["18"], r["22"], r["24"]), ("4250.00", "3650.00", "4450.00"))
        # 33 = 5,000 + 300 = 5,300; overpayment 34 = 850.
        self.assertEqual((r["33"], r["34"], r["37"]), ("5300.00", "850.00", "0.00"))

    def test_capital_loss_and_schedule1_loss_allowed_others_refused(self):
        r = chain(self.base(**{"1z": "1000", "7a": "-3000", "8": "-500"}))
        self.assertEqual((r["9"], r["15"]), ("-2500.00", "0.00"))
        with self.assertRaises(ChainError):
            chain(self.base(**{"16": "-1"}))

    def test_schedule_lines_not_entered_twice(self):
        from taxora.schedule1_1040 import schedule1
        from taxora.individual_schedules_2_3 import schedule2
        with self.assertRaises(ChainError):
            chain(self.base(), schedule1=schedule1("single", {}, {}))
        with self.assertRaises(ChainError):
            chain(self.base(**{"17": "1"}), schedule2=schedule2({"1a": "2"}) | {})
        lines = self.base(**{"17": "2"}); del lines["23"]
        self.assertEqual(chain(lines, schedule2=schedule2({"1a": "2"}))["18"], "2.00")


if __name__ == "__main__":
    unittest.main()


class EICWiringTests(unittest.TestCase):
    """Form 1040 (2025) line 27a from the EIC Worksheet. Worksheet A line 3 is line 11b. Single,
    no child, $10,000 wages: the 2025 EIC Table's no-child column gives $649 (the 2025 maximum)."""
    def setUp(self):
        from taxora.eic_2025 import earned_income_credit, ATTESTATIONS
        self.eic = lambda agi: earned_income_credit(
            filing_status="single", qualifying_children=0, earned_income="10000", agi=agi,
            investment_income="0", attestations={k: True for k in ATTESTATIONS}, age_25_to_64=True)
        self.lines = ScheduleWiringTests.base(None, **{"1z": "10000.00", "12e": "15750.00"})
        del self.lines["27a"]

    def test_eic_feeds_line_27a_and_refund(self):
        out = chain(self.lines, eic=self.eic("10000"))
        self.assertEqual((out["15"], out["24"], out["32"], out["33"], out["34"]),
                         ("0.00", "0.00", "649.00", "649.00", "649.00"))

    def test_eic_agi_must_match_line_11(self):
        with self.assertRaises(ChainError):
            chain(self.lines, eic=self.eic("9000"))

    def test_eic_not_entered_twice(self):
        with self.assertRaises(ChainError):
            chain({**self.lines, "27a": "649.00"}, eic=self.eic("10000"))
