"""End-to-end DRAFT for an eighth synthetic return (2025): single filer with W-2 wages 60,000,
bank interest 1,200 (Schedule B) and foreign-corporation ordinary dividends 2,000 (Schedule B),
with 450 of foreign tax withheld on the dividends. Path: Schedule B (Part III answered because
dividends exceed 1,500) -> regular-tax workpaper (AGI 63,200, standard deduction 15,750, taxable
47,450) -> Form 1116 passive basket, one country (Schedule 3 line 1) -> Schedule 3 -> Form 1040
chain via the wiring adapter -> DRAFT print with Schedule B, Schedule 3 and Form 1116 listed.
Synthetic values only.

Hand arithmetic: Tax Table row 47,450-47,500 gives 5,459.00. Form 1116 line 19 = 2,000 / 47,450
= 0.0421 (four decimals). Line 21 = 5,459.00 x 0.0421 = 229.82, which is below the 450 paid, so
the limit binds: line 24 credit 229.82; carryover 220.18 to 2026. Form 1040 line 20 = 229.82.
Line 22 = 5,459.00 - 229.82 = 5,229.18. Withholding 6,000.00 on line 25d gives a refund of 770.82.

Form 1116 line 17 (2,000) is the foreign dividend income with no expenses allocated; the caller
supplies it and this test does not verify the apportionment.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from taxora.draft_print import render_draft
from taxora.form1040_wiring import chain_from_regular_tax
from taxora.form1116 import credit as form1116_credit
from taxora.individual_payroll import cents, usd
from taxora.individual_regular_tax import ordinary_tax
from taxora.individual_schedules_2_3 import schedule2, schedule3
from taxora.schedule_b import schedule_b
from test_individual_regular_tax import calc as reg_calc, fixture as reg_fixture

INCOME = {"1z": "60000.00", "2b": "1200.00", "3b": "2000.00", "4b": "0.00", "5b": "0.00",
          "6b": "0.00", "7a": "0.00", "8": "0.00", "10": "0.00"}
OTHER = {"17": "0.00", "19": "0.00", "25d": "6000.00", "26": "0.00", "27a": "0.00",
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


class EighthSampleForeignCredit(unittest.TestCase):
    def build(self):
        sched_b = schedule_b(interest=[("bank", "1200.00")], excludable="0",
                             dividends=[("foreign corp", "2000.00")],
                             part3={"7a": False, "8": False})
        tax = usd(ordinary_tax(cents("47450.00"), "single")[0])
        cr = form1116_credit(foreign_source_taxable_income="2000.00",
                             total_taxable_income="47450.00", us_tax_before_credit=tax,
                             foreign_taxes_paid="450.00")
        reg = reg_calc(reg_fixture(agi="63200.00", ded="15750", status="single", line16=tax))
        s3 = schedule3({"1": cr["24"]})
        other = {**OTHER, "20": s3["8"]}
        wired = chain_from_regular_tax(regular=reg, income_lines=INCOME, other_lines=other,
                                       schedule2={"21": schedule2({})["21"]})
        values = {**INCOME, **other, **wired["chain"], "16": reg["1040_line_candidates"]["16"]}
        text = render_draft(values, extra_attachments=("Schedule B", "Schedule 3", "Form 1116"))
        return sched_b, tax, cr, reg, s3, wired, values, text

    def test_schedule_b_lines_and_part3(self):
        sched_b, *_ = self.build()
        self.assertEqual(sched_b["line4"], "1200.00")
        self.assertEqual(sched_b["line6"], "2000.00")
        self.assertTrue(sched_b["part3_required"])

    def test_form1116_hand_values(self):
        _, tax, cr, *_ = self.build()
        self.assertEqual(tax, "5459.00")
        self.assertEqual(cr["19"], "0.0421")
        self.assertEqual(cr["21"], "229.82")
        self.assertEqual(cr["24"], "229.82")
        self.assertEqual(cr["carryover_to_next_year"], "220.18")

    def test_printed_form1040_matches_chain(self):
        *_, wired, _, text = self.build()
        printed = _printed_form1040(text)
        for line, value in wired["chain"].items():
            with self.subTest(line=line):
                self.assertEqual(printed.get(line), value)

    def test_printed_credit_tax_and_refund(self):
        *_, s3, wired, values, text = self.build()
        printed = _printed_form1040(text)
        self.assertEqual(s3["8"], "229.82")
        self.assertEqual(printed["16"], "5459.00")
        self.assertEqual(printed["20"], "229.82")
        self.assertEqual(printed["22"], "5229.18")
        self.assertEqual(printed["33"], "6000.00")
        self.assertEqual(printed["34"], "770.82")

    def test_attachments_listed_with_draft_banner(self):
        *_, text = self.build()
        listed = text.split("Attachments listed on Form 1040", 1)[1]
        for name in ("Schedule B", "Schedule 3", "Form 1116"):
            self.assertIn(name, listed)
        self.assertIn("DRAFT - NOT FOR FILING", text)


if __name__ == "__main__":
    unittest.main()
