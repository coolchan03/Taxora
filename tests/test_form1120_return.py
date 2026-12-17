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
            "schedule_l": sched_l, "schedule_m1": None, "schedule_m2": m2}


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
        self.assertTrue(any("Schedule M-3" in item for item in self.r["open_items"]))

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
