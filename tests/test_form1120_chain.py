"""Form 1120 page 1 income, deductions and tax chain. Synthetic amounts only.

Printed lines: 1c = 1a - 1b; 3 = 1c - 2; 11 = 3 through 10 (4 dividends, 5 interest, 10 other);
27 = 12 through 26 (13 salaries, 17 taxes, 20 depreciation, 22 advertising, 26 other);
28 = 11 - 27; 29c = 29a + 29b; 30 = 28 - 29c; 31 = Schedule J line 12; 35 owed; 36 overpayment.
"""
import unittest
from decimal import Decimal

from taxora.form1120_chain import compute


BASE = dict(
    gross_receipts="1000000.00", returns_allowances="10000.00", cost_of_goods_sold="400000.00",
    dividends="5000.00", interest="2000.00", other_income="1000.00",
    salaries="200000.00", taxes_licenses="0.00", depreciation="0.00", advertising="0.00",
    other_deductions="0.00", nol_deduction="0.00", special_deductions="0.00",
    payments="0.00",
)


class Form1120ChainTests(unittest.TestCase):
    def test_form8993_section250_deduction_flows_through_schedule_c_and_form1120(self):
        from tests.test_form1120_schedule_c import workpaper
        from tests.test_form8993 import workpaper as section250_workpaper
        dividends = workpaper()
        dividends["dividends"] = []
        section250 = section250_workpaper()
        section250["exclusions"] = {key: "0.00" for key in section250["exclusions"]}
        section250["dei_allocable_deductions"] = "0.00"
        section250["qbai"] = "0.00"
        section250["foreign_receipts"] = {"general": "100000.00", "intangible": "0.00", "services": "0.00"}
        section250["foreign_cogs"] = {"general": "0.00", "intangible": "0.00", "services": "0.00"}
        section250["foreign_allocable_deductions"] = {"general": "0.00", "intangible": "0.00", "services": "0.00"}
        section250["interest_deductions"] = section250["research_deductions"] = "0.00"
        section250["other_apportioned_deductions"] = "0.00"
        section250["gilti_inclusion"] = section250["section78_gilti_grossup"] = "0.00"
        result = compute(**{**BASE, "dividends": "0.00", "special_deductions": "37500.00",
                           "schedule_c_inputs": dividends,
                           "form8993_inputs": {"workpaper": section250,
                                                "taxable_income_without_section250": "393000.00"}})
        self.assertEqual(result["form_8993"]["section250_deduction"], Decimal("37500.00"))
        self.assertEqual(result["schedule_c"]["line22"], Decimal("37500.00"))
        self.assertEqual(result["schedule_c"]["line24"], Decimal("37500.00"))
        self.assertEqual(result["29b"], Decimal("37500.00"))
        self.assertEqual(result["30"], Decimal("355500.00"))
        self.assertEqual(result["30"] + result["schedule_c"]["line22"],
                         result["form_8993"]["lines"][24])

    def test_line29a_figured_with_form8993(self):
        # Section 172(a)(2)(B)(ii)(I): the 80% base leaves out section 250. 80% x 393,000 = 314,400, so the
        # 100,000 carryover is used in full; section 250 is then 37.5% x 100,000 FDII = 37,500, limited by
        # 293,000 taxable income; line 30 = 393,000 - 100,000 - 37,500 = 255,500.
        from tests.test_form1120_schedule_c import workpaper
        from tests.test_form8993 import workpaper as section250_workpaper
        dividends = workpaper()
        dividends["dividends"] = []
        section250 = section250_workpaper()
        section250["exclusions"] = {key: "0.00" for key in section250["exclusions"]}
        section250["dei_allocable_deductions"] = section250["qbai"] = "0.00"
        section250["foreign_receipts"] = {"general": "100000.00", "intangible": "0.00", "services": "0.00"}
        section250["foreign_cogs"] = {"general": "0.00", "intangible": "0.00", "services": "0.00"}
        section250["foreign_allocable_deductions"] = {"general": "0.00", "intangible": "0.00", "services": "0.00"}
        section250["interest_deductions"] = section250["research_deductions"] = "0.00"
        section250["other_apportioned_deductions"] = "0.00"
        section250["gilti_inclusion"] = section250["section78_gilti_grossup"] = "0.00"
        result = compute(**{**BASE, "dividends": "0.00", "special_deductions": "37500.00", "nol_deduction": None,
                           "pre2018_nol_carryover": "0.00", "post2017_nol_carryover": "100000.00",
                           "schedule_c_inputs": dividends,
                           "form8993_inputs": {"workpaper": section250,
                                                "taxable_income_without_section250": "293000.00"}})
        self.assertEqual((result["29a"], result["30"]), (Decimal("100000.00"), Decimal("255500.00")))
        self.assertEqual(result["nol"]["base_80pct"], Decimal("393000.00"))

    def test_line29a_not_figured_with_section247(self):
        from tests.test_form1120_schedule_c import workpaper
        wp = dict(workpaper(), section247={"preferred_dividends_paid": "1000", "public_utility": True,
                                          "reviewed": True})
        with self.assertRaisesRegex(ValueError, "section 247"):
            compute(**dict(BASE, dividends="200000.00", nol_deduction=None, pre2018_nol_carryover="0",
                           post2017_nol_carryover="1000", schedule_c_inputs=wp))

    def test_schedule_c_computes_page1_dividends_and_special_deduction(self):
        from tests.test_form1120_schedule_c import workpaper
        result = compute(**{**BASE, "dividends": "200000.00", "special_deductions": "115000.00",
                           "schedule_c_inputs": workpaper()})
        self.assertEqual(result["4"], Decimal("200000.00"))
        self.assertEqual(result["29b"], Decimal("115000.00"))
        self.assertEqual(result["schedule_c"]["line23"], Decimal("200000.00"))
        self.assertEqual(result["schedule_c"]["line24"], Decimal("115000.00"))

    def test_schedule_c_must_reconcile_dividends_and_special_deduction(self):
        from tests.test_form1120_schedule_c import workpaper
        with self.assertRaisesRegex(ValueError, "line 29b"):
            compute(**{**BASE, "dividends": "200000.00", "special_deductions": "115001.00",
                       "schedule_c_inputs": workpaper()})

    def test_gross_profit_and_total_income(self):
        r = compute(**BASE)
        self.assertEqual(r["1c"], Decimal("990000.00"))
        self.assertEqual(r["3"], Decimal("590000.00"))
        self.assertEqual(r["11"], Decimal("598000.00"))

    def test_taxable_income_and_flat_tax(self):
        r = compute(**BASE)
        self.assertEqual(r["27"], Decimal("200000.00"))
        self.assertEqual(r["28"], Decimal("398000.00"))
        self.assertEqual(r["30"], Decimal("398000.00"))
        self.assertEqual(r["31"], Decimal("83580.00"))  # 21% of 398000.00
        self.assertEqual(r["31"], r["schedule_j"]["12"])

    def test_schedule_j_reviewed_credits_flow_into_form1120_tax_and_balance(self):
        r = compute(**{**BASE, "payments": "80000.00",
                       "schedule_j_inputs": {"credit_lines": {"5a": "1000.00"}}})
        self.assertEqual(r["schedule_j"]["1a"], Decimal("83580.00"))
        self.assertEqual(r["schedule_j"]["6"], Decimal("1000.00"))
        self.assertEqual(r["31"], Decimal("82580.00"))
        self.assertEqual(r["35"], Decimal("2580.00"))

    def test_schedule_j_other_taxes_flow_into_form1120_tax_and_balance(self):
        r = compute(**{**BASE, "schedule_j_inputs": {"other_tax_lines": {"9b": "300.00"}}})
        self.assertEqual(r["schedule_j"]["10"], Decimal("300.00"))
        self.assertEqual(r["31"], Decimal("83880.00"))

    def test_schedule_j_limit_refusal_propagates_to_form1120(self):
        with self.assertRaisesRegex(ValueError, "credits exceed"):
            compute(**{**BASE, "schedule_j_inputs": {"credit_lines": {"5a": "90000.00"}}})

    def test_schedule_j_payment_lines_sum_to_form1120_line33_and_reconcile(self):
        payment_lines = {key: "0.00" for key in
                         ("13", "14", "15", "16", "17", "18", "20a", "20b", "20c", "20z", "22a", "22b")}
        payment_lines.update({"13": "100.00", "14": "500.00", "17": "200.00",
                              "20a": "25.00", "22a": "75.00"})
        result = compute(**{**BASE, "payments": "900.00",
                            "schedule_j_inputs": {"payment_lines": payment_lines}})
        self.assertEqual(result["schedule_j"]["19"], Decimal("800.00"))
        self.assertEqual(result["schedule_j"]["21"], Decimal("25.00"))
        self.assertEqual(result["schedule_j"]["23"], Decimal("900.00"))
        self.assertEqual(result["36"], Decimal("0.00"))

    def test_schedule_j_payment_total_must_match_form1120_line33(self):
        payment_lines = {key: "0.00" for key in
                         ("13", "14", "15", "16", "17", "18", "20a", "20b", "20c", "20z", "22a", "22b")}
        payment_lines["14"] = "1.00"
        with self.assertRaisesRegex(ValueError, "line 33 payments do not reconcile"):
            compute(**{**BASE, "payments": "0.00",
                       "schedule_j_inputs": {"payment_lines": payment_lines}})

    def test_schedule_j_reserved_line16_must_be_zero(self):
        payment_lines = {key: "0.00" for key in
                         ("13", "14", "15", "16", "17", "18", "20a", "20b", "20c", "20z", "22a", "22b")}
        payment_lines["16"] = "1.00"
        with self.assertRaisesRegex(ValueError, "line 16 is reserved"):
            compute(**{**BASE, "payments": "1.00",
                       "schedule_j_inputs": {"payment_lines": payment_lines}})

    def test_tax_is_quantized_to_cents_half_up(self):
        r = compute(**{**BASE, "salaries": "200000.01"})
        # taxable 397999.99 * 0.21 = 83579.9979 -> 83580.00
        self.assertEqual(r["31"], Decimal("83580.00"))

    def test_amount_owed_when_payments_short(self):
        r = compute(**{**BASE, "payments": "80000.00"})
        self.assertEqual(r["35"], Decimal("3580.00"))
        self.assertEqual(r["36"], Decimal("0.00"))

    def test_overpayment_when_payments_exceed_tax(self):
        r = compute(**{**BASE, "payments": "90000.00"})
        self.assertEqual(r["36"], Decimal("6420.00"))
        self.assertEqual(r["35"], Decimal("0.00"))

    def test_nol_and_special_deductions_reduce_taxable_income(self):
        r = compute(**{**BASE, "nol_deduction": "10000.00", "special_deductions": "2000.00"})
        self.assertEqual(r["29c"], Decimal("12000.00"))
        self.assertEqual(r["30"], Decimal("386000.00"))

    def test_loss_gives_zero_tax_not_negative(self):
        r = compute(**{**BASE, "gross_receipts": "1000.00", "returns_allowances": "0.00",
                       "salaries": "500000.00"})
        self.assertLess(r["30"], 0)
        self.assertEqual(r["31"], Decimal("0.00"))

    def test_blank_input_refused(self):
        with self.assertRaises(ValueError):
            compute(**{**BASE, "gross_receipts": None})


