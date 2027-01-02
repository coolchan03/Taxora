import unittest
from taxora.amt_6251 import amt_2025, AmtError

def run(**kw):
    d=dict(filing_status="single",agi="300000.00",line14="20000.00",sch1a37="0.00",salt_addback="0.00",
           refund="0.00",nol="0.00",regular_tax="40000.00",other_adjustments={},net_capital_gain="0.00",
           qualified_dividends="0.00")
    d.update(kw);return amt_2025(**d)

class Amt2025Tests(unittest.TestCase):
    def test_single_26_percent_bracket(self):
        r=run()
        self.assertEqual(r["line4"],"280000.00"); self.assertEqual(r["line5"],"88100.00")
        self.assertEqual(r["line6"],"191900.00"); self.assertEqual(r["line9"],"49894.00")
        self.assertEqual(r["line11"],"9894.00")

    def test_salt_addback_increases_amti(self):
        r=run(salt_addback="10000.00")
        self.assertEqual(r["line4"],"290000.00"); self.assertEqual(r["line9"],"52494.00")

    def test_28_percent_bracket_with_subtraction(self):
        r=run(agi="420000.00",regular_tax="70000.00")
        self.assertEqual(r["line4"],"400000.00"); self.assertEqual(r["line9"],"82550.00")
        self.assertEqual(r["line11"],"12550.00")

    def test_no_amt_when_tentative_below_regular(self):
        r=run(regular_tax="60000.00")
        self.assertEqual(r["line11"],"0.00")

    def test_exemption_phase_out_single(self):
        # Line 4 = 680,000; worksheet: 88,100 - 25% x (680,000 - 626,350) = 74,687.50.
        # Line 6 = 605,312.50 at 28% less 4,782 = 164,705.50; AMT = 124,705.50.
        r=run(agi="700000.00")
        self.assertEqual(r["line4"],"680000.00"); self.assertEqual(r["line5"],"74687.50")
        self.assertEqual(r["line6"],"605312.50"); self.assertEqual(r["line9"],"164705.50")
        self.assertEqual(r["line11"],"124705.50")

    def test_exemption_zero_at_single_zero_point(self):
        # Line 4 = 978,750: exemption worksheet gives zero.
        r=run(agi="998750.00")
        self.assertEqual(r["line5"],"0.00"); self.assertEqual(r["line6"],"978750.00")

    def test_mfs_above_900350_adds_the_extra_amount(self):
        # i6251 2025 line 4 example: 920,350 becomes 925,350 (25% of 20,000). Exemption is zero
        # (68,500 - 25% x 299,000 < 0); 925,350 x 28% - 2,391 = 256,707.
        r=run(filing_status="mfs",agi="940350.00")
        self.assertEqual((r["line4"],r["line5"],r["line9"],r["line11"]),
                         ("925350.00","0.00","256707.00","216707.00"))

    def test_mfs_extra_amount_capped(self):
        r=run(filing_status="mfs",agi="1300000.00")
        self.assertEqual(r["line4"],"1348500.00")      # 1,280,000 + 68,500 cap

    def test_other_adjustments_enter_line_4(self):
        # 2g private activity bond interest +5,000, 2i ISO +20,000, 2f ATNOLD (subtracted) 3,000,
        # 2l depreciation -1,000: line 4 = 280,000 + 21,000 = 301,000.
        r=run(other_adjustments={"2g":"5000","2i":"20000","2f":"3000","2l":"-1000"})
        self.assertEqual(r["line4"],"301000.00")

    def test_adjustment_line_checks(self):
        for bad in ({"2a":"1"}, {"2g":"-1"}, {"9":"1"}):
            with self.assertRaises(AmtError):
                run(other_adjustments=bad)

    def test_capital_gain_worksheet_refused(self):
        with self.assertRaises(AmtError):
            run(net_capital_gain="5000.00")

    def test_mfs_thresholds(self):
        r=run(filing_status="mfs",agi="200000.00",line14="10000.00",regular_tax="0.00")
        self.assertEqual(r["line5"],"68500.00")
        self.assertEqual(r["line6"],"121500.00")

