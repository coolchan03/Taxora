"""Form 1040 (2025) return lines from the reviewed workpapers (taxora/form1040_return.py).

The fixture is the existing reviewed refund composition (tests/test_individual_regular_tax.py
Composition().settlement()): wages 0, interest 2,000, dividends 1,000 (500 qualified),
IRA 18,000, pensions 10,800, taxable Social Security 11,980, standard deduction 17,750,
Schedule 1-A 6,000, withholding 2,500.

Hand check against f1040--2025.pdf: line 9 = 2,000 + 1,000 + 18,000 + 10,800 + 11,980 =
43,780; line 14 = 17,750 + 0 + 6,000 = 23,750; line 15 = 20,030; line 24 = 2,105 (tax from
the workpaper); line 33 = 2,500; line 34 = 395.
"""
import copy
import sys
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import test_individual_regular_tax as helpers  # noqa: E402
from test_individual_regular_tax import chain_pins  # noqa: E402

from taxora.form1040_chain import ChainError  # noqa: E402
from taxora.form1040_return import build  # noqa: E402
from taxora.individual_payroll import WorkpaperError  # noqa: E402
from taxora.individual_workpapers import SCHEMA  # noqa: E402


def request():
    rec = helpers.Composition().settlement()
    return dict(schema=SCHEMA, tax_year=2025, workpaper="income-tax-settlement",
                records=rec, trusted=chain_pins(rec))


class Form1040Return(unittest.TestCase):
    def test_lines_agree_with_independent_arithmetic(self):
        lines = build(request())["lines"]
        self.assertEqual((lines["9"], lines["11a"], lines["14"], lines["15"]),
                         ("43780.00", "43780.00", "23750.00", "20030.00"))
        self.assertEqual((lines["24"], lines["33"], lines["34"], lines["37"]),
                         ("2105.00", "2500.00", "395.00", "0.00"))

    def test_disagreement_refused(self):
        from taxora import form1040_return
        real = form1040_return.run(request())
        bad = copy.deepcopy(real)
        bad["1040_line_candidates"]["15"] = "20029.00"
        with mock.patch.object(form1040_return, "run", return_value=bad):
            with self.assertRaisesRegex(ChainError, "disagree"):
                build(request())

    def test_other_routes_refused(self):
        q = request()
        q["workpaper"] = "income-regular-tax"
        with self.assertRaises(ChainError):
            build(q)

    def test_stale_records_refused(self):
        q = copy.deepcopy(request())
        q["records"]["income_chain"]["records"]["deductions"]["agi"] = "999"
        with self.assertRaises(WorkpaperError):
            build(q)


if __name__ == "__main__":
    unittest.main()
