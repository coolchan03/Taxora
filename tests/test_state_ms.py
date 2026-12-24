"""Mississippi resident 2025 Form 80-105 test cases use synthetic return inputs."""
from decimal import Decimal
import unittest
from pathlib import Path
import hashlib

from taxora.state_ms import (
    FORM_SHA256, INSTRUCTIONS_SHA256, MSRefused, corporate_status,
    individual_income_tax, individual_status, prepare_resident_2025,
    resident_income_schedules_2025,
)
from taxora.reference_files import reference_path


class MississippiStatusTests(unittest.TestCase):
    def test_2025_resident_status_is_partial_and_source_pinned(self):
        status = individual_status(2025)
        self.assertFalse(status["computable"])
        self.assertEqual(status["status"], "partial_workpaper")
        self.assertEqual(status["sources"]["form_sha256"], FORM_SHA256)
        self.assertEqual(status["sources"]["instructions_sha256"], INSTRUCTIONS_SHA256)
        self.assertFalse(corporate_status(2025)["computable"])

    def test_other_tax_year_refused(self):
        with self.assertRaisesRegex(MSRefused, "Only the pinned 2025"):
            individual_income_tax(2024, Decimal("20000"))

    def test_injected_source_pins_must_match_exact_documents(self):
        with self.assertRaisesRegex(MSRefused, "does not match"):
            individual_income_tax(2025, Decimal("20000"), pins={
                "tax_year": 2025, "form_sha256": "0" * 64,
                "instructions_sha256": INSTRUCTIONS_SHA256,
            })

    def test_2025_source_files_match_pinned_hashes_when_available(self):
        root = reference_path("state-local", "US-MS", "2025")
        if not root.exists():
            self.skipTest("local official Mississippi reference folder is unavailable")
        for name, expected in (("80105258.pdf", FORM_SHA256),
                               ("80100251.pdf", INSTRUCTIONS_SHA256)):
            with self.subTest(name=name):
                self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), expected)


class MississippiRateScheduleTests(unittest.TestCase):
    def test_zero_tax_through_first_ten_thousand(self):
        self.assertEqual(individual_income_tax(2025, Decimal("10000"))["tax"], 0)

    def test_four_point_four_percent_over_ten_thousand(self):
        out = individual_income_tax(2025, Decimal("20000"))
        self.assertEqual(out["tax"], 440)  # ($20,000 - $10,000) x 4.4%

    def test_whole_dollar_half_up_rounding(self):
        self.assertEqual(individual_income_tax(2025, Decimal("10011.25"))["tax"], 0)
        out = individual_income_tax(2025, Decimal("10011.50"))
        self.assertEqual(out["tax"], 1)  # $0.506 rounds to $1

    def test_joint_loss_offsets_positive_spouse_taxable_income(self):
        out = individual_income_tax(2025, {
            "filing_status": "married_joint", "taxpayer": Decimal("20000"),
            "spouse": Decimal("-5000"),
        })
        self.assertEqual(out["taxable_income"], Decimal("15000.00"))
        self.assertEqual(out["tax"], 220)

    def test_nonjoint_spouse_column_rejected(self):
        with self.assertRaisesRegex(MSRefused, "only for joint"):
            individual_income_tax(2025, {
                "filing_status": "single", "taxpayer": Decimal("20000"),
                "spouse": Decimal("1"),
            })

    def test_float_and_nan_refused(self):
        for value in (20000.0, Decimal("NaN")):
            with self.subTest(value=value), self.assertRaises(MSRefused):
                individual_income_tax(2025, value)

    def test_invalid_pin_container_refused(self):
        with self.assertRaisesRegex(MSRefused, "source package"):
            individual_income_tax(2025, Decimal("20000"), pins=[])


