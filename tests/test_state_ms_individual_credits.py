"""Mississippi 2025 Form 80-105 lines 18 and 26: UNVERIFIED computations, hand-checked on synthetic inputs.

Lines 18 (Form 80-160) and 26 (Form 80-161) are not pinned to a verified 2025 official copy. Every test here
passes allow_unverified_credits=True where a computation is expected, and checks that the output is labelled
unverified. The refusal path (flag off) is tested too.
"""
from decimal import Decimal
import os
import unittest
from unittest import mock

from taxora.state_ms import MSRefused, prepare_resident_2025
from taxora.state_ms_individual_credits import (
    MSCreditRefused, other_state_credit_2025, pass_through_credit_2025,
)


def _state(name, income, deduction="0", exemption="0", tax_paid="0"):
    return {"name": name, "income": Decimal(income), "deduction": Decimal(deduction),
            "exemption": Decimal(exemption), "tax_paid": Decimal(tax_paid)}


def _credit(states, ms_tax_due="1000", **kw):
    return other_state_credit_2025(ms_tax_due=Decimal(ms_tax_due), states=states, reviewed=True,
                                   allow_unverified=True, **kw)


def _entity(name, income, tax):
    return {"name": name, "fein": "12-3456789", "ms_taxable_income": Decimal(income), "tax_paid": Decimal(tax)}


