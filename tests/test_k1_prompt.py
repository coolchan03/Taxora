"""Schedule K-1 optional header prompts: answer parsing (no Tk)."""
import unittest

from taxora.k1_prompt import parse_header_answers, prompt_help
from taxora.k1_print import k1_instance


class K1PromptTests(unittest.TestCase):
    def test_partnership_items_map_to_printed_header_lines(self):
        extra = parse_header_answers(
            "J.profit=25/25, J.loss=10/10, J.capital=0/0, "
            "K.nonrecourse=1/2, K.qualified=3/4, K.recourse=5/6, N=100/200, "
            "D=yes, G=yes, H=yes, M=no, 16=yes, 22=yes, 23=yes")
        self.assertEqual(extra["J.profit.end"], "25")
        self.assertEqual(extra["K1.recourse.end"], "6")
        self.assertEqual(extra["N.beginning"], "100")
        self.assertTrue(all(extra[k] is True for k in ("D.ptp", "G.general", "H1.domestic",
                                                       "M.no", "16", "22", "23")))
        out = k1_instance({"1": "100.00"}, header=extra)
        self.assertEqual(out[(1, "J.profit.begin")], "25.000000")
        self.assertEqual(out[(1, "K1.nonrecourse.end")], "2.00")
        self.assertEqual(out[(1, "N.ending")], "200.00")
        for line in ("D.ptp", "G.general", "H1.domestic", "M.no", "16", "22", "23"):
            self.assertEqual(out[(1, line)], "X")

    def test_no_answers_and_yes_no_boxes(self):
        self.assertEqual(parse_header_answers(""), {})
        self.assertEqual(parse_header_answers("D=no, 16=no"), {})
        self.assertEqual(parse_header_answers("M=yes"), {"M.yes": True})
        self.assertTrue(parse_header_answers("K2=yes", "1120ssk")["K2"])

    def test_20z_statement_marker(self):
        self.assertEqual(parse_header_answers("20z=yes"), {"20Z": True})
        self.assertEqual(parse_header_answers("20Z = true, D=yes"), {"20Z": True, "D.ptp": True})
        self.assertEqual(parse_header_answers("20Z=no"), {})
        out = k1_instance({"1": "100.00"}, header=parse_header_answers("20Z=yes"))
        self.assertEqual((out[(1, "20.1.code")], out[(1, "20.1.amount")]), ("Z", "STMT"))
        with self.assertRaisesRegex(ValueError, "takes yes or no"):
            parse_header_answers("20Z=maybe")
        with self.assertRaisesRegex(ValueError, "1065 Schedule K-1"):
            parse_header_answers("20Z=yes", "1120ssk")
        self.assertIn("20Z=yes", prompt_help("1065sk1"))
        self.assertNotIn("20Z", prompt_help("1120ssk"))

    def test_bad_answers_are_refused(self):
        for text in ("D maybe", "J.profit=25", "D=sometimes", "=5", "final=perhaps"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_header_answers(text)
        self.assertIn("J.profit=", prompt_help("1065sk1"))
        self.assertIn("D.begin=", prompt_help("1120ssk"))


if __name__ == "__main__":
    unittest.main()
