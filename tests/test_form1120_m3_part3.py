import unittest

from taxora import form1120_m3_part3 as m


class CaptionTests(unittest.TestCase):
    def test_line_keys_printed_and_unique(self):
        keys = [k for k, _ in m.PART3_LINES]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(keys, [str(i) for i in range(1, 40)])

    def test_printed_captions(self):
        caps = dict(m.PART3_LINES)
        self.assertEqual(caps["1"], "U.S. current income tax expense")
        self.assertEqual(caps["29"], "Reserved")
        self.assertEqual(caps["31"], "Depreciation")
        self.assertIn("reporting positive amounts as negative", caps["39"])

    def test_four_columns(self):
        self.assertEqual(len(m.PART3_COLUMNS), 4)


class Part2Line27Tests(unittest.TestCase):
    def test_equal_and_opposite_agrees(self):
        self.assertEqual(m.check_part2_line_27(("100.00", "0.00", "5.00", "-95.00"),
                                               ("-100.00", "0.00", "-5.00", "95.00")), [])

    def test_same_sign_is_flagged(self):
        problems = m.check_part2_line_27(("100.00", None, None, None), ("100.00", None, None, None))
        self.assertEqual(len(problems), 1)
        self.assertIn("column (a)", problems[0])

    def test_no_check_without_both(self):
        self.assertEqual(m.check_part2_line_27(None, ("1", "0", "0", "1")), [])


class RenderPart3Tests(unittest.TestCase):
    def test_renders_values_and_missing(self):
        text = m.render_part3({"1": ("10.00", None, "0.00", "10.00")}, entity_name="Synthetic Corp",
                              ein="00-0000000")
        self.assertIn("U.S. current income tax expense", text)
        self.assertIn("10.00", text)
        self.assertIn("MISSING", text)

    def test_reserved_line_refused_when_entered(self):
        with self.assertRaises(m.M3Part3Error):
            m.render_part3({"29": ("1", "0", "0", "1")}, entity_name="X", ein="00-0000000")

    def test_unknown_line_refused(self):
        with self.assertRaises(m.M3Part3Error):
            m.render_part3({"40": ("1", "0", "0", "1")}, entity_name="X", ein="00-0000000")

    def test_mismatch_in_output(self):
        text = m.render_part3({"39": ("10.00", None, None, None)}, entity_name="X", ein="00-0000000",
                              part2_line_27=("10.00", None, None, None))
        self.assertIn("CHECK: Part II line 27", text)


if __name__ == "__main__":
    unittest.main()
