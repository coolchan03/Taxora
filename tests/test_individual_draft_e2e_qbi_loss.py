"""End-to-end DRAFT for a seventh synthetic return (2025): single self-employed filer with W-2 wages
of 50,000 and two Schedule C businesses. Business A has a net loss of -6,000 (gross 40,000, expenses
46,000). Business B has a profit of 10,000 (gross 30,000, expenses 20,000). Net Schedule C = 4,000.

Why two businesses: the chain refuses a negative Form 1040 line 8 (Schedule 1 business income), so a
single loss-only Schedule C cannot reach the return yet. Netting a profitable business keeps line 8
non-negative while the QBI deduction still nets the loss (see the test for the effect of the loss).

Path: two Schedule C -> Schedule SE on the 4,000 net -> regular-tax workpaper with the QBI items
(-6,000 and +10,000) -> Form 1040 chain via the wiring adapter -> DRAFT print with Schedule C,
Schedule SE and Form 8995 listed. Synthetic values only.

Hand arithmetic: SE 4a = 4,000 x 0.9235 = 3,694.00; line 12 = 565.19; line 13 = 282.60.
AGI = 50,000 + 4,000 - 282.60 = 53,717.40. Taxable before QBI = 53,717.40 - 15,750 = 37,967.40.
Form 8995 net QBI = -6,000 + 10,000 = 4,000, so the deduction is 20% = 800.00 (without the loss it
would be 2,000.00). Taxable = 37,167.40. Tax Table row 37,150-37,200 gives 4,223.00.
Schedule 2 line 4 = SE tax 565.19. Total tax 4,788.19.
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
from test_individual_regular_tax import calc as reg_calc, fixture as reg_fixture, item

WAGES = "50000.00"
OTHER = {"17": "0.00", "19": "0.00", "20": "0.00", "25d": "0.00", "26": "0.00", "27a": "0.00",
         "28": "0.00", "29": "0.00", "30": "0.00", "31": "0.00"}
ROW = re.compile(r"^\s*(\S+)\s{2}.*\s(-?[\d,]+\.\d{2})\s*$")
KW = dict(returns="0.00", other_income="0.00", cogs="0.00", line27a="0.00", other_expenses=[],
          home_office="0.00")


def _printed_form1040(text):
    body = text.split("Form 1040 (2025)", 1)[1].split("Attachments listed on Form 1040", 1)[0]
    out = {}
    for row in body.splitlines():
        m = ROW.match(row)
        if m:
            out[m.group(1)] = m.group(2).replace(",", "")
    return out


def _schedules():
    a = schedule_c(gross_receipts="40000.00", expenses={"18": "46000.00"}, **KW)
    b = schedule_c(gross_receipts="30000.00", expenses={"18": "20000.00"}, **KW)
    net = format(float(a["line31"]) + float(b["line31"]), ".2f")
    se = schedule_se(line_1a="0", line_1b="0", line_2=net, line_5a="0", line_8a="0",
                     line_8b="0", line_8c="0", optional_method=False)
    return a, b, net, se


class SeventhSampleQbiLoss(unittest.TestCase):
    def build(self):
        a, b, net, se = _schedules()
        half = se["lines"]["13"]
        income = {"1z": WAGES, "2b": "0.00", "3b": "0.00", "4b": "0.00", "5b": "0.00",
                  "6b": "0.00", "7a": "0.00", "8": net, "10": half}
        agi = format(float(WAGES) + float(net) - float(half), ".2f")
        tax = usd(ordinary_tax(cents("37167.40"), "single")[0])
        reg = reg_calc(reg_fixture(
            agi=agi, ded="15750", status="single",
            items=[item("business", "-6000", "biz_a"), item("business", "10000", "biz_b")],
            line13a="800.00", line16=tax))
        s2 = schedule2({"4": se["lines"]["12"]})
        wired = chain_from_regular_tax(regular=reg, income_lines=income, other_lines=OTHER,
                                       schedule2={"21": s2["21"]})
        values = {**income, **OTHER, **wired["chain"], "16": reg["1040_line_candidates"]["16"],
                  "23": s2["21"]}
        text = render_draft(values, extra_attachments=("Schedule C", "Schedule SE", "Form 8995"))
        return a, b, net, se, s2, reg, wired, values, text

    def test_schedule_c_businesses_and_se(self):
        a, b, net, se, *_ = self.build()
        self.assertEqual(a["line31"], "-6000.00")
        self.assertEqual(b["line31"], "10000.00")
        self.assertEqual(net, "4000.00")
        self.assertEqual(se["lines"]["4a"], "3694.00")
        self.assertEqual(se["lines"]["12"], "565.19")
        self.assertEqual(se["lines"]["13"], "282.60")

    def test_qbi_nets_the_loss(self):
        *_, reg, _, _, _ = self.build()
        q = reg["qbi"]
        self.assertEqual(q["line_candidates"]["2"], "4000.00")
        self.assertEqual(q["deduction"], "800.00")
        self.assertEqual(q["business_loss_carryout"], "0.00")
        self.assertEqual(reg["1040_line_candidates"]["13a"], "800.00")

    def test_printed_form1040_matches_chain(self):
        *_, wired, _, text = self.build()
        printed = _printed_form1040(text)
        for line, value in wired["chain"].items():
            with self.subTest(line=line):
                self.assertEqual(printed.get(line), value)

    def test_printed_amounts(self):
        *_, reg, wired, values, text = self.build()
        printed = _printed_form1040(text)
        self.assertEqual(printed["8"], "4000.00")
        self.assertEqual(printed["10"], "282.60")
        self.assertEqual(printed["11a"], "53717.40")
        self.assertEqual(printed["14"], "16550.00")  # 12e 15750 + 13a QBI 800
        self.assertEqual(printed["15"], "37167.40")
        self.assertEqual(printed["16"], "4223.00")
        self.assertEqual(printed["23"], "565.19")

    def test_attachments_listed_with_draft_banner(self):
        *_, text = self.build()
        listed = text.split("Attachments listed on Form 1040", 1)[1]
        for name in ("Schedule C", "Schedule SE", "Form 8995"):
            self.assertIn(name, listed)
        self.assertIn("DRAFT - NOT FOR FILING", text)


if __name__ == "__main__":
    unittest.main()
