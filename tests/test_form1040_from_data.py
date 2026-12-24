"""Form 1040 (2025) built from entered data, hand-checked end to end. Synthetic figures only.

Return A (married filing jointly): wages $120,000, interest $500, dividends $3,000 ($2,000
qualified), a Schedule C profit of $10,000 with $1,412.96 self-employment tax, an installment sale of
land, an HSA, one college student and two children under 17.
- Form 6252: selling price $100,000, basis $60,000, $20,000 received in 2025. Gross profit $40,000,
  contract price $100,000, gross profit percentage 0.4000, installment sale income $8,000 to
  Schedule D line 11. A $1,000 short-term K-1 loss on line 5: lines 7 -$1,000, 15 $8,000, 16 $7,000;
  both gains, lines 18 and 19 zero; Form 1040 line 7a $7,000; net capital gain $7,000.
- Form 8889: family coverage all year, $6,000 contributed, $1,000 spent on medical care: line 13
  $6,000 to Schedule 1 line 13; no additional tax.
- Schedule 1: line 3 $10,000 (line 10); line 15 $706.48 and line 13 $6,000 (line 26 $6,706.48).
  Line 9 = 120,000 + 500 + 3,000 + 7,000 + 10,000 = 140,500; AGI 133,793.52.
- Form 8995: QBI 10,000 - 706.48 = 9,293.52; line 5 = 20% = 1,858.70 (cents dropped); line 11 =
  133,793.52 - 31,500 = 102,293.52; line 12 = 2,000 + 7,000; line 14 = 18,658.70; line 15 1,858.70.
- Line 15 = 133,793.52 - 31,500 - 1,858.70 = 100,434.82. QDCGT worksheet: line 5 91,434.82; line 9
  (0%) 5,265.18; line 17 3,734.82 at 15% = 560.22; line 22 Tax Table at $91,400-91,450 MFJ = 10,494;
  line 23 11,054.22; line 24 Tax Computation Worksheet 100,434.82 x 22% - 10,172 = 11,923.66; line 16
  = 11,054.22.
- Form 6251: line 4 = 100,434.82 + 31,500 = 131,934.82, under the $137,000 exemption: no AMT.
- Form 8863: $4,000 of expenses: AOC 2,000 + 25% x 2,000 = 2,500; MAGI under $160,000 so no
  reduction; refundable 40% = 1,000 (line 29); nonrefundable 1,500 (Schedule 3 line 3).
- Schedule 8812: 2 x 2,200 = 4,400; no phase-out; Credit Limit Worksheet A 11,054.22 - 1,500 =
  9,554.22; line 14 = 4,400 (line 19); line 16a zero, no ACTC.
- Line 22 = 11,054.22 - 5,900 = 5,154.22; line 24 = + 1,412.96 = 6,567.18; payments 11,000 + 1,000;
  overpaid 5,432.82.

Return B (head of household): wages $25,000, one child age 10. Line 15 = 25,000 - 23,625 = 1,375; Tax
Table $1,375-1,400 = 139; Schedule 8812 line 14 = 139, line 16a 2,061, 16b 1,700, earned income
25,000 - 2,500 at 15% = 3,375, ACTC 1,700; EIC Table $25,000-25,050, one child, HOH column = 4,060.
Refund = 1,000 + 4,060 + 1,700 = 6,760.

Return C (single): wages $200,000, $20,000 qualified dividends, $150,000 incentive stock option
adjustment. Line 15 = 204,250. QDCGT: line 22 = 184,250 x 24% - 7,153 = 37,067; line 18 = 3,000; line
16 = 40,067. Form 6251: line 4 = 204,250 + 15,750 + 150,000 = 370,000; exemption 88,100; line 6
281,900. Part III: line 13 = 20,000 (QDCGT line 4), line 17 261,900 x 28% - 4,782 = 68,550, lines 20
and 27 = 184,250 (QDCGT line 5), line 23 0, line 30 20,000 at 15% = 3,000, line 38 71,550, line 39
74,150, line 7 = 71,550. AMT = 71,550 - 40,067 = 31,483 (Schedule 2 line 2, Form 1040 line 17).
Line 24 = 71,550; withheld 60,000; owed 11,550.

Sources: 2025 Forms 1040, 6252, 8889, 8995, 6251, 8863 and Schedule 8812 and their instructions
(irs.gov/pub/irs-prior, files listed in each module's header), Rev. Proc. 2024-40 as amended by
P.L. 119-21 for the standard deductions ($31,500 MFJ, $23,625 HOH, $15,750 single).
"""
import unittest
from decimal import Decimal

from taxora.form1040_from_data import FromDataError, form1040_from_data
from taxora.form8995a import form8995a

ZERO = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "26", "30")}
FILER = {"birth_date": "1990-06-01", "valid_ssn_by_due_date": True, "nonresident_alien_part_of_2025": False,
         "files_form_2555": False, "main_home_in_us_over_half_2025": True,
         "could_be_qualifying_child_of_another": False, "can_be_claimed_as_dependent": False}
CHILD = {"age_at_year_end": 10, "qualifying_child": True, "us_citizen_national_or_resident": True,
         "tin": "valid_ssn"}
STUDENT = {"credit": "aoc", "expenses": "4000",
           "answers": {"line23_aoc_claimed_4_prior_years": False, "line24_half_time_degree_program": True,
                       "line25_completed_first_4_years": False, "line26_drug_felony": False}}


def return_a(**changes):
    data = dict(
        filing_status="mfj", itemized=False,
        lines=dict(ZERO, **{"1z": "120000", "2b": "500", "3a": "2000", "3b": "3000", "12e": "31500",
                            "25d": "11000"}),
        schedule1={"part1": {"3": "10000"}, "options": {"se_line13": "706.48"}},
        schedule2={"4": "1412.96"},
        capital={"form6252": [{"kind": "capital_long", "year_of_sale": True, "line5": "100000",
                               "line8": "60000", "line21": "20000"}],
                 "schedule_d": {"line5": "-1000"}},
        hsa=[{"months": ["family"] * 12, "married": True, "line2": "6000", "line14a": "1000", "line15": "1000"}],
        qbi={"trades": [{"qbi": "9293.52", "w2": "0", "ubia": "0", "sstb": False}]},
        education={"students": [STUDENT]},
        child_credits={"filer_tins": ["valid_ssn", "valid_ssn"], "dependents": [CHILD, dict(CHILD, age_at_year_end=4)],
                       "business_profit": "10000"})
    data.update(changes)
    return form1040_from_data(**data)


class ReturnA(unittest.TestCase):
    def test_lines(self):
        r = return_a()
        f = r["form1040"]
        expected = {"7a": "7000.00", "8": "10000.00", "9": "140500.00", "10": "6706.48", "11a": "133793.52",
                    "13a": "1858.70", "14": "33358.70", "15": "100434.82", "16": "11054.22", "17": "0.00",
                    "18": "11054.22", "19": "4400.00", "20": "1500.00", "21": "5900.00", "22": "5154.22",
                    "23": "1412.96", "24": "6567.18", "27a": "0.00", "28": "0.00", "29": "1000.00",
                    "32": "1000.00", "33": "12000.00", "34": "5432.82", "37": "0.00"}
        self.assertEqual({k: f[k] for k in expected}, expected)

    def test_feeding_forms(self):
        t = return_a()["trace"]
        self.assertEqual(t["form6252"][0]["lines"]["19"], "0.4000")
        self.assertEqual(t["form6252"][0]["route"]["schedule_d_line11"], "8000.00")
        sd = t["schedule_d"]["lines"]
        self.assertEqual((sd["7"], sd["15"], sd["16"], sd["18"], sd["19"]),
                         ("-1000.00", "8000.00", "7000.00", "0.00", "0.00"))
        self.assertEqual(t["form8889"][0]["schedule1"], {"8f": "0.00", "13": "6000.00"})
        self.assertEqual((t["qbi"]["form"], t["qbi"]["deduction"]), ("8995", "1858.70"))
        q = t["qdcgt"]["line_candidates"]
        self.assertEqual((q["9"], q["18"], q["22"], q["24"]), ("5265.18", "560.22", "10494.00", "11923.66"))
        self.assertEqual((t["form6251"]["line4"], t["form6251"]["line11"]), ("131934.82", "0.00"))
        self.assertEqual(t["form8863"]["line_candidates"], {"1040.29": "1000.00", "schedule3.3": "1500.00"})
        s = t["schedule8812"]
        self.assertEqual((s["lines"]["4"], s["lines"]["13"], s["lines"]["14"]), (2, "9554.22", "4400.00"))

    def test_overrides_replace_and_are_reported(self):
        r = return_a(overrides={"16": "11000"})
        self.assertEqual(r["form1040"]["16"], "11000.00")
        self.assertEqual(r["overrides"], {"16": {"figured": "11054.22", "entered": "11000.00"}})
        # Credits that use line 18 follow the entered tax.
        self.assertEqual(r["trace"]["schedule8812"]["lines"]["13"], "9500.00")

    def test_schedule_c_and_schedule_se_replace_the_hand_entered_schedule_lines(self):
        from taxora.schedule_c import schedule_c
        from taxora.schedule_se import schedule_se
        sc = schedule_c(gross_receipts="10700.00", returns="0.00", other_income="0.00", cogs="0.00",
                        expenses={"8": "500.00", "18": "200.00"}, line27a="0.00", other_expenses=[],
                        home_office="0.00")
        self.assertEqual(sc["line31"], "10000.00")
        se = schedule_se(line_1a="0", line_1b="0", line_2=sc["line31"], line_5a="0", line_8a="0",
                         line_8b="0", line_8c="0", optional_method=False)
        self.assertEqual((se["lines"]["12"], se["lines"]["13"]), ("1412.96", "706.48"))
        r = return_a(schedule1=None, schedule2=None, schedule_c=sc, schedule_se=se)
        hand = return_a()
        self.assertEqual(r["form1040"], hand["form1040"])
        self.assertEqual(r["schedule1"], hand["schedule1"])
        self.assertEqual(r["schedule2"], hand["schedule2"])
        self.assertEqual(r["trace"]["schedule_c"]["line31"], "10000.00")
        self.assertEqual(r["trace"]["schedule_se"]["lines"]["12"], "1412.96")

    def test_refusals(self):
        with self.assertRaises(FromDataError):         # line 7a comes from Schedule D
            return_a(lines=dict(ZERO, **{"1z": "120000", "12e": "31500", "25d": "0", "7a": "7000"}))
        with self.assertRaises(FromDataError):         # Schedule 2 line 17c comes from Form 8889
            return_a(schedule2={"17c": "10"})
        with self.assertRaises(FromDataError):         # Schedule 3 line 3 comes from Form 8863
            return_a(schedule3={"3": "10"})
        with self.assertRaises(FromDataError):         # itemizing needs Schedule A line 7
            return_a(itemized=True)
        with self.assertRaises(FromDataError):         # line 13a is figured; enter it only as an override
            return_a(lines=dict(ZERO, **{"1z": "120000", "12e": "31500", "25d": "0", "13a": "5"}))