class MississippiResidentFormTests(unittest.TestCase):
    def test_single_status_hand_case_lines_10_through_37(self):
        # AGI 50,000 - single standard deduction 2,300 - exemption 6,000
        # = taxable 41,700; ($41,700 - $10,000) x 4.4% = $1,394.80 -> $1,395.
        result = prepare_resident_2025(
            filing_status="single", adjusted_gross_income=Decimal("50000"),
            dependents=0, withholding=Decimal("1000"),
            estimated_payments=Decimal("200"), extension_payment=Decimal("100"),
        )
        lines = result["lines"]
        self.assertEqual(lines["9"], 0)
        self.assertEqual(lines["10"], "0.00")
        self.assertEqual(lines["12"], "6000.00")
        self.assertEqual(lines["14"], "2300.00")
        self.assertEqual(lines["16"], "41700.00")
        self.assertEqual(lines["17"], "1395.00")
        self.assertEqual(lines["23"], "1395.00")
        self.assertEqual(lines["28"], "1300.00")
        self.assertEqual(lines["35"], "95.00")
        self.assertEqual(lines["37"], "95.00")
        self.assertFalse(result["can_file"])

    def test_head_of_family_requires_dependent_and_uses_9500_exemption(self):
        with self.assertRaisesRegex(MSRefused, "requires a qualifying dependent"):
            prepare_resident_2025(filing_status="head_of_family",
                adjusted_gross_income=Decimal("20000"), dependents=0)
        result = prepare_resident_2025(filing_status="head_of_family",
            adjusted_gross_income=Decimal("20000"), dependents=1)
        self.assertEqual(result["lines"]["9"], 1)
        self.assertEqual(result["lines"]["10"], "1500.00")
        self.assertEqual(result["lines"]["12"], "9500.00")
        self.assertEqual(result["lines"]["14"], "3400.00")
        self.assertEqual(result["lines"]["16"], "7100.00")
        self.assertEqual(result["lines"]["17"], "0.00")

    def test_age_blindness_and_dependents_each_add_1500(self):
        result = prepare_resident_2025(filing_status="single",
            adjusted_gross_income=Decimal("20000"), dependents=2,
            taxpayer_age65_or_blind=2)
        self.assertEqual(result["lines"]["10"], "6000.00")
        self.assertEqual(result["lines"]["9"], 4)
        self.assertEqual(result["lines"]["12"], "12000.00")

    def test_joint_status_applies_joint_exemption_and_standard_deduction(self):
        result = prepare_resident_2025(filing_status="married_joint",
            adjusted_gross_income=Decimal("30000"), dependents=0)
        self.assertEqual(result["lines"]["11"], "12000.00")
        self.assertEqual(result["lines"]["14"], "4600.00")
        self.assertEqual(result["lines"]["16"], "13400.00")
        self.assertEqual(result["lines"]["17"], "150.00")

    def test_refund_routes_to_lines_29_31_34(self):
        result = prepare_resident_2025(filing_status="single",
            adjusted_gross_income=Decimal("20000"), dependents=0,
            withholding=Decimal("100"))
        self.assertEqual(result["lines"]["29"], "25.00")
        self.assertEqual(result["lines"]["31"], "25.00")
        self.assertEqual(result["lines"]["34"], "25.00")
        self.assertEqual(result["lines"]["35"], "0.00")

    def test_unsupported_status_allocations_and_credit_input_is_not_exposed(self):
        with self.assertRaisesRegex(MSRefused, "allocations"):
            prepare_resident_2025(filing_status="married_combined",
                adjusted_gross_income=Decimal("20000"), dependents=0)
        with self.assertRaises(TypeError):
            prepare_resident_2025(filing_status="single",
                adjusted_gross_income=Decimal("50000"), dependents=0,
                other_state_credit=Decimal("1"))

    def test_invalid_adjustments_and_dependent_counts_refused(self):
        for args in (
            {"dependents": -1}, {"dependents": True},
            {"dependents": 0, "taxpayer_age65_or_blind": 3},
        ):
            base = {"filing_status": "single", "adjusted_gross_income": Decimal("20000"),
                    "dependents": 0}
            base.update(args)
            with self.subTest(args=args), self.assertRaises(MSRefused):
                prepare_resident_2025(**base)

    def test_resident_path_rejects_unpinned_or_malformed_pin_override(self):
        for pins in ({2024: True}, [], {2025: True}):
            with self.subTest(pins=pins), self.assertRaises(MSRefused):
                prepare_resident_2025(filing_status="single",
                    adjusted_gross_income=Decimal("20000"), dependents=0, pins=pins)