if __name__ == "__main__":
    unittest.main()


class Form1120NolLimitAndScheduleJTests(unittest.TestCase):
    def test_nol_at_80_percent_limit_allowed(self):
        # Line 28 = 398,000; base = 398,000 - special 0; 80% = 318,400.
        r = compute(**dict(BASE, nol_deduction="318400.00"))
        self.assertEqual(r["30"], Decimal("79600.00"))

    def test_nol_above_80_percent_refused(self):
        with self.assertRaises(ValueError):
            compute(**dict(BASE, nol_deduction="318400.01"))

    def test_special_deductions_reduce_nol_base(self):
        # i1120 2025 line 30: the 80% base is taxable income without the 172, 199A and 250
        # deductions, so line 29b special deductions other than section 250 come off it. Without a
        # Schedule C workpaper there is no Form 8993, so all of line 29b is non-250 here.
        # Line 28 398,000 - 10,000 = 388,000; pre-2018 10,000; 80% x 378,000 = 302,400; total 312,400.
        r = compute(**dict(BASE, special_deductions="10000.00", nol_deduction="312400.00",
                           pre2018_nol_carryover="10000.00", post2017_nol_carryover="310400.00"))
        self.assertEqual(r["29a"], Decimal("312400.00"))
        self.assertEqual(r["30"], Decimal("75600.00"))
        self.assertEqual(r["nol"]["post2017_carryover_out"], Decimal("8000.00"))

    def test_pre2018_nol_is_used_before_post2017_eighty_percent_limit(self):
        r = compute(**dict(BASE, pre2018_nol_carryover="10000.00",
                           post2017_nol_carryover="500000.00", nol_deduction="320400.00"))
        self.assertEqual(r["29a"], Decimal("320400.00"))
        self.assertEqual(r["30"], Decimal("77600.00"))

    def test_line29a_is_figured_when_left_out(self):
        # Same vintages as above, line 29a not entered: figured as 10,000 + 80% x 388,000 = 320,400.
        r = compute(**dict(BASE, nol_deduction=None, pre2018_nol_carryover="10000.00",
                           post2017_nol_carryover="500000.00"))
        self.assertEqual(r["29a"], Decimal("320400.00"))
        self.assertEqual(r["30"], Decimal("77600.00"))
        self.assertEqual(r["nol"]["post2017_carryover_out"], Decimal("189600.00"))
        self.assertEqual(r["schedule_j"]["1a"], Decimal("16296.00"))  # 21% of 77,600

    def test_loss_year_carries_its_nol_forward(self):
        # Line 30 below zero is a 2025 NOL (i1120 2025 line 30), added to the post-2017 carryover.
        r = compute(**dict(BASE, salaries="650000.00", nol_deduction=None,
                           pre2018_nol_carryover="0.00", post2017_nol_carryover="5000.00"))
        self.assertEqual(r["28"], Decimal("-52000.00"))
        self.assertEqual(r["29a"], Decimal("0.00"))
        self.assertEqual(r["nol"]["generated_2025"], Decimal("52000.00"))
        self.assertEqual(r["nol"]["post2017_carryover_out"], Decimal("57000.00"))

    def test_line29a_needs_an_amount_or_the_carryovers(self):
        with self.assertRaisesRegex(ValueError, "line 29a"):
            compute(**dict(BASE, nol_deduction=None))
        with self.assertRaisesRegex(ValueError, "Schedule C"):
            compute(**dict(BASE, nol_deduction=None, pre2018_nol_carryover="0",
                           post2017_nol_carryover="1000", schedule_c_inputs={}))

    def test_split_nol_must_match_reported_line29a_amount(self):
        with self.assertRaisesRegex(ValueError, "does not match the reviewed vintage computation"):
            compute(**dict(BASE, pre2018_nol_carryover="10000.00",
                           post2017_nol_carryover="500000.00", nol_deduction="320399.99"))


