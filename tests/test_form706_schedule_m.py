"""Form 706 Schedule M (taxora/form706_schedule_m.py). Hand-checked synthetic values.
Source: f706sm--2025.pdf lines 5-14."""
import unittest
from decimal import Decimal as D

from taxora.form706_schedule_m import schedule_m


def run(**kw):
    args = dict(spouse_us_citizen=True, line1_disclaimer=False,
                line3_election_out_of_annuity_qtip=False, qtip_items=[], w_qtip="0",
                other_items=[], w_other="0", tax_13a="0", tax_13b="0", tax_13c="0",
                reviewed=True)
    args.update(kw)
    return schedule_m(**args)


class ScheduleMTests(unittest.TestCase):
    def test_hand_case(self):
        # QTIP 600,000 + 50,000 (W) = 650,000 (line 7); other 400,000 + 25,000 = 425,000 (11);
        # 12 = 1,075,000; 13d = 10,000 + 5,000 + 0 = 15,000; 14 = 1,060,000.
        r = run(qtip_items=["600000.00"], w_qtip="50000.00", other_items=["300000.00", "100000.00"],
                w_other="25000.00", tax_13a="10000.00", tax_13b="5000.00")
        self.assertEqual((r["7"], r["11"], r["12"], r["13d"], r["14"]),
                         (D("650000.00"), D("425000.00"), D("1075000.00"), D("15000.00"),
                          D("1060000.00")))
        self.assertEqual(r["part5_item_21"], D("1060000.00"))

    def test_feeds_part_v_item_21(self):
        from taxora.form706_part5_part6 import part5
        r = run(other_items=["200000.00"])
        inputs = {str(i): "0" for i in range(1, 24)}
        inputs["1"] = "500000.00"
        inputs["21"] = str(r["part5_item_21"])
        self.assertEqual(part5(inputs)["24"], D("200000.00"))

    def test_refuses_noncitizen_spouse(self):
        with self.assertRaisesRegex(ValueError, "QDOT"):
            run(spouse_us_citizen=False, other_items=["1.00"])

    def test_noncitizen_spouse_with_qdot(self):
        # QDOT trust 800,000 (QTIP income interest) + QDOT outright assignment 200,000 = 1,000,000.
        r = run(spouse_us_citizen=False,
                qtip_items=[{"amount": "800000.00", "interest": "qtip", "qdot": True}],
                other_items=[{"amount": "200000.00", "interest": "outright", "qdot": True}])
        self.assertEqual((r["12"], r["14"], r["qdot_total"]),
                         (D("1000000.00"), D("1000000.00"), D("1000000.00")))
        with self.assertRaisesRegex(ValueError, "QDOT"):
            run(spouse_us_citizen=False,
                other_items=[{"amount": "1.00", "interest": "outright", "qdot": False}])
        with self.assertRaisesRegex(ValueError, "Schedule W"):
            run(spouse_us_citizen=False, w_other="5.00",
                other_items=[{"amount": "1.00", "interest": "outright", "qdot": True}])

    def test_terminable_interest_rules(self):
        r = run(other_items=[{"amount": "300.00", "interest": "life_estate_power"},
                             {"amount": "200.00", "interest": "charitable_remainder_trust"}],
                qtip_items=[{"amount": "100.00", "interest": "joint_survivor_annuity"}])
        self.assertEqual((r["7"], r["11"], r["14"]), (D("100.00"), D("500.00"), D("600.00")))
        with self.assertRaisesRegex(ValueError, "terminable"):
            run(other_items=[{"amount": "1.00", "interest": "terminable"}])
        with self.assertRaisesRegex(ValueError, "line 3"):
            run(line3_election_out_of_annuity_qtip=True,
                qtip_items=[{"amount": "1.00", "interest": "joint_survivor_annuity"}])
        with self.assertRaises(ValueError):
            run(qtip_items=[{"amount": "1.00", "interest": "outright"}])

    def test_refuses_taxes_over_line_12(self):
        with self.assertRaisesRegex(ValueError, "13d"):
            run(other_items=["100.00"], tax_13a="100.01")

    def test_refuses_missing_negative_and_unreviewed(self):
        with self.assertRaises(ValueError):
            run(spouse_us_citizen=None)
        with self.assertRaises(ValueError):
            run(line1_disclaimer=None)
        with self.assertRaises(ValueError):
            run(w_other=None)
        with self.assertRaises(ValueError):
            run(other_items=["-1.00"])
        with self.assertRaises(ValueError):
            run(reviewed=False)


if __name__ == "__main__":
    unittest.main()
