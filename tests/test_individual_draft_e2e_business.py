"""End-to-end DRAFT for a third synthetic return (2025): single filer with a Schedule C business
(gross receipts 80,000, expenses 10,000, net profit 70,000) and Schedule SE. Path: Schedule C ->
Schedule SE -> regular-tax workpaper -> Form 1040 chain via the wiring adapter (Schedule 1 line 10
is the business income, half of SE tax is the adjustment, Schedule 2 line 4 is the SE tax) -> DRAFT
print. Printed Form 1040 amounts are compared with the chain. Synthetic values only.

Hand arithmetic, checked against the code: SE line 4a = 70000 x 0.9235 = 64645.00; line 10 =
64645.00 x 0.124 = 8015.98; line 11 = 64645.00 x 0.029 = 1874.71 (rounded half up from 1874.705);
line 12 = 9890.69; line 13 = 4945.35 (half of 9890.69, rounded half up). AGI = 70000.00 - 4945.35 =
65054.65. Taxable = 65054.65 - 15000.00 standard deduction = 50054.65.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from taxora.draft_print import render_draft
from taxora.form1040_wiring import chain_from_regular_tax
from taxora.individual_payroll import cents, usd
from taxora.individual_regular_tax import ordinary_tax
from taxora.individual_schedules_2_3 import schedule2
from taxora.schedule_c import schedule_c
from taxora.schedule_se import schedule_se
from test_individual_regular_tax import calc as reg_calc, fixture as reg_fixture

OTHER = {"17": "0.00", "19": "0.00", "20": "0.00", "25d": "0.00", "26": "0.00", "27a": "0.00",
         "28": "0.00", "29": "0.00", "30": "0.00", "31": "0.00"}
ROW = re.compile(r"^\s*(\S+)\s{2}.*\s(-?[\d,]+\.\d{2})\s*$")


def _build_schedules():
    c = schedule_c(gross_receipts="80000.00", returns="0.00", other_income="0.00", cogs="0.00",
                   expenses={"18": "10000.00"}, line27a="0.00", other_expenses=[],
                   home_office="0.00")
    se = schedule_se(line_1a="0", line_1b="0", line_2=c["line31"], line_5a="0", line_8a="0",
                     line_8b="0", line_8c="0", optional_method=False)
    return c, se


def _printed_form1040(text):
    body = text.split("Form 1040 (2025)", 1)[1].split("Attachments listed on Form 1040", 1)[0]
    out = {}
    for row in body.splitlines():
        m = ROW.match(row)
        if m:
            out[m.group(1)] = m.group(2).replace(",", "")
    return out


class ThirdSampleBusinessDraft(unittest.TestCase):
    def build(self):
        c, se = _build_schedules()
        se_tax = se["lines"]["12"]
        half = se["lines"]["13"]
        agi = format(float(c["line31"]) - float(half), ".2f")
        taxable = format(float(agi) - 15000, ".2f")
        tax = usd(ordinary_tax(cents(taxable), "single")[0])
        reg = reg_calc(reg_fixture(agi=agi, ded="15000", line16=tax))
        s2 = schedule2({"4": se_tax})
        income = {"1z": "0.00", "2b": "0.00", "3b": "0.00", "4b": "0.00", "5b": "0.00",
                  "6b": "0.00", "7a": "0.00", "8": c["line31"], "10": half}
        wired = chain_from_regular_tax(regular=reg, income_lines=income, other_lines=OTHER,
                                       schedule2={"21": s2["21"]})
        values = {**income, **OTHER, **wired["chain"], "16": reg["1040_line_candidates"]["16"],
                  "23": s2["21"]}
        text = render_draft(values, extra_attachments=("Schedule C", "Schedule SE"))
        return c, se, s2, reg, wired, values, text

    def test_schedule_c_and_se_hand_values(self):
        c, se, *_ = self.build()
        self.assertEqual(c["line31"], "70000.00")
        self.assertEqual(se["lines"]["4a"], "64645.00")
        self.assertEqual(se["lines"]["10"], "8015.98")
        self.assertEqual(se["lines"]["11"], "1874.71")
        self.assertEqual(se["lines"]["12"], "9890.69")
        self.assertEqual(se["lines"]["13"], "4945.35")

    def test_printed_form1040_matches_chain(self):
        *_, wired, _, text = self.build()
        printed = _printed_form1040(text)
        for line, value in wired["chain"].items():
            with self.subTest(line=line):
                self.assertEqual(printed.get(line), value)

    def test_agi_and_tax_flow_from_schedules(self):
        c, se, s2, reg, wired, _, text = self.build()
        printed = _printed_form1040(text)
        self.assertEqual(printed["8"], "70000.00")
        self.assertEqual(printed["10"], "4945.35")
        self.assertEqual(printed["11a"], "65054.65")
        self.assertEqual(printed["23"], "9890.69")
        self.assertEqual(s2["21"], "9890.69")
        self.assertEqual(printed["16"], reg["1040_line_candidates"]["16"])

    def test_schedules_listed_as_attachments(self):
        *_, text = self.build()
        listed = text.split("Attachments listed on Form 1040", 1)[1]
        self.assertIn("Schedule C", listed)
        self.assertIn("Schedule SE", listed)
        self.assertIn("DRAFT - NOT FOR FILING", text)


if __name__ == "__main__":
    unittest.main()
