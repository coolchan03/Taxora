"""End-to-end DRAFT for a sixth synthetic return (2025): single, wages 100,000, itemized deductions
on Schedule A (state income tax 6,000; mortgage interest 9,000 on a post-2017 loan; cash charity
2,000). Path: Schedule A workpaper -> itemized-or-standard workpaper (itemized is chosen because
17,000 exceeds the 15,750 single standard deduction) -> regular-tax workpaper -> Form 1040 chain via
the wiring adapter -> DRAFT print with Schedule A listed. Synthetic values only.

Hand arithmetic: Schedule A line 5e 6,000 + line 8e 9,000 + line 11 2,000 = line 17 17,000.
AGI 100,000 - 17,000 = taxable 83,000. Taxable income under 100,000 uses the printed 2025 Tax Table
row 83,000 to 83,050, which gives 13,180.00. Withholding 12,000 is on line 25d, so the amount owed is 1,180.00.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from taxora.draft_print import render_draft
from taxora.form1040_wiring import chain_from_regular_tax
from taxora.individual_deductions import digest as deduction_digest
from taxora.individual_schedule_a import calculate, calculate_with_deductions, digest as schedule_a_digest
from test_individual_schedule_a import expense, fixture as schedule_a_fixture, loan, pins as schedule_a_pins
from test_individual_deductions import req as deduction_request
from test_individual_regular_tax import calc as reg_calc, fixture as reg_fixture

INCOME = {"1z": "100000.00", "2b": "0.00", "3b": "0.00", "4b": "0.00", "5b": "0.00", "6b": "0.00",
          "7a": "0.00", "8": "0.00", "10": "0.00"}
OTHER = {"17": "0.00", "19": "0.00", "20": "0.00", "25d": "12000.00", "26": "0.00", "27a": "0.00",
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


def _schedule_a():
    a, p = schedule_a_fixture(
        agi="100000", status="single",
        expenses=[expense("state_income", "6000"), expense("cash_charity60", "2000")],
        mortgages=[loan(balance="300000", interest="9000")])
    return a, p, calculate(a, p, schedule_a_pins(a, p))


class SixthSampleItemized(unittest.TestCase):
    def build(self):
        a, p, sa = _schedule_a()
        line17 = sa["line_candidates"]["17"]
        dreq = deduction_request("single", "100000")
        dreq["standard"]["method"] = "itemized"
        dreq["standard"]["itemized_allowed"] = line17
        trusted = {"current": schedule_a_digest(a), "prior": schedule_a_digest(p),
                   "deductions": deduction_digest(dreq)}
        ded = calculate_with_deductions(a, p, dreq, trusted)
        reg = reg_calc(reg_fixture(agi="100000", ded=line17, status="single", line16="13180.00"))
        other = dict(OTHER)
        wired = chain_from_regular_tax(regular=reg, income_lines=INCOME, other_lines=other,
                                       schedule2={"21": "0.00"})
        values = {**INCOME, **other, **wired["chain"], "16": reg["1040_line_candidates"]["16"]}
        text = render_draft(values, extra_attachments=("Schedule A",))
        return sa, ded, reg, wired, values, text

    def test_schedule_a_lines_match_hand_value(self):
        sa = _schedule_a()[2]
        self.assertEqual(sa["line_candidates"]["5e"], "6000.00")
        self.assertEqual(sa["line_candidates"]["8e"], "9000.00")
        self.assertEqual(sa["line_candidates"]["11"], "2000.00")
        self.assertEqual(sa["line_candidates"]["17"], "17000.00")

    def test_itemized_selected_over_standard(self):
        _, ded, *_ = self.build()
        self.assertEqual(ded["return_line_candidates"]["1040.12e"], "17000.00")
        self.assertTrue(ded["schedule_a"]["itemize"])

    def test_regular_tax_on_reduced_taxable_income(self):
        _, _, reg, *_ = self.build()
        self.assertEqual(reg["1040_line_candidates"]["16"], "13180.00")

    def test_printed_form1040_matches_chain(self):
        *_, wired, _, text = self.build()
        printed = _printed_form1040(text)
        for line, value in wired["chain"].items():
            with self.subTest(line=line):
                self.assertEqual(printed.get(line), value)

    def test_printed_deduction_tax_and_owed(self):
        *_, wired, values, text = self.build()
        printed = _printed_form1040(text)
        self.assertEqual(printed["14"], "17000.00")
        self.assertEqual(printed["15"], "83000.00")
        self.assertEqual(printed["16"], "13180.00")
        self.assertEqual(printed["25d"], "12000.00")
        self.assertEqual(printed["37"], "1180.00")

    def test_schedule_a_listed_with_draft_banner(self):
        *_, text = self.build()
        listed = text.split("Attachments listed on Form 1040", 1)[1]
        self.assertIn("Schedule A", listed)
        self.assertIn("DRAFT - NOT FOR FILING", text)


if __name__ == "__main__":
    unittest.main()
