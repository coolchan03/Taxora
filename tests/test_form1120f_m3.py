"""Schedule M-3 (Form 1120-F) 2025 arithmetic and adapter tests (synthetic)."""
import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from niche_pins import assert_pinned
from taxora import form1120f_m3 as m3
from taxora import form_screens, niche_calcs_intl as nc
from taxora.print_from_calc import entry_values


def row(a, b="0", c="0", d="0", e="0"):
    return {"a": a, "b": b, "c": c, "d": d, "e": e}


# Part I: 92,000 + 3,000 - 2,000 + 1,000 - 500 - 4,000 + 500 + 5,000 = 95,000.
PART1 = {
    "4": "92000", "5a": "3000", "5b": "-2000", "5c": "1000", "5d": "-500",
    "6": "0", "7a": "-4000", "7b": "0", "8": "500", "9": "5000", "10": "0",
}

# Part II detail rows and Part III detail rows for the reconciliation tests.
PART2 = {
    "1": row("100000", "0", "0", "-10000", "90000"),
    "24": row("4000", "500", "0", "-500", "4000"),
    "27": row("2000", "0", "0", "0", "2000"),
}
PART3 = {
    "1": row("10000", "0", "10000", "0", "0"),
    "27": row("1000", "0", "1000", "0", "0"),
}


class SourcePinTests(unittest.TestCase):
    def test_sources_are_pinned(self):
        assert_pinned(self, m3)
        self.assertEqual(m3.TAX_YEAR, 2025)


class Part1Tests(unittest.TestCase):
    def test_part1_line11_combines_lines_4_through_10(self):
        parsed, line11 = m3.part1_line11(PART1)
        self.assertEqual(line11, D("95000.00"))
        self.assertEqual(parsed["5b"], D("-2000.00"))
        self.assertEqual(parsed["7a"], D("-4000.00"))

    def test_omitted_part1_lines_count_as_zero(self):
        _, line11 = m3.part1_line11({"4": "100.00", "10": "2.00"})
        self.assertEqual(line11, D("102.00"))

    def test_part1_unknown_line_and_bad_amount_refuse(self):
        with self.assertRaisesRegex(ValueError, "not an entry line"):
            m3.part1_line11({"11": "100.00"})
        with self.assertRaisesRegex(ValueError, "not a dollar amount"):
            m3.part1_line11({"4": "1.234"})


class Part2Part3Tests(unittest.TestCase):
    def test_totals_and_inverse(self):
        parsed2, totals = m3.part2_totals(PART2, PART3)
        parsed3, total33 = m3.part3_total(PART3)
        self.assertEqual(total33, {"a": D("11000.00"), "b": D("0.00"),
                                   "c": D("11000.00"), "d": D("0.00"), "e": D("0.00")})
        self.assertEqual(totals["25"], {"a": D("104000.00"), "b": D("500.00"),
                                        "c": D("0.00"), "d": D("-10500.00"), "e": D("94000.00")})
        # Line 26 is the inverse of Part III line 33 in every column.
        self.assertEqual(totals["26"], {"a": D("-11000.00"), "b": D("0.00"),
                                        "c": D("-11000.00"), "d": D("0.00"), "e": D("0.00")})
        self.assertEqual(totals["27"], row_value("2000", "0", "0", "0", "2000"))
        # Line 28 combines lines 25 through 27.
        self.assertEqual(totals["28"], {"a": D("95000.00"), "b": D("500.00"),
                                        "c": D("-11000.00"), "d": D("-10500.00"),
                                        "e": D("96000.00")})

    def test_row_requires_all_five_columns(self):
        with self.assertRaisesRegex(ValueError, "missing column"):
            m3.part2_totals({"1": {"a": "1", "b": "0", "c": "0", "d": "0"}}, {})
        with self.assertRaisesRegex(ValueError, "unknown column"):
            m3.part2_totals({"1": {"a": "1", "b": "0", "c": "0", "d": "0", "e": "1", "f": "0"}}, {})

    def test_computed_rows_and_unknown_rows_refuse(self):
        for key in ("25", "26", "28"):
            with self.subTest(line=key):
                with self.assertRaisesRegex(ValueError, "is computed"):
                    m3.part2_totals({key: row("1")}, {})
        with self.assertRaisesRegex(ValueError, "is computed"):
            m3.part3_total({"33": row("1")})
        with self.assertRaisesRegex(ValueError, "not a printed detail row"):
            m3.part2_totals({"99": row("1")}, {})
        with self.assertRaisesRegex(ValueError, "not a printed detail row"):
            m3.part3_total({"26f": row("1")})

    def test_line27_takes_equal_columns_a_and_e_only(self):
        with self.assertRaisesRegex(ValueError, "column \\(b\\) must be zero"):
            m3.part2_totals({"27": row("10", "1", "0", "0", "10")}, {})
        with self.assertRaisesRegex(ValueError, "must be equal"):
            m3.part2_totals({"27": row("10", "0", "0", "0", "9")}, {})

    def test_tie_diagnostics(self):
        _, totals = m3.part2_totals(PART2, PART3)
        self.assertEqual(m3.tie_part2(totals, part1_line11_value="95000",
                                      form1120f_line29="96000"), [])
        diags = m3.tie_part2(totals, part1_line11_value="94000",
                             form1120f_line29="97000")
        self.assertEqual(len(diags), 2)
        self.assertIn("Part I line 11", diags[0].line)
        self.assertIn("page 5 line 29", diags[1].line)

    def test_part3_26_subrows_are_separate_rows(self):
        rows = {"26a": row("600"), "26b": row("100", "0", "0", "300", "300"),
                "26c": row("0", "20", "-30", "0", "-10"), "31": row("0", "0", "0", "80", "80")}
        _, total = m3.part3_total(rows)
        self.assertEqual(total["a"], D("700.00"))
        self.assertEqual((total["b"], total["c"], total["d"], total["e"]),
                         (D("20.00"), D("-30.00"), D("380.00"), D("370.00")))