class ScheduleJTests(unittest.TestCase):
    def test_income_tax_is_21_percent_of_page1_line30(self):
        from taxora.form1120_chain import schedule_j
        r = schedule_j(taxable_income="100000.00")
        self.assertEqual(r["1a"], Decimal("21000.00"))
        self.assertEqual(r["2"], Decimal("21000.00"))
        self.assertEqual(r["7"], Decimal("21000.00"))
        self.assertEqual(r["11a"], Decimal("21000.00"))
        self.assertEqual(r["12"], Decimal("21000.00"))

    def test_schedule_j_line12_ties_to_page1_line31(self):
        from taxora.form1120_chain import schedule_j
        r = schedule_j(taxable_income="398000.00")
        self.assertEqual(r["12"], compute(**BASE)["31"])

    def test_negative_taxable_income_gives_zero(self):
        from taxora.form1120_chain import schedule_j
        self.assertEqual(schedule_j(taxable_income="-5.00")["12"], Decimal("0.00"))

    def test_credits_refused_until_built(self):
        from taxora.form1120_chain import schedule_j
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", credits="100.00")


class ScheduleJCreditsAndOtherTaxesTests(unittest.TestCase):
    def test_computed_form8611_recapture_flows_to_schedule_j_line9b(self):
        from tests.test_hoa_form8611 import workpaper
        wp = workpaper(unused_credits="0", unused_basis_addition_credits="0", interest="0")
        result = compute(**{**BASE, "schedule_j_inputs": {"form_8611": [wp]}})
        self.assertEqual(result["schedule_j"]["9b"], Decimal("79.82"))
        self.assertEqual(result["schedule_j"]["10"], Decimal("79.82"))
        self.assertEqual(result["31"], Decimal("83659.82"))
        self.assertEqual(result["form_8611"][0]["lines"][14], Decimal("79.82"))

    def test_form8611_line11_interest_flows_to_schedule_j(self):
        # The C corporation path uses the same daily-compounded line 11 interest as the HOA path.
        from tests.test_hoa_form8611 import workpaper
        rates = [{"quarter_start": f"{y}-{m:02d}-01", "annual_percent": "8", "ruling": "Rev. Rul. test"}
                 for y in (2024, 2025, 2026) for m in (1, 4, 7, 10)
                 if "2024-04-01" <= f"{y}-{m:02d}-01" <= "2026-04-01"]
        vintage = {"prior_year": 2023, "prior_return_due_date_year": 2024, "recapture_amount": "1000.00",
                   "prior_return_due_date": "2024-04-15", "recapture_return_due_date": "2026-04-15",
                   "filed_and_paid_date": "2026-04-15", "rates": rates, "source_id": "interest-2023",
                   "reviewed": True}
        wp = workpaper(unused_credits="0", unused_basis_addition_credits="0", interest="0",
                       interest_vintages=[vintage])
        result = compute(**{**BASE, "schedule_j_inputs": {"form_8611": [wp]}})
        f = result["form_8611"][0]["lines"]
        self.assertGreater(f[11], Decimal("160"))  # about 2 years at 8% on 1,000
        self.assertEqual(result["schedule_j"]["9b"], f[14])
        self.assertEqual(f[14], Decimal("79.82") + f[11])

    def test_computed_form8611_cannot_be_duplicated_on_schedule_j_line9b(self):
        from tests.test_hoa_form8611 import workpaper
        with self.assertRaisesRegex(ValueError, "Do not duplicate"):
            compute(**{**BASE, "schedule_j_inputs": {
                "form_8611": [workpaper(unused_credits="0", unused_basis_addition_credits="0",
                                         interest="0")],
                "other_tax_lines": {"9b": "79.82"}}})

    def test_credits_reduce_line7_and_flow_to_line12(self):
        from taxora.form1120_chain import schedule_j
        r = schedule_j(taxable_income="100000.00", credit_lines={"5c": "1000.00", "5a": "500.00"})
        self.assertEqual(r["4"], Decimal("21000.00"))
        self.assertEqual(r["6"], Decimal("1500.00"))
        self.assertEqual(r["7"], Decimal("19500.00"))
        self.assertEqual(r["12"], Decimal("19500.00"))

    def test_credit_over_tax_refused(self):
        from taxora.form1120_chain import schedule_j
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", credit_lines={"5c": "22000.00"})

    def test_unknown_credit_line_refused(self):
        from taxora.form1120_chain import schedule_j
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", credit_lines={"5g": "1.00"})

    def test_phc_and_other_taxes_add_to_line11a(self):
        from taxora.form1120_chain import schedule_j
        r = schedule_j(taxable_income="100000.00", phc_tax="200.00",
                       other_tax_lines={"9b": "300.00", "9z": "50.00"})
        self.assertEqual(r["10"], Decimal("350.00"))
        self.assertEqual(r["11a"], Decimal("21000.00") + Decimal("200.00") + Decimal("350.00"))

    def test_line11c_entered_directly_refused(self):
        # Changed 2026-12-17: lines 11b/11c are now built. Line 11c is 75% of the LIFO
        # recapture tax (i1120 2025 line 11c Step 4), so entering line 11c itself is refused.
        from taxora.form1120_chain import schedule_j
        with self.assertRaisesRegex(ValueError, "lifo_recapture_amount"):
            schedule_j(taxable_income="100000.00", deferred_11c="5.00")

    def test_blank_other_tax_line_refused_not_zeroed(self):
        from taxora.form1120_chain import schedule_j
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", other_tax_lines={"9b": None})


