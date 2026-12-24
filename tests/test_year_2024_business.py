"""Tax year 2024 support in the business return builders (synthetic data only).

2024 sources are pinned by SHA-256 in taxora/form1120_year_sources.py and checked
against the printed 2024 IRS forms:

* Form 1120 2024: 21% flat rate, line 32 "Reserved for future use" (must be zero),
  lines 35/36 measure line 33 against lines 31 and 34, Schedule J line 22 is the
  elective payment amount and line 23 = 19 + 21 + 22 (f1120--2024.pdf pp. 1, 3).
* Form 1120-S 2024: page 1 lines 1-22 arithmetic same line captions; page 1 line 28
  is a single refund line (f1120s--2024.pdf p. 1).
* Form 1065 2024: page 1 lines 1a-23 same captions; page 1 line 32 is the single
  overpayment line (f1065--2024.pdf p. 1).
"""
import unittest
from decimal import Decimal

from taxora.form1120_chain import compute as compute_1120
from taxora.form1120_return import ReturnError, build as build_1120
from taxora.form1120s_chain import compute as compute_1120s
from taxora.form1120s_return import WorkpaperError, build as build_1120s
from taxora.form1065_chain import compute as compute_1065
from taxora.form1065_return import build as build_1065
from taxora.form1120_year_sources import (PINS_2024, business_source, form_facts,
                                          validate_business_year, verify_reference_files)
from taxora.form1120_pdf import build_1120_pdf
from taxora.form1120s_pdf import build_1120s_pdf
from taxora.form1065_pdf import build_1065_pdf
from taxora.print_set import PrintSetError
from taxora.source_registry import SourceRegistryError

BASE_1120 = dict(
    gross_receipts="1000000.00", returns_allowances="10000.00", cost_of_goods_sold="400000.00",
    dividends="5000.00", interest="2000.00", other_income="1000.00",
    salaries="200000.00", taxes_licenses="0.00", depreciation="0.00", advertising="0.00",
    other_deductions="0.00", nol_deduction="0.00", special_deductions="0.00",
    payments="0.00",
)

BASE_1065 = dict(
    gross_receipts="500000.00", returns_allowances="5000.00", cost_of_goods_sold="200000.00",
    ordinary_income_other_partnerships="0.00", net_farm_profit="0.00", net_gain_4797="0.00",
    other_income="0.00", salaries="60000.00", guaranteed_payments="0.00", repairs="1500.00",
    bad_debts="0.00", rent="12000.00", taxes_licenses="4000.00", interest="2500.00",
    depreciation_16a="8000.00", depreciation_1125a_16b="0.00", depletion="0.00",
    retirement="0.00", employee_benefits="0.00", energy_efficient_20="0.00",
    other_deductions="5000.00",
    form1125a_inputs={"line1": "10000.00", "line2": "200000.00", "line3": "0.00",
                      "line4": "0.00", "line5": "0.00", "line7": "10000.00"},
)


def page1_1120s_2024():
    """Form 1120-S page 1 inputs without the 2025-only Form 4797 workpaper.

    Hand check: line 1c 1,124,560; line 2 669,365; line 3 455,195; line 6 455,195 +
    4,860 other income = 460,055; line 21 = 100,531 + 156,855 + 13,685 + 13,220 +
    1,019 + 4,093 + 52,938 + 34,973 = 377,314; line 22 = 82,741.
    """
    return dict(
        gross_receipts="1124560", returns_allowances="0", cost_of_goods_sold="669365",
        gain_form_4797="0", other_income="4860", salaries="100531", repairs="0", bad_debts="0",
        rents="156855", taxes_licenses="13685", interest="13220", depreciation="1019",
        depletion="0", advertising="4093", pension="0", employee_benefits="0",
        energy_efficient_buildings="0", other_deductions="52938", compensation_officers="34973",
        excess_net_passive_income_tax="0", schedule_d_tax="0", lifo_recapture_tax="0",
        other_line23c_taxes="0", estimated_payments="0", tax_deposited_7004="0", fuel_credit="0",
        elective_payment_3800="0", estimated_penalty="0",
        other_income_inputs={"items": [{"description": "Miscellaneous Income", "income_type": "other",
                                        "source_reference": "synthetic:other-1", "amount": "4860",
                                        "trade_or_business": True, "included_lines_1_to_4": False}]},
        other_deductions_inputs={"items": [{"description": "Other deductions", "deduction_type": "other",
                                            "source_reference": "synthetic:ded-1", "amount": "52938",
                                            "allowable_trade_or_business": True, "reported_elsewhere": False}]},
        excess_net_passive_inputs={"accumulated_e_and_p_at_year_end": False,
                                   "gross_receipts": "1124560", "passive_investment_income": "0",
                                   "directly_connected_deductions": "0", "taxable_income": "0"},
    )


