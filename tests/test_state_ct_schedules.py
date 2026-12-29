import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_ct_schedules as sch
from taxora.state_ct_1040 import compute_ct1040, property_tax_credit, tax_calculation
from taxora.state_ct_1040nrpy import compute_ct1040nrpy

P = "Connecticut"
R = dict(filing_status="single", federal_agi="60000", reviewed=True)
NR = dict(filing_status="single", residency="nonresident", federal_agi="40000", connecticut_income="20000", reviewed=True)
PY = dict(filing_status="single", residency="part-year", federal_agi="60000", modified_income={"1": "58000", "2": "2000"},
          resident_period={"1": "30000", "2": "2000"}, nonresident_connecticut={"1": "8000"}, reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: compute_ct1040nrpy(**NR), lambda: sch.social_security(P, "single", D(0), taxable="0"),
                         lambda: sch.pension_subtraction(P, "single", D(0)), lambda: sch.charities(P, "0", 63, {}),
                         lambda: sch.modifications(P, 0, {}, "single", D(0), "0", "0", None, None),
                         lambda: sch.jurisdiction_credit(P, 0, [], D(0), D(0), {}), lambda: sch.earned_income_credit(P, "0", False),
                         lambda: sch.income_tax_credits(P, "0", D(0)), lambda: sch.use_tax(P, "0", 62, {}),
                         lambda: sch.finish(P, {}, 0, apply_to_estimates="0", chet="0", charity=D(0), months_late=0,
                                            underpayment_interest="0")):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def test_social_security(self):
        f = lambda st, agi, **kw: sch.social_security(P, st, D(agi), taxable="10000", **kw)
        self.assertEqual((f("single", 74999), f("hoh", 99999)), (10000, 10000))
        self.assertEqual(f("single", 75000, benefits="20000", line_9="16000"), 6000)
        with self.assertRaisesRegex(ValueError, "worksheet"):
            f("mfj", 100000)

    def test_pension_table(self):
        f = lambda st, agi: sch.pension_subtraction(P, st, D(agi), ira="4000", pensions="8000", exempt_part="1000")
        self.assertEqual([f("single", a) for a in (74999, 75000, 77500, 89999, 90000, 94999, 95000, 99999, 100000)],
                         [10000, 8500, 7000, 1000, 500, 500, 250, 250, 0])
        self.assertEqual([f("mfj", a) for a in (99999, 100000, 129999, 139999, 149999, 150000)], [10000, 8500, 1000, 500, 250, 0])
        with self.assertRaisesRegex(ValueError, "surviving spouse"):
            f("widowed", 75000)

    def test_eitc(self):
        self.assertEqual(sch.earned_income_credit(P, "2000", True)["16"], 1050)
        s = sch.earned_income_credit(P, "2000", False, "15000", "45000")
        self.assertEqual((s["14"], s["15"], s["16"]), (D("0.3333"), 267, 267))
        with self.assertRaisesRegex(ValueError, "joint"):
            sch.earned_income_credit(P, "2000", False, "1", "0")

    def test_resident_return(self):
        r = compute_ct1040(**R, additions={"31": "500"}, subtractions={"39": "200", "48c": "300"},
                           other_jurisdictions=[dict(name="NY", income="15000", tax="700"), dict(name="MA", income="6000", tax="100")],
                           other_credits={"3": "50"}, use_tax={"general": "64"}, charity={"organ": "10"}, withholding="2500")
        # tax 2,317; 25% = 579 and 10% = 232 limited to 100; 1,638 - 50 + 64 = 1,652
        self.assertEqual((r["38"], r["50"], r["5"], r["56a"], r["58b"], r["7"]), (500, 500, 60000, 579, 100, 679))
        self.assertEqual((r["17"], r["22"], r["24a"], r["25"]), (1652, 848, 10, 838))
        late = compute_ct1040(**R, months_late=2, underpayment_interest="5")
        self.assertEqual((late["26"], late["27"], late["28"], late["30"]), (2317, 232, 46, 2600))
        mfs = compute_ct1040(filing_status="mfs", federal_agi="15000", federal_eic="1000", joint_federal_agi="30000", reviewed=True)
        self.assertEqual(mfs["20a"], 200)

    def test_resident_refusals(self):
        ny = dict(name="NY", income="1", tax="1")
        for bad in (dict(additions={"39": "1"}), dict(subtractions={"41": "1"}, social_security={"taxable": "1"}),
                    dict(other_jurisdictions=[ny], other_jurisdiction_credit="1"), dict(other_jurisdictions=[ny] * 3),
                    dict(other_jurisdictions=[dict(name="CT", income="1", tax="1")]), dict(other_credits={"3": "99999"}),
                    dict(federal_eic="1", joint_federal_agi="5"), dict(charity={"organ": "1"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_ct1040(**R, **bad)

    def test_nonresident(self):
        r = compute_ct1040nrpy(**NR, withholding="600")
        self.assertEqual((r["9"], r["10"]), (D("0.5000"), (r["8"] / 2).quantize(D(1), "ROUND_HALF_UP")))
        self.assertEqual(r["26"] + r["27"] - r["28"], 600 - r["18"])
        # booklet example: Connecticut income above Connecticut AGI gives 1.0000 and tax on the larger amount
        r = compute_ct1040nrpy(**{**NR, "federal_agi": "30000", "connecticut_income": {"1": "42000", "25": "2000"}})
        self.assertEqual((r["7"], r["9"], r["8"], r["schedule_si"]["29"]),
                         (40000, 1, tax_calculation(filing_status="single", ct_agi="40000")["10"], 2000))
        r = compute_ct1040nrpy(**{**NR, "connecticut_income": {"5": "-500"}})
        self.assertEqual((r["6"], r["9"], r["10"]), (-500, 0, 0))
        # Connecticut AGI 0 with a Connecticut-source loss: line 5 is equal to or greater than line 6 only when both are zero;
        # the instructions say to enter 0 on line 9 when the ratio would be less than zero (no division by zero).
        r = compute_ct1040nrpy(filing_status="single", residency="nonresident", federal_agi="0", connecticut_income={"5": "-500"},
                               reviewed=True)
        self.assertEqual((r["5"], r["6"], r["7"], r["8"], r["9"], r["10"]), (0, -500, 0, 0, 0, 0))

    def test_part_year(self):
        r = compute_ct1040nrpy(**PY, other_jurisdictions=[dict(name="RI", income="16000", tax="900")])
        aw, si = r["schedule_aw"], r["schedule_si"]
        self.assertEqual((aw["1c"], aw["30c"], si["1"], si["30"], r["9"]), (28000, 28000, 38000, 40000, D("0.6667")))
        # tax 2,317 x .6667 = 1,545; 32,000 / 40,000 = .8 of it = 1,236; 16,000 / 32,000 = half = 618
        self.assertEqual((r["10"], r["57a"], r["58a"], r["61"], r["12"]), (1545, 1236, 618, 618, 927))

    def test_nrpy_refusals(self):
        for base, bad in ((NR, dict(reviewed=False)), (NR, dict(residency="resident")), (NR, dict(filing_status="x")),
                          (NR, dict(other_jurisdictions=[dict(name="NY", income="1", tax="1")])), (NR, dict(connecticut_income={"15": "1"})),
                          (PY, dict(connecticut_income="1")), (PY, dict(modified_income={"1": "1"})), (NR, dict(apply_to_estimates="1"))):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_ct1040nrpy(**{**base, **bad})


if __name__ == "__main__":
    unittest.main()