class ReturnB(unittest.TestCase):
    def test_eic_and_actc(self):
        kid = {"relationship": "son", "birth_date": "2015-05-01", "days_lived_with_you_in_us": 365,
               "valid_ssn": True}
        r = form1040_from_data(
            filing_status="hoh", itemized=False,
            lines=dict(ZERO, **{"1z": "25000", "12e": "23625", "25d": "1000"}),
            eic={"filer": FILER, "children": [kid], "earned_income": "25000", "investment_income": "0",
                 "no_disallowance_requiring_8862": True},
            child_credits={"filer_tins": ["valid_ssn"], "dependents": [CHILD]})
        f = r["form1040"]
        expected = {"11a": "25000.00", "15": "1375.00", "16": "139.00", "19": "139.00", "22": "0.00",
                    "27a": "4060.00", "28": "1700.00", "32": "5760.00", "33": "6760.00", "34": "6760.00"}
        self.assertEqual({k: f[k] for k in expected}, expected)
        s = r["trace"]["schedule8812"]["lines"]
        self.assertEqual((s["16a"], s["16b"], s["20"], s["27"]), ("2061.00", "1700.00", "3375.00", "1700.00"))


class ReturnC(unittest.TestCase):
    def test_amt_part3_from_the_regular_tax_worksheet(self):
        r = form1040_from_data(
            filing_status="single", itemized=False,
            lines=dict(ZERO, **{"1z": "200000", "3a": "20000", "3b": "20000", "12e": "15750", "25d": "60000"}),
            amt={"other_adjustments": {"2i": "150000"}})
        a = r["trace"]["form6251"]
        self.assertEqual((a["line4"], a["line5"], a["line6"], a["line7"], a["line11"]),
                         ("370000.00", "88100.00", "281900.00", "71550.00", "31483.00"))
        p = a["part3"]["lines"]
        self.assertEqual((p["13"], p["18"], p["20"], p["27"], p["31"], p["38"], p["39"]),
                         ("20000.00", "68550.00", "184250.00", "184250.00", "3000.00", "71550.00", "74150.00"))
        f = r["form1040"]
        expected = {"15": "204250.00", "16": "40067.00", "17": "31483.00", "18": "71550.00", "24": "71550.00",
                    "33": "60000.00", "37": "11550.00"}
        self.assertEqual({k: f[k] for k in expected}, expected)


class ScheduleDTaxWorksheetIntoAmt(unittest.TestCase):
    def test_zero_taxable_income_still_sets_part3(self):
        # Long-term gain $5,000 with $1,000 unrecaptured section 1250 gain; no wages. Line 15 is zero,
        # so no worksheet is completed for line 16, but Form 6251 Part III takes Schedule D Tax
        # Worksheet lines 10 and 13 (5,000 and 5,000 - 1,000 = 4,000), line 14 = 1,000 and lines 20
        # and 27 = line 15 = 0. AMTI = 5,000 - 15,750 + 15,750 + 400,000 = 405,000 - 88,100 = 316,900.
        r = form1040_from_data(
            filing_status="single", itemized=False,
            lines=dict(ZERO, **{"1z": "0", "12e": "15750", "25d": "0"}),
            capital={"line11_other": "5000", "schedule_d": {"section_1250": {"reported_other": "1000"}}},
            amt={"other_adjustments": {"2i": "400000"}})
        p = r["trace"]["form6251"]["part3"]["lines"]
        self.assertEqual((r["form1040"]["15"], r["form1040"]["16"]), ("0.00", "0.00"))
        self.assertEqual((p["12"], p["13"], p["14"], p["15"], p["20"], p["27"]),
                         ("316900.00", "4000.00", "1000.00", "5000.00", "0.00", "0.00"))


class Routing(unittest.TestCase):
    def test_qss_uses_the_single_qbi_threshold(self):
        # 2025 Form 8995 line 11: $394,600 MFJ only; QSS uses $197,300. Before QBI = 300,000 - 31,500.
        trade = {"qbi": "300000", "w2": "100000", "ubia": "0", "sstb": False}
        r = return_a(filing_status="qss", lines=dict(ZERO, **{"1z": "300000", "12e": "31500", "25d": "0"}),
                     schedule1=None, schedule2=None, capital=None, hsa=(), qbi={"trades": [trade]},
                     education=None, child_credits=None)
        direct = form8995a(trades=[trade], taxable_income="268500.00", filing_status="qss", reit_ptp="0",
                           reit_ptp_carryforward=0, net_capital_gain_and_qualified_dividends=0, dpad="0",
                           qbi_loss_carryforward="0")
        self.assertEqual(r["trace"]["qbi"]["form"], "8995-A")
        self.assertEqual(r["trace"]["qbi"]["lines"]["39"], direct["lines"]["39"])

    def test_above_threshold_uses_form_8995a(self):
        trade = {"qbi": "300000", "w2": "100000", "ubia": "0", "sstb": False}
        r = form1040_from_data(
            filing_status="single", itemized=False,
            lines=dict(ZERO, **{"1z": "0", "12e": "15750", "25d": "0"}),
            schedule1={"part1": {"3": "300000"}}, qbi={"trades": [trade]})
        direct = form8995a(trades=[trade], taxable_income="284250.00", filing_status="single", reit_ptp="0",
                           reit_ptp_carryforward="0.00", net_capital_gain_and_qualified_dividends="0.00",
                           dpad="0")
        self.assertEqual(r["trace"]["qbi"]["form"], "8995-A")
        self.assertEqual(r["form1040"]["13a"], direct["lines"]["39"])

    def test_no_capital_data_takes_distributions_on_7a(self):
        r = form1040_from_data(filing_status="single", itemized=False,
                               lines=dict(ZERO, **{"1z": "50000", "7a": "1000", "12e": "15750", "25d": "0"}))
        self.assertEqual(r["trace"]["line16_method"], "qualified_dividends_capital_gain_tax_worksheet")
        with self.assertRaises(FromDataError):
            form1040_from_data(filing_status="single", itemized=False,
                               lines=dict(ZERO, **{"1z": "50000", "7a": "-1000", "12e": "15750", "25d": "0"}))


