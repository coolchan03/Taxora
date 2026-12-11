import unittest
from taxora.form8995a import form8995a, Form8995AError


def trade(qbi, w2="0.00", ubia="0.00", **kw):
    d = dict(name="Trade A", qbi=qbi, w2=w2, ubia=ubia, sstb=False, patron="0.00")
    d.update(kw)
    return d


def run(trades=None, ti="150000.00", filing="single", **kw):
    d = dict(trades=trades if trades is not None else [trade("100000.00")], taxable_income=ti,
             filing_status=filing, reit_ptp="0.00", reit_ptp_carryforward="0.00",
             net_capital_gain_and_qualified_dividends="0.00", dpad="0.00")
    d.update(kw)
    return form8995a(**d)


class Form8995ATests(unittest.TestCase):
    def test_below_threshold_is_twenty_percent_of_qbi(self):
        # Taxable income 150,000 <= 197,300: line 3 goes straight to line 13.
        # line 36 = 20% of 150,000 = 30,000, so line 37 = min(20,000, 30,000) = 20,000.
        r = run()
        self.assertEqual(r["components"][0]["3"], "20000.00")
        self.assertEqual(r["components"][0]["13"], "20000.00")
        self.assertEqual(r["lines"]["37"], "20000.00")
        self.assertEqual(r["lines"]["39"], "20000.00")

    def test_above_full_range_w2_wage_limit_applies_in_full(self):
        # Taxable income 300,000 is above 247,300 (Part III skipped); no wages or UBIA,
        # so line 11 = min(20,000, 0) = 0 and the deduction is zero.
        r = run(ti="300000.00")
        self.assertEqual(r["components"][0]["11"], "0.00")
        self.assertEqual(r["components"][0]["12"], "0.00")
        self.assertEqual(r["lines"]["39"], "0.00")

    def test_phase_in_reduces_qbi_component(self):
        # TI 222,300 = threshold + 25,000, so phase-in 50%. Line 10 = 5,000, line 11 = 5,000.
        # Part III: line 19 = 15,000; line 25 = 7,500; line 26 = 12,500 = line 12; line 13 = 12,500.
        r = run(trades=[trade("100000.00", w2="10000.00")], ti="222300.00")
        self.assertEqual(r["components"][0]["11"], "5000.00")
        self.assertEqual(r["components"][0]["12"], "12500.00")
        self.assertEqual(r["components"][0]["13"], "12500.00")
        self.assertEqual(r["lines"]["37"], "12500.00")

    def test_reit_ptp_component_added_before_limitation(self):
        # Line 31 = 20% of 10,000 = 2,000; line 32 = 20,000 + 2,000 = 22,000; line 37 = min(22,000, 30,000).
        r = run(reit_ptp="10000.00")
        self.assertEqual(r["lines"]["31"], "2000.00")
        self.assertEqual(r["lines"]["32"], "22000.00")
        self.assertEqual(r["lines"]["37"], "22000.00")

    def test_income_limitation_uses_taxable_income_less_net_capital_gain(self):
        # Line 35 = 150,000 - 140,000 = 10,000; line 36 = 2,000; line 37 = min(20,000, 2,000).
        r = run(net_capital_gain_and_qualified_dividends="140000.00")
        self.assertEqual(r["lines"]["36"], "2000.00")
        self.assertEqual(r["lines"]["37"], "2000.00")

    def test_mfj_threshold_is_394600(self):
        # 300,000 is below the MFJ threshold of 394,600, so line 3 goes straight to line 13.
        r = run(ti="300000.00", filing="mfj")
        self.assertEqual(r["components"][0]["13"], "20000.00")

    def test_sstb_flag_refused(self):
        with self.assertRaises(Form8995AError):
            run(trades=[trade("100000.00", sstb=True)])

    def test_negative_qbi_refused(self):
        with self.assertRaises(Form8995AError):
            run(trades=[trade("-100.00")])

    def test_patron_reduction_refused(self):
        with self.assertRaises(Form8995AError):
            run(trades=[trade("100000.00", patron="500.00")])

    def test_line38_dpad_adds_to_line39(self):
        # line 37 = 20,000 (default fixture); line 33 minus line 37 = 130,000.
        r = run(dpad="5000.00")
        self.assertEqual((r["lines"]["37"], r["lines"]["38"], r["lines"]["39"]),
                         ("20000.00", "5000.00", "25000.00"))

    def test_line38_capped_at_line33_minus_line37(self):
        r = run(dpad="200000.00")
        self.assertEqual((r["lines"]["38"], r["lines"]["39"]), ("130000.00", "150000.00"))

    def test_negative_dpad_refused(self):
        with self.assertRaises(Form8995AError):
            run(dpad="-1.00")

    def test_negative_carryforward_shown_on_line_40(self):
        # Line 28 + 29 = -4,000 combined; line 40 = -4,000.
        r = run(reit_ptp="1000.00", reit_ptp_carryforward="-5000.00")
        self.assertEqual(r["lines"]["40"], "-4000.00")


if __name__ == "__main__":
    unittest.main()
