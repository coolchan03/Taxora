"""Schedule EIC tests and EIC Steps 1, 3 and 4 (2025 Instructions for Form 1040, pages 40-44).

Credits are read from the 2025 EIC Table (same instructions, pages 49-59): $649 at $10,000 with no
child, $4,328 at $20,000 with one child (single column).
"""
import unittest

from taxora.eic_2025 import EICError
from taxora.schedule_eic_2025 import child_tests, eic_eligibility, eic_with_schedule, treated_as_child_of

FILER = {"birth_date": "1990-06-01", "valid_ssn_by_due_date": True, "nonresident_alien_part_of_2025": False,
         "files_form_2555": False, "main_home_in_us_over_half_2025": True,
         "could_be_qualifying_child_of_another": False, "can_be_claimed_as_dependent": False}
KID = {"relationship": "son", "birth_date": "2015-05-01", "days_lived_with_you_in_us": 365, "valid_ssn": True}


def kid(**k):
    return dict(KID, **k)


def run(c, **k):
    return child_tests(c, filing_status=k.pop("fs", "single"), filer_birth_date=k.pop("filer", "1990-06-01"), **k)


class ChildTests(unittest.TestCase):
    def test_under_19_qualifies(self):
        r = run(kid())
        self.assertEqual((r["qualifies"], r["age_test"]), (True, "under 19"))

    def test_age_cutoffs_use_day_before_birthday(self):
        self.assertEqual(run(kid(birth_date="2007-01-01"))["failed"], ["age"])
        self.assertTrue(run(kid(birth_date="2007-01-02"))["qualifies"])
        self.assertEqual(run(kid(birth_date="2002-01-02", full_time_student=True))["age_test"],
                         "under 24 full-time student")
        self.assertEqual(run(kid(birth_date="2002-01-01", full_time_student=True))["failed"], ["age"])

    def test_must_be_younger_unless_disabled(self):
        self.assertEqual(run(kid(relationship="sister", birth_date="2008-01-01"), filer="2009-01-01")["failed"],
                         ["age"])
        self.assertTrue(run(kid(relationship="sister", birth_date="1985-01-01",
                                  permanently_totally_disabled=True))["qualifies"])
        # On a joint return the child need only be younger than one spouse.
        self.assertTrue(run(kid(relationship="brother", birth_date="2008-01-01"), fs="mfj",
                              filer="2009-01-01", spouse_birth_date="1990-01-01")["qualifies"])

    def test_residency_and_its_exception(self):
        self.assertEqual(run(kid(days_lived_with_you_in_us=182))["failed"], ["residency"])
        self.assertTrue(run(kid(days_lived_with_you_in_us=183))["qualifies"])
        self.assertTrue(run(kid(birth_date="2025-10-01", days_lived_with_you_in_us=92,
                                  born_died_or_placed_2025_home_more_than_half_the_time=True))["qualifies"])

    def test_relationship_joint_return_and_married_child(self):
        self.assertEqual(run(kid(relationship="cousin"))["failed"], ["relationship"])
        self.assertTrue(run(kid(relationship="descendant"))["qualifies"])
        self.assertEqual(run(kid(files_joint_return=True))["failed"], ["joint return"])
        self.assertTrue(run(kid(files_joint_return=True, joint_return_only_for_refund=True))["qualifies"])
        self.assertEqual(run(kid(married_end_of_2025=True))["failed"], ["married child"])
        self.assertTrue(run(kid(married_end_of_2025=True, you_can_claim_as_dependent=True))["qualifies"])


class TieBreakerTests(unittest.TestCase):
    def c(self, name, parent, agi, days=365, claims=True):
        return {"name": name, "parent": parent, "agi": agi, "days_lived": days, "claims": claims}

    def test_parent_wins_over_grandparent(self):
        self.assertEqual(treated_as_child_of([self.c("you", True, 20000), self.c("grandma", False, 90000)]), "you")

    def test_two_parents_longer_time_then_higher_agi(self):
        self.assertEqual(treated_as_child_of([self.c("a", True, 50000, 200), self.c("b", True, 90000, 165)]), "a")
        self.assertEqual(treated_as_child_of([self.c("a", True, 50000, 180), self.c("b", True, 90000, 180)]), "b")

    def test_parent_not_claiming(self):
        parent = self.c("mom", True, 30000, claims=False)
        self.assertEqual(treated_as_child_of([parent, self.c("grandma", False, 40000)]), "grandma")
        self.assertIsNone(treated_as_child_of([parent, self.c("grandma", False, 25000)]))