class CapitalLeavesAndScheduleA(unittest.TestCase):
    def _casualty(self):
        from taxora.form4684_section_b import casualty, part2
        loss = casualty([dict(basis="2000", totally_destroyed=True, held="short", kind="income_producing",
                              reimbursement="0", fmv_before="0", fmv_after="0", reviewed=True)])
        return part2([loss])

    def _schedule_a(self, casualty_b, with_casualty=True):
        from test_individual_schedule_a import calculate, expense, fixture, pins
        a, p = fixture("100000", expenses=[expense("state_income", "5000")])
        return calculate(a, p, pins(a, p), casualty_loss=casualty_b if with_casualty else None)

    def test_8824_4684_and_schedule_a_line16_feed_form1040(self):
        from taxora.form8824_part3 import part3
        ex = part3(section_1245_recapture="35000", basis_like_kind_given="100000", fmv_like_kind_received="250000",
                   cash_received="40000", liabilities_assumed_by_other="80000", liabilities_assumed_by_you="150000",
                   fmv_non_1245_like_kind_received="250000", line22_character="1231", reviewed=True)
        b = self._casualty()
        sched = self._schedule_a(b)
        self.assertEqual((sched["line_candidates"]["16"], sched["line_candidates"]["17"]), ("2000.00", "7000.00"))
        r = form1040_from_data(
            filing_status="single", itemized=True, schedule_a=sched,
            lines=dict(ZERO, **{"1z": "100000", "25d": "10000"}),
            capital={"form8824": [ex], "form4684_b": b, "schedule_d": {}})
        f = r["form1040"]
        self.assertEqual((f["7a"], f["8"], f["9"], f["11a"], f["12e"]),
                         ("5000.00", "35000.00", "140000.00", "140000.00", "7000.00"))
        self.assertEqual(r["schedule_a_line16"], "2000.00")
        t = r["trace"]
        self.assertEqual(t["schedule_a_line16"], "2000.00")
        self.assertEqual(t["form4684_b"]["to_schedule_a_line_16"].__str__(), "2000.00")
        self.assertEqual(t["form8824"][0]["to_form_4797_line_16"], "35000.00")
        self.assertEqual(t["schedule_a"]["line_candidates"]["16"], "2000.00")
        # Line 12e may also be entered if it agrees to the cent.
        r2 = form1040_from_data(
            filing_status="single", itemized=True, schedule_a=sched,
            lines=dict(ZERO, **{"1z": "100000", "12e": "7000", "25d": "10000"}),
            capital={"form8824": [ex], "form4684_b": b, "schedule_d": {}})
        self.assertEqual(r2["form1040"]["12e"], "7000.00")

    def test_schedule_a_and_line16_mismatches_are_refused(self):
        from taxora.form8824_part3 import part3
        b = self._casualty()
        sched = self._schedule_a(b)
        base = dict(filing_status="single", itemized=True, schedule_a=sched,
                    lines=dict(ZERO, **{"1z": "100000", "25d": "10000"}), capital={"form4684_b": b, "schedule_d": {}})
        with self.assertRaises(FromDataError):                      # 12e disagrees with Schedule A line 17
            form1040_from_data(**dict(base, lines=dict(ZERO, **{"1z": "100000", "12e": "1", "25d": "10000"})))
        with self.assertRaises(FromDataError):                      # schedule_a without itemizing
            form1040_from_data(**dict(base, itemized=False, schedule_a_line7="0"))
        with self.assertRaises(FromDataError):                      # both line 7 sources
            form1040_from_data(**dict(base, schedule_a_line7="5000"))
        no_casualty = self._schedule_a(b, with_casualty=False)
        with self.assertRaises(FromDataError):                      # Schedule A line 16 not wired to 4684
            form1040_from_data(**dict(base, schedule_a=no_casualty))
        ex = part3(basis_like_kind_given="1", fmv_like_kind_received="2", line22_character="capital", reviewed=True)
        with self.assertRaises(ValueError):                         # capital 8824 gain needs manual routing
            form1040_from_data(**dict(base, schedule_a=self._schedule_a(b), capital={"form8824": [ex], "schedule_d": {}}))


if __name__ == "__main__":
    unittest.main()


class ScheduleRAndItemizedAmt(unittest.TestCase):
    """Single filer, 70, taxable pension 12,000, itemized deductions of 1,000 (state and local
    taxes on Schedule A line 7). Line 15 11,000; Tax Table $11,000-11,050 single = 1,103.
    Form 6251 line 4 = 11,000 + the 1,000 taxes added back = 12,000, under the exemption: no AMT.
    Schedule R box 1: 5,000 - (12,000 - 7,500) / 2 = 2,750; 15% = 412.50; the Credit Limit
    Worksheet allows 1,103. Schedule 3 line 6d 412.50; line 22 = 1,103 - 412.50 = 690.50."""

    def run_return(self, **extra):
        return form1040_from_data(filing_status="single", itemized=True, schedule_a_line7="1000",
                                  lines=dict(ZERO, **{"1z": "0", "5b": "12000", "12e": "1000",
                                                      "25d": "0"}), **extra)

    def test_itemized_salt_addback_is_in_dollars(self):
        r = self.run_return()
        self.assertEqual(r["trace"]["form6251"]["line4"], "12000.00")
        self.assertEqual((r["form1040"]["16"], r["form1040"]["17"]), ("1103.00", "0.00"))

    def test_schedule_r_feeds_schedule_3_line_6d(self):
        r = self.run_return(elderly_disabled={"box": 1, "nontaxable_social_security": "0",
                                              "other_nontaxable_pensions": "0"})
        self.assertEqual(r["schedule3"]["6d"], "412.50")
        self.assertEqual((r["form1040"]["20"], r["form1040"]["22"]), ("412.50", "690.50"))
        with self.assertRaises(FromDataError):
            self.run_return(schedule3={"6d": "1"}, elderly_disabled={
                "box": 1, "nontaxable_social_security": "0", "other_nontaxable_pensions": "0"})


class ScheduleHIntoScheduleTwo(unittest.TestCase):
    def test_household_taxes_reach_line_23(self):
        # The nanny case from tests/test_schedule_h_2025.py: Schedule H line 26 4,632 goes to
        # Schedule 2 line 9 and so to Form 1040 line 23.
        base = dict(filing_status="single", itemized=False,
                    lines=dict(ZERO, **{"1z": "100000", "12e": "15750", "25d": "0"}))
        plain = form1040_from_data(**base)
        r = form1040_from_data(household={
            "employees": [{"name": "Nanny", "cash_wages": "30000", "fica_exempt": False,
                           "futa_exempt": False}],
            "quarter_1000_test": True,
            "futa": {"section": "A", "state": "TX", "contributions": "100"}}, **base)
        self.assertEqual(r["schedule2"]["9"], "4632.00")
        self.assertEqual(r["form1040"]["23"], "4632.00")
        self.assertEqual(float(r["form1040"]["24"]) - float(plain["form1040"]["24"]), 4632.0)
        with self.assertRaises(FromDataError):
            form1040_from_data(schedule2={"9": "1"}, household={
                "employees": [], "quarter_1000_test": False}, **base)


class ChildAndLumpSumForms(unittest.TestCase):
    """Forms 8814, 8615 and 4972 wired into line 16 (2025)."""

    def parent(self, **extra):
        lines = dict(ZERO, **{"1z": "60000", "12e": "15750", "25d": "0"})
        lines.update(extra.pop("lines", {}))
        return form1040_from_data(filing_status="single", itemized=False, lines=lines, **extra)

    def test_form_8814_matches_entering_its_lines_by_hand(self):
        # i8814 2025 example (Fred): dividends 2,190 (qualified), capital gain distributions 610:
        # line 9 78.21 (to lines 3a and 3b), line 10 21.79 (to line 7a), line 12 0, line 15 135.
        r = self.parent(child_income={"taxable_interest": "0", "ordinary_dividends": "2190",
                                      "qualified_dividends": "2190",
                                      "capital_gain_distributions": "610", "reviewed": True})
        by_hand = self.parent(lines={"3a": "78.21", "3b": "78.21", "7a": "21.79"})
        f, h = r["form1040"], by_hand["form1040"]
        self.assertEqual((f["3a"], f["3b"], f["7a"], f["11a"]), (h["3a"], h["3b"], h["7a"], h["11a"]))
        self.assertEqual(float(f["16"]) - float(h["16"]), 135.0)

    def test_form_8814_for_two_children(self):
        # Line C: Fred plus a child with 3,000 of interest (line 12 300, line 15 135): line 16 adds 270,
        # Schedule 1 line 8z holds 300, lines 3a/3b and 7a as for Fred alone.
        fred = {"taxable_interest": "0", "ordinary_dividends": "2190", "qualified_dividends": "2190",
                "capital_gain_distributions": "610", "reviewed": True}
        r = self.parent(child_income=[fred, {"taxable_interest": "3000", "reviewed": True}])
        by_hand = self.parent(lines={"3a": "78.21", "3b": "78.21", "7a": "21.79"},
                              schedule1={"part1": {"8z": "300"}})
        f, h = r["form1040"], by_hand["form1040"]
        self.assertEqual((f["3a"], f["7a"], f["8"], f["11a"]), (h["3a"], h["7a"], h["8"], h["11a"]))
        self.assertEqual(float(f["16"]) - float(h["16"]), 270.0)

    def test_form_8615_sets_the_childs_tax(self):
        # Child, single, 10,000 of interest, 12e 1,350: line 15 8,650. Form 8615: line 5 7,300;
        # parents (joint) 100,000 taxable with 11,828 tax; tax on 107,300 = 13,434; line 13
        # 1,606; tax on 1,350 = 136; line 16 1,742, more than 868 on 8,650: line 18 1,742.
        r = form1040_from_data(filing_status="single", itemized=False,
                               lines=dict(ZERO, **{"1z": "0", "2b": "10000", "12e": "1350",
                                                   "25d": "0"}),
                               kiddie_tax={"unearned_income": "10000",
                                           "parent_taxable_income": "100000",
                                           "parent_tax_line10": "11828", "parent_status": "mfj",
                                           "reviewed": True})
        self.assertEqual(r["form1040"]["16"], "1742.00")
        self.assertEqual(r["trace"]["line16_method"], "form_8615")

    def test_form_8615_schedule_d_tax_worksheet_route(self):
        # Child: 20,000 of capital gain distributions (line 7a), 12e 1,350: line 15 18,650. Parents (joint): 150,000
        # taxable, 10,000 net capital gain with 3,000 unrecaptured section 1250 gain, tax 22,828. Line 9 by the
        # Schedule D Tax Worksheet = 24,933 (tests/test_form8615_kiddie_tax.py), line 18 = 2,105.
        r = form1040_from_data(filing_status="single", itemized=False,
                               lines=dict(ZERO, **{"1z": "0", "7a": "20000", "12e": "1350", "25d": "0"}),
                               kiddie_tax={"unearned_income": "20000", "parent_taxable_income": "150000",
                                           "parent_tax_line10": "22828", "parent_status": "mfj",
                                           "parent_net_capital_gain": "10000", "sdtw": {"parent_1250": "3000"},
                                           "reviewed": True})
        self.assertEqual((r["form1040"]["16"], r["trace"]["form8615"]["line9_box"]),
                         ("2105.00", "Schedule D Tax Worksheet"))

    def test_form_4972_adds_to_line_16(self):
        plain = self.parent()
        r = self.parent(lump_sum={"entire_balance": True, "rolled_over": False,
                                  "born_before_1936_qualifies": True, "used_before": False,
                                  "use_10_year": True, "reviewed": True, "ordinary": "30000",
                                  "capital_gain": "1000"})
        # tests/test_form4972.py: this distribution's line 30 is 2,721.
        self.assertEqual(float(r["form1040"]["16"]) - float(plain["form1040"]["16"]), 2721.0)


