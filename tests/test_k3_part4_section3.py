"""K-3 Part IV Section 3 lines 13-16 (taxora/k3_part4_section3.py). Synthetic values, hand-checked against
f1065sk3--2025.pdf page 10 (column layout) and the 2025 i1065s23 Section 3 text (lines 13-16)."""
import unittest
from decimal import Decimal as D

from taxora.k3_part4_section3 import part4_section3

Z3 = {"a": "0", "b": "0", "c": "0"}
ZSIC = {"sic": "", "a": "0", "b": "0", "c": "0"}


def base(**overrides):
    values = {
        "13A": dict(Z3), "13B": dict(Z3), "13C": {"c": "0"},
        "14A": dict(Z3), "14B": dict(Z3), "14C": dict(Z3), "14D": dict(Z3), "14E": dict(Z3),
        "15A": dict(ZSIC), "15B": dict(ZSIC), "15C": dict(ZSIC),
        "16A": {"sic": "", "amount": "0"}, "16B": {"sic": "", "amount": "0"}, "16C": {"sic": "", "amount": "0"},
    }
    values.update(overrides)
    return values


def hand_case(**overrides):
    values = base(**{
        "13A": {"a": "100.00", "b": "40.00", "c": "200.00"},
        "13B": {"a": "0", "b": "10.00", "c": "30.00"},
        "13C": {"c": "70.00"},
        "14A": {"a": "5000.00", "b": "1000.00", "c": "6000.00"},
        "14B": {"a": "-200.00", "b": "0", "c": "-200.00"},
        "14C": {"a": "500.00", "b": "0", "c": "500.00"},
        "14D": {"a": "100.00", "b": "0", "c": "100.00"},
        "14E": {"a": "300.00", "b": "0", "c": "300.00"},
        "15A": {"sic": "737", "a": "2000.00", "b": "500.00", "c": "3000.00"},
        "15B": dict(ZSIC), "15C": dict(ZSIC),
        "16A": {"sic": "737", "amount": "400.00"},
        "16B": {"sic": "", "amount": "0"}, "16C": {"sic": "", "amount": "0"},
    })
    values.update(overrides)
    return values


class Part4Section3Tests(unittest.TestCase):
    def test_hand_case_14f_per_column(self):
        # (a): (5,000 - 200) - (500 + 100 + 300) = 3,900.
        # (b): (1,000 + 0) - 0 = 1,000.
        # (c): (6,000 - 200) - (500 + 100 + 300) = 4,900.
        r = part4_section3(lines=hand_case(), reviewed=True)
        self.assertEqual(r["14F"]["a"], D("3900.00"))
        self.assertEqual(r["14F"]["b"], D("1000.00"))
        self.assertEqual(r["14F"]["c"], D("4900.00"))

    def test_line_13_and_16_are_entries_not_formulas(self):
        r = part4_section3(lines=hand_case(), reviewed=True)
        self.assertEqual(r["13A"], {"a": D("100.00"), "b": D("40.00"), "c": D("200.00")})
        self.assertEqual(r["13C"], {"c": D("70.00")})
        # (c) total is not forced to equal (a) + (b): 13B's (c) of 30.00 is kept as entered.
        self.assertEqual(r["13B"]["c"], D("30.00"))
        self.assertEqual(r["16A"], {"sic": "737", "amount": D("400.00")})

    def test_line_15_keeps_columns_and_sic(self):
        r = part4_section3(lines=hand_case(), reviewed=True)
        self.assertEqual(r["15A"], {"sic": "737", "a": D("2000.00"), "b": D("500.00"), "c": D("3000.00")})
        self.assertEqual(r["15B"]["sic"], "")

    def test_negative_asset_adjustment_is_allowed_but_base_cannot_go_below_zero(self):
        ok = part4_section3(lines=hand_case(), reviewed=True)
        self.assertEqual(ok["14B"]["a"], D("-200.00"))
        bad = hand_case(**{"14C": {"a": "6000.00", "b": "0", "c": "6000.00"}})
        with self.assertRaisesRegex(ValueError, "14F \\(a\\) is below zero"):
            part4_section3(lines=bad, reviewed=True)

    def test_zero_entries_all_round_trip(self):
        r = part4_section3(lines=base(), reviewed=True)
        self.assertTrue(all(v == D("0.00") for c in ("a", "b", "c") for v in [r["14F"][c]]))

    def test_13c_refuses_columns_a_and_b(self):
        with self.assertRaisesRegex(ValueError, "enter columns \\(c\\)"):
            part4_section3(lines=hand_case(**{"13C": {"a": "1.00", "b": "0", "c": "1.00"}}), reviewed=True)

    def test_refuses_unreviewed(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            part4_section3(lines=base(), reviewed=False)

    def test_refuses_missing_line(self):
        partial = base()
        del partial["14E"]
        with self.assertRaisesRegex(ValueError, "missing lines 14E"):
            part4_section3(lines=partial, reviewed=True)

    def test_refuses_line_outside_13_to_16(self):
        with self.assertRaisesRegex(ValueError, "no line 17"):
            part4_section3(lines=base(**{"17": "0"}), reviewed=True)

    def test_refuses_negative_interest_and_rd(self):
        with self.assertRaisesRegex(ValueError, "13A \\(a\\) can't be negative"):
            part4_section3(lines=hand_case(**{"13A": {"a": "-1.00", "b": "0", "c": "0"}}), reviewed=True)
        with self.assertRaisesRegex(ValueError, "16A can't be negative"):
            part4_section3(lines=hand_case(**{"16A": {"sic": "737", "amount": "-1.00"}}), reviewed=True)

    def test_refuses_blank_entry(self):
        with self.assertRaisesRegex(ValueError, "Missing K-3 Part IV Section 3 entry: line 14C"):
            part4_section3(lines=hand_case(**{"14C": {"a": None, "b": "0", "c": "0"}}), reviewed=True)

    def test_sic_must_be_three_digits_when_amount_present(self):
        with self.assertRaisesRegex(ValueError, "three digits"):
            part4_section3(lines=hand_case(**{"15A": {"sic": "7377", "a": "1", "b": "0", "c": "1"}}),
                           reviewed=True)
        with self.assertRaisesRegex(ValueError, "needs a three-digit SIC code"):
            part4_section3(lines=hand_case(**{"16A": {"sic": "", "amount": "10.00"}}), reviewed=True)

    def test_unused_sic_row_with_zeros_is_accepted(self):
        r = part4_section3(lines=base(**{"16B": {"sic": "", "amount": "0"}}), reviewed=True)
        self.assertEqual(r["16B"], {"sic": "", "amount": D("0.00")})

    def test_refuses_14_without_all_three_columns(self):
        with self.assertRaisesRegex(ValueError, "enter columns \\(a\\), \\(b\\), \\(c\\)"):
            part4_section3(lines=hand_case(**{"14A": {"a": "1", "b": "0"}}), reviewed=True)


if __name__ == "__main__":
    unittest.main()
