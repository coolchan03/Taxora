import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_va_500_502 import compute_va500, compute_va502


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_va500, compute_va502):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


F3 = dict(property_factor={"total": 400000, "virginia": 100000}, payroll_factor={"total": 0}, sales_factor={"total": 1000000, "virginia": 400000})


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class VaBusinessTests(unittest.TestCase):
    def test_500_in_state(self):
        r = compute_va500(federal_taxable_income="100000", additions={"1": "-2000", "4": 7000, "6a": 500}, subtractions={"3": 1500}, nonrefundable_credits=240,
                          estimated_payments=5000, extension_payment=500, vk1_withholding=[{"entity_fein": "00-0000001", "amount": 300}], interest=4,
                          reviewed=True)
        # 100,000 + 5,500 - 1,500 = 104,000 x 6% = 6,240 - 240 = 6,000; paid 5,800
        self.assertEqual((r["2"], r["7"], r["9"], r["11"], r["16"], r["17"], r["21"]), (5500, 104000, 6240, 6000, 5800, 200, 204))
        self.assertEqual(r["schedule_500adj"]["dtotal"], 300)
        self.assertNotIn("8a", r)

    def test_500_apportioned(self):
        r = compute_va500(federal_taxable_income="110000", total_dividends=10000, dividends_allocated_to_virginia=1000, estimated_payments=3000,
                          credit_to_2026=50, amended=True, original_payments=100, original_overpayment=20, reviewed=True, **F3)
        # property 25% + 2 x 40% = 105% / 3 = 35%; 100,000 x 35% + 1,000 = 36,000 x 6% = 2,160
        a = r["schedule_500a"]
        self.assertEqual((a["2e"], a["2f"], a["3h"], r["8a"], r["9"], r["22"], r["24"]), (105, 35, 35000, 36000, 2160, 840, 790))
        c = r["schedule_500adj"]
        self.assertEqual((c["c4"], c["c5"], c["c6"]), (3080, 0, 920))
        r = compute_va500(federal_taxable_income="30000", single_factor={"total": 3, "virginia": 1}, reviewed=True)
        self.assertEqual((r["8b"], r["8a"], r["9"]), (D("33.3333"), 10000, 600))
        self.assertEqual(compute_va500(federal_taxable_income="-5", reviewed=True)["9"], 0)

    def test_502(self):
        k = dict(owners=3, nonresident_owners=1, reviewed=True, withholding_due=1000)
        r = compute_va502(**k, taxable_income="90000", virginia_domicile=False, dividends=5000, nonapportionable_investment_loss=1000, **F3,
                          pte_additions={"8": "2000"}, other_additions=[{"code": "14", "amount": 100}], pte_subtractions={"16": 300},
                          nonrefundable_credits_passed={"13": 50, "27": 25}, refundable_credits_passed={"9": 10}, withholding_paid=400,
                          extension_penalty_months=3, interest=7)
        self.assertEqual((r["5"], r["6"], r["7"], r["13"], r["18"], r["19"], r["20"]), (4000, 86000, 35, 2100, 300, 75, 10))
        # 600 due; 2% x 3 = 36; 636 + 7
        self.assertEqual((r["w4"], r["w5"], r["w8"], r["w13"], r["w16"], r["w20"]), (600, 36, 43, 636, 643, 643))
        r = compute_va502(**k, withholding_paid=400, late_return=True)
        self.assertEqual((r["w6"], r["w9"], r["w13"], r["w15"], r["w16"]), (180, 1200, 600, 1200, 1800))
        r = compute_va502(**k, withholding_paid=1500, late_return=True)      # 1,200 is more than the 500 overpaid
        self.assertEqual((r["w10"], r["w13"], r["w16"]), (0, -500, 700))
        r = compute_va502(**k, withholding_paid=2500, late_return=True, credit_to_2026=100, motion_picture_credit_refund=40)
        self.assertEqual((r["w10"], r["w12"], r["w16"], r["w21"]), (300, 200, 0, 240))

    def test_refusals(self):
        many = [{"code": "1", "amount": 1}] * 19
        for f, bad in ((compute_va500, dict(reviewed=False)), (compute_va500, dict(nonrefundable_credits=1)), (compute_va500, dict(credit_to_2026=1)),
                       (compute_va500, dict(total_dividends=1)), (compute_va500, dict(additions={"8": 1})), (compute_va500, dict(original_payments=1)),
                       (compute_va500, dict(vk1_withholding=many)), (compute_va500, dict(single_factor={"total": 1}, sales_factor={"total": 1})),
                       (compute_va500, dict(single_factor={"total": 1, "virginia": 2})), (compute_va500, dict(property_factor={"total": 1})),
                       (compute_va500, dict(single_factor={"virginia": 0})), (compute_va500, dict(single_factor={"total": 1, "x": 0})),
                       (compute_va500, dict(single_factor={"total": 1}, dividends_allocated_to_virginia=1)),
                       (compute_va502, dict(reviewed=False)), (compute_va502, dict(nonresident_owners=1)), (compute_va502, dict(withholding_due=1)),
                       (compute_va502, dict(dividends=1)), (compute_va502, dict(single_factor={"total": 1}, nonapportionable_investment_income=1)),
                       (compute_va502, dict(other_additions=many)), (compute_va502, dict(other_additions=[{"amount": 1}])),
                       (compute_va502, dict(extension_penalty_months=1, late_return=True)), (compute_va502, dict(interest=1)),
                       (compute_va502, dict(credit_to_2026=1)), (compute_va502, dict(nonrefundable_credits_passed={"9": 1}))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{"reviewed": True, **bad})
