import inspect
import os
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope, state_oh_schedules as s, state_oh_sd100 as sd
from taxora.state_oh_it1040 import business_income_deduction, residency_ratio


def ints(lines, *names):
    return [int(lines[n]) for n in names]


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class OhScheduleTests(unittest.TestCase):
    def test_adjustments(self):
        r = s.compute_adjustments(line_1_non_ohio_interest="120", line_9_depreciation_addback="600", line_15_state_tax_refunds="250",
                                  line_16_social_security="18000", line_37_529_plan="8000", beneficiaries_529=2, reviewed=True)
        self.assertEqual(ints(r, "12", "47"), [720, 26250])

    def test_business_income(self):
        r = s.compute_business_income(filing_status="mfj", line_2_schedule_c="-15000", line_4_schedule_e="310000", line_7_it4738_addback="5000",
                                      it1040_line_1="290000", it1040_line_5="38500", reviewed=True)
        # 10 = 300,000; 11 = 290,000; 13 = 250,000; 14 = 40,000; 15 = 38,500; 3% = 1,155
        self.assertEqual(ints(r, "10", "11", "13", "14", "15", "16"), [300000, 290000, 250000, 40000, 38500, 1155])

    def test_itnrc(self):
        r = s.compute_itnrc(part_year_resident=True, line_1b_wages_ohio="30000", line_10b_interest_while_resident="500", line_14b_deductions_while_resident="200",
                            businesses=[dict(federal_income="9000", depreciation_adjustment="100", apportioned_income="4000"),
                                        dict(federal_income="1000", apportioned_income="1000")],
                            business_income_deduction_line_13="4500", line_16_ohio_agi="75000", credits_line_37="2000", reviewed=True)
        # 22c 5,000 - 4,500 = 500; 9 = 30,000 + 500 + 100; 15 = 300; 17 = 30,900; 18 = 44,100; .5880; 1,176
        self.assertEqual(ints(r, "22a", "22b", "22c", "24", "9", "15", "17", "18", "20"), [10000, 100, 5000, 500, 30600, 300, 30900, 44100, 1176])
        self.assertEqual(r["19"], D("0.5880"))
        loss = s.compute_itnrc(businesses=[dict(apportioned_income="-700")], line_16_ohio_agi="1000", reviewed=True)
        self.assertEqual(ints(loss, "5b", "9", "17"), [-700, -700, 0])

    def test_itnrc_business_reweights_a_missing_payroll_factor(self):
        r = s.compute_itnrc_business(line_1a_owned_ohio="50", line_1a2_owned_everywhere="100", line_3a_sales_ohio="25", line_3b_sales_everywhere="100",
                                     line_6_schedule_c="8000", line_13_other_deductions="0", line_19_depreciation_addback="800", reviewed=True)
        # booklet page 37: with no payroll the weights are 25% and 75%: .5 x .25 + .25 x .75 = .3125
        self.assertEqual((r["1weighted"], r["3weighted"], r["4"]), (D("0.125000"), D("0.187500"), D("0.312500")))
        self.assertEqual(ints(r, "14", "15", "18", "21", "22"), [8000, 2500, 2500, 800, 250])
        with self.assertRaisesRegex(ValueError, "everywhere"):
            s.compute_itnrc_business(line_2a_payroll_ohio="1", reviewed=True)

    def test_itrc(self):
        r = s.compute_itrc(income_taxed={"NY": "12000", "ca": "3000"}, tax_paid={"NY": "700", "CA": "90"}, line_3_ohio_agi="90000",
                           credits_line_37="2600", credits_line_38="0", reviewed=True)
        # 15,000 / 90,000 = .1666 (cut, not .1667) x 2,600 = 433.16
        self.assertEqual((r["4"], *ints(r, "1", "2", "6", "7")), (D("0.1666"), 15000, 790, 433, 433))

    def test_sd100_booklet_examples(self):
        r = sd.compute_sd100(line_1_ohio_agi="70000", line_4_exemptions="5000", traditional_district_a="8601",
                             line_22a_line_5_while_resident="21723", reviewed=True)
        self.assertEqual(ints(r, "5", "23a", "25a", "16"), [65000, 21723, 217, 217])  # Hannah's base, at a 1% district
        r = sd.compute_sd100(line_1_ohio_agi="166000", earned_district_a="1505", line_29a_wages="58000", line_30a_self_employment="52181",
                             line_32a_line_3_while_resident="104904", age_65_or_older=True, line_11_withholding="600", line_20_credit_forward="25",
                             reviewed=True)
        # Eric and Angela: 110,181 limited to 104,904; x .0050 = 524.52 -> 525 - 50 = 475; 600 - 475 = 125
        self.assertEqual(ints(r, "31a", "33a", "35a", "37a", "8", "19", "21"), [110181, 104904, 525, 475, 475, 125, 100])

    def test_district_table(self):
        self.assertEqual(len(sd.DISTRICTS), 210)
        self.assertEqual(sd.district("3301", "T"), D("0.0150"))
        for number, base in (("7701", "T"), ("3301", "E"), ("1505", "T")):
            with self.assertRaises(ValueError):
                sd.district(number, base)

    def test_refusals(self):
        for call in (lambda: s.compute_adjustments(line_46_organ_donor="10001", reviewed=True),
                     lambda: s.compute_adjustments(line_37_529_plan="4001", reviewed=True),
                     lambda: s.compute_adjustments(taxpayers=3, reviewed=True),
                     lambda: s.compute_business_income(filing_status="x", reviewed=True),
                     lambda: s.compute_itnrc(line_11b_pensions_while_resident="1", reviewed=True),
                     lambda: s.compute_itnrc(businesses=[{}] * 21, reviewed=True),
                     lambda: s.compute_itrc(income_taxed={"TX": "1"}, reviewed=True),
                     lambda: s.compute_itrc(income_taxed={"NY": "1"}, reviewed=True),
                     lambda: sd.compute_sd100(line_1_ohio_agi="1", line_22a_line_5_while_resident="1", reviewed=True),
                     lambda: sd.compute_sd100(line_1_ohio_agi="1", line_29b_wages="1", reviewed=True),
                     lambda: sd.compute_sd100(line_1_ohio_agi="1", line_20_credit_forward="1", reviewed=True)):
            with self.assertRaises(ValueError):
                call()


FUNCTIONS = [f for m in (s, sd) for n, f in vars(m).items() if n.startswith("compute_")]


class GateTests(unittest.TestCase):
    def test_off_unreviewed_and_negative(self):
        for f in FUNCTIONS:
            base = {p.name: "single" if p.name == "filing_status" else "0" for p in inspect.signature(f).parameters.values()
                    if p.default is inspect.Parameter.empty}
            with self.subTest(f.__name__), mock.patch.dict(os.environ, {"TAXORA_STATES": ""}):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(**base, reviewed=True)
            with self.subTest(f.__name__), mock.patch.dict(os.environ, {"TAXORA_STATES": "1"}):
                with self.assertRaisesRegex(ValueError, "reviewed"):
                    f(**base)
        with mock.patch.dict(os.environ, {"TAXORA_STATES": ""}):
            for call in (lambda: business_income_deduction("single", "1", "1"), lambda: residency_ratio(D(1), D(1)), lambda: sd.district("3301", "T")):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


if __name__ == "__main__":
    unittest.main()
