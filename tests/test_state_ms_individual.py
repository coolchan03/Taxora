import unittest

from taxora.diagnostics import DiagnosticError
from taxora.state_ms_individual import (
    individual_return_2025, MississippiIndividualError, SOURCES,
)


def reviewed_inputs(**overrides):
    values = {f"line{number}": 0 for number in (*range(38, 49), *range(50, 65),
        18, 19, 21, 22, 24, 25, 26, 27, 30, 32, 33, 36)}
    values.update(filing_status=5, line7_dependents=0, line8_exemptions=0,
                  deduction_kind="standard", amended=False)
    values.update(overrides)
    return values


def combined_inputs(**overrides):
    values = reviewed_inputs(filing_status=1, filing_method="combined")
    for line in (*range(38, 49), *range(50, 65)):
        values.pop(f"line{line}")
        values[f"line{line}A"] = 0
        values[f"line{line}B"] = 0
    values.update(deduction_kind="standard", line14A=2300, line14B=2300,
                  line15A=6000, line15B=6000)
    values.update(overrides)
    return values


class MississippiIndividualTests(unittest.TestCase):
    def test_sources_are_official_and_hash_pinned(self):
        self.assertEqual(len(SOURCES), 2)
        self.assertEqual([item["url"] for item in SOURCES], [
            "https://www.dor.ms.gov/sites/default/files/tax-forms/individual/80105258%201.pdf",
            "https://www.dor.ms.gov/sites/default/files/tax-forms/individual/80100251%202.pdf",
        ])
        self.assertEqual([item["sha256"] for item in SOURCES], [
            "57fa91016bf72d1ad734b83528985d8ea0a85501e4a0dbf1f44db83c6827d4fa",
            "f0d2eb70d26f0934dba9d7dbceb21ee519d038061210f703c084cfcc85f85824",
        ])

    def test_single_status_tax_and_refund_arithmetic(self):
        result = individual_return_2025(reviewed_inputs(
            line38=40000, line24=1000, line30=0, line32=5, line33=2))
        lines = result["lines"]
        self.assertEqual(lines["line11"], 6000)
        self.assertEqual(lines["line14"], 2300)
        self.assertEqual(lines["line16"], 31700)
        self.assertEqual(lines["line17"], 955)
        self.assertEqual(lines["line23"], 955)
        self.assertEqual(lines["line29"], 45)
        self.assertEqual(lines["line31"], 45)
        self.assertEqual(lines["line34"], 38)
        self.assertFalse(result["can_file"])

    def test_mfs_exemption_is_halved_and_age_dependent_amounts_computed(self):
        lines = individual_return_2025(reviewed_inputs(filing_status=3,
            line7_dependents=1, line8_exemptions=1))["lines"]
        self.assertEqual((lines["line9"], lines["line10"], lines["line11"],
                          lines["line12"], lines["line15"]), (2, 3000, 12000, 15000, 7500))

    def test_itemized_deduction_and_tax_credit_caps(self):
        result = individual_return_2025(reviewed_inputs(filing_status=4,
            line7_dependents=1, deduction_kind="itemized", line14=12000,
            line38=50000, line18=100, line19=50))
        self.assertEqual(result["lines"]["line14"], 12000)
        self.assertEqual(result["lines"]["line17"], 814)
        self.assertEqual(result["lines"]["line20"], 664)

    def test_missing_joint_method_unsupported_widow_and_invalid_head_of_family_are_refused(self):
        for values in (reviewed_inputs(filing_status=1), reviewed_inputs(filing_status=2),
                       reviewed_inputs(filing_status=4)):
            with self.assertRaises(MississippiIndividualError) as ctx:
                individual_return_2025(values)
            self.assertIsInstance(ctx.exception, DiagnosticError)

    def test_joint_uses_married_exemption_standard_deduction_and_single_income_column(self):
        result = individual_return_2025(reviewed_inputs(
            filing_status=1, filing_method="joint", line38=26612))
        lines = result["lines"]
        self.assertEqual((lines["line11"], lines["line14"], lines["line15"],
                          lines["line16"], lines["line17"]), (12000, 4600, 12000, 10012, 1))

    def test_combined_computes_two_zero_rate_columns_and_whole_dollar_boundary(self):
        at_band = individual_return_2025(combined_inputs(line38A=18300, line38B=18300))
        self.assertEqual((at_band["lines"]["line16A"], at_band["lines"]["line16B"],
                          at_band["lines"]["line17"]), (10000, 10000, 0))
        self.assertEqual((at_band["lines"]["line49A"], at_band["lines"]["line49B"],
                          at_band["lines"]["line49"]), (18300, 18300, 36600))
        below_rounding_boundary = individual_return_2025(
            combined_inputs(line38A=18424, line38B=18300))
        at_rounding_boundary = individual_return_2025(
            combined_inputs(line38A=18425, line38B=18300))
        self.assertEqual(below_rounding_boundary["lines"]["line17"], 5)
        self.assertEqual(at_rounding_boundary["lines"]["line17"], 6)

    def test_combined_nets_positive_and_negative_taxable_columns_before_tax(self):
        result = individual_return_2025(combined_inputs(line38A=40000, line39B=-15000))
        lines = result["lines"]
        self.assertEqual((lines["line16A"], lines["line16B"], lines["line16"],
                          lines["line17"]), (31700, -23300, 8400, 0))

    def test_combined_allocations_and_column_inputs_fail_closed(self):
        values = combined_inputs(line38A=20000, line38B=20000, line15A=6000, line15B=4500)
        with self.assertRaises(MississippiIndividualError) as ctx:
            individual_return_2025(values)
        self.assertEqual(ctx.exception.diagnostic.line, "15")
        values = combined_inputs(line38A=20000, line38B=20000)
        del values["line48B"]
        with self.assertRaises(MississippiIndividualError) as ctx:
            individual_return_2025(values)
        self.assertEqual(ctx.exception.diagnostic.line, "38-64")
        with self.assertRaises(MississippiIndividualError) as ctx:
            individual_return_2025(combined_inputs(line38A=20000, line38B=0))
        self.assertEqual(ctx.exception.diagnostic.line, "38-48")

    def test_combined_itemized_deduction_allocations_and_dependent_exemption(self):
        values = combined_inputs(deduction_kind="itemized", line14A=7000, line14B=3000,
                                 line7_dependents=1, line15A=7500, line15B=6000,
                                 line38A=30000, line38B=30000)
        lines = individual_return_2025(values)["lines"]
        self.assertEqual((lines["line12"], lines["line14"], lines["line15"],
                          lines["line16A"], lines["line16B"]), (13500, 10000, 13500, 15500, 21000))
        self.assertEqual(lines["line17"], 726)

    def test_credit_and_overpayment_limits_are_refused(self):
        for values, line in (
            (reviewed_inputs(line18=1), "18"),
            (reviewed_inputs(line27=1), "27"),
            (reviewed_inputs(line32=1), "32"),
            (reviewed_inputs(line38=40000, line30=1), "30"),
        ):
            with self.assertRaises(MississippiIndividualError) as ctx:
                individual_return_2025(values)
            self.assertEqual(ctx.exception.diagnostic.line, line)

    def test_required_amount_and_nonresident_year_paths_fail_closed(self):
        values = reviewed_inputs()
        del values["line38"]
        with self.assertRaises(MississippiIndividualError):
            individual_return_2025(values)
        values = reviewed_inputs(line38=-5000, line39=15000)
        self.assertEqual(individual_return_2025(values)["lines"]["line49"], 10000)

    def test_amended_return_line27_is_explicit(self):
        with self.assertRaises(MississippiIndividualError) as ctx:
            individual_return_2025(reviewed_inputs(line27=1))
        self.assertEqual(ctx.exception.diagnostic.line, "27")


if __name__ == "__main__":
    unittest.main()
