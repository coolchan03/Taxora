"""2026 calculator results flowing into Form 1040 Schedule 1/2/3 and the capital path.

Every expected amount is hand-worked from the real 2026 calculator results and the
printed 2026 schedules; see the individual test comments.
"""
import unittest
from decimal import Decimal

from taxora import form1040_print_2026 as p26
from taxora.form1040_from_data import FromDataError, form1040_from_data
from taxora.form2441_dependent_care import credit as care_credit
from taxora.form461_2026 import excess_business_loss_2026
from taxora.form4684_section_b import casualty, part2
from taxora.form4952 import investment_interest
from taxora.form4972 import figure
from taxora.form5329 import part1, part3
from taxora.form5695_residential_energy import carryforward_2026
from taxora.form6252 import form6252
from taxora.form6781_section1256 import form6781
from taxora.form8396_mortgage_interest_credit import mortgage_interest_credit
from taxora.form8582 import form8582
from taxora.form8606_part3_roth import roth_distributions, traditional_ira
from taxora.form8801_prior_year_minimum_tax import credit as amt_credit
from taxora.form8824_part3 import part3 as p8824
from taxora.form8829_home_office import home_office
from taxora.form8839_adoption import adoption_credit
from taxora.form8859_dc_homebuyer import dc_homebuyer_credit
from taxora.form8880_savers_credit import savers_credit
from taxora.form8919_uncollected import uncollected_tax
from taxora.form8959 import form8959
from taxora.form4137_unreported_tips import unreported_tips
from taxora.farm_rental_4835 import farm_rental_4835
from taxora.schedule_b import schedule_b
from taxora.schedule_c import schedule_c
from taxora.schedule_e import schedule_e_part1
from taxora.schedule_f import compute_cash_method

ZERO = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "26", "30")}
PART3 = {"line18": "0", "line19": "0", "filing_form4952": False, "reviewed": True}
SCHEDULE_F_INCOME = {k: "0" for k in ("1a", "1b", "2", "3a", "3b", "4a", "4b", "5a", "5b", "5c",
                                       "6a", "6b", "6d", "7", "8")}
SCHEDULE_F_EXPENSES = {k: "0" for k in
                       tuple(map(str, range(10, 21))) + ("21a", "21b", "21c")
                       + tuple(map(str, range(22, 32))) + tuple(f"32{x}" for x in "abcdef")}


def one(wages="50000", withholding="0", **kw):
    data = dict(filing_status="single", itemized=False, tax_year=2026,
                lines=dict(ZERO, **{"1z": wages, "12e": "16100", "25d": withholding}))
    data.update(kw)
    return form1040_from_data(**data)


def schedule_f_2026(net=4300):
    income = dict(SCHEDULE_F_INCOME, **{"1a": "5000"})
    expenses = dict(SCHEDULE_F_EXPENSES, **{"10": "700"})
    r = compute_cash_method(income=income, expenses=expenses, tax_year=2026)
    assert r["lines"]["34"] == net
    return r


def schedule_c_with_home_office(home_office_amount="513"):
    return schedule_c(gross_receipts="50000", returns="0", other_income="0", cogs="0",
                      expenses={"8": "1000", "16b": "300", "16c": "600"}, line27a="0",
                      other_expenses=[("Dues", "100")], home_office=home_office_amount,
                      form8829=True, tax_year=2026)