class EligibilityTests(unittest.TestCase):
    def test_no_child_age_band(self):
        for born, ok in (("2001-01-01", True), ("2001-01-02", False), ("1961-01-01", True), ("1960-12-31", False)):
            r = eic_eligibility(filing_status="single", filer=dict(FILER, birth_date=born))
            self.assertEqual(r["eligible"], ok, born)

    def test_no_child_credit(self):
        r = eic_with_schedule(filing_status="single", filer=FILER, earned_income="10000", agi="10000",
                              investment_income="0", no_disallowance_requiring_8862=True)
        self.assertEqual(r["credit"], "649.00")

    def test_one_child_credit(self):
        r = eic_with_schedule(filing_status="hoh", filer=FILER, children=[kid()], earned_income="20000",
                              agi="20000", investment_income="0", no_disallowance_requiring_8862=True)
        self.assertEqual((r["credit"], r["schedule_eic"]["qualifying_children"]), ("4328.00", 1))

    def test_separated_spouse_rule(self):
        together = dict(FILER, same_principal_residence_last_6_months=True,
                        legally_separated_lived_apart_end_2025=False)
        r = eic_eligibility(filing_status="mfs", filer=together, children=[kid()])
        self.assertEqual(r["stop"], "Step 3 question 5: married, lived together, not legally separated")
        apart = dict(FILER, same_principal_residence_last_6_months=False)
        r = eic_with_schedule(filing_status="mfs", filer=apart, children=[kid()], earned_income="20000",
                              agi="20000", investment_income="0", no_disallowance_requiring_8862=True)
        self.assertEqual((r["credit"], r["schedule_eic"]["mfs_separated_rule_met"]), ("4328.00", True))

    def test_stops(self):
        self.assertEqual(eic_eligibility(filing_status="hoh", filer=FILER, married=True)["stop"],
                         "Step 4 question 1: married filing separately or head of household, no qualifying child")
        self.assertTrue(eic_eligibility(filing_status="single", filer=dict(FILER, valid_ssn_by_due_date=False))
                        ["stop"].startswith("Step 1 question 2"))
        self.assertTrue(eic_eligibility(filing_status="single", filer=dict(FILER, can_be_claimed_as_dependent=True))
                        ["stop"].startswith("Step 4 question 6"))
        r = eic_with_schedule(filing_status="single", filer=dict(FILER, files_form_2555=True), earned_income="9000",
                              agi="9000", investment_income="0", no_disallowance_requiring_8862=True)
        self.assertEqual(r["credit"], "0.00")

    def test_child_claimed_by_someone_else_drops_to_no_child_rules(self):
        r = eic_eligibility(filing_status="single", filer=FILER, children=[kid(treated_as_yours=False)])
        self.assertEqual((r["qualifying_children"], r["age_25_to_64"]), (0, True))

    def test_child_without_ssn_gives_self_only_eic(self):
        # Pub 596 (2025) Rule 2: the no-SSN child gives no higher EIC; the filer (35, U.S. home)
        # gets the no-child credit, $649 at $10,000 in the 2025 EIC Table.
        e = eic_eligibility(filing_status="single", filer=FILER, children=[kid(valid_ssn=False)])
        self.assertEqual((e["eligible"], e["qualifying_children"], e["self_only_children_without_ssn"]),
                         (True, 0, True))
        r = eic_with_schedule(filing_status="single", filer=FILER, children=[kid(valid_ssn=False)],
                              earned_income="10000", agi="10000", investment_income="0",
                              no_disallowance_requiring_8862=True)
        self.assertEqual(r["credit"], "649.00")
        # Self-only still needs age 25-64: a 22-year-old filer gets nothing.
        young = eic_eligibility(filing_status="single", filer=dict(FILER, birth_date="2003-06-01"),
                                children=[kid(valid_ssn=False)])
        self.assertTrue(young["stop"].startswith("Step 4 question 2"))

    def test_child_without_ssn_married_refused(self):
        with self.assertRaises(EICError):
            eic_eligibility(filing_status="hoh", married=True, filer=FILER,
                            children=[kid(valid_ssn=False)])


if __name__ == "__main__":
    unittest.main()
