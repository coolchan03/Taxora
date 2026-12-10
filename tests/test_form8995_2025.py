"""Form 8995 (2025) rough draft: hand arithmetic from the printed lines of f8995--2025.pdf."""
import unittest

from taxora.form8995_2025 import Form8995Error, simplified_qbi as q


class Form8995Draft(unittest.TestCase):
    def test_twenty_percent_of_qbi_limited_by_taxable_income(self):
        # line 2 50,000 -> line 5 10,000; line 11 60,000, line 12 0 -> line 13 60,000 -> line 14 12,000
        # line 15 = min(10,000, 12,000) = 10,000
        r = q(line2_qbi="50000.00", line11_taxable_before_qbi="60000.00")
        self.assertEqual((r["5"], r["14"], r["15"]), ("10000.00", "12000.00", "10000.00"))

    def test_income_limitation_binds(self):
        # line 2 100,000 -> line 5 20,000; line 11 50,000, line 12 10,000 -> line 13 40,000 -> line 14 8,000
        r = q(line2_qbi="100000.00", line11_taxable_before_qbi="50000.00", line12_net_cg_qualified_div="10000.00")
        self.assertEqual(r["15"], "8000.00")

    def test_reit_ptp_component_added(self):
        # line 2 10,000 -> 2,000; line 6 5,000 -> line 9 1,000 ; line 10 3,000 ; line 11 100,000 -> line 14 20,000
        r = q(line2_qbi="10000.00", line6_reit_ptp="5000.00", line11_taxable_before_qbi="100000.00")
        self.assertEqual((r["10"], r["15"]), ("3000.00", "3000.00"))

    def test_loss_carryforward_reduces_current_year(self):
        # line 2 10,000 with prior loss -2,000 -> line 4 8,000 -> line 5 1,600 ; line 16 0 ; line 14 large
        r = q(line2_qbi="10000.00", line3_loss_cf="-2000.00", line11_taxable_before_qbi="100000.00")
        self.assertEqual((r["4"], r["5"], r["15"]), ("8000.00", "1600.00", "1600.00"))

    def test_loss_year_carries_forward(self):
        r = q(line2_qbi="-3000.00", line11_taxable_before_qbi="50000.00")
        self.assertEqual((r["16"], r["15"]), ("-3000.00", "0.00"))

    def test_refusals(self):
        with self.assertRaises(Form8995Error):
            q(line2_qbi="1000.00", line11_taxable_before_qbi="1000.00", specified_service_above_threshold=True)
        with self.assertRaises(Form8995Error):
            q(line2_qbi="1000.00", line3_loss_cf="1.00", line11_taxable_before_qbi="1000.00")


if __name__ == "__main__":
    unittest.main()