class Schedule1Flows(unittest.TestCase):
    def test_schedule_e_4835_and_schedule_f(self):
        # Schedule E: rents 2,000 less 100 (13a) and 200 (13b) = 1,700.
        # Form 4835 line 32 = 5,000 - 700 = 4,300. Total Schedule 1 line 5 = 6,000.
        # Schedule F line 34 = 5,000 - 700 = 4,300 on Schedule 1 line 6.
        se = schedule_e_part1([{"name": "A", "rents": "2000", "expenses": {"13a": "100", "13b": "200"},
                                "line22": "0"}], tax_year=2026)
        r = one(schedule_e=se, form4835=farm_rental_4835(income={"1": "5000"},
                                                         expenses={"19b": "700"}, tax_year=2026),
                schedule_f=schedule_f_2026())
        s1, f = r["schedule1"], r["form1040"]
        self.assertEqual((s1["5"], s1["6"], s1["10"]), ("6000.00", "4300.00", "10300.00"))
        self.assertEqual((f["8"], f["11a"]), ("10300.00", "60300.00"))
        for key in ("schedule_e", "form4835", "schedule_f"):
            self.assertIn(key, r["trace"])
        p26._page_values("1040s1", p26._schedule1(r, f))

    def test_form461_schedule1_line_8p(self):
        r461 = excess_business_loss_2026(filing_status="single", reviewed=True, lines={"2": "-400000"})
        # 400,000 - 256,000 threshold = 144,000 excess on Schedule 1 line 8p.
        r = one(form461=r461)
        self.assertEqual((r["schedule1"]["8p"], r["schedule1"]["10"]), ("144000.00", "144000.00"))
        self.assertEqual(r["form1040"]["11a"], "194000.00")
        self.assertEqual(str(r["trace"]["form461"]["schedule1_line_8p"]), "144000.00")

    def test_form8582_limits_schedule_e_loss(self):
        se = schedule_e_part1([{"name": "A", "rents": "0", "expenses": {"13a": "15000", "13b": "0"},
                                "line22": "15000"}], tax_year=2026)
        r = one(schedule_e=se, form8582=form8582(
            filing_status="single", magi="120000", rental_income="0", rental_loss="-15000", rental_prior="0",
            other_income="0", other_loss="0", other_prior="0", tax_year=2026))
        self.assertEqual(r["schedule1"]["5"], "-15000.00")
        self.assertEqual(r["form1040"]["8"], "-15000.00")
        self.assertEqual(r["form1040"]["11a"], "35000.00")
        self.assertEqual(r["trace"]["form8582"]["line9"], "15000.00")

    def test_form8582_refuses_loss_over_allowed_amount(self):
        se = schedule_e_part1([{"name": "A", "rents": "0", "expenses": {"13a": "30000", "13b": "0"},
                                "line22": "30000"}], tax_year=2026)
        with self.assertRaisesRegex(FromDataError, "Form 8582 allows 15000.00"):
            one(schedule_e=se, form8582=form8582(
                filing_status="single", magi="120000", rental_income="0", rental_loss="-30000",
                rental_prior="0", other_income="0", other_loss="0", other_prior="0", tax_year=2026))


class Schedule2Flows(unittest.TestCase):
    def test_5329_4137_8919_8959_4972(self):
        f5329 = {**part1({"1": "1000", "2": "200"}), **part3(
            {"9": "3000", "10": "500", "11": "0", "12": "0", "15": "0", "ira_value": "10000"})}
        # Part I line 4 = 800 x 10% = 80 (2026 Schedule 2 line 5);
        # Part III line 17 = 2,500 x 6% = 150 (2026 Schedule 2 line 18).
        tips = unreported_tips([{"received": "10000", "reported": "0"}], social_security_wages="180000",
                               reviewed=True, tax_year=2026)          # lines 13 = 279 + 145 = 424 (16a)
        wages = uncollected_tax([{"reason_code": "G", "wages": "10000"}], other_ss_wages="184500",
                                reviewed=True, tax_year=2026)         # line 13 = 145 (16b)
        medicare = form8959("single", tax_year=2026, medicare_wages="150000", se_income="100000",
                            rrta_compensation="210000")               # 11 = 450; 17b = 90
        lump = figure(entire_balance=True, rolled_over=False, born_before_1936_qualifies=True,
                      used_before=False, reviewed=True, use_10_year=False, capital_gain="1000",
                      tax_year=2026)                                   # line 30 = 20% x 1,000 = 200 (Schedule 2 line 7)
        r = one(form5329=f5329, form4137=tips, form8919=wages, form8959=medicare, form4972=lump)
        s2, f = r["schedule2"], r["form1040"]
        expected = {"5": "80.00", "7": "200.00", "11": "450.00", "16a": "424.00", "16b": "145.00",
                    "17b": "90.00", "18": "150.00", "15": "730.00", "16c": "569.00", "20": "809.00",
                    "21": "1539.00"}
        for key, value in expected.items():
            self.assertEqual(s2[key], value, key)
        self.assertEqual((f["17"], f["23"]), ("0.00", "1539.00"))
        self.assertEqual(f["24"], "5362.00")                       # 50,000 tax 3,823 + Schedule 2 tax 1,539
        for key in ("form5329", "form4137", "form8919", "form8959", "form4972"):
            self.assertIn(key, r["trace"])
        self.assertIn("i1040gi", r["provisional_sources"])
        p26._page_values("1040s2", p26._schedule2(r, f))


