"""Form 1120 (2025) return set from entered data (taxora/form1120_return.py).

Sources: f1120--2025.pdf pages 1-6 (line 35/36 captions measure line 33 against lines 31 and 34);
i1120--2025.pdf "Item D. Total Assets" (Schedule L line 15, column (d)) and "Schedules L, M-1, and
M-2" (total assets of $10 million or more: Schedule M-3 instead of Schedule M-1); IRS MeF ATS
Form 1120 test scenario 1 (form-1120-ty2025-test-scenario-1.pdf, Help For All, Inc.).
"""
import copy
import unittest
from decimal import Decimal as D

from taxora.form1120_return import ReturnError, build


def scenario1():
    """IRS ATS Form 1120 scenario 1 as printed, except Schedule M-2 (see test_printed_m2_refused)."""
    page1 = dict(
        gross_receipts="684525", returns_allowances="0", cost_of_goods_sold="219245", payments="30000000",
        nol_deduction="0", special_deductions="0", schedule_j_inputs={"credit_lines": {"5c": "16356"}},
        dividends="0", interest="8018387", gross_rents="265386", gross_royalties="0",
        capital_gain_net_income="11802202", gain_4797="0", other_income="375018745",
        officer_compensation="1000000", salaries="6753221", repairs="225729", bad_debts="0", rents="0",
        taxes_licenses="7621914", interest_expense="2716219", charitable_contributions="0",
        depreciation="8961357", depletion="0", advertising="0", pension_plans="25701",
        employee_benefits="5149", energy_efficient_buildings="0", other_deductions="229321851")
    sched_l = {
        "beginning": {"1": "940348325", "2a": "1675642", "2b": "2000", "3": "75770", "6": "6272210",
                      "9": "1170917682", "10a": "320264517", "10b": "115865855", "13a": "2050521992",
                      "13b": "257037784", "16": "22075720", "18": "829763902", "21": "962818384",
                      "22a": "308500000", "22b": "17680774", "23": "675611707", "25": "1300720012"},
        "ending": {"1": "375724013", "2a": "115679010", "2b": "2083", "3": "94676", "6": "5201156",
                   "9": "1230810633", "10a": "364364756", "10b": "138887147", "13a": "2078314078",
                   "13b": "261690133", "16": "38596725", "18": "470253285", "21": "1173826771",
                   "22a": "308500000", "22b": "17513891", "23": "675611707", "25": "1085306580"}}
    # Synthetic correction: the printed M-2 doesn't add up (see KNOWN_ISSUES). Lines 1, 2 and the
    # line 4 total (1,804,817,786, so line 3 is 436,846,829) are as printed; line 7 is set so that
    # line 8 is Schedule L line 25 at the end of the year.
    m2 = dict(beginning="1300720012", net_income_per_books="67250945", other_increases="436846829",
              cash_distributions="0", stock_distributions="0", property_distributions="0",
              other_decreases="719511206")
    return {"header": {"name": "Help For All, Inc.", "ein": "00-0000001"}, "page1": page1,
            "schedule_l": sched_l, "schedule_m1": None, "schedule_m2": m2, "schedule_m3": scenario1_m3()}


def _row(a="0", b="0", c="0", d="0"):
    return {"a": a, "b": b, "c": c, "d": d}


def scenario1_m3():
    """IRS ATS Form 1120 scenario 1 Schedule M-3 (Rev. 12-2019) as printed."""
    part1 = {k: "0" for k in ("4a", "5a", "5b", "6a", "6b", "7a", "7b", "7c", "8", "9", "10a", "10b", "10c")}
    part1["4a"] = "67250945"
    part2 = {"9": _row("313415757", "61602988", "0", "375018745"),
             "13": _row("8018387", "0", "0", "8018387"),
             "17": _row("-199569", "-19676", "0", "-219245"),
             "23a": _row("12052997", "0", "-12052997", "0"),
             "23b": _row("0", "0", "11802202", "11802202"),
             "28": _row("-116453420", "0", "0", "-116453420")}
    part3 = {"1": _row("68193702", "0", "-68193702", "0"),
             "3": _row("7000000", "0", "0", "7000000"),
             "8": _row("-11808495", "14524714", "0", "2716219"),
             "11": _row("442348", "0", "-221174", "221174"),
             "16": _row("26201", "0", "-500", "25701"),
             "28": _row("5399957", "-4680157", "0", "719800"),
             "31": _row("8033864", "927493", "0", "8961357"),
             "38": _row("72295630", "47304279", "-16350", "119583559")}
    return {"part1": part1, "part2": part2, "part3": part3}


