"""Tenth synthetic sample, backend end to end: federal Form 1040 chain (2025) feeds the
Mississippi resident return (Form 80-105). Single taxpayer, wages 50,000, no dependents,
federal standard deduction 15,750, federal withholding 3,000. Synthetic values only.

Federal path: regular-tax workpaper (test_individual_regular_tax fixture) -> Form 1040 wiring
adapter -> 1040 line 11 AGI -> Mississippi line 13 (no MS modifications) -> Form 80-105.
OpenTaxSolver has no Mississippi routine; the federal side is checked by the existing
regular-tax tests, the state side by hand arithmetic from the printed 2025 Form 80-105.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from taxora.draft_print import render_draft
from taxora.form1040_wiring import chain_from_regular_tax
from taxora.individual_schedules_2_3 import schedule2
from taxora.state_ms_80105_2025 import resident_return as ms
from test_individual_regular_tax import calc as reg_calc, fixture as reg_fixture

INCOME = {"1z": "50000.00", "2b": "0.00", "3b": "0.00", "4b": "0.00", "5b": "0.00",
          "6b": "0.00", "7a": "0.00", "8": "0.00", "10": "0.00"}
ROW = re.compile(r"^\s*(\S+)\s{2}.*\s(-?[\d,]+\.\d{2})\s*$")


def _printed_form1040(text):
    body = text.split("Form 1040 (2025)", 1)[1].split("Attachments listed on Form 1040", 1)[0]
    out = {}
    for row in body.splitlines():
        m = ROW.match(row)
        if m:
            out[m.group(1)] = m.group(2).replace(",", "")
    return out


class TenthSampleFederalToMississippi(unittest.TestCase):
    def build(self):
        reg = reg_calc(reg_fixture(agi="50000", ded="15750", status="single", line16="3875.00"))
        other = {"17": "0.00", "19": "0.00", "20": "0.00", "25d": "3000.00", "26": "0.00",
                 "27a": "0.00", "28": "0.00", "29": "0.00", "30": "0.00", "31": "0.00"}
        wired = chain_from_regular_tax(regular=reg, income_lines=INCOME, other_lines=other,
                                       schedule2={"21": schedule2({})["21"]})
        chain = wired["chain"]
        values = {**INCOME, **other, **chain, "16": reg["1040_line_candidates"]["16"]}
        text = render_draft(values)
        state = ms(filing_status="single", ms_agi=chain["11a"], dependents=0,
                   withheld=other["25d"])
        return reg, wired, text, state

    def test_federal_agi_and_tax(self):
        reg, wired, _, _ = self.build()
        self.assertEqual(wired["chain"]["11a"], "50000.00")
        # taxable 50,000 - 15,750 = 34,250 (line 15); tax table line 16 = 3,875.00
        self.assertEqual(reg["1040_line_candidates"]["16"], "3875.00")  # tax table row for taxable 34,250

    def test_state_uses_federal_agi(self):
        _, _, _, state = self.build()
        self.assertEqual(state["13"], "50000.00")
        # taxable 50,000 - 2,300 - 6,000 = 41,700; tax 31,700 x 4.4% = 1,394.80
        self.assertEqual(state["17"], "1394.80")

    def test_state_refund_from_federal_withholding(self):
        _, _, _, state = self.build()
        self.assertEqual(state["28"], "3000.00")
        self.assertEqual(state["29"], "1605.20")
        self.assertEqual(state["refund_or_balance"], "refund")

    def test_printed_federal_matches_chain(self):
        _, wired, text, _ = self.build()
        printed = _printed_form1040(text)
        for line, value in wired["chain"].items():
            with self.subTest(line=line):
                self.assertEqual(printed.get(line), value)
        self.assertIn("DRAFT - NOT FOR FILING", text)


if __name__ == "__main__":
    unittest.main()