class SourcePins2024Tests(unittest.TestCase):
    def test_2024_and_2025_forms_are_verified(self):
        self.assertEqual(business_source("f1120", 2024)["sha256"], PINS_2024["f1120"][1])
        self.assertEqual(business_source("i1120", 2024)["tax_year"], 2024)
        self.assertEqual(business_source("f1065", 2024)["sha256"], PINS_2024["f1065"][1])
        self.assertEqual(business_source("f1120", 2025).sha256,
                         "016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e")

    def test_unknown_or_unsupported_is_refused(self):
        with self.assertRaises(ValueError):
            business_source("f1120", 2031)
        with self.assertRaises(SourceRegistryError):
            business_source("f990", 2024)
        for year in (2023, 2026, True, "2024"):
            with self.assertRaises((ValueError, TypeError)):
                validate_business_year(year)

    def test_local_2024_references_match_their_pins(self):
        missing = verify_reference_files(2024)
        self.assertIsInstance(missing, list)
        self.assertTrue(set(missing) <= {name for name, *_ in PINS_2024.values()})

    def test_form_facts_record_the_printed_2024_differences(self):
        f24, f25 = form_facts(2024), form_facts(2025)
        self.assertFalse(f24["section_1062_on_1120_page1"])
        self.assertTrue(f25["section_1062_on_1120_page1"])
        self.assertEqual(f24["schedule_j_elective_payment_line"], "22")
        self.assertEqual(f25["schedule_j_elective_payment_line"], "22a")
        self.assertEqual(f24["form1065_overpayment_line"], "32")
        self.assertEqual(f25["form1065_overpayment_line"], "32a")