def small():
    """Synthetic: $100,000 taxable income, $15,000 estimated payments, $250 penalty.

    Hand check: line 30 100,000 x 21% = 21,000 (Schedule J 1a and line 31); line 35 = 21,000 +
    250 - 15,000 = 6,250. M-1: 79,000 + 21,000 = 100,000 = line 28. M-2: 40,000 + 79,000 - 20,000
    = 99,000 = Schedule L line 25 end. L end: cash 115,250 = tax payable 6,250 + stock 10,000 +
    retained earnings 99,000.
    """
    page1 = dict(gross_receipts="500000", returns_allowances="0", cost_of_goods_sold="200000",
                 payments="15000", nol_deduction="0", special_deductions="0",
                 dividends="0", interest="0", other_income="0", salaries="150000", taxes_licenses="0",
                 depreciation="0", advertising="0", other_deductions="50000")
    return {"header": {"name": "Synthetic Widgets, Inc.", "ein": "00-0000099"}, "page1": page1,
            "estimated_tax_penalty": "250",
            "schedule_l": {"beginning": {"1": "50000", "22b": "10000", "25": "40000"},
                           "ending": {"1": "115250", "18": "6250", "22b": "10000", "25": "99000"}},
            "schedule_m1": dict(net_income_per_books="79000", federal_income_tax_per_books="21000",
                                excess_capital_losses="0", income_not_recorded_on_books="0",
                                expenses_not_deducted="0", income_on_books_not_on_return="0",
                                deductions_not_charged_to_books="0"),
            "schedule_m2": dict(beginning="40000", net_income_per_books="79000", other_increases="0",
                                cash_distributions="20000", stock_distributions="0",
                                property_distributions="0", other_decreases="0")}


