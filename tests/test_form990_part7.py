"""Form 990 (2025) Part VII (taxora/form990_part7.py). Synthetic values, checked by hand.
Source: f990--2025.pdf Part VII Sections A and B."""
import unittest
from decimal import Decimal as D

from taxora.form990_part7 import section_a, section_b

CONT = {"d": "0", "e": "0", "f": "0"}


def person(name, d, e="0", f="0", **boxes):
    return {"name": name, "d": d, "e": e, "f": f, **boxes}


class SectionATests(unittest.TestCase):
    def test_totals_and_line_4_over_150k(self):
        persons = [person("A", "120000.00", "20000.00", "15000.00", officer=True),
                   person("B", "50000.00", individual_trustee=True)]
        r = section_a(persons=persons, continuation_total={"d": "5000.00", "e": "0", "f": "0"},
                      line2_count=1, line5=False, reviewed=True)
        self.assertEqual(r["1b"]["d"], D("170000.00"))
        self.assertEqual(r["1d"]["d"], D("175000.00"))
        # A: 120,000 + 20,000 + 15,000 = 155,000 > 150,000 -> line 4 Yes -> Schedule J.
        self.assertTrue(r["4"])
        self.assertTrue(r["part_iv_line_23"])

    def test_exactly_150k_is_not_greater(self):
        r = section_a(persons=[person("A", "100000.00", "30000.00", "20000.00", officer=True)],
                      continuation_total=CONT, line2_count=0, line5=False, reviewed=True)
        self.assertFalse(r["4"])
        self.assertFalse(r["part_iv_line_23"])

    def test_former_person_makes_line_3_yes(self):
        p = person("F", "120000.00", former=True, former_role="officer")
        r = section_a(persons=[p], continuation_total=CONT, line2_count=1, line5=False,
                      reviewed=True)
        self.assertTrue(r["3"])
        self.assertTrue(r["part_iv_line_23"])

    def test_former_director_threshold_is_10000(self):
        ok = person("D", "10000.01", former=True, former_role="director_trustee")
        section_a(persons=[ok], continuation_total=CONT, line2_count=0, line5=False, reviewed=True)
        low = person("D", "10000.00", former=True, former_role="director_trustee")
        with self.assertRaisesRegex(ValueError, "10,000"):
            section_a(persons=[low], continuation_total=CONT, line2_count=0, line5=False,
                      reviewed=True)

    def test_line_5_yes_requires_schedule_j(self):
        r = section_a(persons=[person("A", "0", officer=True)], continuation_total=CONT,
                      line2_count=0, line5=True, reviewed=True)
        self.assertTrue(r["part_iv_line_23"])

    def test_refuses_two_boxes_unless_officer_and_director(self):
        with self.assertRaisesRegex(ValueError, "both"):
            section_a(persons=[person("A", "0", officer=True, key_employee=True)],
                      continuation_total=CONT, line2_count=0, line5=False, reviewed=True)
        section_a(persons=[person("A", "0", officer=True, individual_trustee=True)],
                  continuation_total=CONT, line2_count=0, line5=False, reviewed=True)

    def test_refuses_no_box_and_negative(self):
        with self.assertRaisesRegex(ValueError, "box"):
            section_a(persons=[person("A", "0")], continuation_total=CONT, line2_count=0,
                      line5=False, reviewed=True)
        with self.assertRaises(ValueError):
            section_a(persons=[person("A", "-1", officer=True)], continuation_total=CONT,
                      line2_count=0, line5=False, reviewed=True)

    def test_highest_compensated_needs_over_100k_and_max_five(self):
        with self.assertRaisesRegex(ValueError, "highest compensated"):
            section_a(persons=[person("H", "100000.00", highest_compensated=True)],
                      continuation_total=CONT, line2_count=0, line5=False, reviewed=True)
        six = [person(f"H{i}", "120000.00", highest_compensated=True) for i in range(6)]
        with self.assertRaisesRegex(ValueError, "five"):
            section_a(persons=six, continuation_total=CONT, line2_count=6, line5=False,
                      reviewed=True)

    def test_line_2_cannot_be_below_listed_count(self):
        p = person("A", "150000.00", officer=True)
        with self.assertRaisesRegex(ValueError, "line 2"):
            section_a(persons=[p], continuation_total=CONT, line2_count=0, line5=False,
                      reviewed=True)

    def test_unreviewed_and_missing_line_5(self):
        with self.assertRaises(ValueError):
            section_a(persons=[], continuation_total=CONT, line2_count=0, line5=False,
                      reviewed=False)
        with self.assertRaisesRegex(ValueError, "line 5"):
            section_a(persons=[], continuation_total=CONT, line2_count=0, line5=None,
                      reviewed=True)


class SectionBTests(unittest.TestCase):
    def test_contractors_listed_over_100k(self):
        r = section_b(contractors=[{"name": "X", "compensation": "150000.00"},
                                   {"name": "Y", "compensation": "100000.01"}],
                      line2_count=3, reviewed=True)
        self.assertEqual(r["total"], D("250000.01"))
        self.assertEqual(r["listed"], 2)

    def test_refuses_100k_or_less_and_more_than_five(self):
        with self.assertRaisesRegex(ValueError, "100,000"):
            section_b(contractors=[{"name": "X", "compensation": "100000.00"}], line2_count=1,
                      reviewed=True)
        six = [{"name": str(i), "compensation": "200000.00"} for i in range(6)]
        with self.assertRaisesRegex(ValueError, "five"):
            section_b(contractors=six, line2_count=6, reviewed=True)


if __name__ == "__main__":
    unittest.main()
