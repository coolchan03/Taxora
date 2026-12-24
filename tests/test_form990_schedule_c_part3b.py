"""Schedule C (Form 990) 2025 Part III-B and the Form 990-T proxy tax, checked against the i990sc 2025
workpapers for Organizations A, B and C."""
import unittest
from decimal import Decimal as D

from taxora.form990_schedule_c_part3b import part3b


def run(l1, l2a, l3, l4="0", l2b="0", sent=True):
    return part3b(line1=l1, line2a=l2a, line2b=l2b, line3=l3, line4=l4, notices_sent=sent, reviewed=True)


class Part3BTests(unittest.TestCase):
    def test_instruction_examples(self):
        a, b, c = run("800", "600", "100"), run("400", "600", "100"), run("800", "600", "100", "100")
        self.assertEqual((a["5"], a["carryover_to_next_year_2b"]), (D("500.00"), D("0.00")))
        self.assertEqual((b["5"], b["carryover_to_next_year_2b"]), (D("300.00"), D("200.00")))
        self.assertEqual((c["5"], c["carryover_to_next_year_2b"]), (D("400.00"), D("100.00")))
        self.assertEqual(a["proxy_tax"], D("105.00"))  # 21% of 500

    def test_refusals(self):
        for args in (("800", "600", "700"), ("800", "600", "0", "50", "0", False), ("800", "600", "100", "600")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                run(*args)

    def test_feeds_form990t_part2_line3(self):
        from taxora.form990t import form990t, schedule_a
        sched = schedule_a(part1={"12": "10000"})
        r = form990t(entity="corporation", schedules=[sched],
                     schedule_c_part3b={"line1": "800", "line2a": "600", "line2b": "0", "line3": "100",
                                        "line4": "0", "notices_sent": True})
        self.assertEqual(r["part2"]["3"], D("105.00"))
        with self.assertRaises(ValueError):
            form990t(entity="corporation", schedules=[sched], part2={"3": "1"},
                     schedule_c_part3b={"line1": "800", "line2a": "600", "line2b": "0", "line3": "100",
                                        "line4": "0", "notices_sent": True})


if __name__ == "__main__":
    unittest.main()
