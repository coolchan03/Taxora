"""End-to-end DRAFT for one synthetic individual return (2025): regular-tax workpaper -> Form 1040
chain (via the wiring adapter) -> Schedule 2 with Form 5329 -> DRAFT print. The printed Form 1040
amounts are parsed back out of the text and compared with the chain. Synthetic values only.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from taxora.draft_print import render_draft
from taxora.form1040_wiring import chain_from_regular_tax
from taxora.form5329 import part1, part3, part9
from taxora.individual_payroll import cents, usd
from taxora.individual_regular_tax import ordinary_tax
from taxora.individual_schedules_2_3 import schedule2
from test_individual_regular_tax import calc, fixture

INCOME = {"1z": "60000.00", "2b": "0.00", "3b": "0.00", "4b": "0.00", "5b": "0.00", "6b": "0.00",
          "7a": "0.00", "8": "0.00", "10": "0.00"}
OTHER = {"17": "0.00", "19": "0.00", "20": "0.00", "25d": "0.00", "26": "0.00", "27a": "0.00",
         "28": "0.00", "29": "0.00", "30": "0.00", "31": "0.00"}
ROW = re.compile(r"^\s*(\S+)\s{2}.*\s(-?[\d,]+\.\d{2})\s*$")


def _regular():
    tax = usd(ordinary_tax(cents("45000"), "single")[0])      # AGI 60000 less deduction 15000
    return calc(fixture(agi="60000", ded="15000", line16=tax))


def _form5329():
    return {**part1({"1": "10000.00", "2": "2000.00"}),
            **part3({"9": "1000.00", "10": "100.00", "11": "200.00", "12": "100.00",
                      "15": "300.00", "ira_value": "5000.00"})}


def _printed_form1040(text):
    body = text.split("Form 1040 (2025)", 1)[1].split("Form 5329 (2025) - attached", 1)[0]
    out = {}
    for row in body.splitlines():
        m = ROW.match(row)
        if m:
            out[m.group(1)] = m.group(2).replace(",", "")
    return out


class IndividualDraftEndToEnd(unittest.TestCase):
    def build(self):
        reg = _regular()
        merged = _form5329()
        s2 = schedule2({}, form5329=merged)
        wired = chain_from_regular_tax(regular=reg, income_lines=INCOME, other_lines=OTHER,
                                       schedule2={"21": s2["21"]})
        # Line 23 is the Schedule 2 total and line 16 is the regular-tax figure; the chain does not
        # re-emit either, so the draft prints them from their sources.
        values = {**INCOME, **{k: v for k, v in OTHER.items() if k != "23"}, **wired["chain"],
                  "16": reg["1040_line_candidates"]["16"], "23": s2["21"]}
        # Form 5329 is triggered by Schedule 2 line 8, not by a Form 1040 line, so it is named as an extra.
        text = render_draft(values, attachments={"Form 5329": merged}, extra_attachments=("Form 5329",))
        return reg, merged, s2, wired, values, text

    def test_printed_form1040_totals_match_chain(self):
        _, _, _, wired, _, text = self.build()
        printed = _printed_form1040(text)
        for line, value in wired["chain"].items():
            with self.subTest(line=line):
                self.assertEqual(printed.get(line), value)

    def test_line23_matches_schedule2_and_form5329(self):
        _, merged, s2, wired, _, text = self.build()
        printed = _printed_form1040(text)
        self.assertEqual(printed["23"], s2["21"])
        self.assertEqual(s2["8"], "854.00")
        self.assertIn("Form 5329 (2025) - attached", text)

    def test_draft_banner_and_attachment_listed(self):
        *_, text = self.build()
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("Form 5329", text.split("Attachments listed on Form 1040", 1)[1])

    def test_regular_tax_totals_match_printed_line_16_and_37(self):
        reg, _, _, wired, _, text = self.build()
        printed = _printed_form1040(text)
        self.assertEqual(printed["16"], reg["1040_line_candidates"]["16"])
        self.assertEqual(printed["37"], wired["chain"]["37"])


if __name__ == "__main__":
    unittest.main()
