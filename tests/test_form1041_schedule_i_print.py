import unittest

from taxora import form1041_schedule_i_print as s


def _line(text, key):
    prefix = f"{key:>5}  "
    return [ln for ln in text.splitlines() if ln.startswith(prefix)][-1]


def _block(text, key):
    lines = text.splitlines()
    i = next(n for n, ln in enumerate(lines) if ln.startswith(f"{key:>5}  "))
    j = i + 1
    while j < len(lines) and not lines[j][:5].strip().isdigit():
        j += 1
    return " ".join(lines[i:j])


class CaptionTests(unittest.TestCase):
    def test_line_numbers_1_to_83_in_order(self):
        keys = [k for k, _ in s.SCHEDULE_I_LINES]
        self.assertEqual(keys, [str(n) for n in range(1, 84)])

    def test_printed_captions(self):
        caps = dict(s.SCHEDULE_I_LINES)
        self.assertEqual(caps["23"], "Adjusted alternative minimum taxable income. Combine lines 1 through 22")
        self.assertEqual(caps["27"], "Estate's or trust's share of alternative minimum taxable income. "
                                     "Subtract line 26 from line 23")
        self.assertTrue(caps["54"].endswith("Form 1041, Schedule G, line 1c"))
        self.assertEqual(caps["83"], "Enter the smaller of line 81 or line 82 here and on line 50")

    def test_part_headings_at_printed_starts(self):
        self.assertEqual(s.PART_HEADINGS["28"], "Part II Income Distribution Deduction on a Minimum Tax Basis")
        self.assertEqual(s.PART_HEADINGS["55"], "Part IV Line 50 Computation Using Maximum Capital Gains Rates")


class RenderTests(unittest.TestCase):
    def test_amount_to_cents_and_negative_allowed(self):
        text = s.render_schedule_i({"4": "-150", "23": "1000.5"}, estate_or_trust_name="Synthetic Trust",
                                   ein="00-0000000")
        self.assertIn("-150.00", _line(text, "4"))
        self.assertIn("1000.50", _line(text, "23"))

    def test_blank_is_missing_not_zero(self):
        text = s.render_schedule_i({}, estate_or_trust_name="X", ein="00-0000000")
        block = _block(text, "54")
        self.assertIn("MISSING", block)
        self.assertNotIn("0.00", block)

    def test_long_caption_is_wrapped_not_truncated(self):
        text = s.render_schedule_i({}, estate_or_trust_name="X", ein="00-0000000")
        flat = " ".join(text.split())
        self.assertIn("(minus any foreign tax credit from Schedule G, line 2a)", flat)

    def test_headings_printed(self):
        text = s.render_schedule_i({}, estate_or_trust_name="X", ein="00-0000000")
        for heading in s.PART_HEADINGS.values():
            self.assertIn(heading, text)


class RefusalTests(unittest.TestCase):
    def test_unknown_line_refused(self):
        with self.assertRaises(s.ScheduleIPrintError):
            s.render_schedule_i({"84": "1"}, estate_or_trust_name="X", ein="00-0000000")

    def test_non_amount_refused(self):
        with self.assertRaises(Exception):
            s.render_schedule_i({"1": "abc"}, estate_or_trust_name="X", ein="00-0000000")


if __name__ == "__main__":
    unittest.main()
