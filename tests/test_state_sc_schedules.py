import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_sc_sc1040 as sc
from taxora import state_sc_schedules as sch
from taxora.state_sc_schedule_nr import compute_sc1040_nr

P = "South Carolina"
R = dict(filing_status="single", federal_taxable_income="50000", reviewed=True)
NR = dict(filing_status="single", residency="nonresident", federal={"1": "60000", "27": "1000"}, south_carolina={"1": "20000"},
          deductions="15000", reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: compute_sc1040_nr(**NR), lambda: sc.compute_sc1040(**R), lambda: sch.active_trade(P), lambda: sch.credits(P, D(0)),
                         lambda: sch.tuition_credit(P), lambda: sch.state_tax_addback(P, False), lambda: sc.lined({}),
                         lambda: sc.typed_lines("0", None, "2", {}), lambda: sc.finish({}, filing_status="single")):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def test_active_trade(self):
        s = sch.active_trade(P, worksheet_1_profit="50000", worksheet_1_se_tax="3500", worksheet_2_total="10000", adjustments="-1000",
                             partnership_se_tax="500", personal_services="25000", taxed_at_entity="5000")
        # 46,500 + 10,000 - 1,500 = 55,000; less 25,000 = 30,000; less 5,000 = 25,000 x 3% = 750
        self.assertEqual((s["1c"], s["2c"], s["3"], s["5"], s["7"], s["9"]), (56500, -1500, 55000, 30000, 25000, 750))
        self.assertNotIn("5", sch.active_trade(P, worksheet_1_profit="-5"))

    def test_other_state_credit_example(self):
        # Form example: $5,000 of $20,000 taxed by both, tax $546: line 6 = $137.
        s = sch.credits(P, D(2000), [dict(state="NC", sc_gross_income="40000", taxed_by_both="5000", other_state_income="20000", other_state_tax="546")],
                        {"3": "100"}, [dict(description="Agribusiness", code="056", amount="50")])
        self.assertEqual((s["w3a"], s["w5a"], s["w6a"], s["w7a"]), (13, 260, 137, 137))   # 12.5% rounds to 13%
        self.assertEqual((s["6"], s["16"], s["18"]), (50, 287, 287))
        self.assertEqual(sch.credits(P, D(100), (), {"4": "500"})["18"], 100)

    def test_tuition(self):
        f = lambda **k: sch.tuition_credit(P, **k)
        self.assertEqual(f(tuition="20000", independent=True, credit_hours="18")["3"], 7361)      # I-319 example
        self.assertEqual(f(tuition="5000", scholarships="3000")["9"], 1000)
        self.assertEqual(f(tuition="20000", independent=True)["9"], 1500)

    def test_state_tax(self):
        f = lambda sep=False, **k: sch.state_tax_addback(P, sep, **{**dict(itemized="30000", standard="15750", income_tax="9000", property_tax="5000"), **k})
        self.assertEqual((f(), f(itemized="16750"), f(property_tax="35000"), f(sep=True, itemized="8000")), (9000, 1000, 5000, 8000))

    def test_resident_with_schedules(self):
        r = sc.compute_sc1040(**R, additions={"d": "300"}, subtractions={"f": "300"}, net_long_term_gain="10000", dependents=1,
                              state_tax=dict(itemized="17750", standard="15750", income_tax="3000"), active_trade={"worksheet_1_profit": "8000"},
                              retirement=[{"age": 66, "retirement_income": "4000"}], tuition={"tuition": "2000"})
        # additions 2,300; subtractions 300 + 4,400 + 8,000 + 4,000 + 11,000 + 4,930 = 32,630
        self.assertEqual((r["line2"], r["line4"], r["line5"], r["line8"], r["line21"]), (2300, 32630, 19670, 240, 1000))
        self.assertEqual((r["linei"], r["lineq-1"], r["i335"]["9"]), (4400, 11000, 240))

    def test_negative_income_and_penalty_from_refund(self):
        r = sc.compute_sc1040(**{**R, "federal_taxable_income": "-4000"}, additions="1000", sc_withholding="500", underpayment_penalty="30")
        self.assertEqual((r["line1"], r["liner"], r["line5"], r["line30"], r["line34"]), (0, 4000, 0, 470, 0))

    def test_nonresident(self):
        r = compute_sc1040_nr(**NR, sc_withholding="700", child_care_expense="2000", qualifying_children=1)
        s = r["schedule_nr"]
        # 27B = 1,000 x 20/60 = 333; 19,667 / 59,000 = .33; 15,000 x .33 = 4,950; 14,717
        self.assertEqual((s["27b"], s["31b"], s["45"], s["47"], s["48"]), (333, 19667, 33, 4950, 14717))
        self.assertEqual((r["line5"], r["line6"], r["line11"]), (14717, 336, 46))      # (14,750 - 3,560) x 3%; 2,000 x .33 x 7%

    def test_part_year(self):
        r = compute_sc1040_nr(filing_status="mfj", residency="part-year", federal={"1": "80000", "10": "12000", "21": "1000", "26": "4000"},
                              south_carolina={"1": "40000", "10": "6000"}, compensation=dict(south_carolina="40000", federal="80000"),
                              self_employment=dict(south_carolina="0", federal="14000"), retirement=[{"age": 67, "retirement_income": "6000"}],
                              dependents=2, dependents_under_6=1, deductions="35000", net_long_term_gain="0",
                              state_tax=dict(itemized="35000", standard="31500", income_tax="2500"), other_expenses="500",
                              other_states=[dict(state="GA", sc_gross_income="30000", taxed_by_both="3000", other_state_tax="100")], reviewed=True)
        s = r["schedule_nr"]
        # 46,000 - 2,000 = 44,000 / 87,000 = .51; subtractions 9,860 + 6,000 + 9,000 + 4,930 = 29,790; 32,000 x .51 = 16,320
        self.assertEqual((s["26b"], s["21b"], s["45"], s["42"], s["46"], s["47"], s["48"]), (2000, 0, 51, 29790, 32000, 16320, -2110))
        self.assertEqual((r["line5"], r["line13"]), (0, 0))

    def test_refusals(self):
        for call, text in (
                (lambda: compute_sc1040_nr(**{**NR, "reviewed": False}), "reviewed"), (lambda: compute_sc1040_nr(**{**NR, "residency": "x"}), "residency"),
                (lambda: compute_sc1040_nr(**NR, dependents_under_6=1, dependents=1), "part of the year"),
                (lambda: compute_sc1040_nr(**NR, other_states=[dict(state="NC")]), "nonresident cannot"),
                (lambda: compute_sc1040_nr(**{**NR, "south_carolina": {"4": "5"}}), "no typed line 4"),
                (lambda: compute_sc1040_nr(**{**NR, "south_carolina": {"24": "5"}}), "more than the federal"),
                (lambda: compute_sc1040_nr(**{**NR, "federal": {"1": "5000", "26": "50"}}), "total amounts for pay"),
                (lambda: compute_sc1040_nr(**NR, consumer_protection="400"), "line 40"),
                (lambda: sc.compute_sc1040(**R, additions={"z": "1"}), "no typed line z"),
                (lambda: sc.compute_sc1040(**R, additions={"a": "1"}, state_tax=dict(itemized="1", income_tax="1")), "not both"),
                (lambda: sc.compute_sc1040(**R, subtractions={"u": "301"}), "line u"),
                (lambda: sc.compute_sc1040(**R, classroom_credit="401"), "teacher"),
                (lambda: sc.compute_sc1040(**R, business_income_tax="1", active_trade={"worksheet_1_profit": "9"}), "not both"),
                (lambda: sc.compute_sc1040(**{**R, "federal_taxable_income": "9000"}, active_trade={"worksheet_1_profit": "900"}), "17,830"),
                (lambda: sc.compute_sc1040(**R, other_nonrefundable_credits="1", tax_credits={"2": "1"}), "not both"),
                (lambda: sch.credits(P, D(1), [{}, {}, {}]), "two other states"), (lambda: sch.credits(P, D(1), [dict(taxed_by_both="5")]), "line 2"),
                (lambda: sch.credits(P, D(1), (), {"9": "1"}), "no typed line"), (lambda: sch.credits(P, D(1), (), None, [dict(code="5")]), "three-digit")):
            with self.assertRaisesRegex(ValueError, text):
                call()