class AtsScenario1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = build(scenario1())

    def test_page1(self):
        p = self.r["page1"]
        self.assertEqual((p["11"], p["27"], p["28"], p["30"]),
                         (D("395570000"), D("256631141"), D("138938859"), D("138938859")))

    def test_tax_and_overpayment(self):
        # Printed in whole dollars: 29,177,160 / 29,160,804 / 839,196 (cents dropped per i1120 rounding).
        self.assertEqual(self.r["schedule_j"]["1a"], D("29177160.39"))
        self.assertEqual(self.r["page1"]["31"], D("29160804.39"))
        self.assertEqual((self.r["page1"]["35"], self.r["page1"]["36"]), (D("0"), D("839195.61")))

    def test_schedule_l_and_item_d(self):
        self.assertEqual(self.r["schedule_l"]["beginning"]["15"], D("4117170499"))
        self.assertEqual(self.r["schedule_l"]["beginning"]["28"], D("4117170499"))
        self.assertEqual(self.r["item_d"], D("3769608959"))

    def test_m3_required(self):
        self.assertTrue(self.r["schedule_m3_required"])
        self.assertIsNone(self.r["schedule_m1"])
        self.assertEqual(self.r["open_items"], [])
        q = scenario1()
        del q["schedule_m3"]
        with self.assertRaisesRegex(ReturnError, "Schedule M-3 is required"):
            build(q)

    def test_schedule_m3_matches_printed_totals(self):
        m3 = self.r["schedule_m3"]
        self.assertEqual(m3["part1"]["11"], D("67250945"))
        p2 = m3["part2"]
        self.assertEqual(tuple(p2["26"][c] for c in "abcd"),
                         (D("333287572"), D("61583312"), D("-250795"), D("394620089")))
        self.assertEqual(tuple(m3["part3"]["39"][c] for c in "abcd"),
                         (D("149583207"), D("58076329"), D("-68431726"), D("139227810")))
        self.assertEqual(tuple(p2["27"][c] for c in "abcd"),
                         (D("-149583207"), D("-58076329"), D("68431726"), D("-139227810")))
        self.assertEqual(tuple(p2["30"][c] for c in "abcd"),
                         (D("67250945"), D("3506983"), D("68180931"), D("138938859")))

    def test_whole_dollars_match_printed_tax(self):
        q = scenario1()
        q["whole_dollars"] = True
        r = build(q)
        self.assertEqual((r["schedule_j"]["1a"], r["page1"]["31"], r["page1"]["36"]),
                         (D("29177160"), D("29160804"), D("839196")))

    def test_whole_dollar_m3_cents_refused(self):
        q = scenario1()
        q["whole_dollars"] = True
        q["schedule_m3"]["part3"]["16"] = _row("26200.50", "0", "-499.50", "25701")
        q["schedule_m3"]["part3"]["11"] = _row("442348.50", "0", "-221174.50", "221174")
        with self.assertRaisesRegex(ReturnError, r"Schedule M-3 Part III line 1[16]\(a\) is"):
            build(q)

    def test_m3_row_and_tie_gates(self):
        for change, text in (
                (lambda m: m["part3"]["31"].update(d="8961358"), "must equal column"),
                (lambda m: m["part2"]["28"].update(b="1", d="-116453419"), "no differences"),
                (lambda m: m["part1"].update({"10c": "1"}), "Part I line 11"),
                (lambda m: m["part2"]["13"].update(c="1", d="8018388"), "page 1 line 28"),
                (lambda m: m["part2"].update({"29a": _row()}), "isn't an entered line"),
                (lambda m: m["part1"].pop("9"), "Part I needs")):
            q = scenario1()
            change(q["schedule_m3"])
            with self.subTest(text), self.assertRaisesRegex(ReturnError, text):
                build(q)

    def test_m3_with_m1_refused(self):
        q = scenario1()
        q["schedule_m1"] = {}
        with self.assertRaisesRegex(ReturnError, "instead of Schedule M-1"):
            build(q)

    def test_printed_m2_refused(self):
        q = scenario1()
        q["schedule_m2"].update(cash_distributions="1204763902", other_decreases="882718261")
        with self.assertRaisesRegex(ReturnError, "M-2 line 8"):
            build(q)


class SmallCorporation(unittest.TestCase):
    def test_hand_check(self):
        r = build(small())
        self.assertEqual(r["page1"]["28"], D("100000"))
        self.assertEqual(r["page1"]["31"], D("21000"))
        self.assertEqual((r["page1"]["34"], r["page1"]["35"], r["page1"]["36"]), (D("250"), D("6250"), D("0")))
        self.assertEqual(r["schedule_m1"]["10"], D("100000"))
        self.assertEqual(r["item_d"], D("115250"))
        self.assertFalse(r["schedule_m3_required"])
        self.assertEqual(r["open_items"], [])

    def test_voluntary_schedule_m3_instead_of_m1(self):
        # Book income 79,000; federal tax expense 21,000 is a permanent difference (Part III line 1);
        # all other items have no differences (Part II line 28: 100,000). Line 30(a) 79,000 = Part I
        # line 11; line 30(d) = 0 + 0 + 100,000 = page 1 line 28.
        q = small()
        q["schedule_m1"] = None
        p1 = {k: "0" for k in ("4a", "5a", "5b", "6a", "6b", "7a", "7b", "7c", "8", "9", "10a", "10b", "10c")}
        p1["4a"] = "79000"
        q["schedule_m3"] = {"part1": p1, "part2": {"28": _row("100000", "0", "0", "100000")},
                            "part3": {"1": _row("21000", "0", "-21000", "0")}}
        r = build(q)
        self.assertFalse(r["schedule_m3_required"])
        self.assertEqual(tuple(r["schedule_m3"]["part2"]["30"][c] for c in "abcd"),
                         (D("79000"), D("0"), D("21000"), D("100000")))

    def test_penalty_can_turn_overpayment_into_amount_owed(self):
        q = small()
        q["page1"]["payments"] = "21100"
        r = build(q)
        self.assertEqual((r["page1"]["35"], r["page1"]["36"]), (D("150"), D("0")))
        q["estimated_tax_penalty"] = "0"
        q["schedule_l"]["ending"].update({"1": "109100", "18": "100"})  # keep L balanced
        r = build(q)
        self.assertEqual((r["page1"]["35"], r["page1"]["36"]), (D("0"), D("100")))


    def test_line32_counts_with_lines_31_and_34(self):
        # f1120--2025 line 35: line 33 against lines 31, 32 and 34: 21,000 + 1,000 + 250 - 15,000.
        q = small()
        q["page1"]["section1062_installment"] = "1000"
        q["schedule_l"]["ending"].update({"1": "116250", "18": "7250"})  # keep L balanced
        r = build(q)
        self.assertEqual((r["page1"]["32"], r["page1"]["35"], r["page1"]["36"]), (D("1000"), D("7250"), D("0")))


