"""2024 Schedule F and Schedule E Part I flow into Schedule 1 lines 6 and 5 and Form 1040."""
import unittest

from taxora.form1040_from_data import FromDataError, form1040_from_data
from taxora.schedule_e import schedule_e_part1
from taxora.schedule_f import compute_accrual_method, compute_cash_method
from taxora.screens_2024 import SCREENS, calculate

ZERO = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "26", "30")}


def one(**kw):
    data = dict(filing_status="single", itemized=False, tax_year=2024,
                lines=dict(ZERO, **{"1z": "50000", "12e": "14600", "25d": "4000"}))
    data.update(kw)
    return form1040_from_data(**data)


def cash_farm(income=None, expenses=None):
    inc = {k: "0" for k in ("1a", "1b", "2", "3a", "3b", "4a", "4b", "5a", "5b", "5c",
                            "6a", "6b", "6d", "7", "8")}
    exp = {str(k): "0" for k in list(range(10, 21)) + ["21a", "21b"] + list(range(22, 32))}
    exp.update({f"32{c}": "0" for c in "abcdef"})
    inc.update(income or {})
    exp.update(expenses or {})
    return compute_cash_method(income=inc, expenses=exp, tax_year=2024)


def screen_sf(**changes):
    v = {n: "" for n, _c, _k, _ch in SCREENS["1040sf"].fields}
    v.update({"method": "cash", "inventory_method": "general", "reviewed": "X"})
    v.update(changes)
    return calculate("1040sf", v)


def screen_se(**changes):
    v = {n: "" for n, _c, _k, _ch in SCREENS["1040se"].fields}
    v.update({"rents": "12000", "royalties": "0", "l22": "0", "reviewed": "X"})
    v.update(changes)
    return calculate("1040se", v)


