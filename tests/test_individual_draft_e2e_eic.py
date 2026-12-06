"""End-to-end DRAFT for a fifth synthetic return (2025): head of household, wages 15,000, one
qualifying child (age 8). Path: regular-tax workpaper -> Schedule 8812 (child tax credit and the
refundable part) -> Form 1040 chain via the wiring adapter (line 27a is the Earned Income Credit)
-> DRAFT print with Schedule 8812 and Schedule EIC listed. Synthetic values only.

Earned Income Credit: computed by taxora.eic_2025.credit from the printed 2025 EIC Table and
Worksheet A (i1040gi--2025.pdf): head of household, one qualifying child, AGI 15,000 is at the
one-child maximum, 4,328.00. Not taken as an input.

Hand arithmetic: AGI 15000.00; HOH standard deduction 23,625 (printed 2025 instructions), so
taxable income is zero and regular tax is 0.00. Schedule 8812 refundable part = the smaller of
1,700 (per child cap) and 15% x (15,000 - 2,500) = 1,875, so 1,700.00 on line 28. Line 33 total
payments = 4,328.00 + 1,700.00 = 6,028.00.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from taxora.draft_print import render_draft
from taxora.eic_2025 import credit as eic_credit
from taxora.form1040_wiring import chain_from_regular_tax
from taxora.individual_schedules_2_3 import schedule2
from test_individual_credits import dep, fixture as credit_fixture, calc as credit_calc
from test_individual_regular_tax import calc as reg_calc, fixture as reg_fixture

EIC_FROM_TABLE = eic_credit(status="hoh", children=1, agi="15000", wages="15000")["credit"]
INCOME = {"1z": "15000.00", "2b": "0.00", "3b": "0.00", "4b": "0.00", "5b": "0.00", "6b": "0.00",
          "7a": "0.00", "8": "0.00", "10": "0.00"}
OTHER = {"17": "0.00", "20": "0.00", "25d": "0.00", "26": "0.00", "27a": EIC_FROM_TABLE,
         "29": "0.00", "30": "0.00", "31": "0.00"}
ROW = re.compile(r"^\s*(\S+)\s{2}.*\s(-?[\d,]+\.\d{2})\s*$")


def _printed_form1040(text):
    body = text.split("Form 1040 (2025)", 1)[1].split("Attachments listed on Form 1040", 1)[0]
    out = {}
    for row in body.splitlines():
        m = ROW.match(row)
        if m:
            out[m.group(1)] = m.group(2).replace(",", "")
    return out


class FifthSampleEicDraft(unittest.TestCase):
    def build(self):
        reg = reg_calc(reg_fixture(agi="15000", ded="23625", status="hoh", line16="0.00"))
        cr = credit_calc(_child_credit_fixture())
        other = dict(OTHER, **{"19": cr["return_line_candidates"]["1040.19"],
                               "28": cr["return_line_candidates"]["1040.28"]})
        s2 = schedule2({})
        wired = chain_from_regular_tax(regular=reg, income_lines=INCOME, other_lines=other,
                                       schedule2={"21": s2["21"]})
        values = {**INCOME, **other, **wired["chain"], "16": reg["1040_line_candidates"]["16"]}
        text = render_draft(values, extra_attachments=("Schedule 8812", "Schedule EIC"))
        return reg, cr, wired, values, text

    def test_child_credit_matches_hand_value(self):
        _, cr, *_ = self.build()
        self.assertEqual(cr["return_line_candidates"]["1040.19"], "0.00")
        self.assertEqual(cr["return_line_candidates"]["1040.28"], "1700.00")

    def test_printed_form1040_matches_chain(self):
        _, _, wired, _, text = self.build()
        printed = _printed_form1040(text)
        for line, value in wired["chain"].items():
            with self.subTest(line=line):
                self.assertEqual(printed.get(line), value)

    def test_eic_and_total_payments_printed(self):
        reg, _, _, _, text = self.build()
        printed = _printed_form1040(text)
        self.assertEqual(printed["27a"], EIC_FROM_TABLE)
        self.assertEqual(printed["28"], "1700.00")
        self.assertEqual(printed["33"], "6028.00")
        self.assertEqual(printed["16"], reg["1040_line_candidates"]["16"])
        self.assertEqual(printed["16"], "0.00")

    def test_schedules_listed_with_draft_banner(self):
        *_, text = self.build()
        listed = text.split("Attachments listed on Form 1040", 1)[1]
        self.assertIn("Schedule 8812", listed)
        self.assertIn("Schedule EIC", listed)
        self.assertIn("DRAFT - NOT FOR FILING", text)


def _child_credit_fixture():
    q = credit_fixture([dep("c", age=8)], status="single", agi="15000", tax="0",
                       priority="0", earned="15000", ctc="0", actc="1700")
    q["magi"] = "15000"
    return q


if __name__ == "__main__":
    unittest.main()
