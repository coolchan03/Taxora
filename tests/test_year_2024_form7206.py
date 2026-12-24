"""2024 Form 7206, hand-checked against f7206--2024.pdf and i7206--2024.pdf."""
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.schedule1_1040 import schedule1


def run(forms, line15="0", line16="0", year=2024, ptc=False):
    part2 = {"16": line16}
    return schedule1("single", {}, part2, se_line13=line15, year=year,
                     se_health={"form7206": forms, "marketplace_premium_tax_credit": ptc})


class Form7206(unittest.TestCase):
    def test_two_businesses(self):
        # Line 15 = 9,000. Business A: 30,000 of 40,000 -> line 7 = 6,750, line 8 = 23,250,
        # line 9 = 2,000, line 10 = 21,250; line 3 = 6,000 + 1,760 (age 55 limit). Business B:
        # 10,000 of 40,000 -> line 7 = 2,250, line 13 = 7,750; premiums 9,000 -> 7,750.
        r = run([{"line1": "6000", "long_term_care": [{"person_id": "p", "age": 55, "paid": "3000"}],
                  "line4": "30000", "line5": "40000", "line9": "2000"},
                 {"line1": "9000", "line4": "10000", "line5": "40000"}], "9000", "2000")
        a, b = r["worksheets"]["form7206"]
        self.assertEqual((a["2"], a["3"], a["7"], a["10"], a["14"]),
                         ("1760.00", "7760.00", "6750.00", "21250.00", "7760.00"))
        self.assertEqual((b["7"], b["14"]), ("2250.00", "7750.00"))
        self.assertEqual(r["lines"]["17"], "15510.00")

    def test_long_term_care_limit_is_per_person_across_forms(self):
        ltc = [{"person_id": "p", "age": 40, "paid": "400"}]
        r = run([{"line1": "0", "long_term_care": ltc, "s_corporation": True, "line11": "50000"}] * 2)
        self.assertEqual(r["lines"]["17"], "470.00")

    def test_s_corporation_wages_limit(self):
        self.assertEqual(run([{"line1": "8000", "s_corporation": True, "line11": "5000"}])["lines"]["17"], "5000.00")

    def test_refusals(self):
        form = [{"line1": "1", "line4": "10", "line5": "10"}]
        for kwargs in (dict(year=2026), dict(ptc=True)):
            with self.assertRaises(WorkpaperError):
                run(form, **kwargs)
        with self.assertRaises(WorkpaperError):
            run([{"line1": "1", "line4": "10", "line5": "10", "line9": "1"}])


class Form7206Year2025(unittest.TestCase):
    """2025: the same lines (f7206--2025), long-term care limits $480 / $900 / $1,800 / $4,810 /
    $6,020 (i7206--2025)."""

    def test_limits(self):
        r = run([{"line1": "6000", "long_term_care": [{"person_id": "p", "age": 55, "paid": "3000"}],
                  "line4": "30000", "line5": "40000", "line9": "2000"},
                 {"line1": "9000", "line4": "10000", "line5": "40000"}], "9000", "2000", year=2025)
        a, b = r["worksheets"]["form7206"]
        # Age 55: 1,800; line 3 7,800 under line 10 21,250. Business B as in 2024: 7,750.
        self.assertEqual((a["2"], a["3"], a["14"], b["14"]), ("1800.00", "7800.00", "7800.00", "7750.00"))
        self.assertEqual(r["lines"]["17"], "15550.00")
        ltc = [{"person_id": "p", "age": 71, "paid": "7000"}]
        r = run([{"line1": "0", "long_term_care": ltc, "s_corporation": True, "line11": "50000"}], year=2025)
        self.assertEqual(r["lines"]["17"], "6020.00")
