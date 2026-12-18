"""Schedule A calculations are from pinned 2025 Form 1118 p. 1 and instructions pp. 9-12."""
import unittest

from taxora.form1118_schedule_a import DEDUCTION_COLUMNS, INCOME_COLUMNS, compute


def row(**changes):
    entry = {
        "category": "PAS", "foreign_taxpayer_id": "Unrelated code", "country_code": "CA",
        "currency_gain_code": None, "currency_loss_code": None,
        "income": dict.fromkeys(INCOME_COLUMNS, "0"),
        "deductions": dict.fromkeys(DEDUCTION_COLUMNS, "0"),
        "apportioned_deductions": "0", "net_operating_loss_deduction": "0",
        "source_id": "foreign-ledger-2025", "reviewed": True,
    }
    entry.update(changes)
    return entry


class Form1118ScheduleATests(unittest.TestCase):
    def test_country_row_totals_income_allocable_apportioned_and_nol_deductions(self):
        income = dict.fromkeys(INCOME_COLUMNS, "0")
        income.update(section_951_inclusions="1000", section_78_gross_up="100", dividends="200",
                      interest="100", rents_royalties_licenses="500", sales="2000",
                      services="600", currency_gain="50", other_income="150")
        deductions = dict.fromkeys(DEDUCTION_COLUMNS, "0")
        deductions.update(dividends_received="20", section_250_fdii="30", section_250_gilti="40",
                          rental_depreciation_depletion_amortization="40", rental_other_expenses="10",
                          sales_expenses="500", services_expenses="150", currency_loss="5",
                          other_allocable_deductions="25")
        result = compute([row(income=income, deductions=deductions,
                              currency_gain_code="988", currency_loss_code="986c",
                              apportioned_deductions="300", net_operating_loss_deduction="80")])
        item = result["rows"][0]
        self.assertEqual((item["line12"], item["line13k"], item["line14"], item["line15"],
                          item["line16"], item["line17"]),
                         (4700, 820, 300, 80, 1200, 3500))
        self.assertEqual(result["categories"]["PAS"]["line17"], 3500)

    def test_multiple_country_rows_add_by_separate_category(self):
        second = row(category="GEN", foreign_taxpayer_id="ABC123", country_code="GB")
        second["income"]["sales"] = "900"
        result = compute([row(), second])
        self.assertEqual(result["categories"]["PAS"]["line17"], 0)
        self.assertEqual(result["categories"]["GEN"]["line17"], 900)

    def test_schedule_a_accepts_ein_and_reference_id_formats(self):
        ein = row(foreign_taxpayer_id="12-3456789")
        reference = row(category="GEN", foreign_taxpayer_id="ForeignQBU2025", country_code="GB")
        result = compute([ein, reference])
        self.assertEqual([item["foreign_taxpayer_id"] for item in result["rows"]],
                         ["12-3456789", "ForeignQBU2025"])

    def test_currency_gains_and_losses_require_published_type_codes(self):
        bad_gain = row()
        bad_gain["income"]["currency_gain"] = "10"
        with self.assertRaisesRegex(ValueError, "currency_gain needs"):
            compute([bad_gain])
        bad_loss = row()
        bad_loss["deductions"]["currency_loss"] = "10"
        bad_loss["currency_loss_code"] = "999"
        with self.assertRaisesRegex(ValueError, "currency_loss needs"):
            compute([bad_loss])

    def test_rejects_incomplete_unreviewed_or_duplicate_country_source_rows(self):
        with self.assertRaisesRegex(ValueError, "every gross income column"):
            compute([row(income={})])
        with self.assertRaisesRegex(ValueError, "source fields reviewed"):
            compute([row(reviewed=False)])
        with self.assertRaisesRegex(ValueError, "Combine duplicate"):
            compute([row(), row()])


if __name__ == "__main__":
    unittest.main()