class Schedule3Flows(unittest.TestCase):
    def test_2441_8880_5695_8801_8839_8396_8859(self):
        care = care_credit(expenses_by_person=["4000"], earned_income="50000", spouse_earned_income="0",
                           married_filing_jointly=False, agi="50000", qualifying_persons=1,
                           tax_liability_limit="9999", reviewed=True, tax_year=2026)   # line 11 = 1,050
        saver = savers_credit(filing_status="single", persons={"a": {"iras": "3000", "deferrals": "0",
                                                                     "eligible": True}},
                              line4={"a": "0"}, line8_agi="26000", form1040_line18="900",
                              schedule3_credits="0", reviewed=True, tax_year=2026)      # credit = 400
        energy = carryforward_2026(carryforward_from_2025="2500", limit_line2="1800", reviewed=True)  # 1,800
        amt = amt_credit(status_2024="single", line1="1000", line2="0", line3="0", line12="0", line14="0",
                         line16="1000", line19="0", line20="0", line22="1000", line23="0", reviewed=True,
                         tax_year=2026)                                                 # line 25 = 1,000
        adoption = adoption_credit([{"expenses": "20000"}], magi="0", line18_1040="3000", reviewed=True,
                                   tax_year=2026)                                       # line 18 = 3,000
        mortgage = mortgage_interest_credit(interest_paid="10000", credit_rate_percent="10",
                                            credit_limit_line8="500", carry_2023="0", carry_2024="0",
                                            carry_2025="50", reviewed=True, tax_year=2026)  # 6g = 500
        dc = dc_homebuyer_credit(carryforward_from_2025="500", tax_before_credits="300",
                                 other_credits_total="0", reviewed=True, tax_year=2026)    # 6h = 300
        r = one(wages="300000", form2441=care, form8880=saver, form5695=energy, form8801=amt,
                form8839=adoption, form8396=mortgage, form8859=dc)
        s3, f = r["schedule3"], r["form1040"]
        expected = {"2": "1050.00", "4": "400.00", "5a": "1800.00", "6b": "1000.00", "6c": "3000.00",
                    "6g": "500.00", "6h": "300.00", "7": "4800.00", "8": "8050.00"}
        for key, value in expected.items():
            self.assertEqual(s3[key], value, key)
        self.assertEqual(f["20"], "8050.00")
        for key in ("form2441", "form8880", "form5695", "form8801", "form8839", "form8396", "form8859"):
            self.assertIn(key, r["trace"])
        p26._page_values("1040s3", p26._schedule3(r, f))

    def test_form8941_stays_in_trace_with_note(self):
        from taxora.form8941_small_employer_health import credit as health_credit
        r8941 = health_credit(shop_yes=True, prior_credit_year=False, employees=2, total_hours="4000",
                              total_wages="40000", premiums_paid="10000", premiums_average="5000",
                              tax_exempt=False, reviewed=True, tax_year=2026)
        r = one(form8941=r8941)
        self.assertIn("form8941", r["trace"])
        self.assertEqual(r["schedule3"]["7"], "0.00")
        self.assertIn("Form 8941", p26.not_printed(r, r["form1040"]))
        self.assertTrue(any("Form 3800" in note for note in r["calculator_notes"]))


