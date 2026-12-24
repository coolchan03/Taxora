import unittest
from unittest import mock

from taxora import release_scope
from taxora.state_ga_form501 import compute_ga501


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            compute_ga501(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Ga501Tests(unittest.TestCase):
    def test_full_year_trust(self):
        r = compute_ga501(adjusted_total_income="30000", adjustments={"1": 500, "5": 100, "7": 250}, beneficiaries=[5000, 4000], losses={"old": 1000, "new": 20000},
                          credits={"9a": 10}, payments={"11a": 300, "14": 40, "15": 3}, reviewed=True)
        self.assertEqual((r["a6"], r["a12"], r["3"], r["bd"], r["5"], r["7a"]), (600, 350, 30350, 9000, 21350, 20000))
        # 1,000 + the lesser of 20,000 and 80% of 20,000 = 17,000; 3,000 x 5.19% = 155.70
        self.assertEqual((r["7b"], r["7c"], r["8"], r["10"], r["13"], r["19"], r["20"]), (17000, 3000, 156, 146, 154, 0, 111))

    def test_nonresident_estate(self):
        r = compute_ga501(entity="estate", residency="nonresident", adjustments={"1": 1000}, beneficiaries=[2000],
                          all_sources={"1": {"a": 9000}, "3": {"a": 33000, "b": "12000"}, "6": {"a": 3000, "b": 1000}, "7": {"b": "-1000"}}, payments={"16": 5}, reviewed=True)
        self.assertEqual((r["c5a"], r["c7a"], r["c8a"], r["c8b"], r["c9"], r["c11"]), (42000, 1000, 40000, 10000, 25, 675))
        self.assertEqual((r["c13"], r["c14"], r["7a"], r["8"], r["12"], r["19"], "3" in r), (2675, 7325, 7325, 380, 380, 385, False))

    def test_overpayment_smaller_than_penalties(self):
        r = compute_ga501(payments={"11a": 10, "15": 12}, reviewed=True)
        self.assertEqual((r["7a"], r["8"], r["13"], r["19"], r["20"]), (-1350, 0, 10, 2, 0))

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(entity="x"), dict(residency="x"), dict(residency="nonresident"), dict(all_sources={"1": {"a": 1}}), dict(beneficiaries=[1] * 4),
                    dict(residency="part-year", all_sources={"1": {"a": 1}}, adjusted_total_income="5"), dict(credits={"9a": 1}), dict(payments={"14": 1})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_ga501(**{"reviewed": True, **bad})