if __name__=="__main__":
    unittest.main()


from taxora.amt_6251 import part3


class Part3Tests(unittest.TestCase):
    """Form 6251 (2025) Part III lines 12-40, hand-checked line by line against the printed form."""
    def test_fifteen_percent_only(self):
        # 16 = 50,000; 17 = 150,000; 18 = 39,000; 21 = 0; 30 = 50,000; 31 = 7,500; 38 = 46,500; 39 = 52,000.
        r=part3("single",line12="200000",line13="50000",line14="0",line20="200000",line27="200000")
        l=r["lines"]
        self.assertEqual((l["18"],l["31"],l["38"],l["39"],r["line7"]),
                         ("39000.00","7500.00","46500.00","52000.00","46500.00"))
        self.assertEqual(r["skipped_lines"],["35","36","37"])   # line 32 50,000 is not line 12

    def test_zero_rate_band(self):
        # 21 = 48,350 - 20,000 = 28,350 at 0%; 30 = 1,650; 31 = 247.50; 18 = 70,000 x 26% = 18,200.
        r=part3("single",line12="100000",line13="30000",line14="0",line20="20000",line27="20000")
        l=r["lines"]
        self.assertEqual((l["23"],l["30"],l["31"],r["line7"]),("28350.00","1650.00","247.50","18447.50"))

    def test_twenty_percent_band_joint(self):
        # 18 = 300,000 x 28% - 4,782 = 79,218; 29 = 600,050 - 300,000 = 300,050; 31 = 45,007.50;
        # 33 = 99,950; 34 = 19,990; 38 = 144,215.50 < 39 = 191,218.
        r=part3("mfj",line12="700000",line13="400000",line14="0",line20="300000",line27="300000")
        l=r["lines"]
        self.assertEqual((l["18"],l["31"],l["33"],l["34"],r["line7"]),
                         ("79218.00","45007.50","99950.00","19990.00","144215.50"))

    def test_unrecaptured_1250_at_25_percent(self):
        # 15 = min(340,000, 330,000); 17 = 270,000; 18 = 70,818; 31 = 45,000; 35 = 570,000;
        # 36 = 30,000; 37 = 7,500; 38 = 123,318; 39 = 163,218.
        r=part3("single",line12="600000",line13="300000",line14="40000",line20="100000",line27="150000",
                sdtw_line10="330000")
        l=r["lines"]
        self.assertEqual((l["15"],l["18"],l["36"],l["37"],r["line7"]),
                         ("330000.00","70818.00","30000.00","7500.00","123318.00"))

    def test_line14_without_schedule_d_worksheet_refused(self):
        with self.assertRaises(AmtError):
            part3("single",line12="1",line13="1",line14="1",line20="0",line27="0")

    def test_full_form_uses_part3(self):
        # Line 4 = 300,000 - 11,900 = 288,100; line 6 = 200,000; Part III gives 46,500 (first test).
        r=run(agi="300000.00",line14="11900.00",qualified_dividends="50000.00",regular_tax="40000.00",
              part3_inputs=dict(line13="50000",line14="0",line20="200000",line27="200000"))
        self.assertEqual((r["line6"],r["line7"],r["line11"],r["schedule2.2"]),
                         ("200000.00","46500.00","6500.00","6500.00"))

    def test_gains_without_part3_refused(self):
        with self.assertRaises(AmtError):
            run(qualified_dividends="1.00")

    def test_qss_uses_joint_amounts(self):
        r=run(filing_status="qss",agi="300000.00")
        self.assertEqual(r["line5"],"137000.00")


from taxora.amt_6251 import amt_2026


