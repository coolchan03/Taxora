"""Schedule PH (Form 1120) (Rev. 11-2015) and its December 2016 instructions (taxora/form1120_schedule_ph.py).
Synthetic values, worked by hand from the printed lines and the instructions' worksheet and tests."""
import unittest
from decimal import Decimal as D

from taxora.form1120_schedule_ph import schedule_ph


def part2(**kw):
    q = {k: "0" for k in ("14a", "14b", "15a", "15b", "16", "17", "18a", "19a", "20", "21", "22", "23", "24")}
    q.update(kw)
    return q


def run(**kw):
    q = dict(worksheet={"1": "170000", "2": "0", "4a": "15000", "4b": "0", "4c": "0", "4d": "0",
                        "rents_gross": "20000", "royalties_gross": "0", "compensation_gross": "0"},
             part2=part2(**{"14a": "100000", "15a": "50000", "18a": "20000"}),
             part1={"1": "130000", "2": "0", "5": "16800", "6": "0", "7": "0", "8a": "0", "8b": "0",
                    "dividends_after_year_end": "20000"},
             part5_rows=[], part6={"1": "40000", "2": "0", "4": "0"}, owners=["60"], excepted=False,
             reviewed=True)
    q.update(kw)
    return schedule_ph(**q)


class SchedulePHTests(unittest.TestCase):
    def test_investment_company_is_a_phc(self):
        # Ordinary gross income 170,000; adjusted 155,000 after 15,000 of rent deductions. PHC income:
        # 100,000 + 50,000 + 5,000 net rents (rents aren't excluded: 5,000 is under half of 155,000) =
        # 155,000, 100%. Part I: 130,000 - (16,800 tax + 40,000 dividends) = 73,200; line 12 is 20,000
        # paid after year end capped at 20% of 40,000 = 8,000; line 13 65,200; tax 20% = 13,040.
        r = run()
        self.assertEqual((r["worksheet"]["3"], r["worksheet"]["5"], r["part2"]["18c"], r["part2"]["25"]),
                         (D("170000.00"), D("155000.00"), D("5000.00"), D("155000.00")))
        self.assertEqual((r["part1"]["11"], r["part1"]["12"], r["part1"]["13"], r["26"], r["is_phc"]),
                         (D("73200.00"), D("8000.00"), D("65200.00"), D("13040.00"), True))

    def test_ownership_and_income_tests(self):
        self.assertEqual((run(owners=["40", "5"])["26"], run(excepted=True)["is_phc"]), (D("0.00"), False))
        # A rental company: rents 200,000 less 80,000 of deductions = 120,000, at least half of adjusted
        # ordinary gross income (210,000 - 80,000 = 130,000); other PHC income 10,000 is under 10% of
        # ordinary gross income, so rents are excluded and PHC income is 10,000 (7.69%): not a PHC.
        r = run(worksheet={"1": "210000", "2": "0", "4a": "80000", "4b": "0", "4c": "0", "4d": "0",
                           "rents_gross": "200000", "royalties_gross": "0", "compensation_gross": "0"},
                part2=part2(**{"15a": "10000", "18a": "200000", "22": "5000"}))
        self.assertEqual((r["rents_excluded"], r["part2"]["22"], r["part2"]["25"], r["is_phc"]),
                         (True, D("0.00"), D("10000.00"), False))

    def test_sixty_percent_is_exact(self):
        # PHC income 59,995 of adjusted ordinary gross income 100,000 is under 60%, though it rounds to 60.00%.
        ws = {"1": "100000", "2": "0", "4a": "0", "4b": "0", "4c": "0", "4d": "0",
              "rents_gross": "0", "royalties_gross": "0", "compensation_gross": "0"}
        self.assertFalse(run(worksheet=ws, part2=part2(**{"15a": "59995"}))["is_phc"])
        self.assertTrue(run(worksheet=ws, part2=part2(**{"15a": "60000"}))["is_phc"])

    def test_part5_excess_expenses(self):
        # Property expenses 9,000 + 3,000 against 7,000 of rent: 5,000 excess added on Part I line 3.
        r = run(part5_rows=[{"d": "9000", "e": "3000", "g": "7000"}])
        self.assertEqual((r["part5"]["2"], r["part1"]["4"]), (D("5000.00"), D("135000.00")))

    def test_refusals(self):
        # A page 1 loss is allowed on Part I line 1; 4a can't pass the rents it is allocable to.
        loss = run(part1={"1": "-50000", "2": "0", "5": "0", "6": "0", "7": "0", "8a": "0", "8b": "0",
                          "dividends_after_year_end": "0"})
        self.assertEqual((loss["part1"]["11"], loss["26"]), (D("-90000.00"), D("0.00")))
        bad_ws = {"1": "170000", "2": "0", "4a": "30000", "4b": "0", "4c": "0", "4d": "0",
                  "rents_gross": "20000", "royalties_gross": "0", "compensation_gross": "0"}
        for kw in ({"owners": ["10"] * 6}, {"part6": {"1": "1"}}, {"reviewed": False}, {"worksheet": bad_ws},
                   {"part2": part2(**{"14a": "1", "14b": "2"})}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                run(**kw)


    def test_feeds_form1120_schedule_j_line_8(self):
        # Page 1 line 28 is 398,000 (tests/test_form1120_chain.py BASE), so Part I line 11 = 398,000 - 16,800
        # - 40,000 = 341,200; line 12 = 8,000; line 13 = 333,200; tax 66,640, which joins 21% of 398,000
        # (83,580) on Schedule J: line 31 = 150,220.
        from taxora.form1120_chain import compute
        from tests.test_form1120_chain import BASE
        ph = {"worksheet": {"1": "170000", "2": "0", "4a": "15000", "4b": "0", "4c": "0", "4d": "0",
                            "rents_gross": "20000", "royalties_gross": "0", "compensation_gross": "0"},
              "part2": part2(**{"14a": "100000", "15a": "50000", "18a": "20000"}),
              "part1": {"5": "16800", "6": "0", "7": "0", "8a": "0", "8b": "0", "dividends_after_year_end": "20000"},
              "part5_rows": [], "part6": {"1": "40000", "2": "0", "4": "0"}, "owners": ["60"], "excepted": False}
        r = compute(**{**BASE, "schedule_ph_inputs": ph})
        self.assertEqual((r["schedule_ph"]["part1"]["1"], r["schedule_ph"]["26"], r["31"]),
                         (D("398000.00"), D("66640.00"), D("150220.00")))
        with self.assertRaises(ValueError):
            compute(**{**BASE, "schedule_ph_inputs": ph, "schedule_j_inputs": {"phc_tax": "1"}})


if __name__ == "__main__":
    unittest.main()
