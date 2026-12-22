"""Hand-checked synthetic tests for Form 1041-N (2025)."""
import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form1041n import anst_return

D = Decimal


def run(entries=None, **kw):
    base = {"distributes_all_income": False, "reviewed": True}
    base.update(kw)
    return anst_return(entries=entries or {}, **base)


class ANSTTests(unittest.TestCase):
    def test_flat_ten_percent_and_exemption(self):
        out = run({"1a": "5000", "7": "400"}, payments="500")
        self.assertEqual(out["lines"]["13"], D("4500.00"))   # 5,000 - 400 - 100
        self.assertEqual(out["lines"]["14"], D("450.00"))
        self.assertEqual(out["lines"]["21"], D("50.00"))
        self.assertIsNone(out["part4"])
        self.assertEqual(run({"1a": "5000"}, distributes_all_income=True)["lines"]["13"], D("4700.00"))

    def test_part4_zero_rate_on_qualified_dividends_and_gain(self):
        # ordinary 1,000 + qualified 2,000 + LTCG 3,000 - 100 = 5,900; 0% on 5,000; 10% x 900
        out = run({"1a": "1000", "2a": "2000", "2b": "2000"}, capital={"5": "3000"})
        self.assertEqual(out["part4"]["26"], D("5000.00"))
        self.assertEqual(out["lines"]["14"], D("90.00"))
        # 28%/1250 amount comes back into the 10% base
        out = run({"1a": "1000", "2a": "2000", "2b": "2000"}, capital={"5": "3000"},
                  worksheet_1250_and_28="1000")
        self.assertEqual(out["lines"]["14"], D("190.00"))

    def test_loss_limit_and_carryover(self):
        # short loss 2,000, long loss 6,000: line 11 -8,000, deduct 3,000
        out = run({"1a": "10000"}, capital={"1": "-2000", "5": "-6000"})
        self.assertEqual(out["lines"]["3"], D("-3000.00"))
        self.assertEqual(out["lines"]["13"], D("6900.00"))
        w = out["carryover"]
        self.assertEqual(w["9"], D("0.00"))      # 2,000 short used by the 3,000
        self.assertEqual(w["14"], D("5000.00"))  # 6,000 - (3,000 - 2,000)

    def test_carryover_when_income_is_low(self):
        # income 500, loss 2,000 (under 3,000) but line 13 negative: 500-2000-100 = -1,600
        out = run({"1a": "500"}, capital={"1": "-2000"})
        self.assertEqual(out["lines"]["13"], D("-1600.00"))
        self.assertEqual(out["carryover"]["4"], D("500.00"))
        self.assertEqual(out["carryover"]["9"], D("1500.00"))
        self.assertEqual(out["lines"]["14"], D("0.00"))

    def test_refusals(self):
        for kw in ({"reviewed": False}, {"distributes_all_income": None}, {"credits": "1"},
                   {"capital": {"3": "-1"}}, {"capital": {"11": "1"}}, {"credited_to_next_year": "1"}):
            with self.subTest(kw=kw), self.assertRaises(DiagnosticError):
                run(**kw)
        with self.assertRaises(DiagnosticError):
            run({"3": "1"})


if __name__ == "__main__":
    unittest.main()
