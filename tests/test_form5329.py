"""Form 5329 (2025) Parts I, III, IV and IX line arithmetic. Synthetic values only."""
import unittest

from taxora.form5329 import part1, part2, part3, part4, part5, part6, part7, part8, part9, review_record, Form5329Error


class Part1Tests(unittest.TestCase):
    def test_line4_is_ten_percent_of_line3(self):
        r = part1({"1": "10000.00", "2": "2000.00"})
        self.assertEqual(r["3"], "8000.00")
        self.assertEqual(r["4"], "800.00")

    def test_line2_cannot_exceed_line1(self):
        with self.assertRaises(Form5329Error):
            part1({"1": "100.00", "2": "200.00"})


class Part3Tests(unittest.TestCase):
    def test_excess_carried_forward_and_6_percent_tax(self):
        # 14 = 9 - 13 = 1000 - 400 = 600; 16 = 600 + 300 = 900; 17 = 6% of min(900, 5000) = 54.00
        r = part3({"9": "1000.00", "10": "100.00", "11": "200.00", "12": "100.00",
                   "15": "300.00", "ira_value": "5000.00"})
        self.assertEqual(r["13"], "400.00")
        self.assertEqual(r["14"], "600.00")
        self.assertEqual(r["16"], "900.00")
        self.assertEqual(r["17"], "54.00")

    def test_tax_limited_by_ira_value(self):
        # 6% of min(900, 500) = 30.00
        r = part3({"9": "0", "10": "0", "11": "0", "12": "0", "15": "900.00", "ira_value": "500.00"})
        self.assertEqual(r["17"], "30.00")

    def test_prior_excess_absorbed_by_distributions_is_zero(self):
        r = part3({"9": "100.00", "10": "0", "11": "500.00", "12": "0", "15": "0", "ira_value": "1000.00"})
        self.assertEqual(r["14"], "0.00")
        self.assertEqual(r["17"], "0.00")


class Part4Tests(unittest.TestCase):
    def test_roth_6_percent(self):
        # 22 = 18 - 21 = 500 - 200 = 300; 24 = 300 + 100 = 400; 25 = 6% of min(400, 10000) = 24.00
        r = part4({"18": "500.00", "19": "100.00", "20": "100.00", "23": "100.00", "roth_value": "10000.00"})
        self.assertEqual(r["22"], "300.00")
        self.assertEqual(r["24"], "400.00")
        self.assertEqual(r["25"], "24.00")


class Part9Tests(unittest.TestCase):
    def test_excess_accumulation_10_and_25_percent(self):
        # 54a = 10% of (5000-3000)=200.00; 54b = 25% of (2000-500)=375.00; 55 = 575.00
        r = part9({"52a": "5000.00", "53a": "3000.00", "52b": "2000.00", "53b": "500.00"})
        self.assertEqual(r["54a"], "200.00")
        self.assertEqual(r["54b"], "375.00")
        self.assertEqual(r["55"], "575.00")

    def test_distributions_above_minimum_give_zero(self):
        r = part9({"52a": "100.00", "53a": "500.00", "52b": "0", "53b": "0"})
        self.assertEqual(r["55"], "0.00")

    def test_negative_input_refused(self):
        with self.assertRaises(Form5329Error):
            part9({"52a": "-1.00", "53a": "0", "52b": "0", "53b": "0"})


class Part2Tests(unittest.TestCase):
    def test_ten_percent_of_line7(self):
        r = part2({"5": "1000.00", "6": "200.00"})
        self.assertEqual(r["7"], "800.00")
        self.assertEqual(r["8"], "80.00")


class Part5Tests(unittest.TestCase):
    def test_coverdell_excess_6_percent_capped_by_value(self):
        # 30 = 26 - 29 = 500 - (100+50) = 350; 32 = 350 + 0; 33 = 6% of min(350, 10000) = 21.00
        r = part5({"26": "500.00", "27": "100.00", "28": "50.00", "31": "0", "coverdell_value": "10000.00"})
        self.assertEqual(r["30"], "350.00")
        self.assertEqual(r["33"], "21.00")


class Part6Tests(unittest.TestCase):
    def test_archer_msa_6_percent(self):
        # 38 = 34 - 37 = 400 - 100 = 300; 40 = 300 + 100 = 400; 41 = 6% of min(400, 200) = 12.00
        r = part6({"34": "400.00", "35": "50.00", "36": "50.00", "39": "100.00", "msa_value": "200.00"})
        self.assertEqual(r["40"], "400.00")
        self.assertEqual(r["41"], "12.00")


class Part7Tests(unittest.TestCase):
    def test_hsa_6_percent(self):
        # 46 = 42 - 45 = 300 - 100 = 200; 48 = 200 + 50 = 250; 49 = 6% of min(250, 5000) = 15.00
        r = part7({"42": "300.00", "43": "50.00", "44": "50.00", "47": "50.00", "hsa_value": "5000.00"})
        self.assertEqual(r["48"], "250.00")
        self.assertEqual(r["49"], "15.00")


class Part8Tests(unittest.TestCase):
    def test_able_6_percent(self):
        r = part8({"50": "1000.00", "able_value": "500.00"})
        self.assertEqual(r["51"], "30.00")

    def test_missing_value_refused(self):
        with self.assertRaises(Form5329Error):
            part8({"50": "1000.00"})

class ReviewRecordTests(unittest.TestCase):
    def test_review_record_returns_part_outputs_and_schedule2_line8(self):
        result = review_record({"part1": {"1": "100.00", "2": "0.00"},
                                "part3": {"9": "0.00", "10": "0.00", "11": "0.00",
                                           "12": "0.00", "15": "0.00", "ira_value": "0.00"}})
        self.assertEqual(result["part1"]["4"], "10.00")
        self.assertEqual(result["schedule2_line8"], "10.00")

    def test_review_record_refuses_unknown_part(self):
        with self.assertRaises(Form5329Error):
            review_record({"part10": {}})


if __name__ == "__main__":
    unittest.main()