def row_value(*values):
    return dict(zip("abcde", (D(str(v)) for v in values)))


class ReconcileTests(unittest.TestCase):
    def test_full_reconciliation_with_page1_lines(self):
        result = m3.reconcile(part1=PART1, part2=PART2, part3=PART3,
                              form1120f_line29="96000", reviewed=True)
        self.assertTrue(result["parts_ii_iii_completed"])
        self.assertEqual(result["line11"], D("95000.00"))
        self.assertEqual(result["part2_totals"]["28"]["a"], D("95000.00"))
        self.assertEqual(result["part2_totals"]["28"]["e"], D("96000.00"))
        self.assertEqual(result["part3_totals"]["33"]["c"], D("11000.00"))
        self.assertEqual(result["lines"]["4"], D("92000.00"))
        self.assertNotIn("10", result["lines"])
        self.assertEqual(result["part1"]["10"], D("0.00"))
        values, unmapped = entry_values("1120fm3", result, page=1)
        self.assertEqual(values["1120fm3:p1:4"], "92000.00")
        self.assertEqual(values["1120fm3:p1:5b"], "-2000.00")
        self.assertEqual(values["1120fm3:p1:9"], "5000.00")
        self.assertEqual(values["1120fm3:p1:11"], "95000.00")
        self.assertNotIn("line11", unmapped)
        # Line 10 keeps screen key w6 because form_calcs reads w6 as an entry line.
        self.assertIn("1120fm3:p1:w6", {f.name for s in form_screens.sections_for("1120fm3") for f in s.fields})
        self.assertNotIn("1120fm3:p1:10", values)

    def test_part2_and_part3_rows_and_totals_write_back_to_the_screen(self):
        result = m3.reconcile(part1=PART1, part2=PART2, part3=PART3,
                              form1120f_line29="96000", reviewed=True)
        page2, _ = entry_values("1120fm3", result, page=2)
        self.assertEqual([page2[f"1120fm3:p2:1.{c}"] for c in "abcde"],
                         ["100000.00", "0.00", "0.00", "-10000.00", "90000.00"])
        self.assertNotIn("1120fm3:p2:24.a", page2)   # line 24 is printed on page 3
        page3, _ = entry_values("1120fm3", result, page=3)
        self.assertEqual([page3[f"1120fm3:p3:24.{c}"] for c in "abcde"],
                         ["4000.00", "500.00", "0.00", "-500.00", "4000.00"])
        self.assertEqual([page3[f"1120fm3:p3:25.{c}"] for c in "abcde"],
                         ["104000.00", "500.00", "0.00", "-10500.00", "94000.00"])
        self.assertEqual([page3[f"1120fm3:p3:27.{c}"] for c in "abcde"],
                         ["2000.00", "0.00", "0.00", "0.00", "2000.00"])
        self.assertEqual(page3["1120fm3:p3:28.a"], "95000.00")
        self.assertEqual(page3["1120fm3:p3:28.e"], "96000.00")
        # Part III row 1 is printed on page 3 and uses upper-case column suffixes.
        self.assertEqual([page3[f"1120fm3:p3:1.{c}"] for c in "ABCDE"],
                         ["10000.00", "0.00", "10000.00", "0.00", "0.00"])
        page4, _ = entry_values("1120fm3", result, page=4)
        self.assertEqual([page4[f"1120fm3:p4:27.{c}"] for c in "ABCDE"],
                         ["1000.00", "0.00", "1000.00", "0.00", "0.00"])
        self.assertEqual([page4[f"1120fm3:p4:33.{c}"] for c in "ABCDE"],
                         ["11000.00", "0.00", "11000.00", "0.00", "0.00"])
        self.assertNotIn("1120fm3:p4:1.A", page4)    # Part III row 1 is on page 3
        # The same printed line number in Part II and Part III stays distinct.
        self.assertNotIn("1120fm3:p3:1.a", page3)
        self.assertNotIn("1120fm3:p3:1.A", page2)
        # Screen and print round trip use the same checked widgets.
        self.assertEqual(form_screens.print_values("1120fm3", {"1120fm3:p2:1.a": "100000.00"}),
                         {(2, "1.a"): "100000.00"})
        mapped = json.loads(Path("data/pdf_field_maps/1120fm3-2025.json").read_text())["mapped"]
        for page, key, widget in (
                (2, "p2:8.d", "Ln8_Row[0].R1[0]"), (2, "p2:8.e", "Ln8_Row[0].R2[0]"),
                (3, "p3:4.E", "Ln4_Row[0].R12[0]"), (4, "p4:26c.B", "Ln26c_Row[0].f4_73[0]"),
                (1, "p1:11", "f1_18[0]")):
            self.assertIn(widget, mapped[key], (page, key))
        for key in ("p2:1.a", "p2:21b.e", "p3:21c.a", "p3:28.e", "p3:1.A", "p3:12.E", "p4:13.A", "p4:33.E"):
            self.assertIn(key, mapped)

    def test_line11_mismatch_refuses(self):
        with self.assertRaisesRegex(ValueError, "does not equal Part I line 11"):
            m3.reconcile(part1={"4": "90000"}, part2=PART2, part3=PART3, reviewed=True)

    def test_page5_line29_mismatch_refuses(self):
        with self.assertRaisesRegex(ValueError, "page 5 line 29"):
            m3.reconcile(part1=PART1, part2=PART2, part3=PART3,
                         form1120f_line29="96001", reviewed=True)

    def test_part1_only_path_is_allowed(self):
        result = m3.reconcile(part1=PART1, reviewed=True)
        self.assertFalse(result["parts_ii_iii_completed"])
        self.assertIsNone(result["part2_totals"])
        self.assertEqual(result["line11"], D("95000.00"))

    def test_reviewed_gate_and_blank_input(self):
        with self.assertRaisesRegex(ValueError, "not reviewed"):
            m3.reconcile(part1=PART1)
        with self.assertRaisesRegex(ValueError, "No Schedule M-3"):
            m3.reconcile(reviewed=True)
        with self.assertRaisesRegex(ValueError, "mapping"):
            m3.reconcile(part1=["4"], reviewed=True)