class Form4952Election(unittest.TestCase):
    """A Form 4952 line 4g election treats that much of the qualified dividends as investment
    income taxed at ordinary rates: line 16 goes through the Schedule D Tax Worksheet, whose
    line 6 is qualified dividends less (4g - 4e)."""

    def run_return(self, **extra):
        return form1040_from_data(filing_status="single", itemized=False,
                                  lines=dict(ZERO, **{"1z": "100000", "3a": "10000", "3b": "10000",
                                                      "12e": "15750", "25d": "0"}), **extra)

    def test_election(self):
        from taxora.form4952 import investment_interest
        from taxora.individual_regular_tax import ordinary_tax, preferential_tax
        line15 = 9425000  # 110,000 - 15,750, in cents
        full = investment_interest(entries={"1": "12000", "4a": "10000", "4b": "10000",
                                            "4g": "10000"}, reviewed=True)
        r = self.run_return(form4952=full)
        self.assertEqual(r["trace"]["line16_method"], "schedule_d_tax_worksheet")
        self.assertEqual(r["form1040"]["16"], f"{ordinary_tax(line15, 'single')[0] / 100:.2f}")
        part = investment_interest(entries={"1": "4000", "4a": "10000", "4b": "10000",
                                            "4g": "4000"}, reviewed=True)
        r = self.run_return(form4952=part)
        self.assertEqual(r["form1040"]["16"],
                         f"{preferential_tax(line15, 600000, 0, 'single')[0] / 100:.2f}")
        plain = self.run_return()
        self.assertLess(float(plain["form1040"]["16"]), float(r["form1040"]["16"]))


class DualStatusReturn(unittest.TestCase):
    """Pub. 519 (2025) chapter 6 restrictions on a dual-status Form 1040 (line 12c)."""

    def run_return(self, status="single", **extra):
        lines = dict(ZERO, **{"1z": "60000", "12e": "0", "25d": "0"})
        lines.update(extra.pop("lines", {}))
        return form1040_from_data(filing_status=status, itemized=False, lines=lines,
                                  dual_status=True, **extra)

    def test_no_standard_deduction_and_the_tax(self):
        r = self.run_return()
        self.assertEqual(r["form1040"]["15"], "60000.00")
        with self.assertRaises(FromDataError):
            self.run_return(lines={"12e": "15750"})

    def test_refused_statuses_and_credits(self):
        for status in ("mfj", "hoh"):
            with self.assertRaises(FromDataError):
                self.run_return(status)
        with self.assertRaises(FromDataError):
            self.run_return(overrides={"27a": "600"})


class FarmIncomeAveraging(unittest.TestCase):
    """Schedule J line 23 replaces the line 16 tax (i1040sj 2025)."""

    BASE = {2022: {"filing_status": "single", "base": "20000", "tax": "2000"},
            2023: {"filing_status": "single", "base": "20000", "tax": "2000"},
            2024: {"filing_status": "single", "base": "20000", "tax": "2000"}}

    def run_return(self, **extra):
        lines = dict(ZERO, **{"1z": "75750", "12e": "15750", "25d": "0"})
        return form1040_from_data(filing_status="single", itemized=False, lines=lines, **extra)

    def test_line_16_is_schedule_j_line_23(self):
        # Line 15 60,000, elected 30,000: line 3 30,000 (2025 Tax Table row 30,000-30,050: 3,365).
        # Line 6 10,000; each base year 30,000: 2022 1,027.50 + 12% x 19,725 = 3,394.50; 2023
        # 1,100 + 12% x 19,000 = 3,380; 2024 1,160 + 12% x 18,400 = 3,368. Line 17 13,507.50;
        # less 6,000 of base-year tax: line 23 7,507.50, under the 8,120 Tax Table figure.
        r = self.run_return(farm_averaging={"elected_farm_income": "30000", "base_years": self.BASE})
        sj = r["trace"]["schedule_j"]
        self.assertEqual(r["form1040"]["15"], "60000.00")
        self.assertEqual((sj["4"], sj["8"], sj["12"], sj["16"]),
                         (Decimal("3365.00"), Decimal("3394.50"), Decimal("3380.00"), Decimal("3368.00")))
        self.assertEqual(r["form1040"]["16"], "7507.50")
        self.assertEqual(r["trace"]["line16_method"], "schedule_j")
        self.assertEqual(sj["regular_tax_2025"], Decimal("8120.00"))
        self.assertTrue(sj["schedule_j_lower"])

    def test_refusals(self):
        with self.assertRaisesRegex(FromDataError, "come from this return"):
            self.run_return(farm_averaging={"elected_farm_income": "30000", "base_years": self.BASE,
                                            "taxable_income": "1"})
        with self.assertRaisesRegex(FromDataError, "Schedule J: Line 2a"):
            self.run_return(farm_averaging={"elected_farm_income": "90000", "base_years": self.BASE})


class ForeignEarnedIncome(unittest.TestCase):
    """Form 2555 onto Schedule 1 line 8d and Form 1040 line 16 (i1040 2025 worksheet)."""

    def test_exclusion_and_worksheet(self):
        from taxora.form2555_2025 import form2555
        f2555 = form2555(income={"19": "150000"}, qualifying_days=365, housing_expenses="40000",
                         employer_provided="150000", reviewed=True)
        lines = dict(ZERO, **{"1z": "205750", "12e": "15750", "25d": "0"})
        r = form1040_from_data(filing_status="single", itemized=False, lines=lines, foreign_earned=[f2555])
        f = r["form1040"]
        # Line 8 -148,200; AGI 57,550; line 15 41,800; worksheet: tax on 190,000 = 17,651 + 24% x
        # 86,650 = 38,447, less 28,415 on 148,200: line 16 10,032.
        self.assertEqual((f["8"], f["15"], f["16"]), ("-148200.00", "41800.00", "10032.00"))
        self.assertEqual(r["trace"]["line16_method"], "foreign_earned_income_tax_worksheet")
        with self.assertRaisesRegex(FromDataError, "come from Form 2555"):
            form1040_from_data(filing_status="single", itemized=False, lines=lines, foreign_earned=[f2555],
                               schedule1={"part1": {"8d": "1"}})
        with self.assertRaisesRegex(FromDataError, "one Form 2555 per person"):
            form1040_from_data(filing_status="single", itemized=False, lines=lines,
                               foreign_earned=[f2555, f2555])


