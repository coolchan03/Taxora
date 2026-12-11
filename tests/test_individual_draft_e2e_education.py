"""End-to-end DRAFT for a ninth synthetic return (2025): head of household, wages 30,000, one
qualifying child (age 8), and the taxpayer as the student claiming the American opportunity credit
(4,000 of adjusted qualified expenses, Form 8863 Part III). Path: regular-tax workpaper (taxable
6,375; tax 638.00) -> Schedule 8812 (child credit 638.00 absorbs the tax; ACTC 1,562.00) -> Form 8863
(refundable 1,000.00 on Form 1040 line 29; nonrefundable 1,500.00 limited to the tax left, 0.00) ->
Earned Income Credit from taxora.eic_2025 (3,261.00 on line 27a) -> Form 1040 chain via the wiring
adapter -> DRAFT print with Schedule 8812, Schedule 3, Form 8863 and Schedule EIC listed.
Synthetic values only.

Hand arithmetic: standard deduction 23,625 (HOH); taxable 6,375; tax table row 6,350-6,400 = 638.00.
Child credit 2,200 is limited to the tax, so line 19 = 638.00 and the unused 1,562.00 is the ACTC
(earned income 30,000 is above the 15%-over-2,500 limit of 4,125). Form 8863 line 7 = 2,500.00
(4,000 expenses: 2,000 + 25% of 2,000 + 2,000); line 8 = 1,000.00 refundable; line 9 = 1,500.00
nonrefundable, limited to the tax left after the child credit, which is 0.00. Total payments =
1,500.00 withheld + 3,261.00 EIC + 1,562.00 ACTC + 1,000.00 AOTC = 7,323.00, overpaid by 7,323.00.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from taxora.draft_print import render_draft
from taxora.eic_2025 import credit as eic_credit
from taxora.form1040_wiring import chain_from_regular_tax
from taxora.form8863 import american_opportunity
from taxora.individual_schedules_2_3 import schedule2, schedule3
from test_individual_credits import dep, fixture as credit_fixture, calc as credit_calc
from test_individual_regular_tax import calc as reg_calc, fixture as reg_fixture

INCOME = {"1z": "30000.00", "2b": "0.00", "3b": "0.00", "4b": "0.00", "5b": "0.00",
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


def _child_fixture():
    q = credit_fixture([dep("c", age=8)], status="hoh", agi="30000", tax="638.00", priority="0",
                       earned="30000", ctc="638.00", actc="1562.00")
    q["magi"] = "30000"
    return q


class NinthSampleEducation(unittest.TestCase):
    def build(self):
        cr = credit_calc(_child_fixture())
        child = cr["return_line_candidates"]["1040.19"]
        actc = cr["return_line_candidates"]["1040.28"]
        aotc = american_opportunity(filing_status="hoh", magi="30000", expenses="4000.00",
                                    lifetime_line18="0.00", form1040_line18="0.00",
                                    schedule3_1="0.00", schedule3_2="0.00", schedule3_6d="0.00",
                                    schedule3_6l="0.00", line23_prior_claims=False, line24_half_time=True,
                                    line25_first_four_years=False, line26_felony=False)
        s3 = schedule3({"3": aotc["19"]})
        eic = eic_credit(status="hoh", children=1, agi="30000", wages="30000")["credit"]
        reg = reg_calc(reg_fixture(agi="30000", ded="23625", status="hoh", line16="638.00"))
        other = {"17": "0.00", "19": child, "20": s3["8"], "25d": "1500.00", "26": "0.00",
                 "27a": eic, "28": actc, "29": aotc["8"], "30": "0.00", "31": "0.00"}
        wired = chain_from_regular_tax(regular=reg, income_lines=INCOME, other_lines=other,
                                       schedule2={"21": schedule2({})["21"]})
        values = {**INCOME, **other, **wired["chain"], "16": reg["1040_line_candidates"]["16"]}
        text = render_draft(values, extra_attachments=("Schedule 8812", "Schedule 3", "Form 8863",
                                                        "Schedule EIC"))
        return cr, aotc, s3, eic, reg, wired, values, text

    def test_child_credit_and_actc(self):
        cr, *_ = self.build()
        self.assertEqual(cr["return_line_candidates"]["1040.19"], "638.00")
        self.assertEqual(cr["return_line_candidates"]["1040.28"], "1562.00")

    def test_form8863_lines(self):
        _, aotc, s3, *_ = self.build()
        self.assertEqual(aotc["7"], "2500.00")
        self.assertEqual(aotc["8"], "1000.00")
        self.assertEqual(aotc["9"], "1500.00")
        self.assertEqual(aotc["19"], "0.00")
        self.assertEqual(s3["8"], "0.00")

    def test_eic_matches_table(self):
        *_, eic, _, _, _, _ = self.build()
        self.assertEqual(eic, "3261.00")

    def test_printed_form1040_matches_chain(self):
        *_, wired, _, text = self.build()
        printed = _printed_form1040(text)
        for line, value in wired["chain"].items():
            with self.subTest(line=line):
                self.assertEqual(printed.get(line), value)

    def test_printed_credits_and_refund(self):
        *_, values, text = self.build()
        printed = _printed_form1040(text)
        self.assertEqual(printed["16"], "638.00")
        self.assertEqual(printed["28"], "1562.00")
        self.assertEqual(printed["29"], "1000.00")
        self.assertEqual(printed["27a"], "3261.00")
        self.assertEqual(printed["33"], "7323.00")
        self.assertEqual(printed["34"], "7323.00")

    def test_attachments_listed_with_draft_banner(self):
        *_, text = self.build()
        listed = text.split("Attachments listed on Form 1040", 1)[1]
        for name in ("Schedule 8812", "Schedule 3", "Form 8863", "Schedule EIC"):
            self.assertIn(name, listed)
        self.assertIn("DRAFT - NOT FOR FILING", text)


if __name__ == "__main__":
    unittest.main()