class ScheduleJFullLinesTests(unittest.TestCase):
    """2025 Schedule J lines 1b-1z, 3, 11b-11c, line 15 and page 1 line 32 (f1120--2025 page 3;
    i1120 2025 Schedule J line instructions and Line 32). Synthetic hand-checked amounts."""

    def sj(self, **kw):
        from taxora.form1120_chain import schedule_j
        return schedule_j(taxable_income="100000.00", **kw)

    def test_chapter1_taxes_and_camt_build_lines_2_and_4(self):
        # 1a 21,000; 1c 500 + 1f 1,200 -> line 2 22,700; CAMT 3,000 -> line 4 25,700;
        # credit 5c 1,000 -> line 7 24,700 = 11a = 12.
        r = self.sj(tax_lines={"1c": "500.00", "1f": "1200.00"}, camt="3000.00",
                    credit_lines={"5c": "1000.00"})
        self.assertEqual((r["1a"], r["1c"], r["1f"], r["2"]),
                         (Decimal("21000.00"), Decimal("500.00"), Decimal("1200.00"), Decimal("22700.00")))
        self.assertEqual((r["3"], r["4"], r["7"], r["12"]),
                         (Decimal("3000.00"), Decimal("25700.00"), Decimal("24700.00"), Decimal("24700.00")))

    def test_credits_may_absorb_camt_but_not_more_than_line4(self):
        r = self.sj(camt="3000.00", credit_lines={"5a": "24000.00"})
        self.assertEqual(r["7"], Decimal("0.00"))
        with self.assertRaisesRegex(ValueError, "credits exceed"):
            self.sj(camt="3000.00", credit_lines={"5a": "24000.01"})

    def test_deferred_taxes_reduce_line12(self):
        # i1120 line 11c: Step 1 tax on 100,000 = 21,000; Step 2 tax on 100,000 - 10,000 LIFO
        # recapture = 18,900; Step 3 = 2,100; Step 4 = 75% = 1,575. 11b 500.
        # Line 12 = 21,000 - 500 - 1,575 = 18,925.
        r = self.sj(deferred_11b="500.00", lifo_recapture_amount="10000.00")
        self.assertEqual((r["11a"], r["lifo_recapture_tax"], r["11b"], r["11c"], r["12"]),
                         (Decimal("21000.00"), Decimal("2100.00"), Decimal("500.00"),
                          Decimal("1575.00"), Decimal("18925.00")))

    def test_line11c_step2_keeps_other_entries(self):
        # CAMT, other taxes and credits are the same in both runs, so Step 3 is 21% of 10,000.
        r = self.sj(camt="3000.00", other_tax_lines={"9z": "40.00"}, credit_lines={"5c": "1000.00"},
                    lifo_recapture_amount="10000.00")
        self.assertEqual((r["11a"], r["11c"], r["12"]),
                         (Decimal("23040.00"), Decimal("1575.00"), Decimal("21465.00")))
        # Step 2 tax of 18,900 cannot absorb 20,000 of credits: the credit limit isn't built.
        with self.assertRaisesRegex(ValueError, "credits exceed"):
            self.sj(credit_lines={"5c": "20000.00"}, lifo_recapture_amount="10000.00")

    def test_line11c_agrees_with_the_line11c_worksheet_module(self):
        from taxora.form1120_deferred_lifo import deferred_lifo_recapture
        sheet = deferred_lifo_recapture(taxable_income_with_recapture="100000.00",
                                        taxable_income_without_recapture="90000.00",
                                        lifo_recapture_amount="10000.00")
        self.assertEqual(sheet["line11c"], self.sj(lifo_recapture_amount="10000.00")["11c"])

    def test_line11c_rounds_to_cents(self):
        # 21,000.00 - 20,999.98 (99,999.90 x 21%) = 0.02; 75% = 0.015 -> 0.02.
        self.assertEqual(self.sj(lifo_recapture_amount="0.10")["11c"], Decimal("0.02"))

    def test_deferred_taxes_cannot_exceed_line11a(self):
        with self.assertRaisesRegex(ValueError, "line 12 cannot be negative"):
            self.sj(deferred_11b="21000.00", lifo_recapture_amount="100.00")
        with self.assertRaisesRegex(ValueError, "cannot exceed page 1 line 30"):
            self.sj(lifo_recapture_amount="100000.01")

    def test_bad_tax_lines_refused(self):
        for lines, text in (({"1a": "1.00"}, "not a chapter 1"), ({"1h": "1.00"}, "not a chapter 1"),
                            ({"1d": "-5.00"}, "line 5f")):
            with self.assertRaisesRegex(ValueError, text):
                self.sj(tax_lines=lines)
        with self.assertRaisesRegex(ValueError, "line 3"):
            self.sj(camt="-1.00")
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.sj(tax_lines={"1z": None})

    def payment_lines(self, **amounts):
        lines = {k: "0.00" for k in ("13", "14", "15", "16", "17", "18", "20a", "20b", "20c", "20z", "22a", "22b")}
        lines.update(amounts)
        return lines

    def test_line15_form4466_refund_is_subtracted(self):
        # 13 1,000 + 14 20,000 - 15 3,000 + 17 500 = 18,500; 23 = 18,500 + 20b 200 = 18,700.
        r = self.sj(payment_lines=self.payment_lines(**{"13": "1000.00", "14": "20000.00", "15": "3000.00",
                                                        "17": "500.00", "20b": "200.00"}))
        self.assertEqual((r["19"], r["21"], r["23"]),
                         (Decimal("18500.00"), Decimal("200.00"), Decimal("18700.00")))

    def test_line15_larger_than_payments_refused(self):
        with self.assertRaisesRegex(ValueError, "Form 4466"):
            self.sj(payment_lines=self.payment_lines(**{"14": "100.00", "15": "100.01"}))

    def test_line32_adds_to_amount_owed(self):
        base = compute(**{**BASE, "payments": "80000.00"})
        self.assertEqual((base["31"], base["32"], base["35"]),
                         (Decimal("83580.00"), Decimal("0.00"), Decimal("3580.00")))
        r = compute(**{**BASE, "payments": "80000.00", "section1062_installment": "2000.00"})
        self.assertEqual((r["32"], r["35"], r["36"]), (Decimal("2000.00"), Decimal("5580.00"), Decimal("0.00")))
        r = compute(**{**BASE, "payments": "90000.00", "section1062_installment": "2000.00"})
        self.assertEqual((r["35"], r["36"]), (Decimal("0.00"), Decimal("4420.00")))
        with self.assertRaisesRegex(ValueError, "line 32"):
            compute(**{**BASE, "section1062_installment": "-1.00"})

    def test_whole_dollar_lines_1a_and_11c(self):
        # 100,003 x 21% = 21,000.63 -> 21,001; Step 2 on 100,000 = 21,000; Step 3 = 1; 75% = 0.75 -> 1.
        from taxora.form1120_chain import schedule_j
        r = schedule_j(taxable_income="100003.00", lifo_recapture_amount="3.00", whole_dollars=True)
        self.assertEqual((r["1a"], r["lifo_recapture_tax"], r["11c"], r["12"]),
                         (Decimal("21001"), Decimal("1"), Decimal("1"), Decimal("21000")))
        with self.assertRaisesRegex(ValueError, "true or false"):
            schedule_j(taxable_income="1.00", whole_dollars=1)