class ForeignEarnedIncomeCredits(unittest.TestCase):
    """With Form 2555: Schedule 8812 line 2b and no additional child tax credit; no EIC (2025)."""

    def setUp(self):
        from taxora.form2555_2025 import form2555
        self.f2555 = form2555(income={"19": "150000"}, qualifying_days=365, housing_expenses="40000",
                              employer_provided="150000", reviewed=True)

    def test_schedule_8812(self):
        # AGI 57,550 + line 2b 148,200 = 205,750; over 200,000 by 5,750 -> 6,000 x 5% = 300;
        # line 12 = 2,200 - 300 = 1,900, under the tax: line 19 1,900; no line 28.
        r = form1040_from_data(filing_status="hoh", itemized=False,
                               lines=dict(ZERO, **{"1z": "205750", "12e": "23625", "25d": "0"}),
                               foreign_earned=[self.f2555],
                               child_credits={"filer_tins": ["valid_ssn"], "dependents": [CHILD]})
        s = r["trace"]["schedule8812"]["lines"]
        self.assertEqual((s["2b"], s["3"], s["11"], s["12"]), ("148200.00", "205750.00", "300.00", "1900.00"))
        self.assertEqual((r["form1040"]["19"], r["form1040"]["28"]), ("1900.00", "0.00"))
        self.assertIn("16a", r["trace"]["schedule8812"]["skipped_lines"])

    def test_no_eic(self):
        kid = {"relationship": "son", "birth_date": "2015-05-01", "days_lived_with_you_in_us": 365,
               "valid_ssn": True}
        r = form1040_from_data(filing_status="hoh", itemized=False,
                               lines=dict(ZERO, **{"1z": "160000", "12e": "23625", "25d": "0"}),
                               foreign_earned=[self.f2555],
                               eic={"filer": FILER, "children": [kid], "earned_income": "160000",
                                    "investment_income": "0", "no_disallowance_requiring_8862": True})
        self.assertEqual(r["form1040"]["27a"], "0.00")
        self.assertIn("Form 2555", r["trace"]["eic"]["not_allowed"])


class ForeignEarnedIncomeAmt(unittest.TestCase):
    """i6251 2025 Foreign Earned Income Tax Worksheet, line 7."""

    def test_line7(self):
        from taxora.form2555_2025 import form2555
        f2555 = form2555(income={"19": "150000"}, qualifying_days=365, housing_expenses="40000",
                         employer_provided="150000", reviewed=True)
        r = form1040_from_data(filing_status="single", itemized=False,
                               lines=dict(ZERO, **{"1z": "205750", "12e": "15750", "25d": "0"}),
                               foreign_earned=[f2555], amt={"other_adjustments": {"2i": "300000"}})
        a = r["trace"]["form6251"]
        # Line 4 57,550 + 300,000 = 357,550; exemption 88,100; line 6 269,450. Worksheet: line 3
        # 417,650 x 28% - 4,782 = 112,160; line 5 148,200 x 26% = 38,532; line 7 73,628; regular tax
        # 10,032: line 11 63,596.
        w = a["foreign_earned_income_tax_worksheet"]
        self.assertEqual((a["line4"], a["line6"], w["3"], w["4"], w["5"], a["line7"], a["line11"]),
                         ("357550.00", "269450.00", "417650.00", "112160.00", "38532.00", "73628.00", "63596.00"))

    def test_part3_on_worksheet_line3(self):
        # Qualified dividends 20,000: Part III line 12 = 301,900 + 130,000 = 431,900; lines 20 and
        # 27 are the regular QDCGT line 5 figured on 204,250 (184,250). Line 18 on 411,900:
        # 115,332 - 4,782 = 110,550; line 31 20,000 x 15% = 3,000; line 40 113,550.
        from taxora.form2555_2025 import form2555
        f2555 = form2555(income={"19": "150000"}, qualifying_days=365, reviewed=True)
        r = form1040_from_data(filing_status="single", itemized=False,
                               lines=dict(ZERO, **{"1z": "200000", "3a": "20000", "3b": "20000",
                                                   "12e": "15750", "25d": "0"}),
                               foreign_earned=[f2555], amt={"other_adjustments": {"2i": "300000"}})
        p = r["trace"]["form6251"]["part3"]["lines"]
        self.assertEqual((p["12"], p["20"], p["27"], p["18"], p["31"], p["40"]),
                         ("431900.00", "184250.00", "184250.00", "110550.00", "3000.00", "113550.00"))


class ForeignEarnedIncomeMagi(unittest.TestCase):
    """Form 2555 lines 45 and 50 added back for the IRA (Pub. 590-A Worksheet 1-1), student loan
    (Pub. 970 Worksheet 4-1) and education credit (Pub. 970 Worksheet 2-1) MAGI, 2025."""

    def run_return(self, foreign, wages, **extra):
        from taxora.form2555_2025 import form2555
        f2555 = form2555(income={"19": foreign}, qualifying_days=365, reviewed=True)
        return form1040_from_data(filing_status="single", itemized=False,
                                  lines=dict(ZERO, **{"1z": wages, "12e": "15750", "25d": "0"}),
                                  foreign_earned=[f2555], **extra)

    def test_student_loan(self):
        # Line 9 62,000 + line 8d 30,000 = 92,000; over 85,000 by 7,000 / 15,000 = 0.467;
        # 2,500 x 0.467 = 1,167.50; deduction 1,332.50.
        r = self.run_return("30000", "92000", schedule1={"options": {"student_loan": {"interest_paid": "2500"}}})
        w = r["trace"]["schedule1"]["worksheets"]["student_loan"]
        self.assertEqual((w["pub970_4-1_line9"], w["7"], w["9"]), ("92000.00", "0.467", "1332.50"))

    def test_ira(self):
        # Covered, single: AGI without line 20 65,000 + 20,000 = 85,000; 89,000 - 85,000 = 4,000 x 70%
        # = 2,800. Compensation leaves out the excluded wages (Pub. 590-A): 65,000.
        r = self.run_return("20000", "85000", schedule1={"options": {"ira": {
            "you": {"covered": True, "age_50": False, "contribution": "7000"},
            "earned_wages": "65000", "earned_self_employment": "0"}}})
        w = r["trace"]["schedule1"]["worksheets"]["ira"]
        self.assertEqual((w["5"], w["7a"], r["trace"]["schedule1"]["lines"]["20"]),
                         ("85000.00", "2800.00", "2800.00"))

    def test_education_credit(self):
        # AGI 65,000 + 20,000 = MAGI 85,000: halfway through the 80,000-90,000 range, so the
        # 2,500 American opportunity credit is cut to 1,250.
        r = self.run_return("20000", "85000", education={"students": [STUDENT]})
        f = r["trace"]["form8863"]
        self.assertEqual(f["lines"]["3"], "85000.00")
        self.assertEqual(f["lines"]["7"], "1250.00")


class AmtForeignTaxCreditWithoutForm1116(unittest.TestCase):
    """i6251 2025 line 8: with the foreign tax credit claimed without Form 1116, the AMTFTC is the
    Schedule 3 line 1 credit."""

    def run_return(self, **amt):
        return form1040_from_data(
            filing_status="single", itemized=False,
            lines=dict(ZERO, **{"1z": "200000", "3a": "20000", "3b": "20000", "12e": "15750", "25d": "60000"}),
            schedule3={"1": "250"}, amt=dict({"other_adjustments": {"2i": "150000"}}, **amt))

    def test_line8(self):
        # Without the credit (ReturnC): line 7 71,550, line 11 31,483. Line 8 250 lowers line 9 to
        # 71,300, and line 10 falls by the same 250, so line 11 stays 31,483.
        a = self.run_return(ftc_without_form1116=True)["trace"]["form6251"]
        self.assertEqual((a["line7"], a["line8"], a["line9"], a["line11"]),
                         ("71550.00", "250.00", "71300.00", "31483.00"))

    def test_refusals(self):
        with self.assertRaisesRegex(FromDataError, "AMT Form 1116"):
            self.run_return()
        with self.assertRaisesRegex(FromDataError, r"\$300"):
            form1040_from_data(
                filing_status="single", itemized=False,
                lines=dict(ZERO, **{"1z": "200000", "12e": "15750", "25d": "60000"}),
                schedule3={"1": "400"}, amt={"other_adjustments": {"2i": "150000"}, "ftc_without_form1116": True})