class AdapterTests(unittest.TestCase):
    def answers(self):
        return {"part2": json.dumps(PART2), "part3": json.dumps(PART3),
                "line10": "0", "form1120f_line29": "96000"}

    def test_screen_entries_and_json_answers(self):
        entries = {key: value for key, value in PART1.items() if key != "10"}
        result = nc.form1120fm3(entries, self.answers())
        self.assertEqual(result["line11"], D("95000.00"))
        self.assertEqual(result["part1"]["10"], D("0.00"))
        self.assertEqual(result["part2_totals"]["28"]["a"], D("95000.00"))

    def test_line10_from_positional_screen_field_w6(self):
        entries = {key: value for key, value in PART1.items() if key != "10"}
        entries["w6"] = "25"
        part2 = {**PART2, "27": row("2025", "0", "0", "0", "2025")}
        answers = {"part2": part2, "part3": PART3, "form1120f_line29": "96025"}
        result = nc.form1120fm3(entries, answers)
        self.assertEqual(result["part1"]["10"], D("25.00"))
        self.assertEqual(result["part1"]["11"], D("95025.00"))
        self.assertEqual(result["part2_totals"]["28"]["a"], D("95025.00"))

    def test_conflicting_line10_and_unknown_answers_refuse(self):
        entries = {key: value for key, value in PART1.items() if key != "10"}
        entries["w6"] = "25"
        with self.assertRaisesRegex(ValueError, "more than once"):
            nc.form1120fm3(entries, {"part2": PART2, "part3": PART3, "line10": "30",
                                     "form1120f_line29": "96000"})
        with self.assertRaisesRegex(ValueError, "Unknown Calculate answer"):
            nc.form1120fm3(entries, {"part2": PART2, "part3": PART3, "bogus": "1"})

    def test_blank_inputs_refuse(self):
        with self.assertRaises(ValueError):
            nc.form1120fm3({}, {})
        with self.assertRaises(ValueError):
            nc.form1120fm3({}, [])


if __name__ == "__main__":
    unittest.main()
