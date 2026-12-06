import unittest

from taxora import form1120pc_schedule_i as s


class CaptionTests(unittest.TestCase):
    def test_no_schedule_k_in_form_1120pc(self):
        # Schedule I is the other-information schedule; the form has no Schedule K.
        self.assertIn("Schedule I", s.render_schedule_i({}, entity_name="X", ein="00-0000000"))

    def test_printed_captions(self):
        caps = dict(s.YES_NO_LINES)
        self.assertTrue(caps["15"].startswith("Does the corporation have gross receipts of at least $500 million"))
        self.assertEqual(s.CHOICE_LINES[1][1], "Check box for kind of company")

    def test_keys_unique(self):
        keys = [k for k, _ in s.YES_NO_LINES] + [k for k, _ in s.AMOUNT_LINES] + [k for k, _ in s.PERCENT_LINES]
        keys += [k for k, _, _ in s.CHOICE_LINES]
        self.assertEqual(len(keys), len(set(keys)))


class RenderTests(unittest.TestCase):
    def test_yes_no_renders_and_blank_is_missing(self):
        text = s.render_schedule_i({"15": False}, entity_name="Synthetic Co", ein="00-0000000")
        self.assertIn("Synthetic Co", text)
        self.assertIn("No", text)
        self.assertIn("MISSING", text)

    def test_amount_shown_to_cents_and_blank_missing_not_zero(self):
        text = s.render_schedule_i({"9": "1200"}, entity_name="X", ein="00-0000000")
        line9 = [ln for ln in text.splitlines() if ln.startswith("    9 ")][0]
        self.assertIn("1200.00", line9)
        line11 = [ln for ln in text.splitlines() if ln.startswith("   11 ")][0]
        self.assertIn("MISSING", line11)
        self.assertNotIn("0.00", line11)

    def test_choice_option_validated(self):
        text = s.render_schedule_i({"2": "Stock"}, entity_name="X", ein="00-0000000")
        self.assertIn("Stock", text)
        with self.assertRaises(s.ScheduleIError):
            s.render_schedule_i({"2": "Partnership"}, entity_name="X", ein="00-0000000")

    def test_percent_line_renders_with_sign(self):
        text = s.render_schedule_i({"5pct": "50"}, entity_name="X", ein="00-0000000")
        self.assertIn("50%", text)


class RefusalTests(unittest.TestCase):
    def test_unknown_line_refused(self):
        with self.assertRaises(s.ScheduleIError):
            s.render_schedule_i({"99": True}, entity_name="X", ein="00-0000000")

    def test_yes_no_needs_bool(self):
        with self.assertRaises(s.ScheduleIError):
            s.render_schedule_i({"15": "yes"}, entity_name="X", ein="00-0000000")

    def test_amount_line_refuses_bool_style_text(self):
        with self.assertRaises(Exception):
            s.render_schedule_i({"9": "abc"}, entity_name="X", ein="00-0000000")


if __name__ == "__main__":
    unittest.main()
