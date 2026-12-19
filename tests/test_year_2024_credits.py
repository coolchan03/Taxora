"""2024 education and child/dependent credit rules (synthetic amounts).

Sources: f8863--2024.pdf (sha256 71644cc3...), i8863--2024.pdf (sha256 8b0e0fa8...),
f1040s8--2024.pdf (sha256 8b5143ca...), i1040s8--2024.pdf (sha256 90a5507b...).
"""
import unittest

from taxora.form8863 import form8863
from taxora.individual_credits import calculate, digest
from taxora.individual_payroll import WorkpaperError
from taxora.schedule8812_limits import (
    credit_limit_worksheet_b, lines_1_to_11, schedule8812,
)

OK = {"line23_aoc_claimed_4_prior_years": False, "line24_half_time_degree_program": True,
      "line25_completed_first_4_years": False, "line26_drug_felony": False}


class Form8863Year2024(unittest.TestCase):
    def test_same_limits_as_2025(self):
        # 2024 f8863 has the same $180,000/$90,000 ends, $20,000/$10,000 ranges, $4,000 AOC cap
        # and 40% refundable AOC. MAGI 85,000 single: 6=0.500, 7=1,250, 8=500, 9=750.
        r = form8863("single", magi="85000", form1040_line18="1500",
                     students=[{"credit": "aoc", "expenses": "5000", "answers": dict(OK)}], tax_year=2024)
        self.assertEqual(r["tax_year"], 2024)
        self.assertEqual((r["lines"]["6"], r["lines"]["7"], r["lines"]["8"], r["lines"]["9"]),
                         ("0.500", "1250.00", "500.00", "750.00"))

    def test_2024_refuses_other_years(self):
        for year in (2023, 2027):
            with self.subTest(year=year), self.assertRaises(WorkpaperError):
                form8863("single", magi="85000", form1040_line18="1500",
                         students=[{"credit": "llc", "expenses": "1000"}], tax_year=year)


def dep(name="child"):
    return dict(dependent_id=name, source_document_id="dep:" + name, claim="ctc", age_at_year_end=10,
                domestic_eligible=True, qualifying_child_reviewed=True, tin_status="valid_ssn", reviewed=True)


def fixture(year, deps=(), ctc="0", actc="0", tax="10000", agi="50000"):
    return dict(schema="taxora/reviewed-child-credits/1", tax_year=year, client_id="demo", revision_id="r1",
                source_document_id="credits:review", filing_status="single", scope_reviewed=True,
                ordinary_earned_income_reviewed=True, no_worksheet_b_or_disallowance_reviewed=True,
                agi=agi, magi=agi, filers=[dict(owner_id="p1", role="taxpayer", tin_status="valid_ssn", reviewed=True)],
                dependents=list(deps), line18_tax=tax, priority_credits="0", earned_income="50000",
                social_medicare_withheld="0", half_se_tax="0", eitc="0", excess_ss_credit="0",
                controls=dict(source_document_id="credits:control", ctc_count=sum(x["claim"] == "ctc" for x in deps),
                              odc_count=0, reviewed=True, **{"19": ctc, "28": actc}))


class ChildCreditsYear2024(unittest.TestCase):
    def test_2024_ctc_is_2000_per_child(self):
        # 2024 f1040s8 line 5: "Multiply line 4 by $2,000".
        q = fixture(2024, [dep(), dep("b")], ctc="4000")
        r = calculate(q, digest(q))
        self.assertEqual(r["line_candidates"]["5"], "4000.00")
        self.assertEqual(r["line_candidates"]["14"], "4000.00")
        self.assertEqual(r["tax_year"], 2024)

    def test_2025_still_2200(self):
        q = fixture(2025, [dep()], ctc="2200")
        self.assertEqual(calculate(q, digest(q))["line_candidates"]["5"], "2200.00")

    def test_2024_wrong_control_is_refused(self):
        q = fixture(2024, [dep()], ctc="2200")   # 2025 amount for a 2024 return
        with self.assertRaises(WorkpaperError):
            calculate(q, digest(q))

    def test_other_years_refused(self):
        for year in (2023, 2026):
            with self.subTest(year=year), self.assertRaises(WorkpaperError):
                q = fixture(year, [dep()], ctc="2000")
                calculate(q, digest(q))


class Schedule8812Year2024(unittest.TestCase):
    def test_lines_1_to_11_uses_2000(self):
        l = lines_1_to_11(filing_status="single", form1040_line11="50000", ctc_children=2,
                          other_dependents=1, tax_year=2024)
        self.assertEqual((l["5"], l["7"], l["8"]), (400000, 50000, 450000))
        l25 = lines_1_to_11(filing_status="single", form1040_line11="50000", ctc_children=2,
                            other_dependents=1, tax_year=2025)
        self.assertEqual(l25["5"], 440000)

    def test_2024_refundable_credit(self):
        # One child, no tax: line 12 2,000, line 13 0, line 14 0, line 16a 2,000, line 16b 1,700,
        # line 17 1,700, line 18a 50,000 -> line 19 47,500 x 15% = 7,125 -> line 27 = 1,700.
        r = schedule8812(filing_status="single", form1040_line11="50000", ctc_children=1,
                         other_dependents=0, line13=0, earned_income=5_000_000, tax_year=2024)
        self.assertEqual((r["lines"]["16b"], r["lines"]["27"]), ("1700.00", "1700.00"))

    def test_2024_worksheet_b_actc_per_child_1700(self):
        # 2024 i1040s8 Credit Limit Worksheet B line 2: children x $1,700.
        line15, d = credit_limit_worksheet_b(line12_8812="2000", ctc_children=2,
                                             earned_income="10000", ss_medicare_withheld=0)
        self.assertEqual(d["lines"]["2"], "3400.00")
        self.assertEqual(d["lines"]["5"], "1125.00")     # (10,000 - 2,500) x 15%
        self.assertEqual(d["lines"]["13"], "1125.00")    # smaller of 3,400 and 1,125

    def test_other_years_refused(self):
        for year in (2023, 2027):
            with self.subTest(year=year), self.assertRaises(WorkpaperError):
                lines_1_to_11(filing_status="single", form1040_line11="50000", ctc_children=1,
                              other_dependents=0, tax_year=year)
            with self.subTest(year=year, call="schedule"), self.assertRaises(WorkpaperError):
                schedule8812(filing_status="single", form1040_line11="50000", ctc_children=1,
                             other_dependents=0, line13=0, earned_income=500000, tax_year=year)


if __name__ == "__main__":
    unittest.main()
