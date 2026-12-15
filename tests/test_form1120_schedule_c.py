"""2025 Form 1120 Schedule C, restricted domestic DRD cases, hand-calculated."""
from hashlib import sha256
import unittest
from urllib.parse import urlsplit

from taxora.form1120_schedule_c import FORM_SOURCE, INSTRUCTIONS_SOURCE, compute
from taxora.reference_files import reference_path


def workpaper():
    return {"dividends": [
        {"line": "1", "amount": "100000.00", "ownership_percent": "10",
         "holding_period_met": True, "source_id": "domestic-10", "qualification": None,
         "consolidated_return_member": False, "reviewed": True},
        {"line": "2", "amount": "100000.00", "ownership_percent": "25",
         "holding_period_met": True, "source_id": "domestic-25", "qualification": None,
         "consolidated_return_member": False, "reviewed": True}],
        "section1059_addback": "0.00", "capital_loss_carryback_addback": "0.00",
        "reviewed": True}


class Form1120ScheduleCTests(unittest.TestCase):
    def test_source_pins_and_dividends_received_deduction_hand_case(self):
        for source in (FORM_SOURCE, INSTRUCTIONS_SOURCE):
            self.assertEqual(sha256(reference_path("federal", "irs", "2025", urlsplit(source.url).path.rsplit("/", 1)[-1])
                                    .read_bytes()).hexdigest(), source.sha256)
        result = compute(workpaper=workpaper(), line28="500000.00", line4_dividends="200000.00")
        # Line 1: 100,000 x 50%; line 2: 100,000 x 65%; total line 9/24 = 115,000.
        self.assertEqual((result["line1c"], result["line2c"], result["line9"], result["line23"], result["line24"]),
                         (50000, 65000, 115000, 200000, 115000))
        self.assertEqual(result["worksheet"][29], 115000)
        self.assertTrue(result["section246b_limitation_applies"])

    def test_taxable_income_limit_reduces_drds_by_class(self):
        data = workpaper()
        data["dividends"] = [data["dividends"][0]]
        data["dividends"][0]["amount"] = "50000.00"
        result = compute(workpaper=data, line28="40000.00", line4_dividends="50000.00")
        # Schedule C worksheet line 19 caps the 50% category at half of taxable income.
        self.assertEqual(result["line9"], 20000)
        self.assertEqual(result["worksheet"][29], 20000)

    def test_public_utility_preferred_dividend_lines_4_and_5(self):
        data = workpaper()
        data["dividends"] = [
            {"line": "4", "amount": "1000.00", "ownership_percent": "10",
             "holding_period_met": True, "source_id": "utility-under-20",
             "qualification": "section244_eligible_public_utility_preferred",
             "consolidated_return_member": False, "reviewed": True},
            {"line": "5", "amount": "1000.00", "ownership_percent": "25",
             "holding_period_met": True, "source_id": "utility-20-plus",
             "qualification": "section244_eligible_public_utility_preferred",
             "consolidated_return_member": False, "reviewed": True},
        ]
        result = compute(workpaper=data, line28="100000.00", line4_dividends="2000.00")
        self.assertEqual((result["line4c"], result["line5c"], result["line9"], result["line24"]),
                         (233, 267, 500, 500))
        self.assertEqual((result["worksheet"][5], result["worksheet"][16], result["worksheet"][19]),
                         (267, 1000, 233))

    def test_public_utility_lines_require_qualification_and_ownership_class(self):
        data = workpaper()
        row = {"line": "4", "amount": "1000", "ownership_percent": "20",
               "holding_period_met": True, "source_id": "utility", "qualification": None,
               "consolidated_return_member": False, "reviewed": True}
        data["dividends"] = [row]
        with self.assertRaisesRegex(ValueError, "line 4 requires"):
            compute(workpaper=data, line28="10000", line4_dividends="1000")

    def test_us_source_foreign_dividend_lines_6_and_7(self):
        data = workpaper()
        qualification = "section245a_eligible_us_source_foreign_dividend"
        data["dividends"] = [
            {"line": "6", "amount": "1000.00", "ownership_percent": "10",
             "holding_period_met": True, "source_id": "foreign-10", "qualification": qualification,
             "consolidated_return_member": False, "reviewed": True},
            {"line": "7", "amount": "1000.00", "ownership_percent": "25",
             "holding_period_met": True, "source_id": "foreign-25", "qualification": qualification,
             "consolidated_return_member": False, "reviewed": True},
        ]
        result = compute(workpaper=data, line28="100000.00", line4_dividends="2000.00")
        self.assertEqual((result["line6c"], result["line7c"], result["line9"], result["line24"]),
                         (500, 650, 1150, 1150))
        self.assertEqual((result["worksheet"][5], result["worksheet"][16], result["worksheet"][19]),
                         (650, 1000, 500))

    def test_foreign_dividend_classification_enforces_section_245_ownership(self):
        data = workpaper()
        data["dividends"] = [{"line": "6", "amount": "1000", "ownership_percent": "9.99",
                              "holding_period_met": True, "source_id": "foreign-under-10",
                              "qualification": "section245a_eligible_us_source_foreign_dividend",
                              "consolidated_return_member": False, "reviewed": True}]
        with self.assertRaisesRegex(ValueError, "line 6 requires"):
            compute(workpaper=data, line28="10000", line4_dividends="1000")

    def test_wholly_owned_foreign_subsidiary_dividend_line_8(self):
        data = workpaper()
        data["dividends"] = [{"line": "8", "amount": "1000.00", "ownership_percent": "100",
                              "holding_period_met": True, "source_id": "foreign-wholly-owned",
                              "qualification": "section245b_eligible_wholly_owned_subsidiary",
                              "consolidated_return_member": False, "reviewed": True}]
        result = compute(workpaper=data, line28="100000.00", line4_dividends="1000.00")
        self.assertEqual((result["line8a"], result["line8c"], result["line9"], result["line24"]),
                         (1000, 1000, 1000, 1000))
        self.assertEqual((result["worksheet"][5], result["worksheet"][16]), (1000, 1000))
        data["dividends"][0]["ownership_percent"] = "99.99"
        with self.assertRaisesRegex(ValueError, "line 8 requires"):
            compute(workpaper=data, line28="100000.00", line4_dividends="1000.00")

    def test_specified_foreign_source_dividend_line_13(self):
        data = workpaper()
        data["dividends"] = [{"line": "13", "amount": "1000.00", "ownership_percent": "10",
                              "holding_period_met": True, "source_id": "foreign-245a",
                              "qualification": "section245a_eligible_specified_10pct_foreign_dividend",
                              "consolidated_return_member": False, "reviewed": True}]
        result = compute(workpaper=data, line28="10000.00", line4_dividends="1000.00")
        self.assertEqual((result["line13a"], result["line13c"], result["worksheet"][2],
                          result["line9"], result["line24"]), (1000, 1000, 1000, 0, 1000))
        data["dividends"][0]["ownership_percent"] = "9.99"
        with self.assertRaisesRegex(ValueError, "line 13 requires"):
            compute(workpaper=data, line28="10000.00", line4_dividends="1000.00")

    def test_qualifying_fsc_foreign_trade_dividend_line_12(self):
        data = workpaper()
        data["dividends"] = [{"line": "12", "amount": "1000.00", "ownership_percent": "100",
                              "holding_period_met": True, "source_id": "fsc-trade-income",
                              "qualification": "section245c1a_eligible_fsc_foreign_trade_dividend",
                              "consolidated_return_member": False, "reviewed": True}]
        result = compute(workpaper=data, line28="10000.00", line4_dividends="1000.00")
        self.assertEqual((result["line12a"], result["line12c"], result["worksheet"][2],
                          result["line9"], result["line24"]), (1000, 1000, 1000, 0, 1000))
        data["dividends"][0]["qualification"] = None
        with self.assertRaisesRegex(ValueError, "line 12 requires"):
            compute(workpaper=data, line28="10000.00", line4_dividends="1000.00")

    def test_nol_created_by_dividends_deduction_uses_full_drd(self):
        data = workpaper()
        data["dividends"] = [data["dividends"][1]]
        result = compute(workpaper=data, line28="40000.00", line4_dividends="100000.00")
        self.assertEqual(result["line9"], 65000)
        self.assertFalse(result["section246b_limitation_applies"])
        self.assertIsNone(result["worksheet"])

    def test_reported_nol_refuses_incomplete_limitation_base(self):
        with self.assertRaisesRegex(ValueError, "full Schedule C dividend classes and section 250"):
            compute(workpaper=workpaper(), line28="200000.00", line4_dividends="200000.00",
                    nol_deduction="1000.00")

    def test_schedule_c_adjusts_limit_base_for_section1059_and_capital_loss_carryback(self):
        data = workpaper()
        data["dividends"] = [data["dividends"][0]]
        data["dividends"][0]["amount"] = "50000.00"
        data["section1059_addback"] = "5000.00"
        data["capital_loss_carryback_addback"] = "5000.00"
        result = compute(workpaper=data, line28="30000.00", line4_dividends="50000.00")
        self.assertEqual(result["worksheet"][1], 40000)
        self.assertEqual(result["line9"], 20000)

    def test_twenty_percent_dividend_with_equal_base_has_no_zero_division(self):
        data = workpaper()
        data["dividends"] = [data["dividends"][1]]
        result = compute(workpaper=data, line28="100000.00", line4_dividends="100000.00")
        self.assertEqual(result["line9"], 65000)
        self.assertEqual(result["worksheet"][29], 65000)

    def test_sbic_and_affiliated_group_100_percent_deductions_enter_worksheet_line2(self):
        data = workpaper()
        data["dividends"] = [
            {"line": "10", "amount": "10000.00", "ownership_percent": "0",
             "holding_period_met": True, "source_id": "sbic", "qualification": "sbic_federal_licensee",
             "consolidated_return_member": False, "reviewed": True},
            {"line": "11", "amount": "20000.00", "ownership_percent": "85",
             "holding_period_met": True, "source_id": "affiliate",
             "qualification": "section243b_qualified", "consolidated_return_member": False,
             "reviewed": True}]
        result = compute(workpaper=data, line28="200000.00", line4_dividends="30000.00")
        self.assertEqual(result["worksheet"][2], 30000)
        self.assertEqual(result["line9"], 0)
        self.assertEqual(result["line24"], 30000)
        self.assertEqual((result["line10c"], result["line11c"]), (10000, 20000))

    def test_section250_deduction_enters_worksheet_line6_and_is_limited_on_line22(self):
        data = workpaper()
        data["dividends"] = []
        result = compute(workpaper=data, line28="100000.00", line4_dividends="0.00",
                         section250_deduction="100000.00")
        self.assertEqual((result["worksheet"][6], result["worksheet"][30], result["line22"], result["line24"]),
                         (100000, 50000, 50000, 50000))

    def test_rejects_unattested_sbic_and_consolidated_affiliated_dividends(self):
        data = workpaper()
        data["dividends"] = [{"line": "10", "amount": "1000", "ownership_percent": "0",
                              "holding_period_met": True, "source_id": "sbic", "qualification": None,
                              "consolidated_return_member": False, "reviewed": True}]
        with self.assertRaisesRegex(ValueError, "federal SBIC licensee"):
            compute(workpaper=data, line28="10000", line4_dividends="1000")
        data["dividends"][0] = {"line": "11", "amount": "1000", "ownership_percent": "85",
                               "holding_period_met": True, "source_id": "affiliate",
                               "qualification": "section243b_qualified", "consolidated_return_member": True,
                               "reviewed": True}
        with self.assertRaisesRegex(ValueError, "line 11"):
            compute(workpaper=data, line28="10000", line4_dividends="1000")

    def test_requires_holding_period_unique_sources_and_exact_return_tie(self):
        data = workpaper()
        data["dividends"][0]["holding_period_met"] = False
        with self.assertRaisesRegex(ValueError, "holding-period"):
            compute(workpaper=data, line28="500000", line4_dividends="200000")
        data = workpaper()
        data["dividends"][1]["source_id"] = "domestic-10"
        with self.assertRaisesRegex(ValueError, "unique"):
            compute(workpaper=data, line28="500000", line4_dividends="200000")
        with self.assertRaisesRegex(ValueError, "line 23 dividends"):
            compute(workpaper=workpaper(), line28="500000", line4_dividends="199999")

    def test_refuses_unsupported_categories_and_wrong_ownership_ranges(self):
        data = workpaper()
        data["dividends"][0]["line"] = "3"
        with self.assertRaisesRegex(ValueError, "Only Schedule C"):
            compute(workpaper=data, line28="500000", line4_dividends="200000")
        data = workpaper()
        data["dividends"][0]["ownership_percent"] = "20"
        with self.assertRaisesRegex(ValueError, "less than 20%"):
            compute(workpaper=data, line28="500000", line4_dividends="200000")


if __name__ == "__main__":
    unittest.main()
