"""Hand-checked tests for the 2025 Form 1139 computation of decrease in tax (lines 11-29)."""
import unittest

from taxora import form1139
from taxora.diagnostics import DiagnosticError


def year(label, before, after):
    return {"label": label, "before": before, "after": after}


class Form1139Tests(unittest.TestCase):
    def test_two_years_hand_checked(self):
        # 2023 before: 80,000 taxable income, tax 16,800. After: 80,000 - 20,000 NOL = 60,000;
        # 50,000 - 20,000 = 30,000 taxable, tax 7,500; decrease 9,300.
        # 2024 before: 100,000 taxable, tax 21,000 + 500 other tax = 21,500.
        # 2024 after: (100,000 - 30,000) = 70,000 - 30,000 NOL = 40,000; tax 7,500 + 500 = 8,000;
        # decrease 13,500.
        r = form1139.calculate(
            columns=[
                year("2023", {"11": "80000", "12": "0", "14": "0", "16": "16800"},
                     {"11": "50000", "12": "0", "14": "20000", "16": "7500"}),
                year("2024", {"11": "100000", "12": "0", "14": "0", "16": "21000", "25": "500"},
                     {"11": "60000", "12": "0", "14": "30000", "16": "7500", "25": "500"}),
            ],
            claim={"1a": "50000"},
            claim_of_right_overpayment="200",
            reviewed=True,
        )
        c1, c2 = r["columns"]
        self.assertEqual((c1["before"]["13"], c1["before"]["15"], c1["before"]["19"], c1["before"]["23"],
                          c1["before"]["26"]), ("80000.00", "80000.00", "16800.00", "16800.00", "16800.00"))
        self.assertEqual((c1["after"]["13"], c1["after"]["15"], c1["after"]["19"], c1["after"]["23"],
                          c1["after"]["26"], c1["after"]["27"]),
                         ("50000.00", "30000.00", "7500.00", "7500.00", "7500.00", "7500.00"))
        self.assertEqual((c1["before"]["28"], c1["decrease"]), ("9300.00", "9300.00"))
        self.assertEqual((c2["before"]["26"], c2["after"]["26"], c2["after"]["27"], c2["before"]["28"]),
                         ("21500.00", "8000.00", "8000.00", "13500.00"))
        self.assertEqual(r["line27"], ["7500.00", "8000.00"])
        self.assertEqual(r["line28"], ["9300.00", "13500.00"])
        self.assertEqual((r["total_decrease"], r["line29"], r["refund_total"]),
                         ("22800.00", "200.00", "23000.00"))
        self.assertFalse(r["skip_lines_11_15"])
        self.assertEqual(r["sources"]["f1139--2025.pdf"], form1139.SOURCES["f1139--2025.pdf"])

    def test_all_tax_and_credit_lines_and_three_years(self):
        def col(v):
            return year("Y", {"11": "90000", "12": "5000", "14": "10000", "16": v, "17": "100", "18": "200",
                              "20": "300", "21": "400", "24": "700", "25": "800"},
                        {"11": "70000", "12": "5000", "14": "20000", "16": "500", "17": "100", "18": "0",
                         "20": "100", "21": "50", "24": "700", "25": "800"})
        r = form1139.calculate(columns=[col("4000"), col("4000"), col("4000")],
                               claim={"1b": "10000"}, reviewed=True)
        c = r["columns"][0]
        self.assertEqual((c["before"]["13"], c["before"]["15"]), ("85000.00", "75000.00"))
        self.assertEqual((c["before"]["19"], c["before"]["22"], c["before"]["23"], c["before"]["26"]),
                         ("4300.00", "700.00", "3600.00", "5100.00"))
        self.assertEqual((c["after"]["19"], c["after"]["22"], c["after"]["23"], c["after"]["26"]),
                         ("600.00", "150.00", "450.00", "1950.00"))
        self.assertEqual((c["after"]["27"], c["before"]["28"]), ("1950.00", "3150.00"))
        self.assertEqual(len(r["columns"]), 3)
        self.assertEqual(r["refund_total"], "9450.00")

    def test_capital_loss_carryback_is_a_positive_input(self):
        # Line 12 is entered as a positive number: 15,000 - 4,000 = 11,000; tax 1,000 vs 2,200 before.
        r = form1139.calculate(
            columns=[year("2024", {"11": "15000", "12": "0", "14": "0", "16": "2200"},
                          {"11": "15000", "12": "4000", "14": "0", "16": "1000"})],
            claim={"1b": "4000"}, reviewed=True,
        )
        c = r["columns"][0]
        self.assertEqual((c["after"]["13"], c["after"]["15"], c["before"]["28"], r["total_decrease"]),
                         ("11000.00", "11000.00", "1200.00", "1200.00"))

    def test_unused_credit_only_skips_lines_11_through_15(self):
        r = form1139.calculate(
            columns=[year("2024", {"16": "5000", "20": "0"}, {"16": "5000", "20": "3000"})],
            claim={"1c": "3000"}, reviewed=True,
        )
        self.assertTrue(r["skip_lines_11_15"])
        self.assertEqual(r["columns"][0]["before"]["15"], "0.00")
        self.assertEqual((r["columns"][0]["after"]["27"], r["columns"][0]["before"]["28"], r["refund_total"]),
                         ("2000.00", "3000.00", "3000.00"))

    def test_other_claim_only_skips_lines_11_through_15(self):
        r = form1139.calculate(columns=[year("2024", {"16": "0"}, {"16": "0"})], claim={"1d": "250"},
                               claim_of_right_overpayment="250", reviewed=True)
        self.assertTrue(r["skip_lines_11_15"])
        self.assertEqual((r["total_decrease"], r["refund_total"]), ("0.00", "250.00"))

    def test_skipped_lines_refuse_nonzero_income_inputs(self):
        with self.assertRaises(DiagnosticError):
            form1139.calculate(columns=[year("2024", {"11": "1000", "16": "100"}, {"16": "100"})],
                               claim={"1c": "100"}, reviewed=True)

    def test_negative_taxable_income_is_signed(self):
        r = form1139.calculate(
            columns=[year("2024", {"11": "10000", "12": "0", "14": "0", "16": "500"},
                          {"11": "10000", "12": "0", "14": "15000", "16": "0"})],
            claim={"1a": "15000"}, reviewed=True,
        )
        c = r["columns"][0]["after"]
        self.assertEqual((c["13"], c["15"]), ("10000.00", "-5000.00"))

    def test_nol_or_capital_loss_claim_requires_lines_11_to_14(self):
        for claim in ({"1a": "1000"}, {"1b": "1000"}):
            with self.assertRaises(DiagnosticError):
                form1139.calculate(columns=[year("2024", {"16": "100"}, {"16": "50"})],
                                   claim=claim, reviewed=True)

    def test_refusals(self):
        good = year("2024", {"11": "20000", "12": "0", "14": "0", "16": "3000"},
                    {"11": "10000", "12": "0", "14": "5000", "16": "1200"})
        bad_cases = [
            dict(columns=[], claim={"1a": "1000"}, reviewed=True),
            dict(columns=[good] * 4, claim={"1a": "1000"}, reviewed=True),
            dict(columns=[good], claim={"1a": "1000"}, reviewed=False),
            dict(columns=[good], claim={}, reviewed=True),
            dict(columns=[good], claim={"1a": "-1"}, reviewed=True),
            dict(columns=[good], claim={"9": "1"}, reviewed=True),
            dict(columns=[good], claim={"1a": "1000"}, claim_of_right_overpayment="-1", reviewed=True),
            dict(columns=[year("2024", {"11": "20000", "12": "-1", "14": "0", "16": "3000"},
                               {"11": "10000", "12": "0", "14": "0", "16": "1200"})],
                 claim={"1b": "1000"}, reviewed=True),
            dict(columns=[year("2024", {"11": "20000", "12": "0", "14": "0", "16": "-1"},
                               {"11": "10000", "12": "0", "14": "0", "16": "1200"})],
                 claim={"1a": "1000"}, reviewed=True),
            dict(columns=[year("2024", {"11": "20000", "12": "0", "14": "0", "16": "0", "20": "100"},
                               {"11": "10000", "12": "0", "14": "0", "16": "0"})],
                 claim={"1a": "1000"}, reviewed=True),
            dict(columns=[year("2024", {"11": "20000", "12": "0", "14": "0", "16": "0", "13": "1"},
                               {"11": "10000", "12": "0", "14": "0", "16": "0"})],
                 claim={"1a": "1000"}, reviewed=True),
            dict(columns=[{"before": {}, "after": {}, "extra": 1}], claim={"1a": "1000"}, reviewed=True),
        ]
        for kwargs in bad_cases:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(DiagnosticError):
                    form1139.calculate(**kwargs)

    def test_validate_years_helper(self):
        one = [year("2024", {}, {})]
        self.assertEqual(form1139.validate_years(one), one)
        with self.assertRaises(DiagnosticError):
            form1139.validate_years([])
        with self.assertRaises(DiagnosticError):
            form1139.validate_years([{"before": {}, "after": {}}] * 4)
        with self.assertRaises(DiagnosticError):
            form1139.validate_years([{"before": {}}])


