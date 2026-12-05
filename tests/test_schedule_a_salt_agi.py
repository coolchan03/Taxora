import unittest
from taxora.individual_schedule_a import salt_limit

class SaltWorksheetTests(unittest.TestCase):
    def test_worksheet_uses_agi_input_for_phaseout(self):
        # AGI 600,000: excess over 500,000 is 100,000; 30% = 30,000; 40,000 - 30,000 = 10,000 (floor).
        limit,trace=salt_limit("single",60_000_000)
        self.assertEqual(limit,1_000_000)
        self.assertEqual(trace["excess_magi"],"100000.00")

    def test_mfs_half_applies_last(self):
        limit,_=salt_limit("mfs",20_000_000)
        self.assertEqual(limit,2_000_000)

if __name__=="__main__":
    unittest.main()