class ScheduleJForm4626Tests(unittest.TestCase):
    """Schedule J line 3 figured from Form 4626 (i4626--2025 Part II lines 10 and 11)."""
    F4626 = {"determined_previously": True, "fpmg": False,
             "part_ii": {"afs": {"1a": "10000000000"}}}

    def test_line3_from_form4626(self):
        from taxora.form1120_chain import schedule_j
        # AFSI 10,000,000,000 x 15% = 1,500,000,000 tentative minimum tax (line 9). Line 10 =
        # Schedule J line 1a (5,000,000,000 x 21% = 1,050,000,000) less 5a 0; line 13 = 450,000,000.
        r = schedule_j(taxable_income="5000000000.00", form_4626=self.F4626)
        self.assertEqual((r["form_4626"]["part_ii"]["10"], r["3"], r["4"]),
                         (Decimal("1050000000.00"), Decimal("450000000.00"),
                          Decimal("1500000000.00")))
        # A 50,000,000 foreign tax credit on 5a lowers line 10 to 1,000,000,000: line 3 500,000,000,
        # line 4 1,550,000,000, line 7 1,500,000,000.
        r = schedule_j(taxable_income="5000000000.00", credit_lines={"5a": "50000000.00"},
                       form_4626=self.F4626)
        self.assertEqual((r["3"], r["4"], r["7"]),
                         (Decimal("500000000.00"), Decimal("1550000000.00"),
                          Decimal("1500000000.00")))

    def test_lifo_step2_refigures_camt(self):
        from taxora.form1120_chain import schedule_j
        # Step 1: line 4 = 1,050,000,000 + 450,000,000 = 1,500,000,000. Step 2 at 4,000,000,000:
        # line 1a 840,000,000, Form 4626 line 13 = 1,500,000,000 - 840,000,000 = 660,000,000, line 4
        # still 1,500,000,000. The LIFO recapture tax is 0, so line 11c is 0.
        r = schedule_j(taxable_income="5000000000.00", form_4626=self.F4626,
                       lifo_recapture_amount="1000000000.00")
        self.assertEqual((r["11a"], r["11c"]), (Decimal("1500000000.00"), Decimal("0.00")))

    def test_form4626_refusals(self):
        from taxora.form1120_chain import schedule_j
        with self.assertRaises(Exception):
            schedule_j(taxable_income="100.00", camt="1.00", form_4626=self.F4626)
        with self.assertRaises(Exception):
            schedule_j(taxable_income="100.00", form_4626=self.F4626, tax_year=2024)
        bad = {**self.F4626, "part_ii": {"afs": {"1a": "1"}, "regular_tax": "0"}}
        with self.assertRaises(Exception):
            schedule_j(taxable_income="100.00", form_4626=bad)
