"""Form 8863 (2025) education credits, hand-checked against the printed form and the Credit Limit
Worksheet in i8863--2025.pdf. Synthetic amounts."""
import unittest

from taxora.form8863 import form8863
from taxora.individual_payroll import WorkpaperError

OK = {"line23_aoc_claimed_4_prior_years": False, "line24_half_time_degree_program": True,
      "line25_completed_first_4_years": False, "line26_drug_felony": False}


def aoc(expenses):
    return {"credit": "aoc", "expenses": expenses, "answers": dict(OK)}


class Form8863Tests(unittest.TestCase):
    def test_both_credits_in_the_phase_out(self):
        # AOC: 27 = 4,000; 30 = 2,000 + 25% x 2,000 = 2,500. Line 4 = 90,000 - 85,000 = 5,000;
        # 6 = 0.500; 7 = 1,250; 8 = 500; 9 = 750. LLC: 11 = 10,000; 12 = 2,000; 17 = 0.500; 18 = 1,000.
        # Worksheet: 3 = 1,750; 4 = 1,500 (tax); 7 = 1,500 on line 19.
        r = form8863("single", magi="85000", form1040_line18="1500",
                     students=[aoc("5000"), {"credit": "llc", "expenses": "12000"}])
        l = r["lines"]
        self.assertEqual(r["students"][0]["30"], "2500.00")
        self.assertEqual((l["6"], l["7"], l["8"], l["9"], l["12"], l["17"], l["18"], l["19"]),
                         ("0.500", "1250.00", "500.00", "750.00", "2000.00", "0.500", "1000.00", "1500.00"))
        self.assertEqual(r["line_candidates"], {"1040.29": "500.00", "schedule3.3": "1500.00"})

    def test_full_credit_joint_and_small_aoc(self):
        # MFJ MAGI 100,000: line 4 = 80,000 >= 20,000 so 1.000. Expenses 1,500: line 30 = 1,500;
        # 7 = 1,500; 8 = 600; 9 = 900; worksheet 5 = 200 (Schedule 3 line 2), line 6 = 4,800.
        r = form8863("mfj", magi="100000", form1040_line18="5000", schedule3_priority="200",
                     students=[aoc("1500")])
        l = r["lines"]
        self.assertEqual((l["6"], l["7"], l["8"], l["9"], l["19"]), ("1.000", "1500.00", "600.00", "900.00", "900.00"))
        self.assertIn("11", r["skipped_lines"])

    def test_three_place_rounding(self):
        # Line 4 = 90,000 - 83,333 = 6,667; 6,667 / 10,000 = 0.6667 rounds to 0.667; 7 = 2,500 x 0.667 = 1,667.50.
        r = form8863("hoh", magi="83333", form1040_line18="9999", students=[aoc("4000")])
        self.assertEqual((r["lines"]["6"], r["lines"]["7"], r["lines"]["8"]), ("0.667", "1667.50", "667.00"))

    def test_under_24_no_refundable_part(self):
        r = form8863("single", magi="50000", form1040_line18="3000", students=[aoc("4000")],
                     no_refundable_aoc=True)
        self.assertEqual((r["lines"]["8"], r["lines"]["9"], r["lines"]["19"]), ("0.00", "2500.00", "2500.00"))

    def test_over_the_limit_gives_nothing(self):
        r = form8863("single", magi="90000", form1040_line18="3000",
                     students=[aoc("4000"), {"credit": "llc", "expenses": "3000"}])
        self.assertEqual((r["lines"]["7"], r["lines"]["18"], r["lines"]["19"]), ("0.00", "0.00", "0.00"))

    def test_refusals(self):
        bad_aoc = {"credit": "aoc", "expenses": "4000", "answers": {**OK, "line26_drug_felony": True}}
        for kwargs in ({"filing_status": "mfs"}, {"magi_adjusted": True}, {"students": [bad_aoc]},
                       {"students": []}):
            args = {"filing_status": "single", "magi": "1", "form1040_line18": "0", "students": [aoc("1")], **kwargs}
            with self.assertRaises(WorkpaperError):
                form8863(args.pop("filing_status"), **args)


if __name__ == "__main__":
    unittest.main()
