import unittest
from decimal import Decimal as D

from taxora.form6781_section1256 import form6781


def run(**kw):
    base = dict(contracts=[{"loss": "2000", "gain": "12000"}], reviewed=True)
    base.update(kw)
    return form6781(**base)


class Form6781Tests(unittest.TestCase):
    def test_sixty_forty_split(self):
        r = run()
        self.assertEqual(r["line3"], D("10000.00"))
        self.assertEqual(r["line8"], D("4000.00"))
        self.assertEqual(r["line9"], D("6000.00"))

    def test_adjustment_and_cent_rounding_keeps_sum(self):
        r = run(contracts=[{"gain": "100.03"}], form_1099b_adjustment="-0.01")
        self.assertEqual(r["line7"], D("100.02"))
        self.assertEqual(r["line8"] + r["line9"], r["line7"])

    def test_net_loss_carryback_with_box_d(self):
        r = run(contracts=[{"loss": "9000", "gain": "1000"}], box_d=True, carryback="8000")
        self.assertEqual(r["line5"], D("-8000.00"))
        self.assertEqual(r["line7"], D("0.00"))
        with self.assertRaises(ValueError):
            run(contracts=[{"loss": "9000", "gain": "1000"}], box_d=True, carryback="8001")
        with self.assertRaises(ValueError):
            run(contracts=[{"loss": "9000"}], carryback="1")

    def test_straddle_rows(self):
        r = run(loss_rows=[{"gross": "500", "cost": "1500", "unrecognized": "400", "term": "short"},
                           {"gross": "100", "cost": "300", "term": "long"}],
                gain_rows=[{"gross": "900", "cost": "400", "term": "long"}],
                unrecognized_rows=[{"fmv": "5000", "cost": "4000"}, {"fmv": "10", "cost": "20"}])
        self.assertEqual(r["line11a"], D("600.00"))   # 1000 loss less 400 unrecognized gain
        self.assertEqual(r["line11b"], D("200.00"))
        self.assertEqual(r["line13b"], D("500.00"))
        self.assertEqual(r["part3_unrecognized"], D("1000.00"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(mixed_straddle_box=True, gain_rows=[{"gross": "1", "cost": "0", "term": "short"}]),
                   dict(gain_rows=[{"gross": "1", "cost": "0"}]), dict(contracts=[{"loss": "-1"}])):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
