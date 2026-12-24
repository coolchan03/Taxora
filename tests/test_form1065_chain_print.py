"""Form 1065 chain-to-print bridge tests."""
import unittest
import contextlib
import io
import json
from pathlib import Path
import tempfile
from tests.test_form1065_chain import BASE
from taxora.form1065_chain_print import build_page1_print, build_k1_print
from taxora.form1065_print import render_text
from taxora.__main__ import main


class Form1065ChainPrintTests(unittest.TestCase):
    def test_page1_bridge_uses_calculated_lines_and_2025_captions(self):
        model=build_page1_print(BASE)
        self.assertFalse(model.complete)
        text=render_text(model)
        self.assertIn("Form 1065 page 1",text)
        self.assertIn("1a  Gross receipts or sales",text)
        self.assertIn("23  Ordinary business income (loss)",text)
        self.assertIn("208000.00",text)
        self.assertIn("24  Interest due under the look-back method",text)
        self.assertIn("32a  Overpayment",text)
        self.assertIn("One or more lines are MISSING",text)

    def test_printed_calculated_totals_reconcile_to_page_one_components(self):
        from decimal import Decimal
        model = build_page1_print(BASE)
        lines = {row.line: row.amount for row in model.rows}
        self.assertEqual(lines["1c"], lines["1a"] - lines["1b"])
        self.assertEqual(lines["3"], lines["1c"] - lines["2"])
        self.assertEqual(lines["8"], sum((lines[str(n)] for n in range(3, 8)), Decimal("0.00")))
        self.assertEqual(lines["16c"], lines["16a"] - lines["16b"])
        self.assertEqual(lines["22"], sum((lines[str(n)] for n in range(9, 16)), Decimal("0.00"))
                         + lines["16c"] + sum((lines[str(n)] for n in range(17, 22)), Decimal("0.00")))
        self.assertEqual(lines["23"], lines["8"] - lines["22"])

    def test_k1_bridge_is_explicitly_incomplete_for_unbuilt_codes(self):
        model=build_k1_print({"1":"100.00","4a":"10.00","4b":"5.00"})
        self.assertFalse(model.complete)
        text=render_text(model)
        self.assertIn("Schedule K-1 (Form 1065)",text)
        self.assertIn("MISSING",text)
        self.assertIn("15.00",text)

    def test_k1_bridge_refuses_bare_coded_box_without_code(self):
        with self.assertRaisesRegex(ValueError,"reported by code"):
            build_k1_print({"13":"100.00"})

    def test_k1_bridge_refuses_codes_whose_captions_are_not_built(self):
        for key in ("13Q", "11G", "19E", "20F", "15C", "17D"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "not built|not a supported"):
                build_k1_print({key: "1.00"})

    def test_k1_bridge_prints_box_15_17_and_20_codes_in_place(self):
        rows = build_k1_print({"1": "100.00", "15J": "50.00", "17A": "-20.00", "20AA": "300.00"},
                              statements=("20Z",)).rows
        lines = [r.line for r in rows]
        self.assertLess(lines.index("15J"), lines.index("16"))
        self.assertLess(lines.index("17A"), lines.index("18"))
        self.assertEqual(lines[lines.index("19") + 1:lines.index("21")], ["20Z", "20AA"])
        self.assertEqual(rows[lines.index("20Z")].amount, "STMT")
        self.assertNotIn("20", lines)
        with self.assertRaisesRegex(ValueError, "reported by code"):
            build_k1_print({"20": "1.00"})

    def test_k1_bridge_20z_is_statement_only(self):
        with self.assertRaisesRegex(ValueError, "statement-only"):
            build_k1_print({"20Z": "100.00"})
        with self.assertRaisesRegex(ValueError, "not a statement-only"):
            build_k1_print({}, statements=("20A",))
        with self.assertRaisesRegex(ValueError, "must not repeat"):
            build_k1_print({}, statements=("20Z", "20Z"))
        with self.assertRaisesRegex(ValueError, "has entries and cannot be marked none"):
            build_k1_print({}, none_reported=("20",), statements=("20Z",))

    def test_k1_bridge_prints_reconciled_item_l_capital_rows(self):
        item_l = {
            "beginning": "1000", "contributions": "200", "current_year_income_loss": "300",
            "other_increase_decrease": "-50", "withdrawals_distributions": "100", "ending": "1350",
        }
        model = build_k1_print({"1": "100.00"}, item_l=item_l)
        text = render_text(model)
        self.assertIn("L.beginning  Beginning capital account", text)
        self.assertIn("L.ending  Ending capital account", text)
        self.assertIn("1350.00", text)

    def test_k1_bridge_refuses_item_l_mismatch(self):
        item_l = {
            "beginning": "1000", "contributions": "200", "current_year_income_loss": "300",
            "other_increase_decrease": "-50", "withdrawals_distributions": "100", "ending": "1400",
        }
        with self.assertRaisesRegex(ValueError, "does not match"):
            build_k1_print({}, item_l=item_l)

    def test_page1_print_bridge_is_available_through_cli(self):
        data={"mode":"page1","inputs":BASE}
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"form1065-print.json"
            path.write_text(json.dumps(data),encoding="utf-8")
            stdout,stderr=io.StringIO(),io.StringIO()
            with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
                code=main(["--form1065-print",str(path)])
        self.assertEqual(code,0,stderr.getvalue())
        self.assertFalse(stderr.getvalue())
        self.assertIn("208000.00",stdout.getvalue())

    def test_k1_item_l_is_available_through_cli(self):
        data = {
            "mode": "k1", "amounts": {"1": "100.00"},
            "item_l": {
                "beginning": "1000", "contributions": "200", "current_year_income_loss": "300",
                "other_increase_decrease": "-50", "withdrawals_distributions": "100", "ending": "1350",
            },
        }
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "form1065-k1.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = main(["--form1065-print", str(path)])
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertIn("L.ending", stdout.getvalue())
        self.assertIn("1350.00", stdout.getvalue())


if __name__=="__main__":
    unittest.main()
