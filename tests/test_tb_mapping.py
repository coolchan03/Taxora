import unittest
from decimal import Decimal
from taxora.tb_mapping import map_trial_balance, MappingError

MAP={"acct-cash":"1000","acct-ar":"1100"}

class TrialBalanceMappingTests(unittest.TestCase):
    def test_maps_source_ids_to_stable_ids_and_sums(self):
        rows=[("acct-cash","500.00"),("acct-ar","120.00"),("acct-cash","-20.00")]
        out=map_trial_balance(rows,MAP)
        self.assertEqual(out,{"1000":Decimal("480.00"),"1100":Decimal("120.00")})

    def test_unmapped_account_refused(self):
        with self.assertRaises(MappingError):
            map_trial_balance([("acct-x","1.00")],MAP)

    def test_blank_or_bad_amount_refused(self):
        with self.assertRaises(MappingError):
            map_trial_balance([("acct-cash","")],MAP)

    def test_empty_stable_id_refused(self):
        with self.assertRaises(MappingError):
            map_trial_balance([("acct-cash","1.00")],{"acct-cash":""})

if __name__=="__main__":
    unittest.main()