class Form1120Year2024Tests(unittest.TestCase):
    def test_page1_and_tax_2024(self):
        r = compute_1120(tax_year=2024, **BASE_1120)
        self.assertEqual(r["1c"], Decimal("990000.00"))
        self.assertEqual(r["28"], Decimal("398000.00"))
        self.assertEqual(r["31"], Decimal("83580.00"))  # 21% of 398,000 (2024 i1120 line 1a)
        self.assertEqual(r["32"], Decimal("0.00"))
        self.assertEqual(r["35"], Decimal("83580.00"))
        self.assertEqual(r["36"], Decimal("0.00"))

    def test_section1062_line32_is_reserved_on_the_2024_form(self):
        with self.assertRaisesRegex(ValueError, "reserved for future use on the 2024 form"):
            compute_1120(tax_year=2024, section1062_installment="500.00", **BASE_1120)
        ok = compute_1120(tax_year=2025, section1062_installment="500.00", **BASE_1120)
        self.assertEqual(ok["32"], Decimal("500.00"))
        self.assertEqual(ok["35"], Decimal("84080.00"))

    def test_2024_schedule_j_payment_lines_use_line22(self):
        payments = {"13": "1000.00", "14": "0.00", "15": "0.00", "16": "0.00", "17": "0.00",
                    "18": "0.00", "20a": "0.00", "20b": "0.00", "20c": "0.00", "20z": "0.00",
                    "22": "500.00"}
        r = compute_1120(**dict(BASE_1120, payments="1500.00", tax_year=2024,
                                schedule_j_inputs={"payment_lines": payments}))
        j = r["schedule_j"]
        self.assertEqual(j["19"], Decimal("1000.00"))
        self.assertEqual(j["22"], Decimal("500.00"))
        self.assertEqual(j["23"], Decimal("1500.00"))
        self.assertNotIn("22a", j)
        self.assertEqual(r["31"], Decimal("83580.00"))

    def test_2025_payment_line_keys_are_refused_for_2024(self):
        payments = {"13": "1000.00", "14": "0.00", "15": "0.00", "16": "0.00", "17": "0.00",
                    "18": "0.00", "20a": "0.00", "20b": "0.00", "20c": "0.00", "20z": "0.00",
                    "22a": "500.00", "22b": "0.00"}
        with self.assertRaisesRegex(ValueError, "for 2024"):
            compute_1120(tax_year=2024, schedule_j_inputs={"payment_lines": payments}, **BASE_1120)
        ok = compute_1120(**{**BASE_1120, "payments": "1500.00"},
                          schedule_j_inputs={"payment_lines": payments})
        self.assertEqual(ok["schedule_j"]["23"], Decimal("1500.00"))  # 2025 unchanged

    def test_2025_only_credit_and_sources_workpapers_are_refused_for_2024(self):
        with self.assertRaisesRegex(ValueError, "not verified for tax year 2024"):
            compute_1120(tax_year=2024, schedule_j_inputs={"form_3800": {}}, **BASE_1120)
        with self.assertRaisesRegex(ValueError, "not verified for 2024"):
            compute_1120(tax_year=2024, schedule_c_inputs={}, **BASE_1120)

    def test_return_builder_2024_ties_page1_m1_m2(self):
        from test_form1120_return import tiny
        q = tiny()
        r = build_1120(q, tax_year=2024)
        self.assertEqual(r["page1"]["28"], Decimal("20000.00"))
        self.assertEqual(r["page1"]["31"], Decimal("4200.00"))
        self.assertEqual(r["page1"]["32"], Decimal("0.00"))
        self.assertEqual(r["schedule_m1"]["10"], Decimal("20000.00"))
        self.assertEqual(r["schedule_m2"]["8"], Decimal("28800.00"))
        self.assertEqual(r["item_d"], Decimal("38800.00"))
        self.assertNotIn("22a", r["schedule_j"])

    def test_return_builder_2024_refuses_2025_only_options_and_other_years(self):
        from test_form1120_return import tiny, with_2220
        with self.assertRaisesRegex(ReturnError, "not verified for tax year 2024"):
            build_1120(with_2220(), tax_year=2024)
        with self.assertRaisesRegex(ReturnError, "not verified for tax year 2024"):
            build_1120(dict(tiny(), form_8990={}), tax_year=2024)
        with self.assertRaisesRegex(ReturnError, "only Form 1125-A and Form 1125-E|Only Form 1125-A"):
            build_1120(dict(tiny(), sources={"form_4562": {}}), tax_year=2024)
        with self.assertRaisesRegex(ReturnError, "support tax years 2024 and 2025|supports tax years 2024 and 2025"):
            build_1120(tiny(), tax_year=2023)

    def test_pdf_set_2024_validates_input_first(self):
        # 1120 PDF support for 2024 is covered in tests/test_year_2024_form1120_pdf.py.
        with self.assertRaises(ReturnError):
            build_1120_pdf({}, None, tax_year=2024)


class Form1120SYear2024Tests(unittest.TestCase):
    def test_page1_chain_2024(self):
        r = compute_1120s(tax_year=2024, **page1_1120s_2024())
        self.assertEqual(r["6"], Decimal("460055.00"))
        self.assertEqual(r["21"], Decimal("377314.00"))
        self.assertEqual(r["22"], Decimal("82741.00"))
        self.assertEqual(r["26"], Decimal("0.00"))
        self.assertEqual(r["27"], Decimal("0.00"))

    def test_2024_form_4797_and_built_in_gains(self):
        # Form 4797 (2024) and Schedule D (Form 1120-S) (2024) Part III have the 2025 lines (compared
        # 2026-12-24). Line 4 = Form 4797 line 17 = line 10's 2,000; line 6 = 460,055 + 2,000 = 462,055.
        inputs = dict(page1_1120s_2024(), gain_form_4797="2000", form4797_inputs={"part1": [], "line10": "2000.00"})
        r = compute_1120s(tax_year=2024, **inputs)
        self.assertEqual(r["6"], Decimal("462055.00"))
        # Built-in gains: the smaller of 100,000, 80,000 and 90,000 x 21% = 16,800 on line 23b.
        r = compute_1120s(tax_year=2024, **dict(page1_1120s_2024(), schedule_d_builtin_gains_inputs={
            "line16": "100000.00", "line17": "80000.00", "schedule_b_line8": "90000.00", "line19": "0.00",
            "line22": "0.00"}))
        self.assertEqual(r["23b"], Decimal("16800.00"))

    def test_return_2024_is_assembled_and_pdf_supported(self):
        # 2024 input validation is now the first gate (the assembled 2024 return set and
        # its 2024 PDF set are built; see tests/test_year_2024_pass_through_return.py).
        with self.assertRaisesRegex(WorkpaperError, "needs exactly"):
            build_1120s({}, tax_year=2024)
        with self.assertRaisesRegex(WorkpaperError, "needs exactly"):
            build_1120s_pdf({}, None, tax_year=2024)


