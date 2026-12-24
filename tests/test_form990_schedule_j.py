"""Hand-checked synthetic tests for Schedule J (Form 990) Part II."""
import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form990_schedule_j import part1_and_3, part2

D = Decimal


def row(bi="0", bii="0", biii="0", c="0", d="0", f="0"):
    return {"B(i)": bi, "B(ii)": bii, "B(iii)": biii, "C": c, "D": d, "F": f}


def person(**kw):
    p = {"name": "Synthetic Director", "i": row("150000", "10000", "5000", "8000", "2000", "5000"),
         "ii": row("12000"), "part7_d": "165000", "part7_e": "0",
         "related_excluded_from_e": "12000"}
    p.update(kw)
    return p


class ScheduleJTests(unittest.TestCase):
    def test_totals(self):
        out = part2([person()], reviewed=True)
        self.assertEqual(out["persons"][0]["i"]["E"], D("175000.00"))  # 165,000 + 8,000 + 2,000
        self.assertEqual(out["totals"]["E"], D("187000.00"))
        self.assertEqual(out["totals"]["F"], D("5000.00"))

    def test_refusals(self):
        for p in (person(part7_d="164999"), person(related_excluded_from_e="0"), person(name=""),
                  person(ii=row("12000", f="12001")), person(ii={"B(i)": "12000"})):
            with self.subTest(p=p), self.assertRaises(DiagnosticError):
                part2([p], reviewed=True)
        with self.assertRaises(DiagnosticError):
            part2([], reviewed=True)
        with self.assertRaises(DiagnosticError):
            part2([person()], reviewed=False)


class ScheduleJPart1Tests(unittest.TestCase):
    ANSWERS = {"1a": [], "3": ["compensation_committee"], "4a": True, "4b": False, "4c": False,
               "5a": False, "5b": False, "6a": False, "6b": False, "7": False, "8": False}

    def run_it(self, answers=None, c3=True, lines=("4a",)):
        return part1_and_3(answers or dict(self.ANSWERS),
                           explanations=[{"line": ln, "text": "synthetic"} for ln in lines],
                           section_501c3_c4_c29=c3, reviewed=True)

    def test_accepted(self):
        self.assertEqual(self.run_it()["part1"]["3"], ("compensation_committee",))
        short = {k: self.ANSWERS[k] for k in ("1a", "3", "4a", "4b", "4c")}
        self.assertNotIn("5a", self.run_it(short, c3=False)["part1"])

    def test_refusals(self):
        for kw in ({"lines": ()}, {"c3": False},  # missing Part III; lines 5-8 not for this filer
                   {"answers": dict(self.ANSWERS, **{"1a": ["personal_services"]})},  # 1b, 2 missing
                   {"answers": dict(self.ANSWERS, **{"8": True}), "lines": ("4a", "8")}):  # 9 missing
            with self.subTest(kw=kw), self.assertRaises(DiagnosticError):
                self.run_it(**kw)


if __name__ == "__main__":
    unittest.main()
