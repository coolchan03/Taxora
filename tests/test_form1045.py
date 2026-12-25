"""Hand-checked tests for the 2025 Form 1045 computation of decrease in tax (lines 10-34)."""
import unittest

from taxora import form1045
from taxora.diagnostics import DiagnosticError


def year(label, before, after):
    return {"label": label, "before": before, "after": after}


class Form1045Tests(unittest.TestCase):
    def test_two_years_hand_checked(self):
        # 2023 before: 50,000 - 15,000 = 35,000; tax 4,000.
        # 2023 after: AGI 40,000 - 15,000 = 25,000; tax 2,500; decrease 1,500.
        # 2024 before: 70,000 - 20,000 = 50,000; tax 7,000 less 500 credit = 6,500.
        # 2024 after: AGI 60,000 - 20,000 = 40,000; tax 5,800 less 500 credit = 5,300; decrease 1,200.
        r = form1045.calculate(
            columns=[
                year("2023", {"11": "50000", "12": "15000", "14": "0", "16": "4000"},
                     {"10": "10000", "11": "40000", "12": "15000", "14": "0", "16": "2500"}),
                year("2024", {"11": "70000", "12": "20000", "14": "0", "16": "7000", "21": "500"},
                     {"10": "10000", "11": "60000", "12": "20000", "14": "0", "16": "5800", "21": "500"}),
            ],
            claim={"1a": "20000"},
            claim_of_right_overpayment="300",
            reviewed=True,
        )
        c1, c2 = r["columns"]
        self.assertEqual((c1["before"]["13"], c1["before"]["15"], c1["before"]["19"], c1["before"]["24"], c1["before"]["30"]),
                         ("35000.00", "35000.00", "4000.00", "4000.00", "4000.00"))
        self.assertEqual((c1["after"]["13"], c1["after"]["15"], c1["after"]["19"], c1["after"]["24"], c1["after"]["30"],
                          c1["after"]["31"]),
                         ("25000.00", "25000.00", "2500.00", "2500.00", "2500.00", "2500.00"))
        self.assertEqual(c1["before"]["32"], "1500.00")
        self.assertEqual((c2["before"]["30"], c2["after"]["23"], c2["after"]["24"], c2["after"]["30"]),
                         ("6500.00", "500.00", "5300.00", "5300.00"))
        self.assertEqual((c2["after"]["31"], c2["before"]["32"]), ("5300.00", "1200.00"))
        self.assertEqual(r["line31"], ["2500.00", "5300.00"])
        self.assertEqual(r["line32"], ["1500.00", "1200.00"])
        self.assertEqual(r["total_decrease"], "2700.00")
        self.assertEqual((r["line33"], r["refund_total"]), ("300.00", "3000.00"))
        self.assertFalse(r["skip_lines_10_15"])
        self.assertEqual(r["sources"]["f1045--2025.pdf"], form1045.SOURCES["f1045--2025.pdf"])

    def test_three_years_and_all_tax_lines(self):
        # One year with every tax line populated; the other two repeat it to test the 3-column limit.
        def col(v):
            return year("Y", {"11": "60000", "12": "10000", "14": "2000", "16": v, "17": "100", "18": "200",
                              "20": "300", "21": "400", "22": "500", "25": "600", "26": "700", "27": "800",
                              "28": "0", "29": "900"},
                        {"11": "50000", "12": "10000", "14": "2000", "16": "200", "17": "100", "18": "0",
                         "20": "100", "21": "200", "22": "0", "25": "600", "26": "700", "27": "800",
                         "28": "0", "29": "900"})
        r = form1045.calculate(columns=[col("4000"), col("4000"), col("4000")],
                               claim={"1a": "10000", "1b": "50", "1c": "0"}, reviewed=True)
        c = r["columns"][0]
        self.assertEqual((c["before"]["13"], c["before"]["15"]), ("50000.00", "48000.00"))
        self.assertEqual((c["before"]["19"], c["before"]["23"], c["before"]["24"], c["before"]["30"]),
                         ("4300.00", "1200.00", "3100.00", "6100.00"))
        self.assertEqual((c["after"]["19"], c["after"]["23"], c["after"]["24"], c["after"]["30"]),
                         ("300.00", "300.00", "0.00", "3000.00"))
        self.assertEqual((c["after"]["31"], c["before"]["32"]), ("3000.00", "3100.00"))
        self.assertEqual(len(r["columns"]), 3)
        self.assertEqual(r["refund_total"], "9300.00")

    def test_credit_only_claim_skips_lines_10_through_15(self):
        r = form1045.calculate(
            columns=[year("2024", {"16": "3000", "20": "0"}, {"16": "3000", "20": "1200"})],
            claim={"1b": "1200"}, reviewed=True,
        )
        self.assertTrue(r["skip_lines_10_15"])
        self.assertEqual(r["columns"][0]["before"]["15"], "0.00")
        self.assertEqual((r["columns"][0]["before"]["30"], r["columns"][0]["after"]["31"]), ("3000.00", "1800.00"))
        self.assertEqual((r["columns"][0]["before"]["32"], r["total_decrease"], r["refund_total"]),
                         ("1200.00", "1200.00", "1200.00"))

    def test_claim_of_right_only_skips_lines_10_through_15(self):
        r = form1045.calculate(columns=[year("2024", {"16": "0"}, {"16": "0"})], claim={},
                               claim_of_right_overpayment="500", reviewed=True)
        self.assertTrue(r["skip_lines_10_15"])
        self.assertEqual((r["total_decrease"], r["refund_total"]), ("0.00", "500.00"))

    def test_skipped_lines_refuse_nonzero_nol_inputs(self):
        with self.assertRaises(DiagnosticError):
            form1045.calculate(columns=[year("2024", {"11": "1000", "16": "100"}, {"16": "100"})],
                               claim={"1b": "1000"}, reviewed=True)

    def test_negative_agi_and_deduction_refigures_are_signed(self):
        r = form1045.calculate(
            columns=[year("2024", {"11": "10000", "12": "12000", "14": "0", "16": "0"},
                          {"11": "-5000", "12": "12000", "14": "0", "16": "0"})],
            claim={"1c": "15000"}, reviewed=True,
        )
        c = r["columns"][0]["after"]
        self.assertEqual((c["13"], c["15"]), ("-17000.00", "-17000.00"))

    def test_nol_or_1256_claim_requires_lines_10_to_14(self):
        for claim in ({"1a": "1000"}, {"1c": "1000"}):
            with self.assertRaises(DiagnosticError):
                form1045.calculate(columns=[year("2024", {"16": "100"}, {"16": "50"})],
                                   claim=claim, reviewed=True)

    def test_refusals(self):
        good = year("2024", {"11": "10000", "12": "1000", "14": "0", "16": "900"},
                    {"11": "9000", "12": "1000", "14": "0", "16": "800"})
        bad_cases = [
            dict(columns=[], claim={"1a": "1000"}, reviewed=True),
            dict(columns=[good] * 4, claim={"1a": "1000"}, reviewed=True),
            dict(columns=[good], claim={"1a": "1000"}, reviewed=False),
            dict(columns=[good], claim={}, reviewed=True),
            dict(columns=[good], claim={"1a": "-1"}, reviewed=True),
            dict(columns=[good], claim={"9": "1"}, reviewed=True),
            dict(columns=[good], claim={"1a": "1000"}, claim_of_right_overpayment="-1", reviewed=True),
            dict(columns=[year("2024", {"11": "10000", "12": "1000", "14": "0", "16": "-1"},
                               {"11": "9000", "12": "1000", "14": "0", "16": "800"})],
                 claim={"1a": "1000"}, reviewed=True),
            dict(columns=[year("2024", {"11": "10000", "12": "1000", "14": "0", "16": "900", "28": "5"},
                               {"11": "9000", "12": "1000", "14": "0", "16": "800"})],
                 claim={"1a": "1000"}, reviewed=True),
            dict(columns=[year("2024", {"11": "10000", "12": "1000", "14": "0", "16": "900", "20": "1000"},
                               {"11": "9000", "12": "1000", "14": "0", "16": "800"})],
                 claim={"1a": "1000"}, reviewed=True),
            dict(columns=[year("2024", {"11": "10000", "12": "1000", "14": "0", "16": "900", "13": "1"},
                               {"11": "9000", "12": "1000", "14": "0", "16": "800"})],
                 claim={"1a": "1000"}, reviewed=True),
            dict(columns=[{"before": {}, "after": {}, "extra": 1}], claim={"1a": "1000"}, reviewed=True),
        ]
        for kwargs in bad_cases:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(DiagnosticError):
                    form1045.calculate(**kwargs)

    def test_validate_years_helper(self):
        one = [year("2024", {}, {})]
        self.assertEqual(form1045.validate_years(one), one)
        with self.assertRaises(DiagnosticError):
            form1045.validate_years([])
        with self.assertRaises(DiagnosticError):
            form1045.validate_years([{"before": {}, "after": {}}] * 4)
        with self.assertRaises(DiagnosticError):
            form1045.validate_years([{"before": {}}])


if __name__ == "__main__":
    unittest.main()