class MississippiIncomeScheduleTests(unittest.TestCase):
    def test_page_2_income_and_adjustment_lines_hand_case(self):
        # Wages 40,000 + interest 100 + capital loss -500 + other income 200 = 39,800;
        # adjustments: IRA 2,000 + National Guard 20,000 capped to 15,000 + SE tax 1,500 = 18,500;
        # line 66 = 39,800 - 18,500 = 21,300 (Form 80-100 2025 pp. 10-14).
        out = resident_income_schedules_2025(
            filing_status="single",
            income={"38": Decimal("40000"), "40": Decimal("-500"), "43": Decimal("100"), "48": Decimal("200")},
            adjustments={"50": Decimal("2000"), "55": Decimal("20000"), "61": Decimal("1500")},
        )
        lines = out["lines"]
        self.assertEqual(lines["38A"], "40000.00")
        self.assertEqual(lines["49A"], "39800.00")
        self.assertEqual(lines["55A"], "15000.00")
        self.assertEqual(lines["65A"], "18500.00")
        self.assertEqual(lines["66A"], "21300.00")
        self.assertEqual(out["line66_total"], "21300.00")

    def test_joint_columns_macs_cap_and_prepare_integration(self):
        out = resident_income_schedules_2025(
            filing_status="married_joint",
            income={"38": {"taxpayer": Decimal("30000"), "spouse": Decimal("15000")}},
            adjustments={"57": {"taxpayer": Decimal("15000"), "spouse": Decimal("4000")}},
        )
        self.assertEqual(out["lines"]["38B"], "15000.00")
        self.assertEqual(out["lines"]["57A"], "15000.00")
        self.assertEqual(out["lines"]["57B"], "4000.00")  # 19,000 total is under the 20,000 joint cap
        self.assertEqual(out["line66_total"], "26000.00")
        # Spouse-died uses the same joint exemption; single column includes both.
        single = resident_income_schedules_2025(
            filing_status="single",
            income={"38": Decimal("30000")},
            adjustments={"57": Decimal("15000")},
        )
        self.assertEqual(single["lines"]["57A"], "10000.00")
        self.assertEqual(single["line66_total"], "20000.00")
        prepared = prepare_resident_2025(filing_status="single", dependents=0, income_schedules=single)
        self.assertEqual(prepared["lines"]["13"], "20000.00")
        self.assertEqual(prepared["lines"]["17"], "75.00")  # (20,000 - 2,300 - 6,000 - 10,000) x 4.4% = 74.80 -> $75

    def test_line_13_must_match_line_66_and_catastrophe_limit_required(self):
        with self.assertRaisesRegex(MSRefused, "line 60 requires"):
            resident_income_schedules_2025(filing_status="single",
                income={"38": Decimal("30000")}, adjustments={"60": Decimal("1000")})
        out = resident_income_schedules_2025(filing_status="single",
            income={"38": Decimal("30000")}, adjustments={"60": Decimal("5000")},
            catastrophe_savings_limit=Decimal("2000"))
        self.assertEqual(out["lines"]["60A"], "2000.00")
        with self.assertRaisesRegex(MSRefused, "must equal page 2 line 66"):
            prepare_resident_2025(filing_status="single", adjusted_gross_income=Decimal("29999"),
                                  dependents=0, income_schedules=out)

    def test_spouse_column_and_negative_lines_refused(self):
        with self.assertRaisesRegex(MSRefused, "joint, combined or spouse-died"):
            resident_income_schedules_2025(filing_status="single",
                income={"38": {"taxpayer": Decimal("1"), "spouse": Decimal("1")}})
        with self.assertRaises(MSRefused):
            resident_income_schedules_2025(filing_status="single", income={"38": Decimal("-1")})
        with self.assertRaisesRegex(MSRefused, "Unknown"):
            resident_income_schedules_2025(filing_status="single", income={"67": Decimal("1")})


if __name__ == "__main__":
    unittest.main()
