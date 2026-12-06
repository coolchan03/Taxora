import unittest

from taxora import form1041_page1_print as p


class CaptionTests(unittest.TestCase):
    def test_keys_printed_in_order(self):
        keys = [k for k, _ in p.PAGE1_LINES]
        self.assertEqual(keys, ["1", "2a", "2b", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14",
                                "15a", "15b", "16", "17", "18", "19", "20", "21", "22", "23", "24"])

    def test_printed_captions(self):
        caps = dict(p.PAGE1_LINES)
        self.assertEqual(caps["23"], "Taxable income. Subtract line 22 from line 17. If a loss, see instructions")
        self.assertEqual(caps["18"], "Income distribution deduction (from Schedule B, line 15). Attach Schedules K-1 (Form 1041)")
        self.assertEqual(caps["21"], "Exemption")

    def test_chain_keys_all_have_captions(self):
        caps = {k for k, _ in p.PAGE1_LINES}
        for key in p.CHAIN_PAGE1_KEYS:
            self.assertIn(key, caps)


class RenderTests(unittest.TestCase):
    def test_renders_values_and_missing(self):
        text = p.render_page1({"9": "1000.00", "23": "250.50"}, estate_or_trust_name="Synthetic Trust", ein="00-0000000")
        self.assertIn("Total income. Combine lines 1, 2a, and 3 through 8", text)
        self.assertIn("1000.00", text)
        self.assertIn("250.50", text)
        self.assertIn("MISSING", text)

    def test_unknown_line_refused(self):
        with self.assertRaises(p.Form1041PrintError):
            p.render_page1({"25a": "1"}, estate_or_trust_name="X", ein="00-0000000")


if __name__ == "__main__":
    unittest.main()