def tiny():
    """Synthetic small corporation for Schedule K question 13.

    Hand check: total receipts = line 1a 200,000 + line 5 interest 1,000 + line 10 other income 500
    = 201,500 (1b and COGS aren't subtracted). Line 28 = 200,000 - 50,000 + 1,500 - 131,500 = 20,000;
    tax 4,200 = payments. M-1: 15,800 + 4,200 = 20,000. M-2: 20,000 + 15,800 - 5,000 cash - 2,000
    property = 28,800. L end: cash 38,800 = stock 10,000 + retained earnings 28,800. Question 13 amount
    = 5,000 + 2,000 = 7,000.
    """
    page1 = dict(gross_receipts="200000", returns_allowances="0", cost_of_goods_sold="50000",
                 payments="4200", nol_deduction="0", special_deductions="0",
                 dividends="0", interest="1000", other_income="500", salaries="100000", taxes_licenses="0",
                 depreciation="0", advertising="0", other_deductions="31500")
    return {"header": {"name": "Synthetic Tiny Co.", "ein": "00-0000098"}, "page1": page1,
            "schedule_l": {"beginning": {"1": "30000", "22b": "10000", "25": "20000"},
                           "ending": {"1": "38800", "22b": "10000", "25": "28800"}},
            "schedule_m1": dict(net_income_per_books="15800", federal_income_tax_per_books="4200",
                                excess_capital_losses="0", income_not_recorded_on_books="0",
                                expenses_not_deducted="0", income_on_books_not_on_return="0",
                                deductions_not_charged_to_books="0"),
            "schedule_m2": dict(beginning="20000", net_income_per_books="15800", other_increases="0",
                                cash_distributions="5000", stock_distributions="0",
                                property_distributions="2000", other_decreases="0")}


def without_schedules(q, assets="38800", distributions="7000"):
    q.update(schedule_l=None, schedule_m1=None, schedule_m2=None,
             small_corporation={"total_assets_end": assets, "distributions": distributions})
    return q


