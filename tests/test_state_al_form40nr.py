import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_al_form40nr import compute_40nr, itemized


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn in (lambda: compute_40nr(status="single"), lambda: itemized({}, agi_b=D(0), agi_c=D(0), ratio=D(0))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form40NRTests(unittest.TestCase):
    def run_(self, **kw):
        return compute_40nr(**{**dict(status="single", wages_b="60000", wages_c="30000", withholding="1500", reviewed=True), **kw})

    def test_standard(self):
        r = self.run_(income={"1": {"b": "1000", "c": "0"}}, adjustments={"1": {"b": "1000"}}, dependents=1,
                      federal_tax={"federal_tax_line22": "5500", "eic": "500"})
        # half: 1,250 + 2,500 + 750 + 250; 25,250 -> 10 + 100 + 1,112.50 (row 25,200-25,300)
        self.assertEqual([r[k] for k in ("10", "13", "14", "15", "16", "17", "18")], [D(50), D(1250), D(2500), D(750), D(250), D(4750), D(25250)])
        self.assertIn(r["19"], (D(1222), D(1223)))
        self.assertEqual(r["33"], D(1500) - r["19"])

    def test_itemized_and_separate(self):
        r = self.run_(status="mfs", joint_federal_agi="100000", own_federal_agi="60000", federal_tax={"federal_tax_line22": "10000"},
                      other_adjustments={"1": {"amount": "2000"}},
                      schedule_a={"1": {"amount": "5320"}, "6": {"amount": "4000"}, "11": {"amount": "3000"}, "25": {"amount": "880"}})
        # B 58,000, C 29,000; medical 3,000 + 4,000 + 3,000 = 10,000 x .5; job 880 - 580 = 300
        self.assertEqual((r["12_B"], r["12_C"], r["schedule_a"]["23"], r["13"]), (D(58000), D(29000), D(5000), D(5300)))
        self.assertEqual((r["IV3"], r["IV5"], r["14"]), (D(60), D(6000), D(3000)))
        a = itemized({"11": {"amount": "12000"}, "24a": {"amount": "900"}}, agi_b=D(104500), agi_c=D(5000), ratio=D(1))
        self.assertEqual((a["11c"], a["24c"]), (D(9000), D(400)))                   # 10,000 - 5 x 200; 900 - 500

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(part_year=True), dict(status="hoh"), dict(net_operating_loss=True), dict(prior_refund="1"),
                    dict(income={"2": {"c": "1"}}), dict(income={"9": {"b": "1"}}), dict(joint_federal_agi="5"), dict(apply_to_2026="9999"),
                    dict(schedule_a={"99": {"amount": "1"}}), dict(status="mfs", spouse_other_deduction_type=True)):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(**bad)

    def test_alabama_loss(self):
        r = self.run_(wages_c="0", income={"4": {"b": "0", "c": "-500"}})
        self.assertEqual((r["10"], r["18"], r["31"]), (D(0), D(0), D(1500)))


if __name__ == "__main__":
    unittest.main()