class EligibilityAndDepositTests(unittest.TestCase):
    def facts(self, **changes):
        row = {"entity_type": "corporation", "loss_year_end": "2025-12-31",
               "filing_date": "2026-09-30", "original_return_filing_date": "2026-04-15",
               "claim": {"1a": "20000"}, "nol_kind": "farming", "section_965_year": False,
               "column_count": 2, "reviewed": True}
        row.update(changes)
        return row

    def test_farming_nol_claim_is_eligible(self):
        r = form1139.eligibility(**self.facts())
        self.assertEqual((r["filing_deadline"], r["nol_kind"], r["nol_carryback_years"],
                          r["capital_loss_carryback_years"], r["unused_credit_carryback_years"]),
                         ("2026-12-31", "farming", 2, 0, 0))
        self.assertEqual(r["sources"]["f1139--2025.pdf"], form1139.SOURCES["f1139--2025.pdf"])

    def test_net_capital_loss_allows_three_years(self):
        r = form1139.eligibility(**self.facts(claim={"1b": "5000"}, nol_kind=None, column_count=3))
        self.assertEqual((r["capital_loss_carryback_years"], r["column_count"]), (3, 3))

    def test_unused_credit_allows_one_year(self):
        r = form1139.eligibility(**self.facts(claim={"1c": "3000"}, nol_kind=None, column_count=1))
        self.assertEqual(r["unused_credit_carryback_years"], 1)
        with self.assertRaises(DiagnosticError):
            form1139.eligibility(**self.facts(claim={"1c": "3000"}, nol_kind=None, column_count=2))

    def test_section_965_year_allows_nol_but_not_other_carrybacks(self):
        r = form1139.eligibility(**self.facts(section_965_year=True))
        self.assertEqual(r["nol_carryback_years"], 2)
        for claim in ({"1b": "5000"}, {"1c": "3000"}):
            with self.subTest(claim=claim):
                with self.assertRaises(DiagnosticError):
                    form1139.eligibility(**self.facts(claim=claim, nol_kind=None,
                                                      section_965_year=True, column_count=1))

    def test_eligibility_refusals(self):
        bad = [
            dict(entity_type="s_corporation"),
            dict(reviewed=False),
            dict(filing_date="2027-01-01"),
            dict(filing_date="2026-04-01"),
            dict(original_return_filing_date="2026-10-01"),
            dict(nol_kind="none"),
            dict(nol_kind=None),
            dict(column_count=3),
            dict(column_count=0),
            dict(claim={}),
            dict(claim={"1a": "-1"}),
            dict(claim={"9": "1"}),
            dict(claim_of_right_overpayment="-1"),
            dict(loss_year_end="2025-02-30"),
            dict(section_965_year="no"),
        ]
        for change in bad:
            with self.subTest(change=change):
                with self.assertRaises(DiagnosticError):
                    form1139.eligibility(**self.facts(**change))

    def test_direct_deposit_screen_values(self):
        self.assertEqual(
            form1139.direct_deposit(routing_number="021000021", account_number="A-123", account_type="checking"),
            {"1139:p2:w116": "021000021", "1139:p2:w117": "A-123", "1139:p2:cb1": "X"})
        self.assertEqual(
            form1139.direct_deposit(routing_number="011000015", account_number="123456789", account_type="savings"),
            {"1139:p2:w116": "011000015", "1139:p2:w117": "123456789", "1139:p2:cb2": "X"})

    def test_direct_deposit_refusals(self):
        good = {"routing_number": "021000021", "account_number": "123456789", "account_type": "checking"}
        for change in ({"routing_number": "991234567"}, {"routing_number": "12345678"},
                       {"account_number": ""}, {"account_number": "123456789012345678"},
                       {"account_number": "----"}, {"account_number": "12 34"},
                       {"account_type": "ira"}):
            with self.subTest(change=change):
                with self.assertRaises(DiagnosticError):
                    form1139.direct_deposit(**dict(good, **change))

    def test_calculate_adds_direct_deposit_only_when_there_is_a_refund(self):
        columns = [year("2024", {"11": "20000", "12": "0", "14": "0", "16": "3000"},
                        {"11": "10000", "12": "0", "14": "5000", "16": "1200"})]
        deposit = {"routing_number": "021000021", "account_number": "123456789", "account_type": "savings"}
        r = form1139.calculate(columns=columns, claim={"1a": "5000"}, reviewed=True, deposit=deposit)
        self.assertEqual(r["refund_total"], "1800.00")
        self.assertEqual(r["direct_deposit"]["1139:p2:cb2"], "X")
        with self.assertRaises(DiagnosticError):
            form1139.calculate(columns=[year("2024", {"16": "1000"}, {"16": "1000"})],
                               claim={"1c": "100"}, reviewed=True, deposit=deposit)
        with self.assertRaises(DiagnosticError):
            form1139.calculate(columns=columns, claim={"1a": "5000"}, reviewed=True,
                               deposit=dict(deposit, extra="1"))


if __name__ == "__main__":
    unittest.main()
