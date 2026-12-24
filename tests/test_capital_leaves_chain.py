"""Forms 8824 and 4684 Section B route into Form 4797, Schedule D and Schedule 1 (hand-checked)."""
import unittest

from taxora.capital_leaves_1040 import capital_leaves
from taxora.form4684_section_b import casualty, part2
from taxora.form8824_part3 import part3
from taxora.individual_payroll import WorkpaperError


class ChainedFormsTests(unittest.TestCase):
    def test_8824_and_4684_section_b_route_into_4797_schedule_d_and_schedule_1(self):
        ex = part3(section_1245_recapture="35000", basis_like_kind_given="100000", fmv_like_kind_received="250000",
                   cash_received="40000", liabilities_assumed_by_other="80000", liabilities_assumed_by_you="150000",
                   fmv_non_1245_like_kind_received="250000", line22_character="1231", reviewed=True)   # line 21 35,000; line 22 5,000
        loss = casualty([dict(basis="3500", totally_destroyed=True, held="short", kind="business", reviewed=True,
                              reimbursement="0", fmv_before="0", fmv_after="0")])
        r = capital_leaves(form8824=[ex], form4684_b=part2([loss]))
        L = r["form4797"]["lines"]
        self.assertEqual((L["5"], L["14"], L["16"], L["7"], L["9"]), ("5000.00", "-3500.00", "35000.00", "5000.00", "5000.00"))
        self.assertEqual(r["schedule_d"]["line11"], "5000.00")          # line 9 gain
        self.assertEqual(r["schedule1"]["4"], "31500.00")               # 35,000 recapture - 3,500 casualty loss
        self.assertEqual(r["schedule_a_line16"], "0.00")

    def test_income_producing_loss_goes_to_schedule_a_line_16(self):
        loss = casualty([dict(basis="2000", totally_destroyed=True, held="short", kind="income_producing", reviewed=True,
                              reimbursement="0", fmv_before="0", fmv_after="0")])
        r = capital_leaves(form4684_b=part2([loss]))
        self.assertEqual((r["schedule_a_line16"], r["form4797"]["lines"]["14"]), ("2000.00", "0.00"))

    def test_capital_8824_gain_is_not_routed_automatically(self):
        ex = part3(basis_like_kind_given="1", fmv_like_kind_received="2", line22_character="capital", reviewed=True)
        with self.assertRaises(WorkpaperError):
            capital_leaves(form8824=[ex])


if __name__ == "__main__":
    unittest.main()
