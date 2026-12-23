import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora import state_hi_schedules as s
from taxora.state_hi_n11 import compute_n11, tax
from taxora.state_hi_n15 import compute_n15, ratio

A = lambda v: {"amount": str(v)}


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn in (lambda: compute_n15(filing_status="1", residency="nonresident", federal_agi="0", exemptions=1, reviewed=True), lambda: ratio(D(1), D(2)),
                       lambda: s.standard_deduction("1"), lambda: s.exemption("1", 1), lambda: s.itemized_n11({}, D(0), False), lambda: s.schedule_cr({}, D(0)),
                       lambda: s.form_n311({}, filing_status="1", federal_agi=D(0)), lambda: s.child_care_credit({}, agi=D(0), filing_status="1")):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class HawaiiTests(unittest.TestCase):
    def test_nonresident(self):
        r = compute_n15(filing_status="1", residency="nonresident", federal_agi="90000", exemptions=1, income={"7": {"a": "80000", "b": "50000"}, "17": {"a": "10000", "b": "10000"}},
                        withholding="3000", reviewed=True)
        # 60,000 / 90,000 = .666 -> .67; 4,400 x .67 = 2,948; 1,144 x .67 = 766; 60,000 - 2,948 - 766 = 56,286
        self.assertEqual([r[k] for k in ("37", "40b", "42b", "43")], [D("0.67"), D(2948), D(766), D(56286)])
        self.assertEqual((r["44"], r["65"]), (D(3168), D(168)))                 # 2,539 + (56,275 - 48,000) x .076 = 3,167.9
        self.assertEqual((ratio(D(5), D(-5)), ratio(D(-5), D(5)), ratio(D(6649), D(10000))), (D(1), D(0), D("0.66")))

    def test_part_year_credits(self):
        r = compute_n15(filing_status="4", residency="part_year", federal_agi="28000", exemptions=2, income={"7": {"a": "28000", "b": "14000"}}, n311={"persons": 1, "agency_children": 1},
                        renters={"rent": "9000", "exclusions": "1000", "persons": 2}, child_care={"persons": 1, "expenses": "3000", "earned": "28000"}, reviewed=True)
        # 2 x 140; 2 x 50; 3,000 x .24
        self.assertEqual([r[k] for k in ("45", "46", "47", "50")], [D(280), D(100), D(720), D(1100)])
        self.assertEqual([p["title"] for p in print_states.needed("HI N-15", r) if p.get("title")], ["Form N-311", "Schedule X"])

    def test_capital_gains(self):
        regular = lambda t: tax("1", str(t))
        got = s.capital_gains_tax({"long_term": "50000", "net": "60000"}, filing_status="1", taxable=D(150000), regular=regular)
        # tax on 100,000 = 2,539 + 52,000 x .076 = 6,491; + 50,000 x .0725 = 3,625; regular 8,391 + 25,000 x .079 = 10,366
        self.assertEqual(got, (D(10116), D(50000)))
        self.assertEqual(s.capital_gains_tax({"long_term": "5000", "net": "5000"}, filing_status="1", taxable=D(20000), regular=regular)[1], D(0))

    def test_n11_worksheets(self):
        r = compute_n11(filing_status="2", federal_agi="200000", exemptions=2, adjustments={"9": A(1000), "14": A(1000)}, reviewed=True,
                        itemized_worksheets={"medical": "20000", "real_estate_tax": "10000", "mortgage_1098": "15000", "cash_gifts": "5000", "preparation": "5000"},
                        schedule_cr={"8": A(100), "32": {"b": "500", "c": "400"}}, other_state={"income": "50000", "state_tax": "9000"})
        # medical 20,000 - 15,000; misc 5,000 - 4,000; total 36,000; limit 33,200 x 3% = 996
        self.assertEqual([r[k] for k in ("20", "21a", "21f", "22", "26")], [D(v) for v in (200000, 5000, 1000, 35004, 162708)])
        # 5,078 + 66,708 x .076 = 10,147.81 -> 10,148; without 50,000: 112,708 -> 5,078 + 16,708 x .076 = 6,348
        self.assertEqual((r["27"], r["32"], r["schedule_cr"]["12"], r["35"], r["36"]), (D(10148), D(100), D(3800), D(4200), D(5848)))
        self.assertEqual(r["schedule_cr"]["32d"], D(100))

    def test_small_rules(self):
        self.assertEqual([s.standard_deduction("1", True, v) for v in ("0", "3000", "9000")], [D(500), D(3000), D(4400)])
        self.assertEqual([s.exemption("2", 4, 1), s.exemption("2", 4, 1, True), s.exemption("2", 4, 2), s.exemption("1", 3, 1)], [D(8144), D(9288), D(14000), D(7000)])
        self.assertEqual(s.form_n311({"persons": 1}, filing_status="2", federal_agi=D(59999))["9"], D(70))
        c = s.child_care_credit({"persons": 1, "expenses": "12000", "earned": "60000", "benefits": "4000"}, agi=D(60000), filing_status="1")
        self.assertEqual([c[k] for k in ("c15", "c16", "c19", "c20", "c28")], [D(4000), D(0), D(6000), D(8000), D(900)])

    def test_refusals(self):
        base = dict(filing_status="1", residency="nonresident", federal_agi="50000", exemptions=1, income={"7": {"a": "50000", "b": "50000"}}, reviewed=True)
        for bad in (dict(reviewed=False), dict(residency="x"), dict(filing_status="9"), dict(renters={"rent": "5000", "persons": 1}), dict(n311={"persons": 1}), dict(other_state={"income": "5"}),
                    dict(income={"32": {"a": "9000"}}), dict(income={"20": {"a": "1"}}), dict(itemized={"gambling": A(5)}), dict(contributions="5"), dict(schedule_cr={"14": {"c": "5"}}),
                    dict(schedule_cr={"14": {"a": "5", "b": "5"}}), dict(schedule_cr={"99": A(5)}), dict(residency="part_year", filing_status="3", child_care={"persons": 1})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_n15(**{**base, **bad})
        n11 = dict(filing_status="1", federal_agi="50000", exemptions=1, reviewed=True)
        for bad in (dict(additions="1", adjustments={"9": A(1)}), dict(itemized_deductions="1", itemized_worksheets={"medical": "1"}), dict(refundable_credits="1", child_restraint=True)):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_n11(**{**n11, **bad})


if __name__ == "__main__":
    unittest.main()
