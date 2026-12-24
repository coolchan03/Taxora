"""Hand-checked synthetic tests for Schedule F (Form 990)."""
import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form990_schedule_f import part1, part2, part3, part4

D = Decimal
PART5 = {"I line 2": "Reports and site visits.", "I line 3 accounting method": "Accrual",
         "II accounting method": "Accrual", "III accounting method": "Cash"}


def activity(**kw):
    a = {"region": "South Asia", "activity": "program services", "offices": 1, "people": 4,
         "description": "synthetic clinic", "amount": "12000"}
    a.update(kw)
    return a


def org(cash="0", noncash="0", charity=True):
    return {"region": "South America", "purpose": "school supplies", "cash": cash, "noncash": noncash,
            "manner": "wire", "noncash_description": "books", "valuation": "FMV", "charity": charity}


class ScheduleFTests(unittest.TestCase):
    def test_part1_totals(self):
        invest = {"region": "North America", "activity": "investments", "amount": "150000"}
        out = part1([activity(), activity(activity="grantmaking", description="", amount="8000"), invest],
                    grantmaker=True, records_maintained=True, total_offices=1, total_people=5,
                    part5=PART5, reviewed=True)
        self.assertEqual(out["3c"], {"b": 1, "c": 5, "f": D("170000.00")})
        with self.assertRaises(DiagnosticError):  # 9 people exceeds the 8 on the rows
            part1([activity(), activity()], grantmaker=False, total_offices=1, total_people=9,
                  part5=PART5, reviewed=True)

    def test_part1_continuation_rows(self):
        out = part1([activity(amount="100")] * 18, grantmaker=False, total_offices=1, total_people=4,
                    part5=PART5, reviewed=True)
        self.assertEqual((out["3a"], out["3b"]), (D("1700.00"), D("100.00")))

    def test_part2_threshold_and_counts(self):
        out = part2([org("5000"), org("5000", "0.01"), org("9000", charity=False)], part5=PART5,
                    reviewed=True)
        self.assertEqual((len(out["rows"]), len(out["5000_or_less"]), out["2"], out["3"]), (2, 1, 1, 1))

    def test_part3_and_4(self):
        row = {"type": "scholarships", "region": "Sub-Saharan Africa", "recipients": 3, "estimated": False,
               "cash": "5000", "manner": "wire"}
        self.assertFalse(part3([row], part5=PART5, reviewed=True)["required"])
        self.assertTrue(part3([dict(row, cash="5001")], part5=PART5, reviewed=True)["required"])
        with self.assertRaises(DiagnosticError):  # estimate without the Part V explanation
            part3([dict(row, estimated=True)], part5=PART5, reviewed=True)
        out = part4({k: k == "3" for k in "123456"}, reviewed=True)
        self.assertEqual(out["forms_to_consider"], ["5471"])


if __name__ == "__main__":
    unittest.main()
