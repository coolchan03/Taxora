"""End-to-end DRAFT for a second synthetic return (2025): single filer, AGI 60,000, deduction
15,000, two qualifying children. Path: regular-tax workpaper -> Schedule 8812 (child tax credit,
reviewed and digest-bound) -> Form 1040 chain via the wiring adapter -> DRAFT print. Printed Form
1040 amounts are parsed back out and compared with the chain and the 8812 output. Synthetic only.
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
from test_individual_credits import dep, fixture as credit_fixture, calc as credit_calc
from test_individual_regular_tax import calc as reg_calc, fixture as reg_fixture

INCOME = {"1z": "60000.00", "2b": "0.00", "3b": "0.00", "4b": "0.00", "5b": "0.00", "6b": "0.00",
          "7a": "0.00", "8": "0.00", "10": "0.00"}
OTHER = {"17": "0.00", "20": "0.00", "25d": "0.00", "26": "0.00", "27a": "0.00",
         "29": "0.00", "30": "0.00", "31": "0.00"}
ROW = re.compile(r"^\s*(\S+)\s{2}.*\s(-?[\d,]+\.\d{2})\s*$")


def _regular():
    tax = usd(ordinary_tax(cents("45000"), "single")[0])
    return tax, reg_calc(reg_fixture(agi="60000", ded="15000", line16=tax))


def _credits(tax):
    q = credit_fixture([dep("a", age=10), dep("b", age=8)], agi="60000", tax=tax,
                       priority="0", earned="60000", ctc="4400", actc="0")
    q["magi"] = "60000"
    return credit_calc(q)


def _printed_form1040(text):
    body = text.split("Form 1040 (2025)", 1)[1].split("Attachments listed on Form 1040", 1)[0]
    out = {}
    for row in body.splitlines():
        m = ROW.match(row)
        if m:
            out[m.group(1)] = m.group(2).replace(",", "")
    return out


class SecondSampleDraftEndToEnd(unittest.TestCase):
    def build(self):
        tax, reg = _regular()
        cr = _credits(tax)
        other = dict(OTHER, **{"19": cr["return_line_candidates"]["1040.19"],
                               "28": cr["return_line_candidates"]["1040.28"]})
        wired = chain_from_regular_tax(regular=reg, income_lines=INCOME, other_lines=other,
                                       schedule2={"21": "0.00"})
        values = {**INCOME, **other, **wired["chain"],
                  "16": reg["1040_line_candidates"]["16"]}
        text = render_draft(values)
        return reg, cr, wired, values, text

    def test_printed_totals_match_chain(self):
        _, _, wired, _, text = self.build()
        printed = _printed_form1040(text)
        for line, value in wired["chain"].items():
            with self.subTest(line=line):
                self.assertEqual(printed.get(line), value)

    def test_child_credits_printed_match_form8812(self):
        _, cr, _, _, text = self.build()
        printed = _printed_form1040(text)
        self.assertEqual(printed["19"], cr["return_line_candidates"]["1040.19"])
        self.assertEqual(printed["28"], cr["return_line_candidates"]["1040.28"])
        self.assertEqual(printed["19"], "4400.00")
        self.assertEqual(printed["28"], "0.00")   # tax covers the credit; no refundable part

    def test_schedule_8812_listed_and_regular_tax_printed(self):
        reg, _, _, _, text = self.build()
        printed = _printed_form1040(text)
        self.assertEqual(printed["16"], reg["1040_line_candidates"]["16"])
        self.assertIn("Schedule 8812", text.split("Attachments listed on Form 1040", 1)[1])
        self.assertIn("DRAFT - NOT FOR FILING", text)


if __name__ == "__main__":
    unittest.main()