class NolDeduction(unittest.TestCase):
    """Schedule 1 line 8a from the NOL carryovers (i172 Rev. 12-2024, 80% limit)."""

    def test_eighty_percent_limit(self):
        # Wages 100,000 less 15,750 = 84,250; 80% = 67,400 of the 100,000 post-2017 NOL:
        # AGI 32,600, line 15 16,850; 32,600 carried to 2026.
        r = form1040_from_data(filing_status="single", itemized=False,
                               lines=dict(ZERO, **{"1z": "100000", "12e": "15750", "25d": "0"}),
                               nol={"pre2018_carryover": "0", "post2017_carryover": "100000",
                                    "deductions_fixed": True})
        self.assertEqual((r["form1040"]["11a"], r["form1040"]["15"]), ("32600.00", "16850.00"))
        self.assertEqual(r["trace"]["nol"]["post2017_carryover_out"], Decimal("32600.00"))

    def test_refusals(self):
        with self.assertRaisesRegex(FromDataError, "deductions_fixed"):
            form1040_from_data(filing_status="single", itemized=False,
                               lines=dict(ZERO, **{"1z": "100000", "12e": "15750", "25d": "0"}),
                               nol={"pre2018_carryover": "0", "post2017_carryover": "100000",
                                    "deductions_fixed": False})
        with self.assertRaisesRegex(FromDataError, "comes from the NOL"):
            form1040_from_data(filing_status="single", itemized=False,
                               lines=dict(ZERO, **{"1z": "100000", "12e": "15750", "25d": "0"}),
                               schedule1={"part1": {"8a": "5"}},
                               nol={"pre2018_carryover": "0", "post2017_carryover": "1", "deductions_fixed": True})


class EstimatedTaxPenalty(unittest.TestCase):
    """Form 2210 (2025) on line 38 (i1040 2025)."""

    def run_return(self, paid, payments):
        from datetime import date
        return form1040_from_data(
            filing_status="single", itemized=False,
            lines=dict(ZERO, **{"1z": "100000", "12e": "15750", "25d": "0", "26": paid}),
            estimated_penalty={"prior_year_amount_line8": "12000", "reviewed": True,
                               "payments": [(date(2026, 1, 15), paid)] if payments else []})

    def test_added_to_the_amount_owed(self):
        # Line 22 13,455; line 9 the smaller of 12,109.50 and 12,000. All 12,000 paid January 15:
        # 3,000 for each of the first three installments, late 275, 214 and 122 days at 7%:
        # 210 x 611 / 365 = 351.53. Line 37 = 13,455 - 12,000 + 351.53 = 1,806.53.
        r = self.run_return("12000", True)
        f = r["form1040"]
        self.assertEqual((f["22"], f["38"], f["37"]), ("13455.00", "351.53", "1806.53"))
        self.assertEqual(r["trace"]["form2210"]["line9"], Decimal("12000.00"))

    def test_taken_from_an_overpayment(self):
        # 14,000 paid January 15: line 34 545; the penalty (351.53) leaves 193.47 for lines 35a and 36.
        r = self.run_return("14000", True)
        f = r["form1040"]
        self.assertEqual((f["34"], f["38"], f["37"]), ("545.00", "351.53", "0.00"))
        self.assertEqual(r["trace"]["line35a_plus_36"], "193.47")

    def test_farmer_or_fisher(self):
        # Form 2210-F: 13,455 x 0.667 = 8,974.49 (under the 12,000 prior-year tax); 5,000 paid
        # January 15; 3,974.49 unpaid to April 15: 90 days x 7% = 68.60. Line 37 8,455 + 68.60.
        from datetime import date
        r = form1040_from_data(
            filing_status="single", itemized=False,
            lines=dict(ZERO, **{"1z": "100000", "12e": "15750", "25d": "0", "26": "5000"}),
            estimated_penalty={"prior_year_amount_line8": "12000", "reviewed": True, "farmer_or_fisher": True,
                               "payments": [(date(2026, 1, 15), "5000")]})
        self.assertEqual(r["trace"]["form2210f"]["13"], Decimal("3974.49"))
        self.assertEqual((r["form1040"]["38"], r["form1040"]["37"]), ("68.60", "8523.60"))


class KiddieTaxQualifiedDividends(unittest.TestCase):
    def test_child_with_dividends(self):
        # The child's 10,000 of qualified dividends (line 15 8,650): Form 8615 line 18 1,095 (see
        # tests/test_form8615_kiddie_tax.py, Worksheet #1).
        r = form1040_from_data(filing_status="single", itemized=False,
                               lines=dict(ZERO, **{"1z": "0", "3a": "10000", "3b": "10000", "12e": "1350",
                                                   "25d": "0"}),
                               kiddie_tax={"unearned_income": "10000", "parent_taxable_income": "100000",
                                           "parent_tax_line10": "11828", "parent_status": "mfj", "reviewed": True})
        self.assertEqual(r["form1040"]["16"], "1095.00")
        self.assertEqual(r["trace"]["form8615"]["line5_worksheet"]["form"], "#1")


class KiddieTaxLine1(unittest.TestCase):
    """i8615 2025 line 1 figured from the return."""

    def run_return(self, lines, **kt):
        return form1040_from_data(filing_status="single", itemized=False, lines=dict(ZERO, **lines),
                                  kiddie_tax=dict({"parent_taxable_income": "100000", "parent_tax_line10": "11828",
                                                   "parent_status": "mfj", "reviewed": True}, **kt))

    def test_no_earned_income_uses_agi(self):
        r = self.run_return({"1z": "0", "2b": "10000", "12e": "1350", "25d": "0"})
        self.assertEqual(r["trace"]["form8615_line1"]["1"], "10000.00")
        self.assertEqual(r["form1040"]["16"], "1742.00")          # as in test_form_8615_sets_the_childs_tax

    def test_childs_unearned_income_worksheet(self):
        # Wages 3,000 and interest 10,000: line 9 13,000 less 3,000 earned = 10,000. Line 15 9,550
        # (standard deduction 3,450); line 5 7,300; 107,300 MFJ tax 13,434 less 11,828 = 1,606; line
        # 14 2,250 at the child's rate 226 (Tax Table row 2,250-2,275); line 16 1,832 over line 17.
        r = self.run_return({"1z": "3000", "2b": "10000", "12e": "3450", "25d": "0"})
        self.assertEqual(r["trace"]["form8615_line1"]["worksheet"], "Child's Unearned Income Worksheet")
        self.assertEqual((r["trace"]["form8615"]["line1"], r["form1040"]["16"]), (Decimal("10000.00"), "1832.00"))
        with self.assertRaisesRegex(FromDataError, "not both"):
            self.run_return({"1z": "3000", "2b": "10000", "12e": "3450", "25d": "0"},
                            unearned_income="10000", earned_income="3000")


class Form6781IntoScheduleD(unittest.TestCase):
    def test_section_1256_split(self):
        # Form 6781 Part I: gain 10,000, loss 2,500 -> line 7 7,500; line 8 = 40% = 3,000 to Schedule D line 4,
        # line 9 = 4,500 to line 11. A long-term straddle gain of 1,000 (13b) is added to line 11; a short-term
        # straddle loss of 200 (11a: cost 1,200 over price 1,000) comes off line 4.
        # Schedule D: line 7 = 2,800, line 15 = 5,500, line 16 = 8,300.
        r = form1040_from_data(
            filing_status="single", itemized=False, lines=dict(ZERO, **{"1z": "50000", "12e": "15750", "25d": "0"}),
            capital={"schedule_d": {}, "form6781": {
                "contracts": [{"gain": "10000", "loss": "2500"}],
                "loss_rows": [{"gross": "1000", "cost": "1200", "term": "short"}],
                "gain_rows": [{"gross": "3000", "cost": "2000", "term": "long"}]}})
        f = r["trace"]["form6781"]
        self.assertEqual((str(f["line8"]), str(f["line9"]), str(f["line11a"]), str(f["line13b"])),
                         ("3000.00", "4500.00", "200.00", "1000.00"))
        sd = r["trace"]["schedule_d"]["lines"]
        self.assertEqual((sd["7"], sd["15"], sd["16"]), ("2800.00", "5500.00", "8300.00"))
        self.assertEqual(r["form1040"]["7a"], "8300.00")


class Form2439Notice(unittest.TestCase):
    def test_boxes(self):
        # Form 2439: box 1a 4,000 to Schedule D line 11 (line 15 = 4,000), box 1b 1,000 to the Unrecaptured
        # Section 1250 Gain Worksheet line 11 (Schedule D line 19 = 1,000), box 2 840 to Schedule 3 line 13a.
        r = form1040_from_data(
            filing_status="single", itemized=False, lines=dict(ZERO, **{"1z": "50000", "12e": "15750", "25d": "0"}),
            capital={"schedule_d": {}, "form2439": [{"box_1a": "4000", "box_1b": "1000", "box_2": "840"}]})
        sd = r["trace"]["schedule_d"]["lines"]
        self.assertEqual((sd["11"], sd["15"], sd["19"]), ("4000.00", "4000.00", "1000.00"))
        self.assertEqual(r["form1040"]["31"], "840.00")         # Schedule 3 line 15 (only line 13a here)
        with self.assertRaises(FromDataError):
            form1040_from_data(filing_status="single", itemized=False, lines=dict(ZERO, **{"1z": "50000", "12e": "15750"}),
                               capital={"schedule_d": {}, "form2439": [{"box_1a": "4000", "box_1c": "100"}]})


