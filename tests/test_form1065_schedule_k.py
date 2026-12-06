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
            k.compute_schedule_k({"22": "1.00"})


if __name__ == "__main__":
    unittest.main()


class ScheduleKRestTests(unittest.TestCase):
    def test_captions_14_to_21_printed(self):
        caps = dict(k.SCHEDULE_K_LINES_14_21)
        self.assertEqual(caps["14a"], "Net earnings (loss) from self-employment")
        self.assertEqual(caps["15c"], "Qualified rehabilitation expenditures (rental real estate) (attach Form 3468, if applicable)")
        self.assertEqual(caps["21"], "Total foreign taxes paid or accrued")
        self.assertEqual(len(k.SCHEDULE_K_LINES_14_21), 26)

    def test_checkboxes_are_16a_and_16b(self):
        self.assertEqual(k.CHECKBOX_KEYS, frozenset({"16a", "16b"}))

    def test_incomplete_names_missing_rest_lines(self):
        entered = {key: "0.00" for key, _ in k.SCHEDULE_K_LINES_14_21}
        entered["16a"] = False
        entered["16b"] = False
        entered.pop("20c")
        self.assertEqual(k.schedule_k_rest_incomplete(entered), ["20c"])

    def test_checkbox_must_be_bool(self):
        with self.assertRaises(k.ScheduleKError):
            k.schedule_k_rest_incomplete({"16a": "yes"})

    def test_rest_lines_refused_by_compute_only_if_unknown(self):
        out, _, _ = k.compute_schedule_k({"14a": "5.00"})
        self.assertEqual(out, {"3c": None, "4c": None})
