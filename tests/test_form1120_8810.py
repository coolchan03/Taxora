"""Form 8810 (2025) Part II for Form 1120 corporations (taxora/form1120_8810.py), hand-worked from the
i8810--2025 Computation for Line 7 (lines A-Q) and Worksheet 6."""
import unittest
from decimal import Decimal as D

from taxora.form1120_8810 import form8810


def row(activity, line, current="0", prior="0"):
    return {"activity": activity, "form3800_line": line, "current": current, "prior": prior}


class Form8810Tests(unittest.TestCase):
    def test_personal_service_part1(self):
        # A 21,000; B 100,000; C 40,000; D 60,000; E 12,600; F 8,400 = line 7. Line 6 10,000 -> 8 = 1,600.
        r = form8810(corporation_type="personal_service", schedule_j_line2="21000", taxable_income="100000",
                     line1d="40000", credits=[row("Rental", "2", current="10000")], reviewed=True)
        self.assertEqual((r["computation"]["F"], r["7"], r["8"], r["9"]),
                         (D("8400.00"), D("8400.00"), D("1600.00"), D("8400.00")))
        self.assertEqual((r["form3800"]["2"], r["form3800"]["3"]), (D("10000.00"), D("8400.00")))

    def test_closely_held_parts_1_and_2_with_worksheet_6(self):
        # F = 21,000 - 21% x 70,000 = 6,300. G 14,700; K = 50,000 + 30,000; L 20,000; M 4,200; N 10,500;
        # O 2,000; P 8,500; Q 14,800. Line 6 20,000 -> line 8 5,200, split 60/40: 3,120 and 2,080.
        r = form8810(corporation_type="closely_held", schedule_j_line2="21000", taxable_income="100000",
                     line1d="30000", net_active_income="50000", nonpassive_credits="2000", reviewed=True,
                     credits=[row("Warehouse", "2", current="12000"), row("Solar", "32", prior="8000")])
        c = r["computation"]
        self.assertEqual([c[k] for k in "EFGKLMNPQ"],
                         [D(x) for x in ("14700.00", "6300.00", "14700.00", "80000.00", "20000.00", "4200.00",
                                         "10500.00", "8500.00", "14800.00")])
        self.assertEqual((r["7"], r["8"], r["9"]), (D("14800.00"), D("5200.00"), D("14800.00")))
        self.assertEqual([(w["c"], w["d"]) for w in r["worksheet6"]],
                         [(D("3120.00"), D("8880.00")), (D("2080.00"), D("5920.00"))])
        self.assertEqual({k: r["form3800"][k] for k in ("2", "3", "32", "33")},
                         {"2": D("12000.00"), "3": D("8880.00"), "32": D("0.00"), "33": D("5920.00")})

    def test_closely_held_passive_loss_against_active_income(self):
        # Line 1d -30,000 is less than line 2 50,000, so Part II: G = A 21,000; J -30,000; K 20,000;
        # L 80,000; M 16,800; N 4,200 = line 7.
        r = form8810(corporation_type="closely_held", schedule_j_line2="21000", taxable_income="100000",
                     line1d="-30000", net_active_income="50000", credits=[row("A", "2", current="5000")],
                     reviewed=True)
        self.assertEqual((r["computation"]["F"], r["7"], r["8"]), (D("0.00"), D("4200.00"), D("800.00")))

    def test_line_7_zero_cases(self):
        for kw in ({"corporation_type": "personal_service", "line1d": "0"},
                   {"corporation_type": "personal_service", "line1d": "10000", "disposition_loss": "10000"},
                   {"corporation_type": "closely_held", "line1d": "-50000", "net_active_income": "50000"},
                   {"corporation_type": "closely_held", "line1d": "10000", "net_active_income": "5000",
                    "disposition_loss": "15000"}):
            with self.subTest(kw=kw):
                r = form8810(schedule_j_line2="21000", taxable_income="100000", reviewed=True,
                             credits=[row("A", "2", current="5000")], **kw)
                self.assertEqual((r["7"], r["8"], r["9"], r["computation"]), (D("0.00"), D("5000.00"), D("0.00"), None))

    def test_refusals(self):
        for kw in ({"corporation_type": "personal_service", "net_active_income": "1"},
                   {"corporation_type": "s_corporation"},
                   {"corporation_type": "closely_held", "credits": [row("A", "1", current="1")]}):
            args = {"schedule_j_line2": "0", "taxable_income": "0", "line1d": "0", "reviewed": True,
                    "credits": [row("A", "2", current="1")]}
            args.update(kw)
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                form8810(**args)


if __name__ == "__main__":
    unittest.main()


class Worksheet6RoundingTests(unittest.TestCase):
    def test_no_negative_allowed_credit_and_rows_kept_apart(self):
        # Line 7 = 21% x 10 = 2.10; line 6 = 3.10; line 8 = 1.00 split 0.32 / 0.32 / 0.35 = 0.99, and the
        # 0.01 remainder goes to the largest credit (1.10), not the 0 row.
        r = form8810(corporation_type="personal_service", schedule_j_line2="2.10", taxable_income="10",
                     line1d="10", reviewed=True,
                     credits=[row("A", "2", current="1.00"), row("B", "2", current="1.00"),
                              row("A", "2", current="1.10"), row("C", "32")])
        self.assertEqual([w["c"] for w in r["worksheet6"]], [D("0.32"), D("0.32"), D("0.36"), D("0.00")])
        self.assertTrue(all(w["d"] >= 0 for w in r["worksheet6"]))
        self.assertEqual((r["form3800"]["3"], r["form3800"]["33"]), (r["9"], D("0.00")))
        # Two rows of activity A stay separate in the carryforward list.
        self.assertEqual([(u["activity"], u["unallowed"]) for u in r["unallowed_to_2026"]],
                         [("A", D("0.32")), ("B", D("0.32")), ("A", D("0.36"))])