class EicStep5FromTheReturn(unittest.TestCase):
    KID = {"relationship": "son", "birth_date": "2015-05-01", "days_lived_with_you_in_us": 365, "valid_ssn": True}

    def run_(self, **eic):
        return form1040_from_data(
            filing_status="hoh", itemized=False, lines=dict(ZERO, **{"1z": "25000", "2b": "300", "3b": "200",
                                                                      "12e": "23625", "25d": "1000"}),
            eic=dict({"filer": FILER, "children": [self.KID], "no_disallowance_requiring_8862": True}, **eic),
            child_credits={"filer_tins": ["valid_ssn"], "dependents": [CHILD]})

    def test_step5_and_step2(self):
        # Step 5: line 1z 25,000 with no Medicaid waiver and no combat pay gives earned income 25,000. Step 2:
        # 2a 100 + 2b 300 + 3b 200 + 7a 0 = 600 (under $11,950). The credit equals the one with both entered.
        r = self.run_(tax_exempt_interest="100", no_pub596_worksheet=True)
        e = r["trace"]["eic"]
        self.assertEqual((e["figured_inputs"]["5"], e["figured_inputs"]["investment_income"]), ("25000.00", "600.00"))
        entered = self.run_(earned_income="25000", investment_income="600")
        self.assertEqual(r["form1040"]["27a"], entered["form1040"]["27a"])
        # A Medicaid waiver payment of 5,000 excluded on Schedule 1 line 8s comes off line 1z: 20,000.
        r = self.run_(medicaid_waiver_excluded="5000", investment_income="600")
        self.assertEqual(r["trace"]["eic"]["figured_inputs"]["3"], "20000.00")
        with self.assertRaises(FromDataError):       # Pub. 596 Worksheet 1 not confirmed away
            self.run_(earned_income="25000")


class EicWorksheetBFromScheduleSE(unittest.TestCase):
    def test_worksheet_b(self):
        # Wages 15,000 and a Schedule C profit of 10,000 (Schedule SE line 3 = 10,000, line 13 = 706.48).
        # Worksheet B: 1c 10,000 - 1d 706.48 = 1e 9,293.52; 4a 15,000; 4b 24,293.52 = earned income.
        from taxora.schedule_c import schedule_c
        from taxora.schedule_se import schedule_se
        sc = schedule_c(gross_receipts="10700.00", returns="0.00", other_income="0.00", cogs="0.00",
                        expenses={"8": "500.00", "18": "200.00"}, line27a="0.00", other_expenses=[], home_office="0.00")
        se = schedule_se(line_1a="0", line_1b="0", line_2=sc["line31"], line_5a="0", line_8a="0", line_8b="0",
                         line_8c="0", optional_method=False)
        kid = {"relationship": "son", "birth_date": "2015-05-01", "days_lived_with_you_in_us": 365, "valid_ssn": True}
        args = dict(filing_status="hoh", itemized=False, lines=dict(ZERO, **{"1z": "15000", "12e": "23625", "25d": "0"}),
                    schedule_c=sc, schedule_se=se)
        r = form1040_from_data(**args, eic={"filer": FILER, "children": [kid], "worksheet": "B",
                                            "investment_income": "0", "no_disallowance_requiring_8862": True})
        wb = r["trace"]["eic"]["figured_inputs"]["worksheet_b"]
        self.assertEqual((str(wb["1e"]), str(wb["4a"]), str(wb["4b"])), ("9293.52", "15000.00", "24293.52"))
        typed = form1040_from_data(**args, eic={"filer": FILER, "children": [kid], "worksheet": "B",
                                                "earned_income": "24293.52", "investment_income": "0",
                                                "no_disallowance_requiring_8862": True})
        self.assertEqual(r["form1040"]["27a"], typed["form1040"]["27a"])


class PuertoRicoChildCredit(unittest.TestCase):
    def test_part_ii_b_for_a_puerto_rico_resident(self):
        # Wages 3,000 (plus 10,000 excluded Puerto Rico income on line 2a): line 14 = 0, line 17 = 1,700,
        # line 20 = 75; Part II-B for a bona fide resident of Puerto Rico gives line 27 = 229.50.
        def run(**extra):
            return form1040_from_data(
                filing_status="single", itemized=False,
                lines=dict(ZERO, **{"1z": "3000", "12e": "15750", "25d": "0"}),
                child_credits=dict({"filer_tins": ["valid_ssn"], "dependents": [CHILD],
                                    "ss_medicare_withheld": "229.50"}, **extra))
        r = run(puerto_rico_resident=True, puerto_rico_excluded="10000")
        s = r["trace"]["schedule8812"]["lines"]
        self.assertEqual((s["3"], s["20"], s["21"], s["27"]), ("13000.00", "75.00", "229.50", "229.50"))
        self.assertEqual(r["form1040"]["28"], "229.50")
        self.assertEqual(run()["form1040"]["28"], "75.00")


class PremiumTaxCreditOnTheReturn(unittest.TestCase):
    def run_ptc(self, aptc, **extra):
        return form1040_from_data(
            filing_status="single", itemized=False,
            lines=dict(ZERO, **{"1z": "30000", "12e": "15750", "25d": "0"}),
            premium_tax_credit=dict({"mfs_exception": False, "family_size": 1, "region": "48",
                                     "dependents_modified_agi": "0", "calculation": "monthly",
                                     "months": [{"a": "500", "b": "600", "f": aptc}] * 12, "reviewed": True,
                                     "tax_exempt_interest": "120"}, **extra))

    def test_net_ptc_to_schedule_3(self):
        # Worksheet 1-1: AGI 30,000 + 120 tax-exempt interest = 30,120 (200%): 8b = 50, (e) = 500 x 12 = 6,000;
        # APTC 4,800: net PTC 1,200 -> Schedule 3 line 9 -> Form 1040 line 31.
        r = self.run_ptc("400")
        self.assertEqual(r["trace"]["form8962"]["worksheet_1_1"]["5"], "30120.00")
        self.assertEqual(r["form1040"]["31"], "1200.00")

    def test_excess_aptc_to_schedule_2(self):
        # APTC 7,200: excess 1,200, limited to 975 (200-299%, single) -> Schedule 2 line 1a -> Form 1040 line 17.
        r = self.run_ptc("600")
        self.assertEqual((r["form1040"]["17"], r["form1040"]["31"]), ("975.00", "0.00"))
        with self.assertRaises(FromDataError):
            self.run_ptc("600", modified_agi="1")


class ForeignTaxCreditOnTheReturn(unittest.TestCase):
    """Form 1116 (2025) wired: line 18 by the i1116 Worksheet for Line 18, line 20 = line 16 + Schedule 2 line 1z,
    line 35 -> Schedule 3 line 1."""

    def run_1116(self, **ft):
        return form1040_from_data(
            filing_status="single", itemized=False,
            lines=dict(ZERO, **{"1z": "100000", "3a": "10000", "3b": "10000", "12e": "15750", "25d": "0"}),
            foreign_tax_credit=dict({"categories": [{"category": "passive", "taxes_paid_line9": "1500",
                                                    "foreign_income_line15": "4054"}],
                                     "foreign_qd_and_net_capital_gain": "10000", "reviewed": True}, **ft))

    def test_worksheet_for_line_18(self):
        # Taxable income 94,250 with 10,000 of foreign qualified dividends at 15% (QDCGT line 17): Worksheet line 9 =
        # 10,000 x 0.5946 = 5,946, line 18 = 88,304. Line 1a used 10,000 x 0.4054 = 4,054 (entered on line 15).
        # Line 19 = 0.0459, line 20 = 14,955, line 21 = 686.43 -> Schedule 3 line 1.
        r = self.run_1116()
        t = r["trace"]["form1116"]
        self.assertEqual((t["line18"], t["line20"]), ("88304.00", "14955.00"))
        self.assertEqual((r["form1040"]["20"], r["form1040"]["22"]), ("686.43", "14268.57"))

    def test_adjustment_exception_elected(self):
        # Under $20,000 of foreign dividends and QDCGT line 5 at most $197,300: no adjustments, line 18 = 94,250,
        # line 19 = 0.1061, line 21 = 1,586.73, limited to the 1,500 of tax paid.
        r = self.run_1116(elect_adjustment_exception=True,
                          categories=[{"category": "passive", "taxes_paid_line9": "1500",
                                       "foreign_income_line15": "10000"}])
        self.assertEqual((r["trace"]["form1116"]["line18"], r["form1040"]["20"]), ("94250.00", "1500.00"))
        with self.assertRaises(FromDataError):
            self.run_1116(foreign_qd_and_net_capital_gain="25000", elect_adjustment_exception=True)


