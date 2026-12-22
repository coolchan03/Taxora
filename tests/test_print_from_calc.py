"""Calculation results flow onto entry screens and into the printed set (synthetic data, hand-checked)."""
import os
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora.form4137_unreported_tips import unreported_tips
from taxora.form8829_home_office import home_office
from taxora.print_from_calc import entry_values
from taxora.schedule_c import schedule_c
from taxora.workspace import Workspace

FM = Path(os.environ.get("TAXORA_FM_DIR", "/home/user/src-2025/fm"))
HAVE_PDFS = all((FM / n).is_file() for n in ("f1040--2025.pdf", "f1040sc--2025.pdf", "f8829--2025.pdf"))


def sc():
    return schedule_c(gross_receipts="10000.00", returns="0.00", other_income="0.00", cogs="0.00",
                      expenses={"8": "500.00", "18": "200.00"}, line27a="0.00", other_expenses=[], home_office="0.00")


def hm():
    return home_office(area_business="300", area_total="2000", line8="20000", reviewed=True, direct={"18": "100"},
                       indirect={"10": "9000", "11": "3000", "18": "1200", "21": "3000"}, home_basis="300000", land_value="60000")


class EntryValuesTests(unittest.TestCase):
    def test_schedule_c_lines_land_on_their_printed_lines(self):
        values, unmapped = entry_values("1040sc", sc())
        self.assertEqual(values["1040sc:p1:3"], "10000.00")
        self.assertEqual(values["1040sc:p1:28"], "700.00")
        self.assertEqual(values["1040sc:p1:31"], "9300.00")
        self.assertIsInstance(unmapped, list)

    def test_ratio_lines_print_as_given_and_money_has_two_decimals(self):
        values, unmapped = entry_values("8829", hm())
        self.assertEqual(values["8829:p1:3"], "15")          # a percentage, printed as given
        self.assertEqual(values["8829:p1:41"], "2.564")      # depreciation percentage keeps its third decimal
        self.assertEqual(values["8829:p1:34"], "3453.00")       # whole dollars, printed with the two-decimal money format
        self.assertIn("schedule_c_line30", unmapped)         # memo keys are reported, not dropped

    def test_more_than_two_decimals_on_a_money_line_is_refused(self):
        with self.assertRaises(ValueError):
            entry_values("1040sc", {"line3": D("10.005")})
        with self.assertRaises(ValueError):
            entry_values("1040sc", {"line3": "abc"})

    def test_none_and_booleans_are_reported_not_printed(self):
        values, unmapped = entry_values("1040sc", {"line3": None, "line7": True, "line31": "5.00"})
        self.assertEqual(values, {"1040sc:p1:31": "5.00"})
        self.assertEqual(sorted(unmapped), ["line3", "line7"])

    def test_unchecked_or_unknown_form_is_refused(self):
        with self.assertRaises(ValueError):
            entry_values("9999", {"line1": "1"})
        vals, _ = entry_values("1040es", {"line1": "1"}, page=8)   # 1040-ES pages 8-11 are now visually checked
        self.assertEqual(vals, {"1040es:p8:1": "1.00"})

    def test_bare_line_keys_from_the_1040_chain(self):
        from taxora.form1040_chain import chain
        base = {"1z": "50000.00", "2b": "0", "3b": "0", "4b": "0", "5b": "0", "6b": "0", "7a": "0", "8": "0", "10": "0",
                "12e": "15000.00", "13a": "0", "13b": "0", "16": "5000.00", "17": "0", "19": "0", "20": "0", "23": "0",
                "25d": "6000.00", "26": "0", "27a": "0", "28": "0", "29": "0", "30": "0", "31": "0"}
        r = chain(base)
        values, unmapped = entry_values("1040", r)
        self.assertEqual(values["1040:p1:9"], r["9"])
        self.assertEqual(values["1040:p2:15"], r["15"])
        self.assertEqual(unmapped, [])

    def test_4137_and_8919_results_map(self):
        from taxora.form8919_uncollected import uncollected_tax
        r = unreported_tips(employers=[dict(received="12000", reported="9000"), dict(received="5000", reported="5000")],
                            tips_under_20="200", social_security_wages="30000", reviewed=True)
        values, unmapped = entry_values("4137", r)
        self.assertEqual(values["4137:p1:2"], "17000.00")
        self.assertEqual(values["4137:p1:4"], "3000.00")
        self.assertEqual(values["4137:p1:6"], "2800.00")
        w = uncollected_tax(firms=[dict(reason_code="G", wages="40000")], other_ss_wages="150000", reviewed=True)
        values, _ = entry_values("8919", w)
        self.assertTrue(values)
        self.assertTrue(all(k.startswith("8919:p") for k in values))