def run26(**kw):
    d=dict(filing_status="single",agi="300000.00",line14="20000.00",sch1a43="0.00",salt_addback="0.00",
           refund="0.00",nol="0.00",regular_tax="40000.00",other_adjustments={},net_capital_gain="0.00",
           qualified_dividends="0.00")
    d.update(kw);return amt_2026(**d)


class Amt2026Tests(unittest.TestCase):
    """Form 6251 (2026) lines 1-11 from the printed 2026 form and Rev. Proc. 2025-32."""
    def test_single_26_percent_bracket(self):
        r=run26()
        self.assertEqual((r["line1a"],r["line1b"],r["line4"],r["line5"],r["line6"],r["line9"],r["line11"]),
                         ("20000.00","280000.00","280000.00","90100.00","189900.00","49374.00","9374.00"))

    def test_28_percent_bracket_with_subtraction(self):
        # Line 4 = 420,000 - 20,000 = 400,000; line 6 = 309,900; 28% x 309,900 - 4,890.
        r=run26(agi="420000.00")
        self.assertEqual((r["line4"],r["line6"],r["line9"],r["line11"]),
                         ("400000.00","309900.00","81882.00","41882.00"))

    def test_50_percent_exemption_phase_out(self):
        # Line 4 = 600,000; exemption 90,100 - 50% x (600,000 - 500,000) = 40,100;
        # line 6 = 559,900; 28% x 559,900 - 4,890 = 151,882.
        r=run26(agi="600000.00",line14="0.00",regular_tax="0.00")
        self.assertEqual((r["line4"],r["line5"],r["line6"],r["line9"]),
                         ("600000.00","40100.00","559900.00","151882.00"))

    def test_exemption_zero_at_680200(self):
        r=run26(agi="680200.00",line14="0.00",regular_tax="0.00")
        self.assertEqual((r["line5"],r["line6"]),("0.00","680200.00"))

    def test_schedule1a_line43_subtracts_from_line14(self):
        r=run26(sch1a43="5000.00")
        self.assertEqual((r["line1a"],r["line1b"],r["line4"]),
                         ("15000.00","285000.00","285000.00"))

    def test_mfs_bracket_and_26_percent(self):
        r=run26(filing_status="mfs",agi="192350.00",line14="0.00",salt_addback="0.00",regular_tax="0.00")
        self.assertEqual((r["line4"],r["line5"],r["line6"],r["line9"]),
                         ("192350.00","70100.00","122250.00","31785.00"))
        r=run26(filing_status="mfs",agi="192351.00",line14="0.00",salt_addback="0.00",regular_tax="0.00")
        self.assertEqual((r["line6"],r["line9"]),("122251.00","31785.28"))

    def test_mfs_over_640200_adds_half_the_excess(self):
        # 2026 Instructions for Form 6251, line 4 example: 660,200 becomes 670,200.
        for agi, line4 in (("640200.00","640200.00"),("660200.00","670200.00"),("780400.00","850500.00"),
                           ("780399.00","850498.50"),("900000.00","970100.00")):
            r=run26(filing_status="mfs",agi=agi,line14="0.00",salt_addback="0.00")
            self.assertEqual((r["line4"],r["line5"]),(line4,"0.00"))

    def test_part3_uses_2026_line19_and_line25(self):
        r=part3("mfj",line12="100000",line13="20000",line14="0",line20="0",line27="0",year=2026)
        self.assertEqual((r["lines"]["19"],r["lines"]["25"],r["line7"]),
                         ("98900.00","613700.00","20800.00"))

    def test_full_form_uses_part3_2026(self):
        r=run26(agi="300000.00",line14="0.00",salt_addback="0.00",qualified_dividends="50000.00",
                part3_inputs=dict(line13="50000",line14="0",line20="200000",line27="200000"))
        # 17 = 159,900 at 26% = 41,574; 31 = 15% x 50,000 = 7,500; 38 = 49,074.
        self.assertEqual((r["line6"],r["line7"],r["line11"]),
                         ("209900.00","49074.00","9074.00"))
