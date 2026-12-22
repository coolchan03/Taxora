"""Schedule C and Schedule SE wired into Form 1040 from entered data, 2025.

Sources: the printed 2025 Schedule C (f1040sc--2025.pdf), Schedule SE (f1040sse--2025.pdf),
Schedule 1 (f1040s1--2025.pdf) and Form 1040 (f1040--2025.pdf) and their instructions, as
cited by taxora/schedule_c.py, taxora/schedule_se.py, taxora/schedule1_1040.py and
taxora/form1040_from_data.py. Schedule C line 31 (net profit or loss) is Schedule 1 line 3;
Schedule SE line 12 (self-employment tax) is Schedule 2 line 4; Schedule SE line 13 (half of
line 12) is Schedule 1 line 15 (the se_line13 option of schedule1_1040).

Hand check, Case 1 (single, wages $30,000, standard deduction $15,750):
- Schedule C: gross receipts 10,000; line 8 500 + line 18 200 = 700; Part V bank fees 150
  plus Form 4562 Part VI amortization 600 (18,000 of startup costs over 180 months from
  2025-07-01: July-December = 6 months, 18,000 / 180 x 6 = 600.00) = 750; line 28 = 1,450;
  line 29 = 8,550; line 31 = 8,550.
- Schedule SE: line 2 = 8,550; line 4a = 8,550 x 92.35% = 7,895.925 -> 7,895.93; line 6 =
  7,895.93; line 10 = 7,895.93 x 12.4% = 979.09532 -> 979.10; line 11 = 7,895.93 x 2.9% =
  228.98197 -> 228.98; line 12 = 1,208.08; line 13 = 604.04.
- Schedule 1: line 3 = 8,550; line 10 = 8,550; line 15 = 604.04; line 26 = 604.04.
- Form 1040: line 8 = 8,550; line 9 = 38,550; line 10 = 604.04; line 11a = 37,945.96; line 14
  = 15,750; line 15 = 22,195.96; Tax Table single = 2,423.00; line 16 = 2,423.00; line 17 = 0;
  line 18 = 2,423.00; line 23 = 1,208.08; line 24 = 3,631.08; withheld 10,000; overpaid 6,368.92.

Case 2 (Schedule C loss): gross receipts 1,000, line 8 expenses 5,000 -> line 31 = -4,000;
Schedule SE line 3 is negative, line 4c is under $400, so lines 12 and 13 are zero. Form 1040
line 8 = -4,000; line 9 = 26,000; line 11a = 26,000; line 15 = 10,250.00; line 23 = 0.
"""
import unittest

from taxora.form1040_from_data import FromDataError, form1040_from_data
from taxora.schedule_c import schedule_c
from taxora.schedule_se import schedule_se

ZERO = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "26", "30")}


def base(**changes):
    data = dict(filing_status="single", itemized=False,
                lines=dict(ZERO, **{"1z": "30000", "12e": "15750", "25d": "10000"}))
    data.update(changes)
    return data


def amortization_row():
    return {"description": "Startup costs", "date_amortization_begins": "2025-07-01",
            "amortizable_amount": "18000.00", "code_section": "195", "period_months": 180,
            "percentage": None}


def schedule_c_with_4562():
    return schedule_c(gross_receipts="10000.00", returns="0.00", other_income="0.00", cogs="0.00",
                      expenses={"8": "500.00", "18": "200.00"}, line27a="0.00",
                      other_expenses=[("Bank fees", "150.00")], home_office="0.00",
                      form4562_amortization={"part_vi": {"current_year": [amortization_row()]}})


def schedule_c_loss():
    return schedule_c(gross_receipts="1000.00", returns="0.00", other_income="0.00", cogs="0.00",
                      expenses={"8": "5000.00"}, line27a="0.00", other_expenses=[], home_office="0.00")


def se_result(net_profit, year=2025):
    return schedule_se(line_1a="0", line_1b="0", line_2=net_profit, line_5a="0", line_8a="0",
                       line_8b="0", line_8c="0", optional_method=False, year=year)


