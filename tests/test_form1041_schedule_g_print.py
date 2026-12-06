import unittest

from taxora import form1041_schedule_g_print as g


def _line(text, key):
    prefix = f"{key:>5}  "
    return [ln for ln in text.splitlines() if ln.startswith(prefix)][-1]


class CaptionTests(unittest.TestCase):
    def test_printed_captions(self):
        caps = dict(g.AMOUNT_LINES)
        self.assertEqual(caps["1a"], "Tax on taxable income. See instructions")
        self.assertEqual(caps["3"], "Subtract line 2e from line 1e. If zero or less, enter -0-")
        self.assertEqual(caps["19"].split(".")[0], "Total payments and section 1062 net tax liability deferred")

    def test_keys_unique_and_part_split(self):
        keys = [k for k, _ in g.AMOUNT_LINES] + [k for k, _ in g.YES_NO_LINES] + [k for k, _ in g.FILL_IN_LINES]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(g.AMOUNT_LINES[18][0], "9")
        self.assertEqual(g.AMOUNT_LINES[19][0], "10")

    def test_yes_no_lines_are_1_to_15(self):
        self.assertEqual([k for k, _ in g.YES_NO_LINES][:3], ["oi1", "oi2", "oi3"])
        self.assertEqual(len(g.YES_NO_LINES), 16)


class RenderTests(unittest.TestCase):
    def test_amount_renders_to_cents(self):
        text = g.render_schedule_g({"1a": "1234.5"}, estate_or_trust_name="Synthetic Trust", ein="00-0000000")
        self.assertIn("1234.50", _line(text, "1a"))
        self.assertIn("Synthetic Trust", text)

    def test_blank_amount_is_missing_not_zero(self):
        text = g.render_schedule_g({"1a": "10"}, estate_or_trust_name="X", ein="00-0000000")
        self.assertIn("MISSING", _line(text, "1b"))
        self.assertNotIn("0.00", _line(text, "1b"))

    def test_part_headings_present(self):
        text = g.render_schedule_g({}, estate_or_trust_name="X", ein="00-0000000")
        self.assertIn("Part I -- Tax Computation", text)
        self.assertIn("Part II -- Payments", text)
        self.assertIn("Other Information", text)

    def test_yes_no_and_fill_in(self):
        text = g.render_schedule_g({"oi1": True, "oi1amt": "250", "oi3": False}, estate_or_trust_name="X",
                                   ein="00-0000000")
        self.assertIn("Yes", _line(text, "oi1"))
        self.assertIn("250.00", _line(text, "oi1amt"))
        self.assertIn("No", _line(text, "oi3"))
        self.assertIn("MISSING", _line(text, "oi3cty"))

    def test_fill_in_country_text(self):
        text = g.render_schedule_g({"oi3": True, "oi3country": "Canada"}, estate_or_trust_name="X", ein="00-0000000")
        self.assertIn("Canada", _line(text, "oi3cty"))


class RefusalTests(unittest.TestCase):
    def test_unknown_line_refused(self):
        with self.assertRaises(g.ScheduleGPrintError):
            g.render_schedule_g({"20": "1"}, estate_or_trust_name="X", ein="00-0000000")

    def test_yes_no_needs_bool(self):
        with self.assertRaises(g.ScheduleGPrintError):
            g.render_schedule_g({"oi2": "yes"}, estate_or_trust_name="X", ein="00-0000000")

    def test_bad_amount_refused(self):
        with self.assertRaises(Exception):
            g.render_schedule_g({"1a": "abc"}, estate_or_trust_name="X", ein="00-0000000")


if __name__ == "__main__":
    unittest.main()