class OtherStateCreditLine18Tests(unittest.TestCase):
    def test_single_state_hand_case(self):
        # taxable 30,000 - 2,300 - 6,000 = 21,700; tax at MS rates = (21,700 - 10,000) x 4.4% = 514.80
        out = _credit([_state("X", "30000", "2300", "6000", "600")])
        self.assertEqual(out["columns"][0]["taxable_income"], "21700.00")
        self.assertEqual(out["tax_at_mississippi_rates"], "514.80")
        self.assertEqual(out["credit"], "514.80")

    def test_limited_by_tax_actually_paid_to_other_state(self):
        out = _credit([_state("X", "30000", "2300", "6000", "300")])
        self.assertEqual(out["credit"], "300.00")

    def test_limited_by_mississippi_tax_due_line_17(self):
        out = _credit([_state("X", "30000", "2300", "6000", "600")], ms_tax_due="400")
        self.assertEqual(out["credit"], "400.00")

    def test_two_states_split_by_taxable_ratio(self):
        # total 25,000 -> tax 15,000 x 4.4% = 660.00; ratios 0.6 / 0.4 -> 396.00 / 264.00
        # paid X 500 -> 396.00; paid Y 100 -> 100.00 (less than 264.00); line 10 total 496.00
        out = _credit([_state("X", "15000", tax_paid="500"), _state("Y", "10000", tax_paid="100")])
        self.assertEqual(out["tax_at_mississippi_rates"], "660.00")
        self.assertEqual([c["line7_tax"] for c in out["columns"]], ["396.00", "264.00"])
        self.assertEqual(out["line10_total"], "496.00")
        self.assertEqual(out["credit"], "496.00")

    def test_total_at_or_under_threshold_gives_zero(self):
        out = _credit([_state("X", "8000", tax_paid="500")])
        self.assertEqual(out["credit"], "0.00")

    def test_three_state_cent_rounding_per_column(self):
        # total 15,000 -> tax 220.00; each third = 73.333... -> 73.33 per column; sum 219.99
        out = _credit([_state("X", "5000", tax_paid="1000"), _state("Y", "5000", tax_paid="1000"),
                       _state("Z", "5000", tax_paid="1000")])
        self.assertEqual([c["line7_tax"] for c in out["columns"]], ["73.33", "73.33", "73.33"])
        self.assertEqual(out["credit"], "219.99")

    def test_output_is_labelled_unverified(self):
        out = _credit([_state("X", "30000", "2300", "6000", "600")])
        self.assertTrue(out["unverified"])
        self.assertEqual(out["verification_status"], "unverified")
        self.assertIn("UNVERIFIED", out["note"])
        self.assertFalse(out["can_file"])

    def test_flag_off_refuses_with_official_path_message(self):
        with self.assertRaisesRegex(MSCreditRefused, "not pinned to a verified"):
            other_state_credit_2025(ms_tax_due=Decimal("1000"),
                                    states=[_state("X", "30000", "2300", "6000", "600")], reviewed=True)

    def test_unreviewed_inputs_refused(self):
        with self.assertRaisesRegex(MSCreditRefused, "reviewed=True"):
            other_state_credit_2025(ms_tax_due=Decimal("1000"),
                                    states=[_state("X", "30000", "2300", "6000", "600")],
                                    reviewed=False, allow_unverified=True)

    def test_negative_other_state_taxable_refused(self):
        with self.assertRaisesRegex(MSCreditRefused, "negative"):
            _credit([_state("X", "1000", "2300")])

    def test_float_and_extra_state_columns_refused(self):
        with self.assertRaisesRegex(MSCreditRefused, "not a float"):
            _credit([{**_state("X", "30000"), "income": 30000.0}])
        with self.assertRaisesRegex(MSCreditRefused, "1 to 3"):
            _credit([_state(f"S{i}", "100") for i in range(4)])

    def test_gate_off_refuses_even_with_flag(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                _credit([_state("X", "30000", "2300", "6000", "600")])


class PassThroughCreditLine26Tests(unittest.TestCase):
    def test_sums_column_d_across_entities(self):
        # 50,000 and 20,000 taxable; tax paid 1,500 + 500 = 2,000 -> line 26 = 2,000.00
        out = pass_through_credit_2025(entities=[_entity("A", "50000", "1500"), _entity("B", "20000", "500")],
                                       reviewed=True, allow_unverified=True)
        self.assertEqual(out["credit"], "2000.00")
        self.assertEqual(out["line_3c_mississippi_taxable_income"], "70000.00")
        self.assertTrue(out["unverified"])

    def test_flag_off_refused(self):
        with self.assertRaisesRegex(MSCreditRefused, "line 26 is refused"):
            pass_through_credit_2025(entities=[_entity("A", "50000", "1500")], reviewed=True)

    def test_negative_and_missing_fields_refused(self):
        with self.assertRaisesRegex(MSCreditRefused, "cannot be negative"):
            pass_through_credit_2025(entities=[_entity("A", "50000", "-1")], reviewed=True, allow_unverified=True)
        with self.assertRaisesRegex(MSCreditRefused, "needs exactly"):
            pass_through_credit_2025(entities=[{"name": "A", "fein": "1"}], reviewed=True, allow_unverified=True)


class PrepareIntegrationTests(unittest.TestCase):
    def test_lines_18_20_26_28_29_hand_case(self):
        # AGI 40,000 single: taxable 40,000 - 2,300 - 6,000 = 31,700; line 17 = 21,700 x 4.4% = 954.80 -> 955
        # line 18 = 514.80 (other state); line 20 = 440.20; line 26 = 2,000.00 (PTE)
        # payments = 500 withheld + 2,000 = 2,500; overpayment = 2,500 - 440.20 = 2,059.80
        out = prepare_resident_2025(
            filing_status="single", adjusted_gross_income=Decimal("40000"), dependents=0,
            withholding=Decimal("500"),
            other_states={"reviewed": True, "states": [_state("X", "30000", "2300", "6000", "1000")]},
            pass_through_entities={"reviewed": True, "entities": [_entity("A", "50000", "2000")]},
            allow_unverified_credits=True)
        lines = out["lines"]
        self.assertEqual(lines["17"], "955.00")
        self.assertEqual(lines["18"], "514.80")
        self.assertEqual(lines["20"], "440.20")
        self.assertEqual(lines["23"], "440.20")
        self.assertEqual(lines["26"], "2000.00")
        self.assertEqual(lines["28"], "2500.00")
        self.assertEqual(lines["29"], "2059.80")
        self.assertEqual(lines["35"], "0.00")
        self.assertEqual(out["unverified_lines"], ["18", "26"])
        self.assertEqual(out["verification_status"], "unverified")
        self.assertTrue(any("UNVERIFIED" in d for d in out["diagnostics"]))

    def test_flag_off_refuses_when_credit_input_supplied(self):
        with self.assertRaisesRegex(MSCreditRefused, "not pinned"):
            prepare_resident_2025(
                filing_status="single", adjusted_gross_income=Decimal("40000"), dependents=0,
                other_states={"reviewed": True, "states": [_state("X", "30000", "2300", "6000", "1000")]})
        with self.assertRaisesRegex(MSCreditRefused, "line 26 is refused"):
            prepare_resident_2025(
                filing_status="single", adjusted_gross_income=Decimal("40000"), dependents=0,
                pass_through_entities={"reviewed": True, "entities": [_entity("A", "50000", "2000")]})

    def test_no_credit_input_keeps_official_zero_lines(self):
        out = prepare_resident_2025(filing_status="single", adjusted_gross_income=Decimal("40000"), dependents=0)
        self.assertEqual(out["lines"]["18"], "0.00")
        self.assertEqual(out["lines"]["26"], "0.00")
        self.assertEqual(out["unverified_lines"], [])
        self.assertEqual(out["verification_status"], "not_applicable")

    def test_malformed_credit_containers_refused(self):
        with self.assertRaisesRegex(MSCreditRefused, "reviewed"):
            prepare_resident_2025(filing_status="single", adjusted_gross_income=Decimal("40000"), dependents=0,
                                  other_states={"states": []}, allow_unverified_credits=True)
        with self.assertRaises(TypeError):
            prepare_resident_2025(filing_status="single", adjusted_gross_income=Decimal("40000"), dependents=0,
                                  other_state_credit=Decimal("1"))


if __name__ == "__main__":
    unittest.main()