class ForeignTaxCreditLumpSumCategory(unittest.TestCase):
    """Form 1116 category g by the i1116 2025 Worksheet for Lump-Sum Distributions, from this return's Form 4972."""

    def go(self, taxes, foreign="15500", with_lump=True):
        lump = {"entire_balance": True, "rolled_over": False, "born_before_1936_qualifies": True,
                "used_before": False, "use_10_year": True, "reviewed": True, "ordinary": "30000",
                "capital_gain": "1000"}
        return form1040_from_data(
            filing_status="single", itemized=False,
            lines=dict(ZERO, **{"1z": "100000", "3a": "10000", "3b": "10000", "12e": "15750", "25d": "0"}),
            lump_sum=lump if with_lump else None,
            foreign_tax_credit={"categories": [
                {"category": "passive", "taxes_paid_line9": "1500", "foreign_income_line15": "4054"},
                {"category": "lump_sum", "taxes_paid_line9": taxes, "foreign_source_form4972_lines_6_12": foreign}],
                "foreign_qd_and_net_capital_gain": "10000", "reviewed": True})

    def test_worksheet(self):
        # Form 4972 lines 6 + 12 = 1,000 + 30,000 = 31,000, half foreign (15,500): line 4 = 0.5000; line 5 = 2,721
        # (Form 4972 line 30); line 6 = 1,360.50; line 7 = smaller of 1,000 tax paid and 1,360.50 = 1,000 (line 31).
        # The passive Form 1116 keeps line 20 = 14,955 (line 16 less the Form 4972 tax) and line 24 = 686.43, so
        # line 32 = 1,686.43 and line 33 = 1,686.43.
        r = self.go("1000")
        lump = [c for c in r["trace"]["form1116"]["categories"] if c["category"] == "lump_sum"][0]
        self.assertEqual((str(lump["line19"]), str(lump["line21"]), str(lump["line24"])), ("0.5000", "1360.50", "1000.00"))
        self.assertEqual(r["trace"]["form1116"]["line20"], "14955.00")
        self.assertEqual(r["form1040"]["20"], "1686.43")
        self.assertEqual(self.go("2000")["form1040"]["20"], "2046.93")  # 686.43 + 1,360.50

    def test_needs_form_4972(self):
        with self.assertRaises(FromDataError):
            self.go("1000", with_lump=False)


class AmtForeignTaxCredit(unittest.TestCase):
    """AMT Form 1116 (i6251 2025 Line 8, Steps 1-6) feeding Form 6251 line 8."""

    def go(self, **amt):
        return form1040_from_data(
            filing_status="single", itemized=False,
            lines=dict(ZERO, **{"1z": "200000", "3a": "10000", "3b": "10000", "12e": "15750", "25d": "0"}),
            amt={"other_adjustments": {"2i": "200000"}},
            foreign_tax_credit=dict({"categories": [{"category": "passive", "taxes_paid_line9": "3000",
                                                    "foreign_income_line15": "5946"}],
                                     "foreign_qd_and_net_capital_gain": "10000", "reviewed": True}, **amt))

    def test_amt_worksheet_for_line_18(self):
        # Form 6251 line 4 = 210,000 + 15,750 + 200,000 = 410,000; Part III line 38 (84,050) < line 39 (85,350) and
        # line 17 = 311,900 > 0, so the AMT Worksheet for Line 18: line 8 = line 30 (10,000) x 0.4643 = 4,643, line
        # 12 = 405,357. AMT line 17 = 10,000 x 0.5357 = 5,357; line 19 = 0.0132; line 20 = Form 6251 line 7 = 84,050;
        # line 21 = 1,109.46 (less than the 3,000 paid) -> Form 6251 line 8. Line 10 = 38,567 - 1,218.72 = 37,348.28;
        # line 11 = 84,050 - 1,109.46 - 37,348.28 = 45,592.26.
        r = self.go(amt={"categories": [{"category": "passive", "foreign_income_line15": "5357"}]})
        a, f = r["trace"]["amt_form1116"], r["trace"]["form6251"]
        self.assertEqual((a["line18"], f["line8"], f["line11"]), ("405357.00", "1109.46", "45592.26"))
        self.assertEqual(r["schedule2"]["2"], "45592.26")

    def test_simplified_limitation_election(self):
        # Line 17 is the regular 5,946: 5,946 / 405,357 = 0.0147; 84,050 x 0.0147 = 1,235.54 (cents half up).
        r = self.go(amt={"simplified_limitation_election": True})
        self.assertEqual(r["trace"]["form6251"]["line8"], "1235.54")
        with self.assertRaises(FromDataError):
            self.go()
        with self.assertRaises(FromDataError):
            self.go(amt={"simplified_limitation_election": True,
                         "categories": [{"category": "passive", "foreign_income_line15": "5357"}]})


class KiddieTaxWithForm2555(unittest.TestCase):
    """Form 8615 when the child files Form 2555 (i8615 2025 Lines 4 and 18), ordinary tax route."""

    def go(self, **lines):
        from taxora.form2555_2025 import form2555
        f = form2555(income={"19": "20000"}, qualifying_days=365, housing_expenses="0", employer_provided="0",
                     reviewed=True)
        return form1040_from_data(
            filing_status="single", itemized=False, foreign_earned=[f],
            lines=dict(ZERO, **dict({"1z": "20000", "2b": "30000", "12e": "15750", "25d": "0"}, **lines)),
            kiddie_tax={"parent_taxable_income": "100000", "parent_tax_line10": "11828", "parent_status": "mfj",
                        "reviewed": True})

    def test_line4_and_line18_through_the_worksheet(self):
        # Line 15 = 30,000 - 15,750 = 14,250; worksheet line 3 = 14,250 + 20,000 = 34,250 = Form 8615 line 4.
        # Line 5 = 27,300 (30,000 - 2,700); line 9 = MFJ tax on 127,300 = 17,834; line 11 = 6,006; line 14 = 6,950,
        # tax 698; line 16 = 6,704; line 17 = tax on 34,250 = 3,875; line 18 = 6,704 -> worksheet line 4; less the
        # tax on 20,000 (2,165): line 16 of the return = 4,539.
        r = self.go()
        k = r["trace"]["form8615"]
        self.assertEqual((str(k["line4"]), str(k["line18"])), ("34250.00", "6704.00"))
        self.assertEqual(r["form1040"]["16"], "4539.00")

    def test_with_qualified_dividends_refused(self):
        with self.assertRaises(FromDataError):
            self.go(**{"3a": "1000", "3b": "1000"})


class Form8978LineFourteen(unittest.TestCase):
    """Form 8978 line 14 on the 2025 return (i1040 2025: line 16 box 3; Schedule 3 line 6l and Schedule 2
    line 17z Negative Form 8978 Adjustment Worksheets; i6251 and i1116 line 10/line 20 adjustments)."""

    def test_positive_goes_on_line_16(self):
        # Return A with a $500 Form 8978 tax: line 16 11,054.22 + 500; credits unchanged; line 24 7,067.18;
        # overpaid 12,000 - 7,067.18 = 4,932.82.
        r = return_a(form8978={"line14": "500"})
        f = r["form1040"]
        self.assertEqual((f["16"], f["18"], f["22"], f["24"], f["34"]),
                         ("11554.22", "11554.22", "5654.22", "7067.18", "4932.82"))
        self.assertEqual(r["trace"]["form8978"]["line16_box3"], "500.00")

    def test_negative_limited_to_line_18_then_part_ii_chapter_1_taxes(self):
        # -12,000: line 6l = line 18 11,054.22; the 945.78 left meets no chapter 1 tax in Part II (line 4
        # self-employment tax isn't one), so it is unused. The Credit Limit Worksheets then leave no room for
        # the education and child credits: Schedule 3 line 3 and line 19 are zero, the child credit becomes
        # 3,400 additional child tax credit, and line 24 is the 1,412.96 self-employment tax.
        r = return_a(form8978={"line14": "-12000"})
        f = r["form1040"]
        self.assertEqual((r["schedule3"]["6l"], r["schedule3"]["3"], f["19"], f["22"], f["24"], f["34"]),
                         ("11054.22", "0.00", "0.00", "0.00", "1412.96", "13987.04"))
        ws = r["trace"]["form8978"]["negative_adjustment_worksheets"]
        self.assertEqual(ws["schedule3_line6l"]["3"], "-945.78")
        self.assertEqual(ws["schedule2_line17z"]["not_used"], "945.78")
        self.assertNotIn("17z", r["schedule2"])
        # -11,500 with a $300 additional tax on a retirement plan (line 8, a chapter 1 tax): 445.78 is left
        # after line 6l, of which 300 is listed as (300.00) "Form 8978 ADJ" on line 17z.
        r = return_a(form8978={"line14": "-11500"}, schedule2={"4": "1412.96", "8": "300"})
        self.assertEqual((r["schedule2"]["17z"], r["schedule2"]["21"], r["form1040"]["23"]),
                         ("-300.00", "1412.96", "1412.96"))
        self.assertEqual(r["trace"]["form8978"]["negative_adjustment_worksheets"]["schedule2_line17z"]["not_used"],
                         "145.78")

    def test_refusals(self):
        with self.assertRaises(FromDataError):
            return_a(form8978={"line14": "-100"}, schedule3={"6l": "100"})
        with self.assertRaises(FromDataError):
            return_a(form8978={"line14": "100", "extra": "1"})