class ScheduleFE2024Flow(unittest.TestCase):
    def test_schedule_f_cash_profit_and_schedule_e_flow_to_schedule_1(self):
        f = cash_farm({"1a": "1000", "3a": "500", "3b": "500"}, {"10": "200", "24": "300"})
        e = schedule_e_part1([{"name": "A", "rents": "12000", "expenses": {"14": "2000", "16": "1000"}}],
                             tax_year=2024)
        r = one(schedule_f=f, schedule_e=e)
        self.assertEqual((r["schedule1"]["5"], r["schedule1"]["6"], r["schedule1"]["10"]),
                         ("9000.00", "1000.00", "10000.00"))
        self.assertEqual((r["form1040"]["8"], r["form1040"]["11a"], r["form1040"]["15"]),
                         ("10000.00", "60000.00", "45400.00"))
        self.assertEqual(r["trace"]["schedule_f"]["lines"]["34"], 1000.00)
        self.assertEqual(r["trace"]["schedule_e"]["line26"], "9000.00")
        self.assertTrue(r["trace"]["schedule_f"]["reviewed"])
        self.assertTrue(r["trace"]["schedule_e"]["reviewed"])
        self.assertEqual(r["trace"]["schedule_e_summary"]["line41"], "9000.00")
        self.assertIn("schedule_fe_notes", r["trace"])

    def test_accrual_schedule_f_flows_to_schedule_1_line_6(self):
        income = {k: "0" for k in ("37", "38a", "38b", "39a", "39b", "40a", "40b", "40c",
                                   "41", "42", "43", "45", "46", "48")}
        income["37"] = "50000"
        expenses = {str(k): "0" for k in list(range(10, 21)) + ["21a", "21b"] + list(range(22, 32))}
        expenses.update({f"32{c}": "0" for c in "abcdef"})
        expenses["14"] = "10000"
        f = compute_accrual_method(income=income, expenses=expenses, inventory_method="general", tax_year=2024)
        r = one(schedule_f=f)
        self.assertEqual((r["schedule1"]["6"], r["form1040"]["8"], r["form1040"]["11a"], r["form1040"]["15"]),
                         ("40000.00", "40000.00", "90000.00", "75400.00"))
        self.assertEqual(r["trace"]["schedule_f"]["method"], "accrual")

    def test_farm_and_rental_losses_are_signed_and_reduce_agi(self):
        f = cash_farm(expenses={"32a": "100"})
        e = schedule_e_part1([{"name": "B", "rents": "1000", "expenses": {"18": "5000"}, "line22": "3000"}],
                             tax_year=2024)
        r = one(schedule_f=f, schedule_e=e)
        self.assertEqual((r["schedule1"]["6"], r["schedule1"]["5"], r["schedule1"]["10"]),
                         ("-100.00", "-3000.00", "-3100.00"))
        self.assertEqual((r["form1040"]["8"], r["form1040"]["11a"]), ("-3100.00", "46900.00"))
        self.assertTrue(r["trace"]["schedule_f"]["partner_level_loss_review_required"])

    def test_screens_feed_the_same_flow(self):
        f = screen_sf(i1a="1000", i3a="500", i3b="500", e10="200", e24a="300", e24b="50")
        e = screen_se(name="A", rents="12000", e14="2000", e16="1000")
        # Screen cash F: line 9 = 1,000 + 500 = 1,500; line 33 = 200 + 350 = 550; line 34 = 950.
        self.assertEqual(f["lines"]["34"], 950.00)
        r = one(schedule_f=f, schedule_e=e)
        self.assertEqual((r["schedule1"]["5"], r["schedule1"]["6"], r["schedule1"]["10"]),
                         ("9000.00", "950.00", "9950.00"))
        self.assertTrue(r["trace"]["schedule_f"]["reviewed"])
        self.assertTrue(r["trace"]["schedule_e"]["reviewed"])

    def test_wrong_year_results_are_refused(self):
        income = {k: "0" for k in ("1a", "1b", "2", "3a", "3b", "4a", "4b", "5a", "5b", "5c",
                                   "6a", "6b", "6d", "7", "8")}
        expenses = {str(k): "0" for k in list(range(10, 21)) + ["21a", "21b"] + list(range(22, 32))}
        expenses.update({f"32{c}": "0" for c in "abcdef"})
        with self.assertRaisesRegex(FromDataError, "schedule_f must be a 2024 Schedule F result"):
            one(schedule_f=compute_cash_method(income=income, expenses=expenses, tax_year=2025))
        with self.assertRaisesRegex(FromDataError, "schedule_e must be a 2024 Schedule E Part I result"):
            one(schedule_e=schedule_e_part1([{"name": "A", "rents": "1"}], tax_year=2025))
        with self.assertRaisesRegex(FromDataError, "schedule_e must be a 2024 Schedule E Part I result"):
            one(schedule_e=schedule_e_part1([{"name": "A", "rents": "1"}], tax_year=2026))

    def test_unreviewed_and_inconsistent_results_are_refused(self):
        with self.assertRaisesRegex(FromDataError, "schedule_f must be reviewed"):
            one(schedule_f=dict(cash_farm(), reviewed=False))
        with self.assertRaisesRegex(FromDataError, "schedule_e must be reviewed"):
            one(schedule_e=dict(schedule_e_part1([{"name": "A", "rents": "1"}], tax_year=2024), reviewed=False))
        bad = cash_farm()
        bad["lines"]["34"] = 1
        with self.assertRaisesRegex(FromDataError, "line 34 must equal line 9 less line 33"):
            one(schedule_f=bad)
        bad_e = schedule_e_part1([{"name": "A", "rents": "1"}], tax_year=2024)
        bad_e["line26"] = "99.00"
        with self.assertRaisesRegex(FromDataError, "line 26 must equal line 24 less line 25"):
            one(schedule_e=bad_e)

    def test_manual_schedule_1_conflicts_are_refused(self):
        with self.assertRaisesRegex(FromDataError, "line 5 comes from Schedule E"):
            one(schedule_e=schedule_e_part1([{"name": "A", "rents": "1"}], tax_year=2024),
                schedule1={"part1": {"5": "1.00"}})
        with self.assertRaisesRegex(FromDataError, "line 6 comes from Schedule F"):
            one(schedule_f=cash_farm(), schedule1={"part1": {"6": "1.00"}})

    def test_only_schedule_e_and_f_calculators_are_allowed_for_2024(self):
        with self.assertRaisesRegex(FromDataError, "Only schedule_e and schedule_f"):
            one(form461={"schedule1_line_8p": "1.00"})
        with self.assertRaisesRegex(FromDataError, "Only schedule_e and schedule_f"):
            one(calculators={"schedule_e": schedule_e_part1([{"name": "A", "rents": "1"}], tax_year=2024)})
        with self.assertRaisesRegex(FromDataError, "2026 calculator results"):
            one(tax_year=2025, schedule_f=cash_farm(), lines=dict(
                ZERO, **{"1z": "50000", "12e": "15000", "25d": "4000"}))

    def test_baseline_2024_return_without_schedule_fe_is_unchanged(self):
        r = one()
        self.assertEqual((r["form1040"]["11a"], r["form1040"]["15"], r["form1040"]["24"]),
                         ("50000.00", "35400.00", "4019.00"))


if __name__ == "__main__":
    unittest.main()
