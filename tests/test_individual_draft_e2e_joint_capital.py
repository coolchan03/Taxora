"""End-to-end DRAFT for a fourth synthetic return (2025): married filing jointly, wages 90,000,
and a capital gain from Form 8949 (box A short-term 5,000 - 4,000 = 1,000; box D long-term
30,000 - 20,000 = 10,000) reported on Schedule D. Path: Form 8949 box totals -> Schedule D totals ->
regular-tax workpaper (qualified dividends and capital gain worksheet) -> Form 1040 chain via the
wiring adapter (line 7a = Schedule D line 16) -> DRAFT print with Schedule D and Form 8949 listed.

Hand arithmetic: AGI = 90000 + 11000 = 101000. Taxable = 101000 - 31500 standard deduction = 69500.
Net long-term gain 10000 is taxed at 0% (its 0% band covers all of it). Ordinary tax on 59500 for
MFJ: the table row starting at 59500 has midpoint 59525; 2385 + 0.12 x (59525 - 23850) = 6666.00.
Standard deduction 31500 is the 2025 MFJ amount as entered here; it is an input, not looked up.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from taxora.draft_print import render_draft
from taxora.form1040_wiring import chain_from_regular_tax
from taxora.form8949 import box_totals, schedule_d_totals
from taxora.individual_payroll import cents, usd
from taxora.individual_regular_tax import preferential_tax
from taxora.individual_schedules_2_3 import schedule2
from test_individual_regular_tax import calc as reg_calc, cap, fixture as reg_fixture

ROWS = [
    dict(box="A", description="Short-term covered sale", proceeds="5000.00", cost="4000.00",
         adjustment="0.00", code="", reviewed=True),
    dict(box="D", description="Long-term covered sale", proceeds="30000.00", cost="20000.00",
         adjustment="0.00", code="", reviewed=True),
]
OTHER = {"17": "0.00", "19": "0.00", "20": "0.00", "25d": "0.00", "26": "0.00", "27a": "0.00",
         "28": "0.00", "29": "0.00", "30": "0.00", "31": "0.00"}
ROW = re.compile(r"^\s*(\S+)\s{2}.*\s(-?[\d,]+\.\d{2})\s*$")


def _printed_form1040(text):
    body = text.split("Form 1040 (2025)", 1)[1].split("Attachments listed on Form 1040", 1)[0]
    out = {}
    for row in body.splitlines():
        m = ROW.match(row)
        if m:
            out[m.group(1)] = m.group(2).replace(",", "")
    return out


class FourthSampleJointCapitalDraft(unittest.TestCase):
    def build(self):
        boxes = box_totals(ROWS)
        sd = schedule_d_totals(ROWS)
        capital = cap(mode="schedule_d", st=sd["schedule_d_7"], lt=sd["schedule_d_15"],
                      net=sd["schedule_d_16"], seven=sd["schedule_d_16"])
        agi = format(float("90000") + float(sd["schedule_d_16"]), ".2f")
        taxable = format(float(agi) - 31500, ".2f")
        tax, _ = preferential_tax(cents(taxable), cents("0"), cents(sd["schedule_d_15"]), "mfj")
        reg = reg_calc(reg_fixture(agi=agi, ded="31500", status="mfj", capital=capital,
                                   line16=usd(tax)))
        s2 = schedule2({})
        income = {"1z": "90000.00", "2b": "0.00", "3b": "0.00", "4b": "0.00", "5b": "0.00",
                  "6b": "0.00", "7a": sd["schedule_d_16"], "8": "0.00", "10": "0.00"}
        wired = chain_from_regular_tax(regular=reg, income_lines=income, other_lines=OTHER,
                                       schedule2={"21": s2["21"]})
        values = {**income, **OTHER, **wired["chain"], "16": reg["1040_line_candidates"]["16"]}
        text = render_draft(values, extra_attachments=("Schedule D", "Form 8949"))
        return boxes, sd, reg, wired, values, text

    def test_form8949_box_and_schedule_d_totals(self):
        boxes, sd, *_ = self.build()
        self.assertEqual(boxes["A"]["gain"], "1000.00")
        self.assertEqual(boxes["D"]["gain"], "10000.00")
        self.assertEqual(sd["lines"], {"1b": "1000.00", "8b": "10000.00"})
        self.assertEqual(sd["schedule_d_16"], "11000.00")

    def test_regular_tax_line16_matches_hand_value(self):
        _, _, reg, *_ = self.build()
        self.assertEqual(reg["1040_line_candidates"]["11a"], "101000.00")
        self.assertEqual(reg["1040_line_candidates"]["15"], "69500.00")
        self.assertEqual(reg["1040_line_candidates"]["16"], "6666.00")

    def test_printed_form1040_matches_chain(self):
        *_, wired, _, text = self.build()
        printed = _printed_form1040(text)
        for line, value in wired["chain"].items():
            with self.subTest(line=line):
                self.assertEqual(printed.get(line), value)

    def test_capital_gain_printed_on_line_7a_and_agi_11a(self):
        *_, text = self.build()
        printed = _printed_form1040(text)
        self.assertEqual(printed["7a"], "11000.00")
        self.assertEqual(printed["11a"], "101000.00")
        self.assertEqual(printed["16"], "6666.00")

    def test_schedule_d_and_8949_listed_with_draft_banner(self):
        *_, text = self.build()
        listed = text.split("Attachments listed on Form 1040", 1)[1]
        self.assertIn("Schedule D", listed)
        self.assertIn("Form 8949", listed)
        self.assertIn("DRAFT - NOT FOR FILING", text)


if __name__ == "__main__":
    unittest.main()
