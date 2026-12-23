"""Hand-worked checks of the Metro and Multnomah County 2025 personal income tax returns."""
import unittest
from decimal import Decimal as D

from taxora import state_or_local as orl
from test_state_mo_schedules import keys as run


class PortlandAreaTests(unittest.TestCase):
    def test_met40(self):
        # 300,000 - 200,000 = 100,000 at 1% = 1,000. Credit = min(1,000, 500, 1,000 x 40,000/320,000 = 125) = 125.
        r = run(orl.compute_met40, line_1=300000, line_8=600, line_9=400, line_a=40000, line_b=320000, line_t=500, line_13b=50,
                filing_status="Married filing jointly", oregon_credit_claimed=True)
        self.assertEqual([r[k] for k in ("4", "5", "6", "7", "8", "9", "12", "13", "13a", "13b", "14")],
                         [-200000, 100000, 1000, -125, -600, -400, -125, 125, 75, 50, 0])
        # Retirement benefits and pass-through gains come off; below the threshold nothing is due.
        r = run(orl.compute_met40, line_1=130000, line_2=4000, line_3=-2000, filing_status="Single")
        self.assertEqual((r["5"], r["14"]), (0, 0))

    def test_policy_example_four(self):
        # Portland policy example 4: 40,000 / 250,000 x 2,000 = 320, Idaho tax 100, so the credit is 100.
        r = run(orl.compute_met40, line_1=325000, line_a=40000, line_b=250000, line_t=100, filing_status="Single", oregon_credit_claimed=True)
        self.assertEqual((r["6"], r["7"]), (2000, -100))
        r = run(orl.compute_met40, line_1=325000, line_a=40000, line_b=250000, line_t=900, filing_status="Single", oregon_credit_claimed=True)
        self.assertEqual(r["7"], -320)

    def test_mc40(self):
        # Single 300,000: 175,000 x 1.5% = 2,625 and 50,000 x 1.5% = 750.
        r = run(orl.compute_mc40, line_1=300000, line_10=3000, line_12=10, filing_status="Single")
        self.assertEqual([r[k] for k in ("5a", "5b", "6", "7", "8", "14", "16")], [175000, 50000, 2625, 750, 3375, 385, 385])
        r = run(orl.compute_mc40, line_1=450000, filing_status="Head of household")
        self.assertEqual((r["5b"], r["8"]), (50000, 3750 + 750))

    def test_nonresident(self):
        inc = run(orl.compute_schedule_inc, line_f1=300000, line_m1=150000, line_f2=10000, line_f18=0, line_f13=20000, line_f26=10000,
                  line_31=20000, line_32=8000, line_33=0, line_37=500)
        # Federal 320,000, local 150,000: 46.875%. 28,000 x .46875 = 13,125 + 500.
        self.assertEqual([inc[k] for k in ("f14", "f29", "m29", "30", "34", "36", "38")], [330000, 320000, 150000, D("0.468750"), -28000, -13125, 13625])
        r = run(orl.compute_met40np, line_1=150000, line_3=13625, filing_status="Single")
        self.assertEqual((r["3"], r["5"], r["6"]), (-13625, 11375, 114))
        r = run(orl.compute_mc40np, line_1=150000, line_3=13625, line_a=1000, line_b=150000, line_t=50, filing_status="Single", part_year_resident=True,
                oregon_credit_claimed=True)
        self.assertEqual((r["6"], r["9"], r["16"]), (171, -1, 170))

    def test_schedule_inc_percent_and_signs(self):
        self.assertEqual(run(orl.compute_schedule_inc, line_f1=100, line_m1=200)["30"], 1)
        self.assertEqual(run(orl.compute_schedule_inc, line_f6=-100, line_m1=200)["30"], 1)
        self.assertEqual(run(orl.compute_schedule_inc, line_f6=-100, line_m6=-200)["30"], D("0.5"))
        self.assertEqual(run(orl.compute_schedule_inc, line_f6=-200, line_m6=-100)["30"], 1)
        self.assertEqual(run(orl.compute_schedule_inc, line_f1=200, line_m6=-100)["30"], 0)
        # A positive modification larger than the deductions leaves zero on line 38.
        self.assertEqual(run(orl.compute_schedule_inc, line_f1=100, line_m1=100, line_33=500)["38"], 0)

    def test_refusals(self):
        for f, kw, words in (
            (orl.compute_met40, {"filing_status": "Widow"}, "filing status"),
            (orl.compute_met40, {"line_1": 200000, "line_t": 5, "line_a": 1, "line_b": 9}, "Oregon return"),
            (orl.compute_mc40, {"line_1": 200000, "line_t": 5, "line_a": 10, "line_b": 9, "oregon_credit_claimed": True}, "adjusted gross"),
            (orl.compute_mc40np, {"line_1": 200000, "line_t": 5, "line_a": 1, "line_b": 9, "oregon_credit_claimed": True}, "nonresident"),
            (orl.compute_met40, {"line_9": 10, "line_13b": 11}, "13b"),
        ):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                run(f, **kw)
        with self.assertRaisesRegex(ValueError, "reviewed"):
            orl.compute_mc40(reviewed=False)


if __name__ == "__main__":
    unittest.main()
