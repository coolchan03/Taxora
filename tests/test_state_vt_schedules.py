import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_vt_schedules as sch
from taxora.state_vt_in111 import compute_in111

BASE = dict(filing_status="single", federal_agi="50000", use_tax="0", reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: sch.modifications(agi=D(0), joint=False, additions={}, subtractions={}, worksheets={}, standard_and_exemptions=D(0)),
                         lambda: sch.refundable_credits({}, agi=D(0)), lambda: sch.income_adjustment(agi=D(0)),
                         lambda: sch.child_care_contribution("0"), lambda: sch.use_tax(D(0), {})):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class VtScheduleTests(unittest.TestCase):
    def test_modifications(self):
        f = lambda agi, joint=False, a=None, s=None, w=None: sch.modifications(agi=D(agi), joint=joint, additions=a or {}, subtractions=s or {},
                                                                             worksheets=w or {}, standard_and_exemptions=D(12950))
        r = f(60190, a={"1": "900", "2": "300"}, s={"7": "100", "16a": "3000", "16b": "2500"}, w={"social_security": "10000", "medical": "20000", "medical_not_allowed": "2000"})
        # 4,810 / 10,000 = .48; medical 18,000 - 12,950
        self.assertEqual((r["12"], r["11"], r["16c"], r["19"]), (4800, 5050, 500, 600 - 10450))
        self.assertEqual((f(54999, w={"other_retirement": "15000"})["12"], f(80000, True, w={"social_security": "9"})["12"]), (10000, 0))
        self.assertEqual((f(150000, w={"military_retirement": "20000"})["13"], f(125000, w={"military_retirement": "20000"})["13"]), (10000, 20000))
        self.assertEqual(f(120001, s={"16a": "50"})["16c"], 0)
        for kw in (dict(a={"2": "1"}), dict(a={"3": "1"}), dict(w={"social_security": "1", "other_retirement": "1"})):
            with self.assertRaises(ValueError):
                f(1, **kw)
        r = compute_in111(**BASE, in112_subtractions={"7": "1000"})
        self.assertEqual((r["2"], r["7"]), (-1000, 36050))
        with self.assertRaises(ValueError):
            compute_in111(**BASE, modifications="1", in112_subtractions={"7": "1000"})

    def test_refundable_credits(self):
        f = lambda agi, **k: sch.refundable_credits(k, agi=D(agi))
        r = f(26250, care_credit="600", children=2, eic_children=1, federal_eitc="1000", veteran=True)
        self.assertEqual((r["2"], r["4"], r["7"], r["12"], r["13"]), (432, 2000, 380, 190, 3002))
        self.assertEqual([f(a, children=1)["4"] for a in (125000, 125001, 126000, 150500, 174000, 174001)], [1000, 980, 980, 480, 20, 0])
        self.assertEqual((f(1, federal_eitc="600")["7"], f(30000, veteran=True)["12"]), (600, 0))

    def test_part_year(self):
        r = compute_in111(**BASE, residency="part-year", in113={"1": {"federal": "50000", "vermont": "20000"}}, in112_credits={"care_credit": "500"})
        self.assertEqual((r["14"], r["15"], r["16"], r["26c"]), (1241, D("40"), 496, 144))    # 7 = 37,050: 37,050 x 3.35%
        with self.assertRaises(ValueError):
            compute_in111(**BASE, residency="nonresident", in113={"1": {"federal": "50000"}}, in112_credits={"care_credit": "5"})
        for kw in (dict(residency="nonresident"), dict(in113={"1": {"federal": "50000"}}), dict(residency="part-year", in113={"1": {"federal": "1"}}),
                   dict(residency="part-year", in113={"14": {}}), dict(residency="x")):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_in111(**BASE, **kw)

    def test_military_pay(self):
        self.assertEqual(sch.income_adjustment(agi=D(45000), military={"training": "2000", "active_duty": "13000"})["35"], D("66.6667"))
        self.assertEqual((sch.income_adjustment(agi=D(-5))["35"], sch.income_adjustment(agi=D(5), military={"active_duty": "9"})["35"]), (0, 0))
        for agi, pay in ((50000, "1"), (100, "2001")):
            with self.assertRaises(ValueError):
                sch.income_adjustment(agi=D(agi), military={"training": pay})

    def test_worksheets(self):
        self.assertEqual(sch.child_care_contribution("50000", "10000"), 44)
        self.assertEqual([sch.use_tax(D(a), {"estimate": True}) for a in (20000, 20001, 30000, 45000, 100000, 200000, 400000)], [0, 10, 10, 20, 45, 100, 150])
        self.assertEqual(sch.use_tax(D(1), {"under_1000": "500", "over_1000": "2000", "tax_paid": "40"}), 110)
        r = compute_in111(**{**BASE, "use_tax": None}, purchases={"under_1000": "500"}, self_employment={"total": "10000"})
        self.assertEqual((r["21"], r["22"]), (11, 30))
        for call in (lambda: sch.child_care_contribution("1", "2"), lambda: sch.use_tax(D(1), {"estimate": True, "under_1000": "1"}),
                     lambda: compute_in111(**BASE, child_care_contribution="1", self_employment={"total": "1"})):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