class Form1065Year2024Tests(unittest.TestCase):
    def test_page1_chain_2024(self):
        r = compute_1065(tax_year=2024, **BASE_1065)
        self.assertEqual(r["1c"], Decimal("495000.00"))
        self.assertEqual(r["8"], Decimal("295000.00"))
        self.assertEqual(r["22"], Decimal("93000.00"))
        self.assertEqual(r["23"], Decimal("202000.00"))
        self.assertEqual(r, compute_1065(**BASE_1065))  # same printed page 1 lines as 2025

    def test_2024_page1_statements_4797_and_schedule_f(self):
        # Compared with the 2024 forms on 2026-12-24: the line 4 and line 7 statements, Form 4797 and Schedule F
        # (2024) have the 2025 lines. Line 8 = 495,000 - 200,000 + 1,000 + 1,000 + 2,000 + 3,000 = 302,000.
        farm = {"income": {"1a": "1000", "1b": "0", "2": "0", "3a": "0", "3b": "0", "4a": "0", "4b": "0",
                           "5a": "0", "5b": "0", "5c": "0", "6a": "0", "6b": "0", "6d": "0", "7": "0", "8": "0"},
                "expenses": {line: "0" for line in (list(map(str, range(10, 21))) + ["21a", "21b"]
                                                    + list(map(str, range(22, 32))) + [f"32{x}" for x in "abcdef"])}}
        cfg = dict(BASE_1065, ordinary_income_other_partnerships="1000.00", net_farm_profit="1000.00",
                   net_gain_4797="2000.00", other_income="3000.00",
                   other_pass_through_inputs={"return_period_start": "2024-01-01", "return_period_end": "2024-12-31",
                       "sources": [{"name": "Synthetic Partnership", "address": "1 Main St, Austin, TX 78701",
                                    "ein": "12-3456789", "entity_kind": "partnership", "period_end": "2024-12-31",
                                    "ordinary_income_loss": "1000.00", "portfolio_income_loss": "0.00",
                                    "rental_activity_income_loss": "0.00", "is_ptp": False,
                                    "basis_limit_reviewed": True}]},
                   other_income_inputs={"items": [{"description": "Synthetic business income", "income_type": "other",
                                                   "source_reference": "synthetic-ledger:OTHER-24", "amount": "3000.00",
                                                   "trade_or_business": True, "included_lines_1_to_6": False}]},
                   form4797_inputs={"part1": [], "line10": "2000.00"},
                   schedule_f_inputs={"method": "cash", **farm})
        r = compute_1065(tax_year=2024, **cfg)
        self.assertEqual((r["4"], r["5"], r["6"], r["7"], r["8"]),
                         (Decimal("1000.00"), Decimal("1000.00"), Decimal("2000.00"), Decimal("3000.00"),
                          Decimal("302000.00")))
        # A 2025 period on the 2024 line 4 statement is refused.
        bad = dict(cfg, other_pass_through_inputs=dict(cfg["other_pass_through_inputs"], return_period_start="2026-01-01",
                                                       return_period_end="2026-12-31"))
        with self.assertRaisesRegex(ValueError, "2024 filing year"):
            compute_1065(tax_year=2024, **bad)

    def test_unknown_year_refused(self):
        with self.assertRaisesRegex(ValueError, "not 2023"):
            compute_1065(tax_year=2023, **BASE_1065)

    def test_return_2024_is_assembled_and_pdf_refused(self):
        # 2024 input validation is now the first gate (the assembled 2024 return set is built).
        with self.assertRaisesRegex(WorkpaperError, "missing or unknown parts"):
            build_1065({}, tax_year=2024)
        with self.assertRaisesRegex(PrintSetError, "2024 Form 1065 official PDF"):
            build_1065_pdf({}, None, tax_year=2024)


if __name__ == "__main__":
    unittest.main()
