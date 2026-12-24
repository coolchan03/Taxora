"""Hand-checked tests for Illinois 2025 Form IL-2210 (taxora/state_il_2210.py) and its link to Form IL-1040.

Form and instructions: il-2210.pdf and il-2210-instr.pdf (R-12/25), pinned in data/il-2025-sources-sha256.json.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_il_2210 import compute_il2210
from taxora.state_il_il1040 import compute_il1040

PETERSON = [["2025-04-07", "100"], ["2025-06-09", "200"], ["2025-09-08", "750"], ["2026-01-19", "250"], ["2026-05-10", "400"]]


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IL2210(unittest.TestCase):
    def test_instructions_example(self):
        # Instructions page 5, Penalty Peterson: tax 1,875 less credits 75; 2024 tax 2,600 less 250; payments as listed
        # and $400 paid with the return on May 10, 2026.
        r = compute_il2210(line1="1875", line2="75", prior_line1="2600", prior_line2="250", payments=PETERSON)
        self.assertEqual([r[k] for k in ("3A", "3B", "6", "7", "8", "18", "19")], [1800, 2350, 1620, 1620, 405, 1620, 180])
        rows = [(v["C"], v["D"], v["E"], v["G"], v["H"], v["I"]) for v in r["21"].values()]
        self.assertEqual(rows, [
            (405, 100, 305, 0, 0, D("0.00")), (305, 200, 105, 55, D("0.10"), D("20.00")),
            (105, 750, -645, 146, D("0.10"), D("10.50")), (405, 645, -240, 84, D("0.10"), D("40.50")),
            (405, 240, 165, 0, 0, D("0.00")), (165, 250, -85, 126, D("0.10"), D("16.50")),
            (405, 85, 320, 4, D("0.02"), D("1.70")), (320, 400, -80, 115, D("0.10"), D("32.00"))])
        self.assertEqual(r["22"], 121)  # 121.20 rounded
        rows2 = [(v["C"], v["D"], v["E"], v["G"], v["H"], v["I"]) for v in r["23"].values()]
        self.assertEqual(rows2, [(180, 80, 100, 25, D("0.02"), D("1.60")), (100, 0, 100, None, D("0.10"), D("10.00"))])
        self.assertEqual(r["24"], 12)  # 11.60 rounded

    def test_withholding_overpayment_carries_to_the_next_quarter(self):
        # 7 = lesser of 9,000 and 20,000; 8 = 2,250. Withholding of 4,000 all in quarter 1: 13 = -1,750, 500, 2,250, 2,250.
        r = compute_il2210(line1="10000", prior_line3="20000", withholding="4000", withheld={"1": "4000"})
        self.assertEqual([r["13" + q] for q in "1234"], [-1750, 500, 2250, 2250])
        self.assertEqual(r["122"], 1750)
        # Nothing left to pay them: 10% each = 50 + 225 + 225 = 500. 18 = max(4,000, 9,000); 19 = 1,000 -> 100.
        self.assertEqual((r["22"], r["18"], r["19"], r["24"]), (500, 9000, 1000, 100))

    def test_exceptions(self):
        r = compute_il2210(line1="5000", withholding="4000")  # line 5 is $1,000 or less
        self.assertEqual((r["7"], r["22"]), (0, 0))
        r = compute_il2210(line1="9000", not_required=True)  # a line 34 box, no prior year needed
        self.assertEqual((r["7"], r["22"], r["19"], r["24"]), (0, 0, 9000, 900))
        with self.assertRaises(ValueError):
            compute_il2210(line1="9000")  # prior year left out
        with self.assertRaises(ValueError):
            compute_il2210(line1="9000", prior_line3="1", pass_through="100")  # pass-through without quarters
        with self.assertRaises(ValueError):
            compute_il2210(line1="9000", prior_line3="1", payments=[["2027-01-01", "5"]])

    def test_annualization(self):
        # 3A = 3,819 (77,150 x 4.95%); 7 = 3,437; 8 = 859 (859.25), plain 859, 859, 859, 860.
        r = compute_il2210(line1="3819", prior_line3="5000",
                           annualized={"line38": ["10000", "20000", "40000", "80000"], "line41": ["2850"] * 4})
        s = r["step6"]
        # A: 40,000 - 2,850 = 37,150 x 4.95% = 1,839; x 22.5% = 414; 55 = 859 - 414 = 445.
        self.assertEqual((s["43A"], s["49A"], s["55A"], s["56A"]), (1839, 414, 445, 414))
        # B: 48,000 -> 45,150 -> 2,235 x 45% = 1,006; 51 = 592; 54 = 1,304; 55 = 712.
        self.assertEqual((s["49B"], s["51B"], s["54B"], s["55B"], s["56B"]), (1006, 592, 1304, 712, 592))
        # C: 60,000 -> 57,150 -> 2,829 x 67.5% = 1,910; 51 = 904; 54 = 1,571. D: 3,819 x 90% = 3,437; 51 = 1,527; 54 = 1,527.
        self.assertEqual((s["49C"], s["56C"], s["55C"], s["49D"], s["56D"]), (1910, 904, 667, 3437, 1527))
        self.assertEqual([r["9b" + q] for q in "1234"], [414, 592, 904, 1527])

    def test_late_filing(self):
        # Filed after the extended due date with 9,000 unpaid: 2% = 180, under the $250 cap.
        r = compute_il2210(line1="9000", not_required=True, filed_after_extended_due_date=True,
                           late_filing_lines={"25": "9000"}, line36="9000")
        self.assertEqual((r["31"], r["33"], r["35"], r["37"]), (9000, 180, 180, 900 + 180 + 9000))
        r = compute_il2210(line1="20000", not_required=True, filed_after_extended_due_date=True,
                           late_filing_lines={"25": "20000"})
        self.assertEqual(r["33"], 250)

    def test_il1040_takes_line_34(self):
        base = dict(filing_status="single", federal_agi="100000", use_tax="0", reviewed=True)
        plain = compute_il1040(**base)
        r = compute_il1040(**base, il2210={"prior_line3": "1000"})
        form = r["il2210"]
        self.assertEqual((form["1A"], r["34"]), (plain["14"] + plain["22"], form["22"]))
        self.assertGreater(r["34"], 0)
        self.assertEqual(r["41"], plain["41"] + r["34"])
        self.assertEqual(form["36"], r["41"])
        with self.assertRaises(ValueError):
            compute_il1040(**base, penalty="5", il2210={"prior_line3": "1000"})
        with self.assertRaises(ValueError):
            compute_il1040(**base, il2210={"line1": "5"})

    def test_screen_boxes(self):
        from taxora import entry_states
        r = entry_states.compute("IL IL-1040", {"filing_status": "single", "federal_agi": "100000", "use_tax": "0",
                                                     "reviewed": "1", "il2210.prior_line3": "1000",
                                                     "il2210.payments.1.date": "2025-04-15", "il2210.payments.1.amount": "500"})
        self.assertEqual((r["il2210"]["20"][0][1], r["34"]), (500, r["il2210"]["22"]))
