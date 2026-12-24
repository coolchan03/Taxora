import unittest
from decimal import Decimal as D

from taxora.form8839_adoption import adoption_credit, employer_benefits


def credit(children=None, **kw):
    base = dict(magi="100000", line18_1040="12000", credit_limit_deductions="0", reviewed=True)
    base.update(kw)
    return adoption_credit(children or [dict(expenses="20000", status="final_2025_or_earlier")], **base)


class Form8839Tests(unittest.TestCase):
    def test_instruction_example_split(self):
        r = credit()
        self.assertEqual(r["children"][0]["line6"], D("17280.00"))
        self.assertEqual(r["line13"], D("5000.00"))
        self.assertEqual(r["line14"], D("12280.00"))
        self.assertEqual(r["line17"], D("12000.00"))
        self.assertEqual(r["line18"], D("12000.00"))
        self.assertEqual(r["carryforward_to_2026"], D("280.00"))

    def test_phase_out(self):
        r = credit(magi="279190")
        self.assertEqual(r["line9"], D("0.500"))
        self.assertEqual(r["children"][0]["line10"], D("8640.00"))
        self.assertEqual(r["children"][0]["line11a"], D("8640.00"))
        self.assertEqual(r["line13"], D("5000.00"))
        self.assertEqual(credit(magi="299190")["line12"], D("0.00"))

    def test_special_needs_fixed_amount(self):
        c = dict(special_needs=True, final_2025=True, expenses="0", prior="3000", status="final_2025_or_earlier")
        r = credit([c])
        self.assertEqual(r["children"][0]["line5"], D("14280.00"))
        self.assertEqual(r["children"][0]["line4"], D("14280.00"))

    def test_two_children_refundable_per_child(self):
        r = credit([dict(expenses="3000", status="final_2025_or_earlier"), dict(expenses="9000", status="final_2025_or_earlier")])
        self.assertEqual(r["line13"], D("8000.00"))
        self.assertEqual(r["line12"], D("12000.00"))
        self.assertEqual(r["line14"], D("4000.00"))

    def test_carryforward_buckets_oldest_first(self):
        r = credit(carryforward_buckets={"2020": "500", "2021": "0", "2022": "0", "2023": "1000", "2024": "0"},
                   prior_carryforward="1500", line18_1040="800")
        # line 16 = 13780, limit 800: 2020 absorbs 500, 2023 loses 300 -> 12980 carries, nothing expires
        self.assertEqual(r["carryforward_to_2026"], D("12980.00"))

    def test_2020_bucket_expires(self):
        r = credit(carryforward_buckets={"2020": "500", "2021": "0", "2022": "0", "2023": "0", "2024": "0"},
                   prior_carryforward="500", line18_1040="0")
        self.assertEqual(r["line17"], D("0.00"))
        self.assertEqual(r["carryforward_to_2026"], D("12280.00"))

    def test_part_three(self):
        r = employer_benefits([dict(employer_benefits="20000", prior="0")], magi="100000", reviewed=True)
        self.assertEqual(r["children"][0]["line24"], D("17280.00"))
        self.assertEqual(r["line30"], D("17280.00"))
        self.assertEqual(r["line31"], D("2720.00"))
        r = employer_benefits([dict(employer_benefits="10000", prior="0")], magi="279190", reviewed=True)
        self.assertEqual(r["children"][0]["line28"], D("5000.00"))
        self.assertEqual(r["line30"], D("5000.00"))
        self.assertEqual(r["line31"], D("5000.00"))

    def test_refusals(self):
        for call in (lambda: credit([dict(expenses="1", foreign=True, status="not_final")]),
                     lambda: adoption_credit([], magi="1", reviewed=True),
                     lambda: credit(reviewed=False),
                     lambda: credit(carryforward_buckets={"2020": "0"}),
                     lambda: credit([dict(maximum="20000", expenses="1")]),
                     lambda: employer_benefits([dict(employer_benefits="5", foreign=True, final_2025=True, status="final_2025_or_earlier")],
                                               magi="1", reviewed=True)):
            with self.assertRaises(ValueError):
                call()



class MoreChildrenAndPriorYearBenefits(unittest.TestCase):
    def test_four_children_two_forms(self):
        r = credit([dict(expenses="1000")] * 4)
        self.assertEqual((r["line12"], r["line13"], r["forms_8839"]), (D("4000.00"), D("4000.00"), 2))

    def test_exclusion_of_prior_year_benefits_worksheet(self):
        # Foreign child final in 2025, benefits 10,000 (6,000 before 2025). MAGI 279,190: 0.500 phase-out.
        # 19 = 10,000, 24 = 10,000, 28 = 5,000, 29 = 30 = 5,000, 23 = 10,000. Worksheet: 4 = 5,000, 5 = 6,000,
        # 6 = 0 (line 31), 7 = 5,000, 8 = 4,000, 9 = 1,000 of prior-year benefits excluded.
        kid = dict(employer_benefits="10000", benefits_before_year="6000", foreign=True, final_2025=True,
                   status="final_2025_or_earlier")
        r = employer_benefits([kid], magi="279190", reviewed=True)
        w = r["exclusion_of_prior_year_benefits"]
        self.assertEqual((r["line23"], r["line30"], r["line31"]), (D("10000.00"), D("5000.00"), D("0.00")))
        self.assertEqual((w["4"], w["6"], w["7"], w["8"], w["9"]),
                         (D("5000.00"), D("0.00"), D("5000.00"), D("4000.00"), D("1000.00")))
        # No phase-out: line 30 = line 23, lines 4-6 skipped, 9 = 6,000.
        r = employer_benefits([kid], magi="100000", reviewed=True)
        self.assertEqual((r["line31"], r["exclusion_of_prior_year_benefits"]["9"]), (D("0.00"), D("6000.00")))
        self.assertNotIn("4", r["exclusion_of_prior_year_benefits"])


if __name__ == "__main__":
    unittest.main()
