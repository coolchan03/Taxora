import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_wi_business import compute_wi3, compute_wi4, compute_wi5s


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_wi4, compute_wi5s, compute_wi3):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class WiBusinessTests(unittest.TestCase):
    def test_form_4(self):
        r = compute_wi4(federal_income="500000", additions={"2": 20000, "8k": 3000, "10a": 1000, "6": "-4000"}, subtractions={"5": 9000, "15b": 1000},
                        nonapportionable_income="10000", receipts_wisconsin=2000000, receipts_everywhere=6000000, wisconsin_nonapportionable_income="6000",
                        loss_carryforward=22666, company_totals={"37": 6000000}, credits=1000, estimated_payments=15000, credit_to_2026=100,
                        endangered_resources=5, reviewed=True)
        # 520,000 - 10,000 - 10,000 = 500,000 x 33.3333% = 166,667 (166,666.50); + 6,000 - 22,666 = 150,001 x 7.9% = 11,850
        self.assertEqual((r["2"], r["4"], r["7"], r["8"], r["9"], r["15"], r["16"]), (20000, 10000, 500000, D("33.3333"), 166667, 150001, 11850))
        self.assertEqual((r["21"], r["24"], r["34"], r["36"]), (356, 11211, 3789, 3689))      # 3% is 355.50; 10,850 + 356 + 5
        r = compute_wi4(federal_income="-100", company_totals={"37": 4000000}, reviewed=True)
        self.assertEqual((r["8"], r["15"], r["16"], r["21"], r["33"]), (100, -100, 0, 25, 25))
        self.assertEqual(compute_wi4(federal_income="9000000", company_totals={"37": 9000000}, reviewed=True)["21"], 9800)

    def test_form_5s(self):
        r = compute_wi5s(schedule_5k={"1": {"b": "4000000", "c": "100000"}, "11": {"b": 60000, "c": -10000}, "16c": {"b": 5}}, schedule_5k_other={"13a": 7, "18a": 1, "15a": "-3"},
                         government_interest=10000, receipts_wisconsin=1, receipts_everywhere=2, sales_tax_credit=95, s_company_totals={"23": 5000000},
                         built_in_gain=30000, income_before_apportionment="20000", built_in_loss_carryforward=1000, estimated_payments=6000, interest_and_penalty=9,
                         s_modifications={"1": 100000, "19a": 10}, adjustments_account={"1": {"a": "-5"}, "2": {"a": 100}, "7": {"a": 20}}, reviewed=True)
        self.assertEqual((r["k19b"], r["k19d"], r["k15a"], r["m21"], r["a8a"]), (3940000, 4050000, -3, 99990, 75))
        # 10,000 x 50% x 7.9% = 395 - 95; built-in gain 20,000 x 50% - 1,000 = 9,000 x 7.9%; surcharge .2% of 2,025,000
        self.assertEqual((r["6"], r["q8"], r["7"], r["8"], r["11"], r["19"]), (300, 711, 711, 4050, 5061, 0))
        self.assertEqual((r["17"], r["20"], r["22"]), (6000, 930, 930))

    def test_entity_level(self):
        r = compute_wi5s(entity_level_election=True, s_entity_items={"1": {"b": 50000, "c": 40000, "d": 1000}, "10a": {"b": "-1000"}, "12": {"b": 6000}, "15c": {"c": 4000}},
                         other_state_credit=320, reviewed=True)
        e = r["schedule_5set"]
        self.assertEqual((e["1e"], e["11e"], e["16e"], e["17"], e["18"], e["20"], r["7"]), (91000, 90000, 10000, 80000, 6320, 6000, 6000))
        r = compute_wi3(entity_level_election=True, p_entity_items={"4a": {"b": 700}, "4b": {"c": 300}, "11b": {"d": 1000}, "13": {"b": 1000}}, withholding=100,
                        previously_paid=10, entity_level_job_credits=5, credit_to_2026=6, receipts_wisconsin=1, receipts_everywhere=4,
                        schedule_3k={"4a": {"b": 700}, "4b": {"b": 300, "c": "-100"}, "12": {"b": 1000}}, schedule_3k_other={"14": "-2", "15a": 3},
                        p_modifications={"6k": 50, "7a": 1, "9": 20}, reviewed=True)
        e = r["schedule_3et"]
        self.assertEqual((e["4cb"], e["4ce"], e["12e"], e["17e"], e["18"], e["19"]), (700, 1000, 2000, 1000, 1000, 79))
        self.assertEqual((r["1"], r["8"], r["10"], r["12"], r["19"], r["m17"]), (79, 115, 36, 30, 25, 31))
        self.assertEqual((r["k4cb"], r["k4cd"], r["k23b"], r["k23d"], r["k14"]), (1000, 900, 0, -100, -2))

    def test_refusals(self):
        for f, bad in ((compute_wi4, dict(reviewed=False)), (compute_wi4, dict(additions={"8c": 1})), (compute_wi4, dict(receipts_wisconsin=1)),
                       (compute_wi4, dict(loss_carryforward=1)), (compute_wi4, dict(insurance_loss_adjustment=1)), (compute_wi4, dict(insurance_tax_adjustment=1)),
                       (compute_wi4, dict(credit_to_2026=1)), (compute_wi5s, dict(reviewed=False)), (compute_wi5s, dict(s_entity_items={"1": {"b": 1}})),
                       (compute_wi5s, dict(other_state_credit=1)), (compute_wi5s, dict(schedule_5k_other={"13a": -1})), (compute_wi5s, dict(schedule_5k_other={"99": 1})),
                       (compute_wi5s, dict(s_modifications={"6c": 1})), (compute_wi5s, dict(adjustments_account={"2": {"b": 1}})), (compute_wi3, dict(reviewed=False)), (compute_wi3, dict(schedule_3k={"4c": {"b": 1}})),
                       (compute_wi3, dict(credit_to_2026=1))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{"reviewed": True, **bad})
