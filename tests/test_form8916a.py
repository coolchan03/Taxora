"""Form 8916-A (Rev. November 2019) with IRS ATS Form 1120-S scenario 7 (Tree Fixr Upper, Inc.).

Scenario 7 (ty25-f1120s-ats-scenario07-08012025.pdf, IRS test data) gives Part II line 5 other interest
income 2,500,000 and Part III line 1 interest expense from hybrid securities 120,440, which match its
Schedule M-3 Part II line 11 and Part III line 26. Its Part I lines (1: -259,903,564; 2b: -13,964; 2h: -21,000;
7: -1,599,276,464) add to -1,859,214,992, while it prints -1,859,214,922 on line 8 and -1,860,100,750 on
Schedule M-3 line 15, so the tie test uses the lines' own sum on line 15.
"""
import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora import form8916a
from taxora.diagnostics import DiagnosticError
from taxora.form8916a import PART1, PART2, PART3, build, tie_to_schedule_m3

Z = {"a": "0", "b": "0", "c": "0", "d": "0"}


def same(v):
    return {"a": v, "b": "0", "c": "0", "d": v}


def scenario7():
    p1 = {k: dict(Z) for k in PART1}
    p1.update({"1": same("-259903564"), "2b": same("-13964"), "2h": same("-21000"), "7": same("-1599276464")})
    p2 = {k: dict(Z) for k in PART2}
    p2["5"] = same("2500000")
    p3 = {k: dict(Z) for k in PART3}
    p3["1"] = same("120440")
    return p1, p2, p3


class Scenario7(unittest.TestCase):
    def test_totals_and_ties(self):
        p1, p2, p3 = scenario7()
        r = build(part1=p1, part2=p2, part3=p3)
        self.assertEqual(r["part1"]["8"]["d"], D("-1859214992.00"))
        self.assertEqual((r["part2"]["6"]["a"], r["part3"]["5"]["d"]), (D("2500000.00"), D("120440.00")))
        m3_2 = {"11": same("2500000"), "15": same("-1859214992")}
        m3_3 = {"26": same("120440")}
        self.assertTrue(tie_to_schedule_m3(r, return_form="1120-S", m3_part2=m3_2, m3_part3=m3_3))
        with self.assertRaises(DiagnosticError):
            tie_to_schedule_m3(r, return_form="1120-S", m3_part2=dict(m3_2, **{"15": same("-1860100750")}),
                               m3_part3=m3_3)
        with self.assertRaises(DiagnosticError):
            tie_to_schedule_m3(r, return_form="1065", m3_part2=m3_2, m3_part3=m3_3)   # 1065 uses line 27

    def test_row_rule_and_reserved_line(self):
        p1, p2, p3 = scenario7()
        p1["2a"] = {"a": "-100", "b": "-20", "c": "0", "d": "-100"}
        with self.assertRaises(DiagnosticError):
            build(part1=p1, part2=p2, part3=p3)
        p1["2a"] = dict(Z)
        p1["2i"] = same("-1")
        with self.assertRaises(DiagnosticError):
            build(part1=p1, part2=p2, part3=p3)

    def test_pin(self):
        data = Path(__file__).resolve().parents[1] / "data" / "irs-niche-2025-pdf-sha256.json"
        pins = {i["file"]: i["sha256"] for i in json.loads(data.read_text())["files"]}
        for name, digest in form8916a.SOURCES.items():
            self.assertEqual(pins[name], digest)


if __name__ == "__main__":
    unittest.main()


class InTheReturns(unittest.TestCase):
    """Form 8916-A joined to the Form 1120-S and Form 1065 returns (synthetic): the M-3 lines 11 and 15 and the
    interest expense line must equal its totals; without it, total assets of $50 million or more leave an open
    item."""
    def test_1120s(self):
        from test_form1120s_m3 import ats5, part1, parts23, rebuild
        q = ats5()
        del q["schedule_m1"]
        p2, p3 = parts23()
        p2["25"] = {"a": "97700", "b": "0", "c": "0", "d": "97700"}
        p2["11"] = same("2500")
        p2["15"] = same("-100")
        p3["26"] = same("100")
        q["schedule_m3"] = {"part1": part1(), "part2": p2, "part3": p3}
        f1, f2, f3 = ({k: dict(Z) for k in keys} for keys in (PART1, PART2, PART3))
        f1["7"], f2["5"], f3["4"] = same("-100"), same("2500"), same("100")
        q["form_8916a"] = {"part1": f1, "part2": f2, "part3": f3}
        r = rebuild(q)
        self.assertEqual(r["form_8916a"]["part2"]["6"]["d"], D("2500.00"))
        f2["5"] = same("2501")
        with self.assertRaises(DiagnosticError):
            rebuild(q)

    def test_1065(self):
        from test_form1065_m3_return import part1, parts23, return_input
        from taxora.form1065_return import build as build1065
        q = return_input()
        del q["schedule_m1"]
        p2, p3 = parts23()
        q["schedule_m3"] = {"part1": part1(), "part2": p2, "part3": p3}
        f1, f2, f3 = ({k: dict(Z) for k in keys} for keys in (PART1, PART2, PART3))
        q["form_8916a"] = {"part1": f1, "part2": f2, "part3": f3}
        r = build1065(q)
        self.assertEqual(r["forms"]["form_8916a"]["part3"]["5"]["a"], D("0.00"))
        # Form 8916-A (Rev. November 2019) and Schedule M-3 (Form 1065) (Rev. December 2021) serve 2024 too.
        self.assertEqual(build1065(q, tax_year=2024)["forms"]["form_8916a"]["part3"]["5"]["a"], D("0.00"))
        f3["4"] = same("5")
        with self.assertRaises(DiagnosticError):
            build1065(q)
