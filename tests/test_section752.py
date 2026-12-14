"""Section 752 liability shares (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.section752 import calculate, k1_liabilities


def q(nonrecourse=(), recourse=(), as_of="ending", partners=("A", "B")):
    return {"as_of": as_of, "partners": list(partners), "recourse": list(recourse), "nonrecourse": list(nonrecourse),
            "source_id": "src-752", "reviewed": True}


def nr(amount, **kw):
    row = {"liability_id": "NOTE1", "amount": amount, "qualified_nonrecourse_financing": False,
           "minimum_gain_shares": {}, "section_704c_gain": {}, "excess_method": "profits",
           "excess_704c_gain_first": {}, "excess_ratios": {"A": "1", "B": "1"}}
    row.update(kw)
    return row


def run(x):
    return calculate(x, digest(x))


class Section752(unittest.TestCase):
    def test_regulation_example_1(self):
        # 1.752-3(c) Example 1: $1,000 note, $100 minimum gain each, $800 excess split equally.
        m = run(q([nr("1000.00", minimum_gain_shares={"A": "100.00", "B": "100.00"})]))
        self.assertEqual(m["partners"]["A"]["nonrecourse"], "500.00")
        self.assertEqual(m["partners"]["B"]["nonrecourse"], "500.00")
        self.assertEqual(m["liabilities"][0]["tier_3"], {"A": "400.00", "B": "400.00"})

    def test_qnf_recourse_and_built_in_gain_first(self):
        m = run(q([nr("1000.00", qualified_nonrecourse_financing=True, section_704c_gain={"A": "100.00"},
                      excess_704c_gain_first={"A": "200.00"}, excess_ratios={"A": "1", "B": "2"})],
                  recourse=[{"liability_id": "LOC", "amount": "300.00",
                             "economic_risk_of_loss": {"A": "100.00", "B": "200.00"}}]))
        # Tier 2 100 to A; excess 900: 200 to A first, then 700 split 1:2 (233.33 / 466.67).
        self.assertEqual(m["partners"]["A"], {"nonrecourse": "0.00", "qualified_nonrecourse_financing": "533.33",
                                              "recourse": "100.00"})
        self.assertEqual(m["partners"]["B"]["qualified_nonrecourse_financing"], "466.67")
        self.assertEqual(m["total"], "1300.00")

    def test_built_in_gain_first_shared_when_excess_is_short(self):
        m = run(q([nr("300.00", excess_704c_gain_first={"A": "400.00", "B": "200.00"}, excess_ratios=None)]))
        self.assertEqual(m["liabilities"][0]["tier_3"], {"A": "200.00", "B": "100.00"})

    def test_refusals_and_k1_rows(self):
        for x in (q([nr("100.00", minimum_gain_shares={"A": "80.00"}, section_704c_gain={"B": "30.00"})]),
                  q(recourse=[{"liability_id": "L", "amount": "10.00", "economic_risk_of_loss": {"A": "5.00"}}]),
                  q([nr("100.00", excess_method="whatever")]),
                  q([nr("100.00", excess_ratios={"A": "0"})]),
                  q([nr("100.00", minimum_gain_shares={"Z": "1.00"})]),
                  q([nr("1.00"), nr("2.00")])):
            with self.assertRaises(WorkpaperError):
                run(x)
        b = run(q([nr("1000.00")], as_of="beginning"))
        e = run(q([nr("900.00")]))
        rows = k1_liabilities(b, e)
        self.assertEqual(rows["A"]["beginning"]["nonrecourse"], "500.00")
        self.assertEqual(rows["B"]["ending"]["nonrecourse"], "450.00")
        with self.assertRaises(WorkpaperError):
            k1_liabilities(e, b)


if __name__ == "__main__":
    unittest.main()
