"""Form 8865 (2025) Schedule K, Schedule L and Schedule K-1 Part III amounts (synthetic)."""
import unittest
from decimal import Decimal as D

from taxora import form8865
from taxora.diagnostics import DiagnosticError
from taxora.form8865_schedules import schedule_k, schedule_l, schedules_k1

B = form8865.schedule_b({"1a": "1000", "1b": "100", "2": "300", "7": "-50", "9": "200"}, reviewed=True)


class ScheduleK(unittest.TestCase):
    def test_lines_and_k1_split(self):
        k = schedule_k({"3a": "500", "3b": "120", "4a": "60", "4b": "40", "5": "100.01"}, schedule_b=B, reviewed=True)
        self.assertEqual(k["lines"]["1"], B["lines"]["22"])
        self.assertEqual((k["lines"]["3c"], k["lines"]["4c"]), (D("380.00"), D("100.00")))
        k1 = schedules_k1(k, {"P1": {"numerator": 1, "denominator": 2}, "P2": {"numerator": 1, "denominator": 2}})
        self.assertEqual(k1["P1"]["5"] + k1["P2"]["5"], D("100.01"))
        self.assertEqual(k1["P1"]["3c"], D("190.00"))

    def test_refusals(self):
        with self.assertRaises(DiagnosticError):
            schedule_k({"1": "5"}, schedule_b=B, reviewed=True)          # line 1 comes from Schedule B
        with self.assertRaises(DiagnosticError):
            schedule_k({"6a": "10", "6b": "20"}, schedule_b=B, reviewed=True)
        k = schedule_k({}, schedule_b=B, reviewed=True)
        with self.assertRaises(DiagnosticError):
            schedules_k1(k, {"P1": {"numerator": 1, "denominator": 3}})


class ScheduleL(unittest.TestCase):
    def test_balanced(self):
        assets = {line: "0" for line in ("1", "2a", "2b", "3", "4", "5", "6", "7a", "7b", "8", "9a", "9b", "10a",
                                         "10b", "11", "12a", "12b", "13")}
        assets.update({"1": "500", "9a": "1000", "9b": "200"})
        liab = {line: "0" for line in ("15", "16", "17", "18", "19a", "19b", "20", "21")}
        liab.update({"15": "300", "21": "1000"})
        self.assertEqual(schedule_l(assets=assets, liabilities_capital=liab, reviewed=True)["lines"]["14"], D("1300"))
        liab["21"] = "900"
        with self.assertRaises(Exception):
            schedule_l(assets=assets, liabilities_capital=liab, reviewed=True)


if __name__ == "__main__":
    unittest.main()


class K2Parts(unittest.TestCase):
    def test_parts_through_the_1065_modules(self):
        from taxora.form8865_schedules import k2_parts
        from test_k2_part5 import row as dist_row
        from test_k2_part7 import row as pfic_row
        shares = {"P1": {"numerator": 1, "denominator": 2}, "P2": {"numerator": 1, "denominator": 2}}
        out = k2_parts({"part2": {"items": [{"line": "1", "column": "d", "amount": "1001.00", "country": "CA"}]},
                        "part5": {"rows": [dist_row()], "reviewed": True, "pfic_as_to_partner": {"P1": False, "P2": False}},
                        "part7": {"rows": [pfic_row()]}}, shares)
        self.assertEqual([out["part2"]["k3"][p]["lines"]["1"]["total"]["d"] for p in ("P1", "P2")],
                         [D("500.50"), D("500.50")])
        self.assertEqual(set(out), {"part2", "part5", "part7"})
        with self.assertRaises(DiagnosticError):
            k2_parts({"part9": {}}, shares)
        with self.assertRaises(DiagnosticError):
            k2_parts({"part2": {}}, shares)


class K2PartI(unittest.TestCase):
    """Part I boxes (f8865sk2/sk3--2025 page 1): box 7 reserved, box 12 other international items."""
    def test_boxes(self):
        from taxora.form8865_schedules import k2_parts
        shares = {"P1": {"numerator": 1, "denominator": 2}, "P2": {"numerator": 1, "denominator": 2}}
        ok = {"attached": True, "reviewed": True}
        out = k2_parts({"part1": {"k2": {"10": ok, "12": ok}, "k3": {"P1": {"6": ok}}}}, shares)["part1"]
        self.assertEqual([b["box"] for b in out["k2"]], ["10", "12"])
        self.assertEqual(out["k2"][1]["caption"], "Other international items")
        self.assertEqual(out["k3"]["P1"][0]["caption"], "Section 267A disallowed deduction")
        for bad in ({"k2": {"7": ok}}, {"k2": {"13": ok}}, {"k2": {"1": {"attached": True, "reviewed": False}}},
                    {"k3": {"P9": {"1": ok}}}):
            from taxora.individual_payroll import WorkpaperError
            with self.assertRaises((DiagnosticError, WorkpaperError)):
                k2_parts({"part1": bad}, shares)


class K2PartVIII(unittest.TestCase):
    def test_beat_through_the_1065_part_ix(self):
        from taxora.form8865_schedules import k2_parts
        from taxora.k2_part9 import build
        from test_k2_part9 import SHARES, q
        shares = {p: {"numerator": f.numerator, "denominator": f.denominator} for p, f in SHARES.items()}
        self.assertEqual(k2_parts({"part8": q()}, shares)["part8"], build(q(), shares))
