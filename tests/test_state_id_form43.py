import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora import state_id_schedules as f
from taxora.state_id_40 import compute_id40
from taxora.state_id_form43 import compute_id43

A = lambda v: {"amount": str(v)}


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn in (lambda: compute_id43(filing_status="single", residency="nonresident", federal_agi="1", reviewed=True), lambda: f.ratio(D(1), D(2)),
                       lambda: f.child_care({}, False), lambda: f.form_cg({}), lambda: f.home_credit(0, D(0)), lambda: f.form_44({}, {}, {}), lambda: f.food_credit([]),
                       lambda: f.gift_credits({}, joint=False, tax=D(1), other_state=D(0), investment=D(0)), lambda: f.adjustments_39r({}, {}, status="single"),
                       lambda: f.adjustments_39nr({}, {}, status="single"), lambda: f.other_state_39r({}, tax=D(1), income=D(1)),
                       lambda: f.other_state_39nr({}, tax=D(1), income=D(1), military=False)):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IdahoTests(unittest.TestCase):
    def test_nonresident(self):
        r = compute_id43(filing_status="single", residency="nonresident", federal_agi="60000", income={"7": A(20000), "12": A(4000)},
                         form_cg={"gains": "4000", "net_gain": "5000"}, subtractions_39nr={"6": {"b": "2400"}}, payments={"66": A(300)}, reviewed=True)
        # A: 60,000 - 2,400 = 57,600; B: 24,000 - 2,400 = 21,600; 37.50%; 15,750 x .375 = 5,906; 15,694 - 4,811 = 10,883 x .053 = 576.80
        self.assertEqual([r[k] for k in ("31a", "31b", "38", "39", "41", "42", "53", "71")], [D(v) for v in ("57600", "21600", "37.50", "5906", "15694", "577", "587", "287")])
        self.assertEqual([p["title"] for p in print_states.needed("ID Form 43", r) if p.get("title")], ["Form 39NR", "Form CG"])

    def test_part_year(self):
        r = compute_id43(filing_status="single", residency="part_year", federal_agi="80000", income={"7": A(60000)}, months=6, children=1, food_people=[{"months": 6}, {"months": 6}],
                         other_states=[{"state": "UT", "income": "20000", "both": "10000", "tax": "900"}], gifts={"education": "300"}, reviewed=True)
        # 75%; 60,000 - 11,813 = 48,187 - 4,811 = 43,376 x .053 = 2,298.93; 2,299 x .1667 = 383; 900 x .5 = 450
        self.assertEqual([r[k] for k in ("38", "39", "41", "42", "43", "44", "46", "63")], [D(v) for v in ("75", "11813", "48187", "2299", "383", "150", "102", "155")])
        self.assertEqual((r["47"], r["53"], r["70"], r["74"]), (D(1664), D(1674), D(155), D(1519)))

    def test_form_40_with_39r(self):
        r = compute_id40(filing_status="mfj", federal_agi="150000", additions_39r={"4": A(1000)}, subtractions_39r={"3": A(500)}, energy={"2025": {"cost": "10000"}, "2023": {"cost": "3000"}},
                         retirement={"social_security": "40000", "benefits": "50000"}, child_care={"expenses": "14000", "excluded": "1000", "earned": "60000", "spouse_earned": "9000"},
                         other_states=[{"state": "OR", "income": "20000", "tax": "1800"}], gifts={"youth": "500", "organ": "6000"},
                         form_44={"1": {"allowed": "100", "carryover": "40"}}, food_people=[{"months": 12}, {"months": 3}], home_members=1, reviewed=True)
        nine = r["form_39r"]                               # 4,000 + 600 = 4,600; care 9,000; 72,324 - 40,000 = 32,324
        self.assertEqual([nine[k] for k in ("a7", "b5e", "b6", "b8f", "b24")], [D(v) for v in (1000, 4600, 9000, 32324, 46424)])
        # 104,576 - 31,500 = 73,076 - 9,622 = 63,454 x .053 = 3,363.06; 20,000 / 104,576 = 19.12% = 642.99 -> 643
        self.assertEqual([r[k] for k in ("11", "20", "21", "22", "23", "26", "43", "44")], [D(v) for v in (104576, 3363, 643, 2620, 100, 0, 194, 100)])

    def test_worksheets(self):
        self.assertEqual(f.form_cg({"gains": "10000", "carryover": "1000", "net_gain": "5000"})["11"], D(5000))
        self.assertEqual(f.food_credit([{"actual": "300"}, {"actual": "100"}]), D(350))
        four = f.form_44({}, {"1": A(50)}, {"credits": "300", "carryover": "100", "tax_due": "250"})
        self.assertEqual((four["r6"], four["p3"], four["p5"], four["p6"]), (D(50), D(400), D(250), D(150)))
        nr = f.adjustments_39nr({}, {"22g": {"b": "4549"}}, status="single", retirement={"benefits": "10000"})
        self.assertEqual((nr["b22h_b"], nr["b22i_b"], nr["b27_a"]), (D(45), D(4500), D(10000)))
        self.assertEqual(f.other_state_39nr({"state": "UT", "income": "5000", "tax": "100"}, tax=D(1000), income=D(20000), military=True)["d7"], D(100))
        self.assertEqual((f.ratio(D(5), D(-5)), f.ratio(D(-5), D(5)), f.ratio(D(2), D(3))), (D(1), D(0), D("0.6667")))

    def test_refusals(self):
        base = dict(filing_status="single", residency="nonresident", federal_agi="60000", income={"7": A(20000)}, reviewed=True)
        for bad in (dict(reviewed=False), dict(filing_status="x"), dict(residency="x"), dict(income={"20": A(1)}), dict(food_people=[{"months": 12}]), dict(home_members=1),
                    dict(residency="part_year", home_members=1), dict(prior_credit_44={"credits": "90000", "tax_due": "90000"}), dict(payments={"79": A(1)}), dict(payments={"76": A(1)}),
                    dict(spouse_months=2), dict(subtractions_39nr={"22g": {"b": "5"}}), dict(subtractions_39nr={"13": {"a": "5"}}), dict(filing_status="mfs", retirement={"benefits": "5"}),
                    dict(residency="part_year", other_states=[{"state": "UT", "income": "1", "both": "2"}]), dict(residency="part_year", other_states=[{"tax": "2"}])):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_id43(**{**base, **bad})
        four = dict(filing_status="single", federal_agi="60000", reviewed=True)
        for bad in (dict(additions="5", additions_39r={"1": A(5)}), dict(food_people=[{"months": 1}], food_credit_people=1), dict(home_members=1, subtractions_39r={"15": A(1000)}),
                    dict(form_cg={"gains": "5", "net_gain": "5"}, subtractions_39r={"10": A(3)}), dict(food_people=[{"months": 1, "actual": "5"}]), dict(form_44={"3": {"carryover": "5"}})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_id40(**{**four, **bad})


if __name__ == "__main__":
    unittest.main()
