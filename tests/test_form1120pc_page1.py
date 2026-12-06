import unittest
from decimal import Decimal

from taxora import form1120pc_page1 as p


def full(**over):
    v = {k: "0.00" for k in p.INPUT_LINES}
    v.update(over)
    return v


class CaptionTests(unittest.TestCase):
    def test_keys_printed_and_unique(self):
        keys = [k for k, _ in p.PAGE1_LINES]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(set(p.INPUT_LINES) | set(p.COMPUTED_LINES), set(keys))

    def test_printed_captions(self):
        caps = dict(p.PAGE1_LINES)
        self.assertEqual(caps["15a"], "Total tax. Add lines 10, 11, 12, and 14")
        self.assertEqual(caps["17"], "Total payments, refundable credits, and section 1062 net tax liability. "
                                     "Combine lines 16a through 16z")


class ArithmeticTests(unittest.TestCase):
    def test_full_chain(self):
        lines, incomplete = p.compute_page1(full(**{"1": "100000.00", "3a": "21000.00", "8a": "1000.00",
                                                    "11": "5.00", "12": "2.00", "13a": "3.00",
                                                    "16b": "15000.00", "16z": "500.00", "18": "0.00",
                                                    "15b": "0.00", "5": "0.00", "6": "0.00"}))
        self.assertEqual(incomplete, [])
        self.assertEqual(lines["4"], Decimal("21000.00"))
        self.assertEqual(lines["9"], Decimal("1000.00"))
        self.assertEqual(lines["10"], Decimal("20000.00"))
        self.assertEqual(lines["14"], Decimal("3.00"))
        self.assertEqual(lines["15a"], Decimal("20010.00"))
        self.assertEqual(lines["17"], Decimal("15500.00"))
        self.assertEqual(lines["19"], Decimal("4510.00"))
        self.assertEqual(lines["20"], Decimal("0.00"))

    def test_overpayment_when_payments_exceed(self):
        lines, _ = p.compute_page1(full(**{"3a": "1000.00", "16b": "1500.00"}))
        self.assertEqual(lines["20"], Decimal("500.00"))
        self.assertEqual(lines["19"], Decimal("0.00"))


class MissingAndRefusalTests(unittest.TestCase):
    def test_blank_is_named_and_dependent_none(self):
        v = full()
        v["8c"] = None
        lines, incomplete = p.compute_page1(v)
        self.assertIn("8c", incomplete)
        self.assertIsNone(lines["9"])
        self.assertIsNone(lines["19"])

    def test_computed_line_cannot_be_entered(self):
        with self.assertRaises(p.Form1120PCError):
            p.compute_page1(full(**{"15a": "1.00"}))

    def test_unknown_line_refused(self):
        with self.assertRaises(p.Form1120PCError):
            p.compute_page1(full(**{"21b": "1.00"}))


if __name__ == "__main__":
    unittest.main()
