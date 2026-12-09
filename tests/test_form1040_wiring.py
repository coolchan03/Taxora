"""Form 1040 chain (lines 9-37) fed from the reviewed regular-tax workpaper through the wiring
adapter. Fixtures are digest-bound: the regular-tax workpaper comes from the reviewed
individual_regular_tax fixture and carries its input digests. Synthetic values only."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from taxora.form1040_wiring import chain_from_regular_tax, review_record, WiringError
from taxora.form1040_chain import ChainError
from taxora.diagnostics import DiagnosticError
from taxora.individual_regular_tax import ordinary_tax
from taxora.individual_payroll import cents, usd
from test_individual_regular_tax import fixture, calc

SCHED2_ZERO = {"21": "0.00"}


def _tax(amount):
    return usd(ordinary_tax(cents(amount), "single")[0])


def _regular(agi="60000", ded="15000"):
    taxable = str(int(float(agi)) - int(float(ded)))
    return calc(fixture(agi=agi, ded=ded, line16=_tax(taxable)))


INCOME = {"1z": "60000.00", "2b": "0.00", "3b": "0.00", "4b": "0.00", "5b": "0.00", "6b": "0.00",
          "7a": "0.00", "8": "0.00", "10": "0.00"}
OTHER = {"17": "0.00", "19": "0.00", "20": "0.00", "25d": "0.00", "26": "0.00", "27a": "0.00",
         "28": "0.00", "29": "0.00", "30": "0.00", "31": "0.00"}


class WiredChain(unittest.TestCase):
    def test_review_record(self):
        result=review_record({"regular":_regular(),"income_lines":INCOME,"other_lines":OTHER,"schedule2":SCHED2_ZERO})
        self.assertIn("chain",result)
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(WiringError):
            review_record({"regular":_regular(),"income_lines":INCOME,"other_lines":OTHER,"schedule2":SCHED2_ZERO,"extra":{}})
    def test_chain_reproduces_regular_tax_lines(self):
        reg = _regular()
        out = chain_from_regular_tax(regular=reg, income_lines=INCOME, other_lines=OTHER,
                                     schedule2=SCHED2_ZERO)
        c = out["chain"]
        self.assertEqual(c["11a"], "60000.00")
        self.assertEqual(c["14"], "15000.00")
        self.assertEqual(c["15"], "45000.00")
        self.assertEqual(c["24"], reg["1040_line_candidates"]["16"])
        self.assertEqual(c["37"], reg["1040_line_candidates"]["16"])   # no payments: all owed
        self.assertEqual(out["regular_tax_digests"], reg["input_digests"])

    def test_schedule2_total_enters_line_23(self):
        reg = _regular()
        out = chain_from_regular_tax(regular=reg, income_lines=INCOME, other_lines=OTHER,
                                     schedule2={"21": "100.00"})
        self.assertEqual(out["inputs"].get("23"), None)           # supplied by schedule2, not a typed input
        self.assertEqual(out["chain"]["24"], "%.2f" % (float(reg["1040_line_candidates"]["16"]) + 100))

    def test_wrong_schema_refused(self):
        reg = copy.deepcopy(_regular())
        reg["schema"] = "taxora/something-else/1"
        with self.assertRaises(WiringError):
            chain_from_regular_tax(regular=reg, income_lines=INCOME, other_lines=OTHER, schedule2=SCHED2_ZERO)

    def test_wiring_refusal_has_form_diagnostic(self):
        reg = copy.deepcopy(_regular()); reg["schema"] = "wrong"
        with self.assertRaises(DiagnosticError) as ctx:
            chain_from_regular_tax(regular=reg, income_lines=INCOME, other_lines=OTHER, schedule2=SCHED2_ZERO)
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1040")

    def test_missing_digests_refused(self):
        reg = copy.deepcopy(_regular())
        reg["input_digests"] = {}
        with self.assertRaises(WiringError):
            chain_from_regular_tax(regular=reg, income_lines=INCOME, other_lines=OTHER, schedule2=SCHED2_ZERO)

    def test_missing_income_line_refused(self):
        income = dict(INCOME)
        del income["8"]
        with self.assertRaises(WiringError):
            chain_from_regular_tax(regular=_regular(), income_lines=income, other_lines=OTHER,
                                   schedule2=SCHED2_ZERO)

    def test_income_disagreeing_with_regular_tax_refused(self):
        income = dict(INCOME, **{"1z": "59000.00"})               # AGI 59000 vs regular 60000
        with self.assertRaises(WiringError):
            chain_from_regular_tax(regular=_regular(), income_lines=income, other_lines=OTHER,
                                   schedule2=SCHED2_ZERO)

    def test_typed_line23_refused_with_schedule2(self):
        other = dict(OTHER, **{"23": "5.00"})
        with self.assertRaises(WiringError):
            chain_from_regular_tax(regular=_regular(), income_lines=INCOME, other_lines=other,
                                   schedule2=SCHED2_ZERO)


if __name__ == "__main__":
    unittest.main()
