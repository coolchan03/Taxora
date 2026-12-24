"""Section 7701(b) residency (taxora/substantial_presence_test.py), hand-checked."""
import unittest

from taxora.substantial_presence_test import residency_status


def run(**kw):
    a = dict(lawful_permanent_resident=False, first_year_election=False, days_current=120, days_prior_1=183,
             days_prior_2=183, tax_home_and_closer_connection_foreign=False, adjustment_of_status_steps=False,
             reviewed=True)
    a.update(kw)
    return residency_status(**a)


class ResidencyTests(unittest.TestCase):
    def test_classic_121_day_boundary(self):
        # 120 + 183/3 + 183/6 = 120 + 61 + 30.5 = 211.5 >= 183 (resident); 31 days current year minimum met.
        self.assertTrue(run()["resident"])
        # Exactly 183: 90 + 180/3 + 180/6 = 90 + 60 + 30 = 180 (<183), and 93 + 60 + 30 = 183 (meets).
        self.assertFalse(run(days_current=90, days_prior_1=180, days_prior_2=180)["resident"])
        r = run(days_current=93, days_prior_1=180, days_prior_2=180)
        self.assertTrue(r["resident"])
        self.assertEqual(r["weighted_days_times_6"], 1098)

    def test_31_day_minimum(self):
        # Heavy prior years but only 30 days now: fails the 31-day requirement.
        self.assertFalse(run(days_current=30, days_prior_1=366, days_prior_2=366)["resident"])
        self.assertTrue(run(days_current=31, days_prior_1=366, days_prior_2=366)["resident"])  # 31+122+61 = 214

    def test_closer_connection_exception(self):
        r = run(tax_home_and_closer_connection_foreign=True)
        self.assertTrue(r["closer_connection_exception_applied"])
        self.assertFalse(r["resident"])
        # An adjustment-of-status step defeats the exception (7701(b)(3)(C)).
        self.assertTrue(run(tax_home_and_closer_connection_foreign=True, adjustment_of_status_steps=True)["resident"])
        # A green card holder is a resident regardless.
        self.assertTrue(run(tax_home_and_closer_connection_foreign=True, lawful_permanent_resident=True)["resident"])

    def test_first_year_election_input(self):
        r = run(days_current=10, days_prior_1=0, days_prior_2=0, first_year_election=True)
        self.assertTrue(r["resident"] and not r["substantial_presence_met"])

    def test_refusals(self):
        for kw in (dict(days_current=367), dict(days_current=-1), dict(days_current=120.5),
                   dict(days_current=183, tax_home_and_closer_connection_foreign=True),
                   dict(lawful_permanent_resident=None), dict(reviewed=False)):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