class ScheduleKQuestion13(unittest.TestCase):
    """f1120--2025 Schedule K question 13; i1120 2025 Schedules L, M-1, and M-2 and Item D."""

    def test_large_corporation_answers_no(self):
        k = build(small())["schedule_k_13"]
        self.assertEqual((k["total_receipts"], k["total_assets_end"], k["answer"], k["distributions"]),
                         (D("500000"), D("115250"), "No", None))

    def test_small_corporation_with_schedules_answers_yes(self):
        r = build(tiny())
        self.assertEqual((r["page1"]["28"], r["page1"]["31"], r["page1"]["35"]), (D("20000"), D("4200"), D("0")))
        k = r["schedule_k_13"]
        self.assertEqual((k["total_receipts"], k["total_assets_end"], k["answer"], k["distributions"]),
                         (D("201500"), D("38800"), "Yes", D("7000")))

    def test_small_corporation_may_leave_schedules_out(self):
        r = build(without_schedules(tiny()))
        self.assertEqual((r["schedule_l"], r["schedule_m1"], r["schedule_m2"]), (None, None, None))
        self.assertEqual((r["item_d"], r["schedule_k_13"]["answer"], r["schedule_k_13"]["distributions"]),
                         (D("38800"), "Yes", D("7000")))

    def test_receipts_of_250000_need_the_schedules(self):
        q = without_schedules(tiny())
        q["page1"].update(gross_receipts="248500", other_deductions="80000")  # receipts exactly 250,000
        with self.assertRaisesRegex(ReturnError, "are required"):
            build(q)

    def test_assets_of_250000_need_the_schedules(self):
        with self.assertRaisesRegex(ReturnError, "are required"):
            build(without_schedules(tiny(), assets="250000"))
        self.assertEqual(build(without_schedules(tiny(), assets="249999.99"))["schedule_k_13"]["answer"], "Yes")

    def test_partial_or_mixed_inputs_refused(self):
        q = tiny()
        q["schedule_m2"] = None
        with self.assertRaisesRegex(ReturnError, "both given"):
            build(q)
        q = tiny()
        q["small_corporation"] = {"total_assets_end": "38800", "distributions": "7000"}
        with self.assertRaisesRegex(ReturnError, "only for a return"):
            build(q)
        q = without_schedules(tiny())
        del q["small_corporation"]["distributions"]
        with self.assertRaisesRegex(ReturnError, "small_corporation needs"):
            build(q)


def small_variant(other_deductions, ni_books, cash, tax_payable):
    q = small()
    q["page1"]["other_deductions"] = other_deductions
    q["schedule_m1"]["net_income_per_books"] = ni_books
    q["schedule_m2"]["net_income_per_books"] = ni_books
    end = 40000 - 20000 + D(ni_books)
    q["schedule_l"]["ending"].update({"1": cash, "18": tax_payable, "25": str(end)})
    return q


class WholeDollars(unittest.TestCase):
    """i1120 2025 "Rounding Off to Whole Dollars": $8.40 rounds to $8 and $8.50 to $9."""

    def test_line1a_rounds_down_under_50_cents(self):
        # Line 30 100,001 x 21% = 21,000.21 -> 21,000. Line 35 = 21,000 + 250 - 15,000 = 6,250.
        # M-1: 79,001 + 21,000 = 100,001. L end: 6,250 + 10,000 + 99,001 = 115,251.
        q = small_variant("49999", "79001", "115251", "6250")
        q["schedule_m1"]["federal_income_tax_per_books"] = "21000"
        q["whole_dollars"] = True
        r = build(q)
        self.assertEqual((r["page1"]["30"], r["schedule_j"]["1a"], r["page1"]["31"], r["page1"]["35"]),
                         (D("100001"), D("21000"), D("21000"), D("6250")))

    def test_line1a_rounds_up_from_50_cents(self):
        # Line 30 100,003 x 21% = 21,000.63 -> 21,001. Line 35 = 6,251. M-1: 79,002 + 21,001.
        q = small_variant("49997", "79002", "115253", "6251")
        q["schedule_m1"]["federal_income_tax_per_books"] = "21001"
        q["whole_dollars"] = True
        r = build(q)
        self.assertEqual((r["schedule_j"]["1a"], r["page1"]["35"]), (D("21001"), D("6251")))

    def test_cents_kept_without_the_flag(self):
        q = small_variant("49999", "79000.79", "115251", "6250.21")
        q["schedule_m1"]["federal_income_tax_per_books"] = "21000.21"
        q["schedule_l"]["ending"]["25"] = "99000.79"
        r = build(q)
        self.assertEqual((r["schedule_j"]["1a"], r["page1"]["35"]), (D("21000.21"), D("6250.21")))

    def test_cents_refused_on_a_whole_dollar_return(self):
        q = small()
        q["whole_dollars"] = True
        q["estimated_tax_penalty"] = "250.50"
        q["schedule_l"]["ending"].update({"1": "115250.50", "18": "6250.50"})
        with self.assertRaisesRegex(ReturnError, "page 1 line 3[45] is"):
            build(q)

    def test_flag_must_be_bool(self):
        q = small()
        q["whole_dollars"] = "yes"
        with self.assertRaisesRegex(ReturnError, "true or false"):
            build(q)