class CapitalAndOtherFlows(unittest.TestCase):
    def test_form4952_ties_to_schedule_a_line_9(self):
        f4952 = investment_interest(entries={"1": "100", "4a": "60"}, reviewed=True, tax_year=2026)
        self.assertEqual(f4952["8"], 60)
        schedule_a = {"tax_year": 2026, "itemize": True, "filing_status": "single",
                      "line_candidates": {"7": "0", "9": "60", "17": "60"}}
        r = form1040_from_data(filing_status="single", itemized=True, tax_year=2026,
                               lines=dict(ZERO, **{"1z": "50000", "25d": "0"}), schedule_a=schedule_a,
                               form4952=f4952)
        self.assertEqual(r["form1040"]["12e"], "60.00")
        self.assertIn("f1040sa", r["provisional_sources"])
        with self.assertRaisesRegex(FromDataError, "Schedule A line 9"):
            form1040_from_data(filing_status="single", itemized=True, tax_year=2026,
                               lines=dict(ZERO, **{"1z": "50000", "25d": "0"}),
                               schedule_a=dict(schedule_a, line_candidates={"7": "0", "9": "0", "17": "0"}),
                               form4952=f4952)
        with self.assertRaisesRegex(FromDataError, "investment interest flows to Schedule A line 9"):
            one(form4952=f4952)

    def test_form8606_sets_or_ties_line_4b(self):
        f8606 = traditional_ira(nondeductible_contributions="7000", prior_basis="3000", year_end_value="30000",
                                distributions="5000", converted="5000", reviewed=True, tax_year=2026)
        self.assertEqual(f8606["form_1040_line_4b"], 7500)
        r = one(form8606=f8606)
        self.assertEqual(r["form1040"]["4b"], "7500.00")
        self.assertEqual(r["form1040"]["11a"], "57500.00")
        self.assertTrue(r["trace"]["form8606_line4b_set"])
        tied = one(lines=dict(ZERO, **{"1z": "50000", "4b": "7500", "12e": "16100", "25d": "0"}),
                   form8606=f8606)
        self.assertEqual(tied["form1040"]["11a"], "57500.00")
        with self.assertRaisesRegex(FromDataError, "does not tie to Form 1040 line 4b"):
            one(lines=dict(ZERO, **{"1z": "50000", "4b": "1000", "12e": "16100", "25d": "0"}),
                form8606=f8606)
        roth = roth_distributions(line19="12000", homebuyer_expenses="0", prior_homebuyer_distributions="0",
                                  roth_contribution_basis="5000", conversion_basis="2000", qualified_disaster_25b="0",
                                  repayments_treated_as_rollovers="0", reviewed=True, tax_year=2026)
        self.assertEqual(Decimal(one(form8606=roth)["form1040"]["4b"]), Decimal(0))

    def test_schedule_b_ties_to_form_1040(self):
        sb = schedule_b(interest=[("Bank", "1500")], excludable="0", dividends=[("Fund", "200")], year=2026)
        r = one(lines=dict(ZERO, **{"1z": "50000", "2b": "1500", "3b": "200", "12e": "16100", "25d": "0"}),
                schedule_b=sb)
        self.assertEqual(r["trace"]["schedule_b"]["line4"], "1500.00")
        with self.assertRaisesRegex(FromDataError, "Schedule B line 4 does not tie"):
            one(schedule_b=sb)

    def test_form8829_ties_to_schedule_c_line_30(self):
        f8829 = home_office(area_business="200", area_total="2000", line8="50000", home_basis="250000",
                            land_value="50000", reviewed=True, tax_year=2026)
        sc = schedule_c_with_home_office("513")
        r = one(schedule_c=sc, form8829=f8829)
        self.assertEqual(r["schedule1"]["3"], "47487.00")       # 48,000 - 513
        self.assertEqual(str(r["trace"]["form8829"]["schedule_c_line30"]), "513.00")
        with self.assertRaisesRegex(FromDataError, "does not tie to Schedule C line 30"):
            one(schedule_c=schedule_c_with_home_office("0"), form8829=f8829)
        with self.assertRaisesRegex(FromDataError, "pass schedule_c"):
            one(form8829=f8829)

    def test_form6252_capital_and_business_routes(self):
        # Capital long-term: 12,000 -> Schedule D line 11; with part3 the gain flows to line 7a.
        lt = form6252(kind="capital_long", year_of_sale=True, line5="100000", line8="40000", line21="20000",
                      tax_year=2026)
        r = one(capital={"schedule_d": {"part3": PART3}}, form6252=lt)
        self.assertEqual((r["trace"]["schedule_d"]["lines"]["4"], r["trace"]["schedule_d"]["lines"]["11"]),
                         ("0.00", "12000.00"))
        self.assertEqual(r["form1040"]["7a"], "12000.00")
        self.assertNotIn("provisional_2026", r)
        # Capital short-term works without the both-gains statement.
        st = form6252(kind="capital_short", year_of_sale=True, line5="100000", line8="40000", line21="20000",
                      tax_year=2026)
        short = one(form6252=st)
        self.assertEqual(short["trace"]["schedule_d"]["lines"]["4"], "12000.00")
        self.assertEqual(short["form1040"]["7a"], "12000.00")
        # Business ordinary: 12,000 -> provisional 2026 Form 4797 line 18b -> Schedule 1 line 4.
        biz = form6252(kind="business_short_or_ordinary", year_of_sale=True, line5="100000", line8="40000",
                       line21="20000", tax_year=2026)
        r = one(form6252=biz)
        self.assertEqual((r["schedule1"]["4"], r["form1040"]["8"]), ("12000.00", "12000.00"))
        self.assertEqual(r["trace"]["form4797"]["lines"]["18b"], "12000.00")
        self.assertIn("f4797", r["provisional_sources"])
        self.assertTrue(r["provisional_2026"])

    def test_form4684_b_and_form8824_capital_path(self):
        one_casualty = casualty([{"reviewed": True, "held": "short", "kind": "business", "basis": "1000",
                                  "reimbursement": "0", "fmv_before": "1000", "fmv_after": "0"}])
        casualty_b = part2([one_casualty], tax_year=2026)
        r = one(form4684_b=casualty_b)
        # 2026 Form 4684 line 15 loss -1,000 -> provisional Form 4797 line 14 -> line 18b -1,000.
        self.assertEqual((r["schedule1"]["4"], r["form1040"]["8"], r["form1040"]["7a"]),
                         ("-1000.00", "-1000.00", "0.00"))
        self.assertEqual(r["trace"]["schedule_a_line17d"], "0.00")
        self.assertIn("f4797", r["provisional_sources"])
        # Form 8824 section 1231 like-kind gain 50 -> Form 4797 line 5 -> Schedule D line 11.
        exchange = p8824(basis_like_kind_given="100", fmv_like_kind_received="300", cash_received="50",
                         line22_character="1231", reviewed=True, tax_year=2026)
        x = one(capital={"schedule_d": {"part3": PART3}}, form8824=exchange)
        self.assertEqual(x["trace"]["form4797"]["lines"]["5"], "50.00")
        self.assertEqual(x["trace"]["schedule_d"]["lines"]["11"], "50.00")
        self.assertEqual(x["form1040"]["7a"], "50.00")
        self.assertIn("f4797", x["provisional_sources"])
        self.assertTrue(x["trace"]["form8824"][0]["unverified"].startswith("UNVERIFIED"))
        # A capital (not section 1231) line 22 gain routes to Schedule D line 11 by default and notes it.
        capital_exchange = p8824(basis_like_kind_given="100", fmv_like_kind_received="300", cash_received="50",
                                 line22_character="capital", reviewed=True, tax_year=2026)
        c = one(capital={"schedule_d": {"part3": PART3}}, form8824=capital_exchange)
        self.assertEqual(c["trace"]["schedule_d"]["lines"]["11"], "50.00")
        self.assertTrue(any("Schedule D line 11" in note for note in c["calculator_notes"]))

    def test_form6781_lines_8_and_9_go_to_schedule_d(self):
        f6781 = form6781(contracts=[{"gain": "1000"}], reviewed=True, tax_year=2026)
        r = one(capital={"schedule_d": {"part3": PART3}}, form6781=f6781)
        self.assertEqual((r["trace"]["schedule_d"]["lines"]["4"], r["trace"]["schedule_d"]["lines"]["11"]),
                         ("400.00", "600.00"))
        self.assertEqual(r["form1040"]["7a"], "1000.00")
        self.assertIn("Form 6781", p26.not_printed(r, r["form1040"]))

    def test_print_lists_unprinted_calculator_forms(self):
        r = one(form4137=unreported_tips([{"received": "10000", "reported": "0"}],
                                         social_security_wages="180000", reviewed=True, tax_year=2026),
                form2441=care_credit(expenses_by_person=["4000"], earned_income="50000",
                                     spouse_earned_income="0", married_filing_jointly=False, agi="50000",
                                     qualifying_persons=1, tax_liability_limit="9999", reviewed=True,
                                     tax_year=2026))
        missing = p26.not_printed(r, r["form1040"])
        for name in ("Form 4137", "Form 2441"):
            self.assertIn(name, missing)