class ScheduleCAndScheduleSEIntoForm1040(unittest.TestCase):
    def test_schedule_c_with_form_4562_and_schedule_se_reaches_the_form(self):
        sc = schedule_c_with_4562()
        self.assertEqual((sc["line27b"], sc["line28"], sc["line31"]), ("750.00", "1450.00", "8550.00"))
        se = se_result(sc["line31"])
        self.assertEqual((se["lines"]["12"], se["lines"]["13"]), ("1208.08", "604.04"))
        r = form1040_from_data(**base(), schedule_c=sc, schedule_se=se)
        f = r["form1040"]
        expected = {"8": "8550.00", "9": "38550.00", "10": "604.04", "11a": "37945.96",
                    "12e": "15750", "14": "15750.00", "15": "22195.96", "16": "2423.00",
                    "17": "0.00", "18": "2423.00", "23": "1208.08", "24": "3631.08",
                    "33": "10000.00", "34": "6368.92"}
        self.assertEqual({k: f[k] for k in expected}, expected)
        self.assertEqual((r["schedule1"]["3"], r["schedule1"]["10"], r["schedule1"]["15"],
                          r["schedule1"]["26"]), ("8550.00", "8550.00", "604.04", "604.04"))
        self.assertEqual((r["schedule2"]["4"], r["schedule2"]["21"]), ("1208.08", "1208.08"))
        self.assertEqual(r["trace"]["schedule_c"]["form4562_amortization"]["line44"], "600.00")
        self.assertEqual(r["schedule1"]["3"], "8550.00")
        self.assertEqual(r["trace"]["schedule_se"]["lines"]["12"], "1208.08")

    def test_matches_the_hand_entered_schedule_lines_to_the_cent(self):
        sc = schedule_c_with_4562()
        routed = form1040_from_data(**base(), schedule_c=sc, schedule_se=se_result(sc["line31"]))
        hand = form1040_from_data(**base(),
                                  schedule1={"part1": {"3": "8550.00"}, "options": {"se_line13": "604.04"}},
                                  schedule2={"4": "1208.08"})
        self.assertEqual(routed["form1040"], hand["form1040"])
        self.assertEqual(routed["schedule1"], hand["schedule1"])
        self.assertEqual(routed["schedule2"], hand["schedule2"])

    def test_schedule_c_loss_reduces_income_and_stops_schedule_se(self):
        sc = schedule_c_loss()
        self.assertEqual(sc["line31"], "-4000.00")
        se = se_result(sc["line31"])
        self.assertTrue(se["stop"])
        self.assertEqual((se["lines"]["12"], se["lines"]["13"]), ("0.00", "0.00"))
        r = form1040_from_data(**base(), schedule_c=sc, schedule_se=se)
        f = r["form1040"]
        self.assertEqual({k: f[k] for k in ("8", "9", "11a", "15", "16", "23")},
                         {"8": "-4000.00", "9": "26000.00", "11a": "26000.00", "15": "10250.00",
                          "16": "1028.00", "23": "0.00"})
        hand = form1040_from_data(**base(),
                                  schedule1={"part1": {"3": "-4000.00"}, "options": {"se_line13": "0.00"}})
        self.assertEqual(r["form1040"], hand["form1040"])

    def test_schedule_c_alone_leaves_the_se_lines_to_the_caller(self):
        r = form1040_from_data(**base(), schedule_c=schedule_c_with_4562())
        self.assertEqual((r["schedule1"]["3"], r["schedule1"]["10"]), ("8550.00", "8550.00"))
        self.assertEqual((r["schedule1"]["15"], r["schedule1"]["26"]), ("0.00", "0.00"))
        self.assertNotIn("4", r["schedule2"])
        self.assertEqual(r["form1040"]["11a"], "38550.00")
        self.assertEqual(r["form1040"]["23"], "0.00")

    def test_schedule_se_alone_uses_a_reviewed_schedule_1_line_3(self):
        # Schedule 1 line 3 is a reviewed entry (for example a Schedule K-1 amount); the
        # Schedule SE result is built by the caller for the same income (line 2 = 20,000).
        se = se_result("20000.00")
        self.assertEqual((se["lines"]["12"], se["lines"]["13"]), ("2825.91", "1412.96"))
        r = form1040_from_data(**base(schedule1={"part1": {"3": "20000.00"}}), schedule_se=se)
        self.assertEqual(r["schedule1"]["15"], "1412.96")
        self.assertEqual(r["schedule1"]["26"], "1412.96")
        self.assertEqual(r["form1040"]["8"], "20000.00")
        self.assertEqual(r["form1040"]["11a"], "48587.04")
        self.assertEqual((r["schedule2"]["4"], r["form1040"]["23"]), ("2825.91", "2825.91"))

    def test_schedule_se_matches_reviewed_inputs_in_every_year_and_schedule_c_year_must_match(self):
        # 2025: 10,000 net profit is the 706.48 / 1,412.96 pair used by the Return A check.
        se = se_result("10000.00")
        r = form1040_from_data(**base(schedule1={"part1": {"3": "10000.00"}}), schedule_se=se)
        self.assertEqual((r["schedule1"]["15"], r["schedule2"]["4"]), ("706.48", "1412.96"))
        # 2024: the 2024 Schedule SE result works the same way.
        r24 = form1040_from_data(filing_status="single", itemized=False, tax_year=2024,
                                 lines=dict(ZERO, **{"1z": "30000", "12e": "14600", "25d": "5000"}),
                                 schedule_se=se_result("10000.00", year=2024))
        self.assertEqual((r24["form1040"]["10"], r24["form1040"]["11a"], r24["form1040"]["15"],
                          r24["form1040"]["23"]), ("706.48", "29293.52", "14693.52", "1412.96"))
        # 2026: the 2026 Schedule SE result works the same way (line 15 657.03, line 23 1,314.05).
        r26 = form1040_from_data(**base(tax_year=2026), schedule_se=se_result("9300.00", year=2026))
        self.assertEqual((r26["form1040"]["10"], r26["form1040"]["11a"], r26["form1040"]["23"]),
                         ("657.03", "29342.97", "1314.05"))
        # A 2025 Schedule C result can't be used for another year.
        sc = schedule_c_with_4562()
        for year, message in ((2024, "must be a 2024"), (2026, "built for 2024 and 2025")):
            with self.assertRaisesRegex(FromDataError, message):
                form1040_from_data(**base(tax_year=year), schedule_c=sc)

    def test_schedule_c_and_schedule_se_refusals(self):
        sc = schedule_c_with_4562()
        se = se_result(sc["line31"])
        with self.assertRaisesRegex(FromDataError, "schedule_c must be the result"):
            form1040_from_data(**base(), schedule_c=["not a result"])
        with self.assertRaisesRegex(FromDataError, "schedule_c must be the result"):
            form1040_from_data(**base(), schedule_c={"line31": "8550.00"})
        with self.assertRaisesRegex(FromDataError, "schedule_c has an unknown key"):
            form1040_from_data(**base(), schedule_c=dict(sc, extra="1"))
        with self.assertRaisesRegex(FromDataError, "schedule_c has an invalid amount"):
            form1040_from_data(**base(), schedule_c=dict(sc, line31="not money"))
        with self.assertRaisesRegex(FromDataError, "line 29 must equal line 7 less line 28"):
            form1040_from_data(**base(), schedule_c=dict(sc, line29="1.00"))
        with self.assertRaisesRegex(FromDataError, "Schedule 1 line 3 comes from Schedule C"):
            form1040_from_data(**base(), schedule_c=sc, schedule1={"part1": {"3": "8550.00"}})
        with self.assertRaisesRegex(FromDataError, "schedule_se must be the result"):
            form1040_from_data(**base(), schedule_se={"form": "Schedule SE", "lines": {"12": "1.00"}})
        with self.assertRaisesRegex(FromDataError, "schedule_se must be the result"):
            form1040_from_data(**base(), schedule_se="not a result")
        with self.assertRaisesRegex(FromDataError, "schedule_se has an invalid amount"):
            form1040_from_data(**base(), schedule_se={"form": "Schedule SE",
                                                       "lines": {"12": "x", "13": "0.00"}})
        with self.assertRaisesRegex(FromDataError, "one-half of line 12"):
            form1040_from_data(**base(), schedule_se={"form": "Schedule SE",
                                                       "lines": {"12": "100.00", "13": "60.00"}})
        with self.assertRaisesRegex(FromDataError, "Schedule 1 line 15 comes from Schedule SE"):
            form1040_from_data(**base(), schedule_se=se,
                               schedule1={"options": {"se_line13": "604.04"}})
        with self.assertRaisesRegex(FromDataError, "Schedule 1 line 15 comes from Schedule SE"):
            form1040_from_data(**base(), schedule_se=se, schedule1={"part2": {"15": "604.04"}})
        with self.assertRaisesRegex(FromDataError, "Schedule 2 line 4 comes from Schedule SE"):
            form1040_from_data(**base(), schedule_se=se, schedule2={"4": "1208.08"})
        # An empty schedule2 mapping is not a double entry.
        r = form1040_from_data(**base(), schedule_se=se, schedule2={})
        self.assertEqual(r["schedule2"]["4"], "1208.08")


if __name__ == "__main__":
    unittest.main()
