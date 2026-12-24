"""Schedule D (Form 1120-S) 2025 Parts I and II, and its tie to Schedule K lines 7, 8a and 10 code S.

Synthetic figures. Sources: 2025 Schedule D (Form 1120-S) and its instructions; 2025 i1120s lines 7, 8a
and 10 (code S, non-portfolio capital gain (loss)).
"""
from decimal import Decimal as D
import unittest

from taxora.form1120s_schedule_d import calculate
from taxora.individual_payroll import WorkpaperError
from test_form1120s_return import ats5, rebuild


def raw(**over):
    out = {"1a": {"d": "12000.00", "e": "15000.00"}, "8b": {"d": "40000.00", "e": "31000.00", "g": "-500.00"},
           "13": "1200.00"}
    out.update(over)
    return out


class Parts1And2(unittest.TestCase):
    def test_hand_checked_totals(self):
        # Line 7: 12,000 - 15,000 = -3,000. Line 15: 40,000 - 31,000 - 500 + 1,200 = 9,700.
        r = calculate(raw())
        self.assertEqual((r["7"], r["15"]), (D("-3000.00"), D("9700.00")))
        self.assertEqual(r["schedule_k"], {"7": D("-3000.00"), "8a": D("9700.00"), "10_code_S": D("0.00")})

    def test_built_in_gains_tax_and_non_portfolio_part(self):
        # Line 14 takes 700 of a 900 line 23b tax: line 15 = 9,700 - 700 = 9,000; 2,000 is non-portfolio.
        r = calculate(raw(**{"14": "700.00", "non_portfolio_15": "2000.00"}), line23b=D("900.00"))
        self.assertEqual(r["schedule_k"]["8a"], D("7000.00"))
        self.assertEqual(r["schedule_k"]["10_code_S"], D("2000.00"))

    def test_refusals(self):
        for bad, l23b in ((raw(**{"1a": {"d": "1", "e": "1", "g": "1"}}), None),
                          (raw(**{"14": "700.00"}), None),
                          (raw(**{"14": "700.00"}), D("600.00")),
                          (raw(**{"non_portfolio_7": "1000.00"}), None),
                          (raw(**{"13": "-1.00"}), None)):
            with self.assertRaises(WorkpaperError):
                calculate(bad, line23b=l23b)


class TaxYear2024(unittest.TestCase):
    def test_same_lines_for_2024(self):
        # f1120ssd--2024 has the 2025 lines; only the digital asset boxes are new, and this module takes line totals.
        r24, r25 = calculate(raw(), tax_year=2024), calculate(raw())
        self.assertEqual(r24["lines"], r25["lines"])
        self.assertEqual(r24["tax_year"], 2024)
        self.assertIn("2024 Schedule D (Form 1120-S)", r24["source"])


class Collectibles(unittest.TestCase):
    # 2025 i1120s line 8b: the collectibles part of Schedule D line 15, plus look-through gain on the
    # sale of a partnership interest (Regulations 1.1(h)-1).
    def coll(self, **c):
        out = {"transactions": [{"line": "8b", "description": "Silver bullion", "d": "6000.00", "e": "2500.00",
                                 "g": "0"}],
               "line_8a": "0", "line_13": "200.00", "lookthrough_gain": "75.00"}
        out.update(c)
        return raw(collectibles=out)

    def test_line_8b(self):
        # 3,500.00 on the bullion + 200.00 of the capital gain distributions + 75.00 look-through gain.
        r = calculate(self.coll())
        self.assertEqual(r["collectibles"]["line_8b"], D("3775.00"))
        self.assertIsNone(calculate(raw())["collectibles"])

    def test_refusals(self):
        for bad in (self.coll(transactions=[{"line": "1b", "description": "Coin", "d": "1", "e": "0", "g": "0"}]),
                    self.coll(transactions=[{"line": "9", "description": "Coin", "d": "1", "e": "0", "g": "0"}]),
                    self.coll(transactions=[{"line": "8b", "description": "Coin", "d": "40000.01", "e": "0",
                                             "g": "0"}]),
                    self.coll(transactions=[{"line": "8b", "description": "", "d": "1", "e": "0", "g": "0"}]),
                    self.coll(line_13="1200.01"), self.coll(line_8a="5.00"), self.coll(lookthrough_gain="-1"),
                    raw(collectibles={"transactions": []})):
            with self.subTest(bad=bad["collectibles"]), self.assertRaises(WorkpaperError):
                calculate(bad)


class InTheReturn(unittest.TestCase):
    def test_schedule_k_must_match(self):
        q = ats5()
        w = q["allocation"]["workpaper"]
        self._set(w, {"7": "-3000", "8a": "3000"})
        r = rebuild(q)
        self.assertIn("Schedule K lines 7 and 8a", " ".join(r["open_items"]))
        q["schedule_d"] = {"1a": {"d": "12000", "e": "15000"}, "8b": {"d": "40000", "e": "37000"}}
        r = rebuild(q)
        self.assertEqual(r["schedule_d"]["15"], D("3000.00"))
        self.assertNotIn("Schedule K lines 7 and 8a", " ".join(r["open_items"]))
        q["schedule_d"]["8b"]["e"] = "36000"
        with self.assertRaises(WorkpaperError):
            rebuild(q)

    def test_line_8b_must_match_the_collectibles(self):
        q = ats5()
        w = q["allocation"]["workpaper"]
        self._set(w, {"7": "-3000", "8a": "3000", "8b": "1000"})
        q["schedule_d"] = {"1a": {"d": "12000", "e": "15000"}, "8b": {"d": "40000", "e": "37000"},
                           "collectibles": {"transactions": [{"line": "8b", "description": "Gold coins", "d": "2000",
                                                              "e": "1000", "g": "0"}],
                                            "line_8a": "0", "line_13": "0", "lookthrough_gain": "0"}}
        self.assertEqual(rebuild(q)["schedule_d"]["collectibles"]["line_8b"], D("1000.00"))
        q["schedule_d"]["collectibles"]["transactions"][0]["e"] = "1001"
        with self.assertRaisesRegex(WorkpaperError, "8b"):
            rebuild(q)

    def _set(self, w, lines):
        import test_form1120s_return as t
        base = {"1": "87920", "2": "3575", "11": "11463", "16a": "486", "16c": "486", "16d": "35987"}
        base.update(lines)
        fresh = t.workpaper(base, [t.period("2025-01-01", "2025-12-31", {"SH1": 50, "SH5": 50}, "stock-ledger")],
                            ["SH1", "SH5"], [t.payment("1", "SH1", "17993"), t.payment("2", "SH5", "17994")], "87920")
        w.clear(); w.update(fresh)


if __name__ == "__main__":
    unittest.main()