@unittest.skipUnless(HAVE_PDFS, "pinned PDFs not present")
class WorkspaceCalcTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.w = Workspace(self.tmp.name, template_dir=FM, preparer="AB", backup_key=bytes(range(32)))
        self.path = self.w.create_client(number="1001", code="SMITH", name="Smith, J", entity="1040")
        self.w.open_client(self.path)

    def tearDown(self):
        self.w.close()
        self.tmp.cleanup()

    def test_calc_to_screen_to_print(self):
        self.w.apply_calculation("1040sc", sc())
        self.w.apply_calculation("8829", hm())
        self.w.set_value("1040", "1040:p1:1a", "50000")
        self.assertEqual(self.w.values("1040sc")["1040sc:p1:31"], "9300.00")
        self.assertTrue(self.w.screen("8829").ready)
        self.w.save()
        pdf, manifest = self.w.print_set(["1040", "1040sc", "8829"])
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual([f["form"] for f in manifest["forms"]], ["1040", "1040sc", "8829"])   # sequence 09 then 176

    def test_print_instances_replace_screen_values(self):
        from taxora.form8949_print import sheets
        rows = [dict(box="B", description="X", acquired="01/02/2024", sold="03/04/2025", proceeds="100.00", cost="60.00",
                     adjustment="0.00", code="", reviewed=True)] * 12
        self.w.set_value("1040", "1040:p1:1a", "50000")
        self.w.set_print_instances("8949", sheets(rows, "Smith, J", "000-00-0000"))
        self.w.save()
        self.w.open_client(self.path)
        self.assertEqual(len(self.w.print_instances("8949")), 2)
        pdf, manifest = self.w.print_set(["1040", "8949"])
        self.assertEqual([f.get("instance") for f in manifest["forms"] if f["form"] == "8949"], [1, 2])
        self.w.set_print_instances("8949", [])
        self.assertEqual(self.w.print_instances("8949"), [])

    def test_8949_csv_import_needs_review_confirmation(self):
        csv_text = ("box,description,acquired,sold,proceeds,cost,adjustment,code\n"
                    "B,100 sh XYZ,01/02/2024,03/04/2025,100.00,60.00,,\n")
        with self.assertRaises(ValueError):
            self.w.import_8949_csv(csv_text, "Smith, J", "000-00-0000", reviewed=False)
        with self.assertRaises(ValueError):
            self.w.import_8949_csv("a,b\n1,2\n", "Smith, J", "000-00-0000", reviewed=True)
        self.assertEqual(self.w.import_8949_csv(csv_text, "Smith, J", "000-00-0000", reviewed=True), 1)
        self.assertEqual(len(self.w.print_instances("8949")), 1)


class ChainPrint(unittest.TestCase):
    def test_1120s_chain_prints_page1_and_refuses_ambiguous_page(self):
        from tests.test_form1120s_chain import BASE
        from taxora.form1120s_chain import compute
        res = compute(**BASE)
        vals, unmapped = entry_values("1120s", res, page=1)
        self.assertEqual(unmapped, [])
        self.assertEqual(len(vals), len(res))
        for line, amount in res.items():
            self.assertEqual(vals[f"1120s:p1:{line}"], f"{amount:.2f}")
        with self.assertRaises(ValueError):
            entry_values("1120s", res)          # line 6 sits on pages 1 and 3

    def test_1065_chain_prints_page1(self):
        from tests.test_form1065_chain import BASE
        from taxora.form1065_chain import compute
        res = compute(**BASE)
        vals, unmapped = entry_values("1065", res, page=1)
        self.assertEqual(unmapped, [])
        for line, amount in res.items():
            self.assertEqual(vals[f"1065:p1:{line}"], f"{amount:.2f}")
        with self.assertRaises(ValueError):
            entry_values("1065", res)           # line 10 sits on pages 1 and 5

    def test_nested_schedule_prints_on_its_own_page(self):
        from tests.test_form1120_chain import BASE
        from taxora.form1120_chain import compute
        res = compute(**BASE)
        vals, unmapped = entry_values("1120", res, page=1, nested={"schedule_j": 3})
        self.assertTrue(any(k.startswith("1120:p3:") for k in vals))
        self.assertTrue(any(k.startswith("1120:p1:") for k in vals))
        self.assertIn("payments", unmapped)


if __name__ == "__main__":
    unittest.main()
