"""2024 Schedule EIC tests, hand-checked against i1040gi--2024.pdf and f1040sei--2024.pdf."""
import unittest

from taxora.eic_2025 import EICError
from taxora.schedule_eic_2025 import eic_eligibility


def filer(**kw):
    f = dict(birth_date="1990-05-01", valid_ssn_by_due_date=True, files_form_2555=False,
             nonresident_alien_part_of_2024=False, main_home_in_us_over_half_2024=True,
             could_be_qualifying_child_of_another=False, can_be_claimed_as_dependent=False)
    f.update(kw)
    return f


def child(**kw):
    c = dict(relationship="son", birth_date="2015-03-01", days_lived_with_you_in_us=184, valid_ssn=True)
    c.update(kw)
    return c


def run(children=(), **kw):
    return eic_eligibility(filing_status="single", filer=filer(**kw), children=children, year=2024)


class ScheduleEIC2024(unittest.TestCase):
    def test_residency_is_more_than_half_of_366_days(self):
        self.assertEqual(run([child()])["qualifying_children"], 1)
        self.assertEqual(run([child(days_lived_with_you_in_us=183)])["children"][0]["failed"], ["residency"])

    def test_child_ages(self):
        self.assertEqual(run([child(birth_date="2006-01-02")])["children"][0]["age_test"], "under 19")
        self.assertEqual(run([child(birth_date="2005-12-31")])["children"][0]["failed"], ["age"])
        self.assertTrue(run([child(birth_date="2001-06-01", full_time_student=True)])["children"][0]["qualifies"])
        with self.assertRaises(EICError):
            run([child(birth_date="2006-01-01")])

    def test_filer_age_without_child(self):
        for born, ok in (("2000-01-01", True), ("2000-01-02", False), ("1960-01-01", True), ("1959-12-31", False)):
            self.assertEqual(run(birth_date=born)["eligible"], ok, born)