class Gates(unittest.TestCase):
    def check(self, change, text):
        q = small()
        change(q)
        with self.assertRaisesRegex(ReturnError, text):
            build(q)

    def test_m1_must_equal_line28(self):
        self.check(lambda q: q["schedule_m1"].update(net_income_per_books="80000"), "M-1 line 10")

    def test_l_must_balance(self):
        self.check(lambda q: q["schedule_l"]["ending"].update({"1": "115000"}), "total assets")

    def test_l_totals_not_entered(self):
        self.check(lambda q: q["schedule_l"]["ending"].update({"15": "115250"}), "added up")

    def test_m2_starts_at_l25(self):
        self.check(lambda q: q["schedule_m2"].update(beginning="41000"), "M-2 line 1")

    def test_m1_given_with_m3(self):
        q = scenario1()
        q["schedule_m1"] = copy.deepcopy(small()["schedule_m1"])
        with self.assertRaisesRegex(ReturnError, "M-3"):
            build(q)

    def test_negative_liability_refused(self):
        self.check(lambda q: q["schedule_l"]["ending"].update({"18": "-6250"}), "positive")


if __name__ == "__main__":
    unittest.main()


def with_2220(whole=False, schedule_j_payments=True):
    """tiny() with Form 2220: tax 4,200, no 2024 return, so 1,050 is due each quarter. Three
    installments paid on time; the fourth is paid with Form 7004 on April 15, 2026.
    Hand check (f2220 2025 lines 22-30, Rev. Rul. 2026-5): 1,050 x 16/365 x 7% = 3.22;
    1,050 x 90/365 x 7% = 18.12; 1,050 x 15/365 x 6% = 2.59; line 38 = 23.93."""
    q = tiny()
    if schedule_j_payments:
        lines = {k: "0" for k in ("13", "14", "15", "16", "17", "18", "20a", "20b", "20c", "20z", "22a", "22b")}
        lines.update({"14": "3150", "17": "1050"})
        q["page1"]["schedule_j_inputs"] = {"payment_lines": lines}
    q["form_2220"] = {
        "tax_year_begins": "2025-01-01", "tax_year_ends": "2025-12-31", "section_338_tax": "0",
        "line_2a": "0", "line_2b": "0", "prior_year": None, "large_corporation": False,
        "payments": [{"date": "2025-04-15", "amount": "1050", "kind": "estimated"},
                     {"date": "2025-06-16", "amount": "1050", "kind": "estimated"},
                     {"date": "2025-09-15", "amount": "1050", "kind": "estimated"},
                     {"date": "2026-04-15", "amount": "1050", "kind": "extension_deposit"}]}
    if whole:
        q["whole_dollars"] = True
    return q


