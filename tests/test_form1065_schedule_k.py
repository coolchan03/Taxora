import unittest
from decimal import Decimal

from taxora import form1065_schedule_k as k


def full(**over):
    v = {key: "0.00" for key, _ in k.SCHEDULE_K_LINES if key not in ("3c", "4c")}
    v.update(over)
    return v


class CaptionTests(unittest.TestCase):
    def test_keys_printed_and_unique(self):
        keys = [key for key, _ in k.SCHEDULE_K_LINES]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(keys[0], "1")
        self.assertEqual(keys[-1], "13e")

    def test_printed_captions(self):
        caps = dict(k.SCHEDULE_K_LINES)
        self.assertEqual(caps["1"], "Ordinary business income (loss) (page 1, line 23)")
        self.assertEqual(caps["12"], "Section 179 deduction (attach Form 4562)")
        self.assertEqual(caps["9c"], "Unrecaptured section 1250 gain (attach statement)")


class ArithmeticTests(unittest.TestCase):
    def test_3c_and_4c_computed(self):
        out, incomplete, _ = k.compute_schedule_k(full(**{"3a": "100.00", "3b": "30.00",
                                                           "4a": "5.00", "4b": "7.00"}))
        self.assertEqual(out["3c"], Decimal("70.00"))
        self.assertEqual(out["4c"], Decimal("12.00"))
        self.assertEqual(incomplete, [])

    def test_line1_tie_to_page1_23(self):
        _, _, checks = k.compute_schedule_k(full(**{"1": "548.00"}), page1_line_23="548.00")
        self.assertEqual(checks, [])
        _, _, checks = k.compute_schedule_k(full(**{"1": "548.00"}), page1_line_23="500.00")
        self.assertEqual(len(checks), 1)


class MissingAndRefusalTests(unittest.TestCase):
    def test_blank_entry_named_and_dependent_none(self):
        v = full()
        v["3a"] = None
        out, incomplete, _ = k.compute_schedule_k(v)
        self.assertIn("3a", incomplete)
        self.assertIsNone(out["3c"])

    def test_unknown_line_refused(self):
        with self.assertRaises(k.ScheduleKError):
            k.compute_schedule_k({"14a": "1.00"})


if __name__ == "__main__":
    unittest.main()
