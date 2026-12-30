"""Schedule M-3 (Form 1120-L): Part I/II/III arithmetic, ties, refusals and screen writeback."""
import unittest

from taxora import form1120l_m3 as m
from taxora import form_screens, print_from_calc
from taxora.diagnostics import DiagnosticError

PART2 = {"1": {"a": "1000", "b": "0", "c": "0", "d": "1000"}}
PART3 = {"1": {"a": "100", "b": "0", "c": "0", "d": "100"}}


class PartI(unittest.TestCase):
    def test_line11_sums_signed_lines(self):
        parsed, total = m.part1_line11({"4a": "1000", "5a": "-200", "10b": "50"})
        self.assertEqual(str(total), "850.00")
        self.assertEqual(str(parsed["7a"]), "0.00")

    def test_line11_refuses_computed_or_unknown_lines(self):
        for line in ("11", "1a", "bogus"):
            with self.assertRaises(ValueError) as caught:
                m.part1_line11({line: "1"})
            self.assertEqual(caught.exception.code if hasattr(caught.exception, "code") else "refused", "refused")


class PartsIIIII(unittest.TestCase):
    def test_totals_and_ties(self):
        result = m.reconcile(part1={"4a": "900"}, part2=PART2, part3=PART3,
                             form1120l_line20="900", reviewed=True)
        self.assertEqual(str(result["line11"]), "900.00")
        self.assertEqual(str(result["part2_totals"]["26"]["a"]), "1000.00")
        self.assertEqual(str(result["part2_totals"]["27"]["a"]), "-100.00")
        self.assertEqual(str(result["part2_totals"]["30"]["a"]), "900.00")
        self.assertEqual(str(result["part3_totals"]["40"]["A"] if "A" in result["part3_totals"]["40"] else result["part3_totals"]["40"]["a"]), "100.00")
        self.assertEqual(result["lines"]["1.a"], result["part2_rows"]["1"]["a"])
        self.assertEqual(result["lines"]["1.A"], result["part3_rows"]["1"]["a"])
        self.assertEqual(result["lines"]["40.A"], result["part3_totals"]["40"]["a"])

    def test_line28_no_differences_check(self):
        bad = {**PART2, "28": {"a": "10", "b": "1", "c": "0", "d": "10"}}
        with self.assertRaises(DiagnosticError):
            m.reconcile(part1={"4a": "900"}, part2=bad, part3=PART3, reviewed=True)
        bad = {**PART2, "28": {"a": "10", "b": "0", "c": "0", "d": "11"}}
        with self.assertRaises(DiagnosticError):
            m.reconcile(part1={"4a": "900"}, part2=bad, part3=PART3, reviewed=True)

    def test_tie_refuses_mismatch(self):
        with self.assertRaises(DiagnosticError):
            m.reconcile(part1={"4a": "800"}, part2=PART2, part3=PART3, reviewed=True)
        with self.assertRaises(DiagnosticError):
            m.reconcile(part1={"4a": "900"}, part2=PART2, part3=PART3, form1120l_line20="800", reviewed=True)

    def test_row_refusals(self):
        with self.assertRaises(ValueError):
            m.reconcile(part1={}, part2={"26": PART2["1"]}, reviewed=True)
        with self.assertRaises(ValueError):
            m.reconcile(part1={}, part2={"1": {"a": "1", "b": "0", "c": "0"}}, reviewed=True)
        with self.assertRaises(ValueError):
            m.reconcile(part1={}, part2={"1": {**PART2["1"], "e": "0"}}, reviewed=True)
        with self.assertRaises(ValueError):
            m.reconcile(part1={}, part2={}, reviewed=True)


class AdapterAndPrint(unittest.TestCase):
    def test_calculate_merges_screen_and_answers(self):
        result = m.calculate({"4a": "900"}, {"part2": PART2, "part3": PART3,
                                             "form1120l_line20": "900"})
        self.assertEqual(str(result["line11"]), "900.00")
        values, unmapped = print_from_calc.entry_values("1120lm3", result)
        self.assertEqual(values["1120lm3:p1:11"], "900.00")
        self.assertEqual(values["1120lm3:p2:30.a"], "900.00")
        self.assertEqual(values["1120lm3:p3:40.A"], "100.00")
        self.assertIn("1120lm3:p2:1.a", values)
        self.assertIn("1120lm3:p3:1.A", values)

    def test_conflicting_part1_and_unknown_answers_refused(self):
        with self.assertRaises(ValueError):
            m.calculate({"4a": "900"}, {"part1": {"4a": "800"}})
        with self.assertRaises(ValueError):
            m.calculate({"4a": "900"}, {"bogus": "1"})

    def test_screen_and_map_are_live(self):
        self.assertIn("1120lm3", form_screens.available_forms())
        fields = [f for s in form_screens.sections_for("1120lm3") for f in s.fields]
        self.assertEqual(len(fields), 383)
        kinds = {f.name: f.kind for f in fields}
        self.assertEqual(kinds["1120lm3:p1:name"], "text")
        self.assertEqual(kinds["1120lm3:p1:4a"], "money")
        self.assertEqual(kinds["1120lm3:p2:1.a"], "money")
        self.assertEqual(kinds["1120lm3:p3:1.A"], "money")


if __name__ == "__main__":
    unittest.main()
