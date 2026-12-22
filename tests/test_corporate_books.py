"""Niche corporate returns assembled with Schedules L, M-1 and M-2 (synthetic data only)."""
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from decimal import Decimal as D
from io import StringIO
from pathlib import Path

from taxora import corporate_books as cb
from taxora.__main__ import main
from taxora.diagnostics import DiagnosticError


def ric(**changes):
    data = dict(
        form="1120-RIC", reviewed=True,
        inputs={"income": {"2": "100000"}},
        schedule_l={"beginning": {"1": "50000", "20": "40000", "23": "10000"},
                    "end": {"1": "129000", "20": "40000", "23": "89000"}},
        m1={"1": "79000", "2": "21000"},
        m2={},
    )
    data.update(changes)
    return data


class AssembleTests(unittest.TestCase):
    def test_ric_package_ties_out(self):
        package = cb.assemble(**ric())
        self.assertEqual(package["return"]["part_i"]["26"], D("100000.00"))
        self.assertEqual(package["schedule_m1"]["12"], D("100000.00"))
        self.assertEqual(package["schedule_m2"]["8"], D("89000.00"))
        self.assertEqual(package["schedule_l"]["end"]["13"], D("129000.00"))
        self.assertIn("Schedule M-2", cb.review_text(package))

    def test_unbalanced_sheet_is_refused_not_plugged(self):
        bad = ric()
        bad["schedule_l"]["end"]["1"] = "129001"
        with self.assertRaisesRegex(DiagnosticError, "does not balance"):
            cb.assemble(**bad)

    def test_m1_and_m2_must_tie(self):
        with self.assertRaisesRegex(DiagnosticError, "M-1 line 12"):
            cb.assemble(**ric(m1={"1": "79000"}))
        with self.assertRaisesRegex(DiagnosticError, "M-2 ends"):
            cb.assemble(**ric(m2={"5a": "1"}))

    def test_missing_schedules(self):
        with self.assertRaisesRegex(DiagnosticError, "M-2 are required"):
            cb.assemble(**ric(m2=None))
        with self.assertRaisesRegex(DiagnosticError, "Schedule L is required"):
            cb.assemble(**ric(schedule_l=None))
        small = ric(inputs={"income": {"2": "100"}}, m1=None, m2=None,
                    schedule_l={"beginning": {"1": "1", "20": "1"}, "end": {"1": "2", "20": "2"}})
        self.assertEqual(cb.assemble(**small)["not_required"], ["M-1", "M-2"])

    def test_reit_tax_line_nets_line_2b(self):
        inputs = {"income": {"2": "1000"}, "source_of_income": {"1a": "1000", "3": "1000", "6": "1000"}}
        result = cb.assemble(
            form="1120-REIT", inputs=inputs, reviewed=True,
            schedule_l={"beginning": {"1": "10", "20a": "10"}, "end": {"1": "800", "20a": "10", "23": "790"}},
            m1={"1": "790", "2a": "220", "2b": "10"}, m2={})
        self.assertEqual(result["schedule_m1"]["2c"], D("210.00"))

    def test_life_company_has_its_own_schedule_l(self):
        inputs = {"reserves": {"beginning": {}, "end": {}}}
        column = {"part_i": {"1": "5", "2": "6"}, "part_ii": {"3": "2", "13": "1"}}
        package = cb.assemble(form="1120-L", inputs=inputs, reviewed=True,
                              schedule_l={"beginning": column, "end": column})
        self.assertEqual(package["schedule_l"]["end"]["part_i"]["5"], D("11.00"))
        self.assertEqual(package["schedule_l"]["end"]["part_ii"]["14"], D("3.00"))
        with self.assertRaisesRegex(DiagnosticError, "no Schedule M-1"):
            cb.assemble(form="1120-L", inputs=inputs, reviewed=True, m1={},
                        schedule_l={"beginning": column, "end": column})

    def test_refusals(self):
        with self.assertRaisesRegex(DiagnosticError, "not reviewed"):
            cb.assemble(**ric(reviewed=False))
        with self.assertRaisesRegex(DiagnosticError, "entry name"):
            cb.assemble(**ric(inputs={"incomes": {}}))
        with self.assertRaisesRegex(DiagnosticError, "not one of"):
            cb.assemble(**ric(form="1120-X"))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "in.json"
            path.write_text(json.dumps(ric()), encoding="utf-8")
            out = StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["--corporate-package", str(path)]), 0)
            self.assertIn("review copy - not for filing", out.getvalue())


if __name__ == "__main__":
    unittest.main()