class Form2220Line34(unittest.TestCase):
    """f1120--2025 line 34 and f2220--2025 line 38 ("Enter ... on Form 1120, line 34")."""

    def test_penalty_from_form_2220(self):
        out = build(with_2220())
        self.assertEqual(out["form_2220"]["1"], D("4200.00"))
        self.assertEqual(out["form_2220"]["38"], D("23.93"))
        self.assertEqual(out["page1"]["34"], D("23.93"))
        self.assertEqual(out["page1"]["35"], D("23.93"))

    def test_form_4466_refund_left_out_of_form_2220(self):
        # Regs. 1.6655-7(f): a quick refund is treated as not made for the underpayment and its period,
        # so line 14 stays the gross 3,150 and the penalty is still 23.93 with a 500 refund on line 15.
        q = with_2220()
        q["page1"]["schedule_j_inputs"]["payment_lines"]["15"] = "500"
        q["page1"]["payments"] = "3700"  # line 33 = Schedule J line 23 = 3,150 - 500 + 1,050
        out = build(q)
        self.assertEqual((out["form_2220"]["38"], out["page1"]["34"]), (D("23.93"), D("23.93")))

    def test_whole_dollar_return_rounds_line_34(self):
        out = build(with_2220(whole=True))
        self.assertEqual(out["page1"]["34"], D("24.00"))
        self.assertEqual((out["form_2220"]["38"], out["form_2220"]["penalty"]), (D("24.00"), D("24.00")))

    def test_lines_2a_and_2b_tie_to_schedule_j(self):
        q = with_2220()
        q["form_2220"]["line_2a"] = "10"
        with self.assertRaisesRegex(ReturnError, "line 2a must equal Schedule J line 8"):
            build(q)
        q = with_2220()
        q["form_2220"]["line_2b"] = "5"
        with self.assertRaisesRegex(ReturnError, "lines 9c and 9d"):
            build(q)

    def test_payments_must_tie_to_schedule_j(self):
        q = with_2220()
        q["form_2220"]["payments"][3]["kind"] = "estimated"
        with self.assertRaisesRegex(ReturnError, "line 14 add up to 4200.00"):
            build(q)
        with self.assertRaisesRegex(ReturnError, "Schedule J payment lines"):
            build(with_2220(schedule_j_payments=False))
        q = with_2220()
        q["estimated_tax_penalty"] = "10"
        with self.assertRaisesRegex(ReturnError, "not both"):
            build(q)


class ScheduleJCreditLimits(unittest.TestCase):
    """i1120--2025 Schedule J line 5c (Form 3800 Part II line 38) inside the return set."""

    def test_general_business_credit_reduces_line_31(self):
        # Tax 4,200 = Form 3800 line 11; line 13 = 0 (under $25,000); line 16 = 4,200;
        # Part I line 6 = 1,000 -> line 17 = line 38 = 1,000 = 5c. Line 31 = 3,200;
        # payments 4,200 -> line 36 overpayment 1,000.
        q = tiny()
        q["page1"]["schedule_j_inputs"] = {"form_3800": {"part1_line6": "1000"}}
        out = build(q)
        self.assertEqual(out["schedule_j"]["5c"], D("1000.00"))
        self.assertEqual(out["schedule_j"]["form_3800"]["38"], D("1000.00"))
        self.assertEqual((out["page1"]["31"], out["page1"]["36"]), (D("3200.00"), D("1000.00")))

    def test_credit_detail_feeds_line_5c(self):
        # Same tax 4,200 = line 16. Part I line 1 = 3,000 (Part III line 1c) + line 4 = 2,000
        # (2020 carryforward) = 5,000; line 17 = 4,200: 2020 2,000 used, then 2,200 of the 2025
        # credit; 800 of it is unused. Line 31 = 0; payments 4,200 -> overpayment 4,200.
        q = tiny()
        q["page1"]["schedule_j_inputs"] = {"form_3800": {"credits": {
            "current": [{"line": "1c", "amount": "3000"}],
            "carryforwards": [{"origin_year": 2020, "amount": "2000"}]}}}
        out = build(q)
        use = out["schedule_j"]["form_3800"]["credit_use"]
        self.assertEqual((out["schedule_j"]["5c"], use["unused_2025_credit"], out["page1"]["31"]),
                         (D("4200.00"), D("800.00"), D("0.00")))
        self.assertEqual(use["used_by_origin"], {2020: D("2000.00"), 2025: D("2200.00")})


def amortization_row():
    """18,000 of startup costs over 180 months from 2025-07-01 (July-December = 6 months -> 600.00)."""
    return {"description": "Startup costs", "date_amortization_begins": "2025-07-01",
            "amortizable_amount": "18000.00", "code_section": "195", "period_months": 180,
            "percentage": None}


