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

    def test_sstb_in_phase_in_range(self):
        # Schedule A: (222,300 - 197,300) / 50,000 = 0.5, applicable 50%: QBI 50,000, W-2 20,000.
        # Line 3 = 10,000; line 5 = 10,000 = line 10, not below line 3, so line 13 = 10,000.
        r = run(trades=[trade("100000.00", w2="40000.00", sstb=True)], ti="222300.00")
        self.assertEqual((r["schedule_a"][0]["11"], r["schedule_a"][0]["12"]), ("50000.00", "20000.00"))
        self.assertEqual((r["components"][0]["13"], r["lines"]["37"]), ("10000.00", "10000.00"))

    def test_sstb_above_range_gives_nothing(self):
        r = run(trades=[trade("100000.00", w2="40000.00", sstb=True)], ti="300000.00")
        self.assertEqual(r["lines"]["39"], "0.00")

    def test_sstb_below_threshold_is_full(self):
        r = run(trades=[trade("100000.00", sstb=True)])
        self.assertEqual(r["lines"]["37"], "20000.00")

    def test_loss_netting_with_carryforward(self):
        # Schedule C: line 3 = -16,000 - 4,000 = -20,000; line 4 = 80,000; line 5 = 20,000 shared
        # 60:20 -> 15,000 and 5,000; adjusted 45,000 and 15,000; components 9,000 + 3,000 = 12,000.
        r = run(trades=[trade("60000.00"), trade("20000.00"), trade("-16000.00")],
                qbi_loss_carryforward="4000.00")
        c = r["schedule_c"]
        self.assertEqual((c["3"], c["5"], c["column_b"], c["6"]),
                         ("-20000.00", "20000.00", ["15000.00", "5000.00", "0.00"], "0.00"))
        self.assertEqual((r["lines"]["16"], r["qbi_net_loss_carryforward"]), ("12000.00", "0.00"))

    def test_net_loss_carries_forward(self):
        # 10,000 - 25,000: line 5 = 10,000, line 6 = -15,000 carried to next year; deduction 0.
        r = run(trades=[trade("10000.00", w2="5000.00"), trade("-25000.00")], ti="250000.00")
        self.assertEqual((r["lines"]["39"], r["qbi_net_loss_carryforward"]), ("0.00", "15000.00"))
        self.assertEqual(r["components"][0]["4"], "0.00")          # no W-2 wages once QBI is zero

    def test_qss_uses_the_197300_threshold(self):
        # 250,000 is over 247,300 with no W-2 wages or UBIA: line 13 = 0 (MFJ would get 20,000).
        self.assertEqual(run(ti="250000.00", filing="qss")["lines"]["37"], "0.00")
        self.assertEqual(run(ti="250000.00", filing="mfj")["lines"]["37"], "20000.00")

    def test_patron_reduction_refused(self):
        with self.assertRaises(Form8995AError):
            run(trades=[trade("100000.00", patron="500.00")])

    def test_patron_reduction_and_dpad(self):
        # Schedule D: min(9% x 50,000 = 4,500, 50% x 6,000 = 3,000) = 3,000; line 15 = 17,000.
        # Line 38 = 2,000 (cap 150,000 - 17,000); line 39 = 19,000.
        r = run(trades=[trade("100000.00", patron_qbi="50000.00", patron_w2="6000.00")], dpad="2000.00")
        self.assertEqual((r["components"][0]["14"], r["components"][0]["15"], r["lines"]["38"], r["lines"]["39"]),
                         ("3000.00", "17000.00", "2000.00", "19000.00"))

    def test_dpad_capped_at_taxable_income_less_line37(self):
        r = run(trades=[trade("10000.00")], ti="10000.00", dpad="9000.00")
        self.assertEqual((r["lines"]["37"], r["lines"]["38"], r["lines"]["39"]), ("2000.00", "8000.00", "10000.00"))

    def test_negative_carryforward_shown_on_line_40(self):
        # Line 28 + 29 = -4,000 combined; line 40 = -4,000.
        r = run(reit_ptp="1000.00", reit_ptp_carryforward="-5000.00")
        self.assertEqual(r["lines"]["40"], "-4000.00")

    def test_2026_uses_2025_rules_as_provisional_placeholder(self):
        # Owner direction 2026-12-25: use the 2025 Form 8995-A as a placeholder for 2026 and mark it.
        r = run(tax_year=2026)
        self.assertEqual(r["lines"]["39"], "20000.00")
        self.assertEqual(r["tax_year"], 2026)
        self.assertEqual(r["rules_tax_year"], 2025)
        self.assertTrue(r["provisional_2026"])
        self.assertEqual(r["provisional_sources"], ["f8995a"])
        self.assertIn("PROVISIONAL 2026", r["unverified"])
        self.assertIn("CHANGE WHEN FINAL 2026 SOURCES POST", r["unverified"])
        self.assertFalse(r["can_file"])
        self.assertFalse(r["can_efile"])

    def test_2023_is_refused(self):
        with self.assertRaisesRegex(Form8995AError, "2023 is not built"):
            run(tax_year=2023)

    def test_2025_default_still_computes(self):
        self.assertEqual(run()["lines"]["39"], "20000.00")


if __name__ == "__main__":
    unittest.main()
