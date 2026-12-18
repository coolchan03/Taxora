"""Text previews of 2025 Form 1065 Schedules L, M-1 and M-2 (synthetic amounts)."""
import unittest
from decimal import Decimal

from taxora.form1065_schedule_print import (
    SCHEDULE_L_CAPTIONS, render_schedule_l, render_schedule_m1, render_schedule_m2,
    schedule_l_print, schedule_m1_print, schedule_m2_print,
)
from taxora.form1065_schedules import SCHEDULE_L_ASSET_LINES, SCHEDULE_L_LIABILITY_LINES


def period(assets, liabilities):
    a = {line: "0" for line in SCHEDULE_L_ASSET_LINES}
    a.update(assets)
    lc = {line: "0" for line in SCHEDULE_L_LIABILITY_LINES}
    lc.update(liabilities)
    return {"assets": a, "liabilities_capital": lc}


BEGIN = period({"1": "1000", "2a": "500", "2b": "50", "9a": "1000", "9b": "200", "11": "100"},
               {"15": "400", "21": "1950"})
END = period({"1": "1500", "2a": "600", "2b": "60", "9a": "1000", "9b": "300", "11": "100"},
             {"15": "300", "19a": "200", "21": "2340"})


class ScheduleLPrintTests(unittest.TestCase):
    def test_columns_follow_the_printed_layout(self):
        model = schedule_l_print(beginning=BEGIN, end=END)
        rows = {r["line"]: r for r in model["rows"]}
        self.assertEqual([r["line"] for r in model["rows"]], [k for k, _ in SCHEDULE_L_CAPTIONS])
        # Gross line in the inner column, contra line carries allowance and net.
        self.assertEqual((rows["2a"]["a"], rows["2a"]["b"]), (Decimal("500.00"), None))
        self.assertEqual((rows["2b"]["a"], rows["2b"]["b"]), (Decimal("50.00"), Decimal("450.00")))
        self.assertEqual((rows["9b"]["c"], rows["9b"]["d"]), (Decimal("300.00"), Decimal("700.00")))
        self.assertEqual(rows["14"]["b"], Decimal("2350.00"))
        self.assertEqual(rows["14"]["d"], Decimal("2840.00"))
        self.assertEqual(rows["22"]["d"], Decimal("2840.00"))
        self.assertTrue(model["balanced"])

    def test_rendered_text_shows_captions_and_totals(self):
        text = render_schedule_l(schedule_l_print(beginning=BEGIN, end=END))
        self.assertIn("Loans from partners (or persons related to", text)
        self.assertIn("Total liabilities and capital", text)
        self.assertIn("2840.00", text)
        self.assertIn("not a fileable government copy", text)
        self.assertNotIn("does not equal", text)

    def test_unbalanced_period_is_flagged(self):
        bad = period({"1": "100"}, {"21": "90"})
        model = schedule_l_print(beginning=BEGIN, end=bad)
        self.assertFalse(model["balanced"])
        self.assertEqual(len(model["diagnostics"]), 1)
        self.assertIn("does not equal line 22", render_schedule_l(model))

    def test_missing_period_parts_are_refused(self):
        with self.assertRaisesRegex(ValueError, "end of year"):
            schedule_l_print(beginning=BEGIN, end={"assets": END["assets"]})


class ScheduleM1M2PrintTests(unittest.TestCase):
    def test_m1_print_keeps_every_line(self):
        model = schedule_m1_print(net_income_per_books="10000", income_on_k_not_books="500",
                                  guaranteed_payments="2000", depreciation_book_not_k="300",
                                  travel_entertainment_book_not_k="100", tax_exempt_interest="250",
                                  depreciation_k_not_book="150")
        self.assertEqual(model["lines"]["9"], Decimal("12500.00"))
        text = render_schedule_m1(model)
        self.assertIn("Guaranteed payments (other than health insurance)", text)
        self.assertIn("Tax-exempt interest $", text)
        self.assertIn("12500.00", text)

    def test_m2_print_and_missing_input_refused(self):
        model = schedule_m2_print(beginning="1950", contrib_cash="100", contrib_property="0",
                                  net_income="12500", other_increases="0", distributions_cash="12210",
                                  distributions_property="0", other_decreases="0")
        self.assertEqual(model["lines"]["9"], Decimal("2340.00"))
        text = render_schedule_m2(model)
        self.assertIn("Capital contributed: Cash", text)
        self.assertIn("Balance at end of year. Subtract line 8 from line 5", text)
        with self.assertRaisesRegex(ValueError, "Missing"):
            schedule_m2_print(beginning=None, contrib_cash="0", contrib_property="0", net_income="0",
                              other_increases="0", distributions_cash="0", distributions_property="0",
                              other_decreases="0")


if __name__ == "__main__":
    unittest.main()


class SchedulePrintCliTests(unittest.TestCase):
    def _run(self, data):
        import contextlib, io, json, tempfile
        from pathlib import Path
        from taxora.__main__ import main
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "in.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = main(["--form1065-print", str(path)])
        return code, out.getvalue(), err.getvalue()

    def test_schedule_l_through_cli(self):
        code, out, err = self._run({"mode": "schedule_l", "inputs": {"beginning": BEGIN, "end": END}})
        self.assertEqual(code, 0, err)
        self.assertIn("Balance Sheets per Books", out)
        self.assertIn("2840.00", out)

    def test_unknown_m1_field_is_refused(self):
        with self.assertRaisesRegex(ValueError, "unknown field"):
            schedule_m1_print(net_income_per_books="1", bogus="2")
        code, out, err = self._run({"mode": "schedule_m1", "inputs": {"bogus": "1"}})
        self.assertNotEqual(code, 0)