class Form4562AmortizationWiring(unittest.TestCase):
    """2025 Instructions for Form 4562 page 19 line 44: Part VI line 44 goes on Other deductions,
    Form 1120 page 1 line 26. The entered line 26 is the base without that amortization."""

    def test_line44_is_added_to_line26(self):
        # Base line 26 50,000 + 600 = 50,600; line 27 200,600; line 28 99,400; tax 20,874.00;
        # line 35 = 20,874 + 250 - 15,000 = 6,124. M-1: 79,000 + 20,400 = 99,400.
        # L end: cash 115,124 = tax payable 6,124 + stock 10,000 + retained earnings 99,000.
        q = small_variant("50000", "79000", "115124", "6124")
        q["schedule_m1"]["federal_income_tax_per_books"] = "20400"
        q["form4562_amortization"] = {"part_vi": {"current_year": [amortization_row()]}}
        r = build(q)
        self.assertEqual(q["page1"]["other_deductions"], "50000")  # the caller's input is not changed
        self.assertEqual(r["form4562_amortization"]["line44"], "600.00")
        p = r["page1"]
        self.assertEqual((p["26"], p["27"], p["28"], p["30"]), (D("50600"), D("200600"), D("99400"), D("99400")))
        self.assertEqual((r["schedule_j"]["1a"], p["31"], p["35"], p["36"]),
                         (D("20874.00"), D("20874.00"), D("6124.00"), D("0")))
        self.assertEqual(r["schedule_m1"]["10"], D("99400"))
        self.assertEqual(r["item_d"], D("115124"))

    def test_section_c_records_exceptions_without_changing_line26(self):
        q = small()
        q["form4562_amortization"] = {"section_c": {"answers": {
            "37": "No", "38": "No", "39": "No", "40": "Yes", "41": "No"}}}
        r = build(q)
        section = r["form4562_amortization"]
        self.assertEqual(section["line44"], "0.00")
        self.assertEqual(section["part_vi"], None)
        self.assertEqual(section["section_c"]["exceptions"], ["40"])
        self.assertTrue(section["section_c"]["skip_section_b_for_covered_vehicles"])
        self.assertEqual(r["page1"]["26"], D("50000"))
        self.assertEqual(r["page1"]["31"], D("21000"))

    def test_small_corporation_early_return_includes_the_wiring(self):
        # tiny(): line 26 31,500 + 600 = 32,100; line 28 20,000 - 600 = 19,400; tax 4,074.
        # Paid 4,200, so line 35 is 0 and line 36 overpayment is 4,200 - 4,074 = 126.
        q = without_schedules(tiny())
        q["form4562_amortization"] = {"part_vi": {"current_year": [amortization_row()]}}
        r = build(q)
        self.assertEqual(r["form4562_amortization"]["line44"], "600.00")
        self.assertEqual((r["page1"]["26"], r["page1"]["28"], r["page1"]["31"]), (D("32100"), D("19400"), D("4074")))
        self.assertEqual((r["page1"]["35"], r["page1"]["36"]), (D("0"), D("126")))
        self.assertIsNone(r["schedule_m1"])

    def test_no_amortization_input_leaves_the_key_empty(self):
        self.assertIsNone(build(small())["form4562_amortization"])

    def test_bad_rows_and_bad_base_are_refused(self):
        q = small()
        q["form4562_amortization"] = {"part_vi": {"current_year": [
            {"description": "Startup costs", "date_amortization_begins": "2025-07-01",
             "amortizable_amount": "18000.00", "code_section": "195", "period_months": 180,
             "percentage": "0.10"}]}}
        with self.assertRaisesRegex(ReturnError, "Form 4562"):
            build(q)
        q = small()
        q["page1"]["other_deductions"] = "abc"
        q["form4562_amortization"] = {"part_vi": {"current_year": [amortization_row()]}}
        with self.assertRaisesRegex(ReturnError, "line 26 other deductions"):
            build(q)
        q = small()
        q["page1"]["other_deductions"] = "-1"
        q["form4562_amortization"] = {"part_vi": {"current_year": [amortization_row()]}}
        with self.assertRaisesRegex(ReturnError, "line 26 other deductions is entered as a positive amount"):
            build(q)

    def test_tax_year_2024_refuses_the_2025_pinned_input(self):
        q = small()
        q["form4562_amortization"] = {"part_vi": {"current_year": [amortization_row()]}}
        with self.assertRaisesRegex(ReturnError, "Form 4562 Part VI/Section C amortization is not verified for tax year 2024"):
            build(q, tax_year=2024)