class FlowsRefused(unittest.TestCase):
    def test_unknown_or_duplicate_calculator(self):
        tips = unreported_tips([{"received": "10000", "reported": "0"}], social_security_wages="180000",
                               reviewed=True, tax_year=2026)
        with self.assertRaisesRegex(FromDataError, "Unknown 2026 calculator"):
            one(calculators={"not_a_form": {}})
        with self.assertRaisesRegex(FromDataError, "once"):
            one(form4137=tips, calculators={"form4137": tips})

    def test_calculators_alias_works(self):
        r = one(calculators={"form4137": unreported_tips(
            [{"received": "10000", "reported": "0"}], social_security_wages="180000", reviewed=True,
            tax_year=2026)})
        self.assertEqual(r["schedule2"]["16a"], "424.00")

    def test_2024_and_2025_refuse_calculators(self):
        tips = unreported_tips([{"received": "10000", "reported": "0"}], social_security_wages="180000",
                               reviewed=True, tax_year=2026)
        for year in (2024, 2025):
            expected = ("Only schedule_e and schedule_f" if year == 2024
                        else "only be used with tax_year=2026")
            with self.assertRaisesRegex(FromDataError, expected):
                form1040_from_data(filing_status="single", itemized=False, tax_year=year,
                                   lines=dict(ZERO, **{"1z": "50000", "12e": "14600", "25d": "0"}),
                                   form4137=tips)
        with self.assertRaisesRegex(FromDataError, "only be used with tax_year=2026"):
            form1040_from_data(filing_status="single", itemized=False, tax_year=2025,
                               lines=dict(ZERO, **{"1z": "50000", "12e": "14600", "25d": "0"}),
                               calculators={})

    def test_wrong_year_results_refused(self):
        old2441 = care_credit(expenses_by_person=["4000"], earned_income="50000", spouse_earned_income="0",
                              married_filing_jointly=False, agi="50000", qualifying_persons=1,
                              tax_liability_limit="9999", reviewed=True, tax_year=2025)
        with self.assertRaisesRegex(FromDataError, "Form 2441 must be a 2026 result"):
            one(form2441=old2441)
        old6252 = form6252(kind="business_long", year_of_sale=True, line5="100000", line8="40000",
                           line21="20000", tax_year=2025)
        with self.assertRaisesRegex(FromDataError, "2026"):
            one(form6252=old6252)
        old8959 = form8959("single", tax_year=2025, medicare_wages="300000")
        with self.assertRaisesRegex(FromDataError, "Form 8959 must be a 2026 result"):
            one(form8959=old8959)
        old_8824 = p8824(basis_like_kind_given="100", fmv_like_kind_received="300", cash_received="50",
                         line22_character="1231", reviewed=True, tax_year=2025)
        with self.assertRaisesRegex(FromDataError, "2026"):
            one(form8824=old_8824)

    def test_manual_schedule_leaf_conflict_refused(self):
        tips = unreported_tips([{"received": "10000", "reported": "0"}], social_security_wages="180000",
                               reviewed=True, tax_year=2026)
        with self.assertRaisesRegex(FromDataError, "Schedule 2 line 16a comes from form4137"):
            one(form4137=tips, schedule2={"16a": "10"})
        se = schedule_e_part1([{"name": "A", "rents": "100", "expenses": {}, "line22": "0"}], tax_year=2026)
        with self.assertRaisesRegex(FromDataError, "Schedule 1 line 5 comes from schedule_e"):
            one(schedule_e=se, schedule1={"part1": {"5": "100"}})

    def test_form6252_raw_dict_still_refused(self):
        with self.assertRaisesRegex(FromDataError, "form6252 for 2026 are not built"):
            one(capital={"schedule_d": {}, "form6252": [{"sale_price": "1000"}]})


if __name__ == "__main__":
    unittest.main()
