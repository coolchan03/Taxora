"""Section 736 payments (1.736-1(b)(7) examples, synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.section736 import calculate


def q(amounts=("10000.00", "10000.00", "10000.00"), **kw):
    x = {"partner_id": "A", "payments": [{"year": 2025 + i, "amount": a} for i, a in enumerate(amounts)],
         "fixed_payments": True, "section_736b_value": "12000.00", "outside_basis": "11000.00", "agreed_736b": None,
         "elect_proportionate_basis": False, "source_id": "src-736", "reviewed": True}
    x.update(kw)
    return x


def run(x):
    return calculate(x, digest(x))


class Section736(unittest.TestCase):
    def test_example_1(self):
        m = run(q())  # $9,000 cash plus $1,000 of liabilities in the first year
        self.assertEqual([(y["section_736b"], y["section_736a"]) for y in m["years"]], [("4000.00", "6000.00")] * 3)
        self.assertEqual(m["section_736a_character"], "guaranteed payment")
        self.assertEqual([y["gain_or_loss"] for y in m["years"]], ["0.00", "0.00", "1000.00"])
        m = run(q(elect_proportionate_basis=True))
        self.assertEqual([y["gain_or_loss"] for y in m["years"]], ["333.33", "333.33", "333.34"])

    def test_example_2_and_3(self):
        m = run(q(("5000.00", "8000.00", "6000.00"), fixed_payments=False))
        self.assertEqual([y["section_736b"] for y in m["years"]], ["5000.00", "7000.00", "0.00"])
        self.assertEqual([y["section_736a"] for y in m["years"]], ["0.00", "1000.00", "6000.00"])
        self.assertEqual([y["gain_or_loss"] for y in m["years"]], ["0.00", "1000.00", "0.00"])
        self.assertEqual(m["section_736a_character"], "distributive share")
        m = run(q(section_736b_value="15000.00"))  # Example 3: goodwill provided for in the agreement
        self.assertEqual((m["total_section_736b"], m["total_section_736a"]), ("15000.00", "15000.00"))
        self.assertEqual(m["years"][2]["gain_or_loss"], "4000.00")

    def test_loss_agreed_and_refusals(self):
        m = run(q(section_736b_value="9000.00", fixed_payments=False))
        self.assertEqual(m["years"][2]["gain_or_loss"], "-2000.00")
        m = run(q(agreed_736b=["10000.00", "2000.00", "0"]))
        self.assertEqual(m["years"][0]["section_736b"], "10000.00")
        for x in (q(agreed_736b=["12000.00", "0", "1.00"]), q(section_736b_value="40000.00"),
                  q(fixed_payments=False, elect_proportionate_basis=True), q(()),
                  q(agreed_736b=["1.00"])):
            with self.assertRaises(WorkpaperError):
                run(x)


if __name__ == "__main__":
    unittest.main()
