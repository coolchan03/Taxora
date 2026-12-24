"""K-3 Part IV partner's share, Sections 1-3 (taxora/k3_part4_partner_share.py). Synthetic values, hand-checked
against f1065sk3--2025.pdf page 10 and the 2025 i1065s23 Part IV text (partner's share, lines 1-16)."""
import unittest
from decimal import Decimal as D

from taxora.k3_part4_partner_share import part4_partner_share
from taxora.k3_part4_section1 import LINES as S1, part4_section1
from taxora.k3_part4_section2 import part4_section2
from taxora.k3_part4_section3 import part4_section3

ONE_QUARTER = {"numerator": 1, "denominator": 4}
ONE_HALF = {"numerator": 1, "denominator": 2}
ONE_THIRD = {"numerator": 1, "denominator": 3}
TEN_PERCENT = {"numerator": 1, "denominator": 10}
TWENTY_PERCENT = {"numerator": 1, "denominator": 5}


def sec1(**overrides):
    values = {line: "0" for line in S1}
    values.update(overrides)
    return part4_section1(lines=values, reviewed=True)


def sec2(**overrides):
    rows = {
        "9": {"a": "0", "b": "0", "c": "0"},
        "10": {"a": "0", "b": "0", "c": "0"},
        "11": {"a": "0", "b": "0", "c": "0"},
        "12": {"d": "0"},
    }
    rows.update(overrides)
    return part4_section2(lines=rows, reviewed=True)


def sec3(**overrides):
    zero3 = {"a": "0", "b": "0", "c": "0"}
    lines = {
        "13A": dict(zero3), "13B": dict(zero3), "13C": {"c": "0"},
        "14A": dict(zero3), "14B": dict(zero3), "14C": dict(zero3), "14D": dict(zero3), "14E": dict(zero3),
        "15A": {"sic": "", "a": "0", "b": "0", "c": "0"},
        "15B": {"sic": "", "a": "0", "b": "0", "c": "0"},
        "15C": {"sic": "", "a": "0", "b": "0", "c": "0"},
        "16A": {"sic": "", "amount": "0"},
        "16B": {"sic": "", "amount": "0"},
        "16C": {"sic": "", "amount": "0"},
    }
    lines.update(overrides)
    return part4_section3(lines=lines, reviewed=True)


def share(s1=None, s2=None, s3=None, f=ONE_QUARTER, qbai="0", kind="domestic_corporation"):
    return part4_partner_share(
        partner_kind=kind, share=f,
        section1=s1 if s1 is not None else sec1(),
        section2=s2 if s2 is not None else sec2(),
        section3=s3 if s3 is not None else sec3(),
        partner_qbai_specific=qbai, reviewed=True,
    )


class Part4PartnerShareTests(unittest.TestCase):
    def test_quarter_share_section1_hand_case(self):
        # Partnership: line 1 -400.00; 2a 10,000; 2b 4,000; 2c 3,000; 4 100; line 8 partnership basis 4,000.
        # Quarter share: -100.00, 2,500.00, 1,000.00, 750.00, 25.00; line 8 = 1,000.00 + partner basis 200.00.
        s1 = sec1(**{"1": "-400.00", "2a": "10000.00", "2b": "4000.00", "2c": "3000.00", "4": "100.00",
                     "8": "4000.00"})
        r = share(s1=s1, qbai="200.00")
        self.assertEqual(r["1"], D("-100.00"))
        self.assertEqual(r["2a"], D("2500.00"))
        self.assertEqual(r["2b"], D("1000.00"))
        self.assertEqual(r["2c"], D("750.00"))
        self.assertEqual(r["4"], D("25.00"))
        self.assertEqual(r["8"], D("1200.00"))

    def test_line8_needs_partner_specific_basis(self):
        with self.assertRaises(ValueError):
            share(qbai=None)

    def test_line8_partner_basis_can_not_be_negative(self):
        with self.assertRaises(ValueError):
            share(qbai="-1.00")

    def test_non_exact_cent_share_is_refused(self):
        # One third of 100.00 is 33.333... so no rounding rule is applied.
        s1 = sec1(**{"2a": "100.00"})
        with self.assertRaises(ValueError):
            share(s1=s1, f=ONE_THIRD)

    def test_exact_third_share_is_accepted(self):
        s1 = sec1(**{"2a": "300.00"})
        self.assertEqual(share(s1=s1, f=ONE_THIRD)["2a"], D("100.00"))

    def test_section2_column_d_is_sum_of_partner_columns(self):
        # Partnership line 9: a 1,000, b 200, c 300 (d 1,500). Half share: 500, 100, 150, d 750.
        s2 = sec2(**{"9": {"a": "1000", "b": "200", "c": "300"}})
        r = share(s2=s2, f=ONE_HALF)
        self.assertEqual(r["9"], {"a": D("500.00"), "b": D("100.00"), "c": D("150.00"), "d": D("750.00")})

    def test_section2_line12_is_column_d_only(self):
        s2 = sec2(**{"12": {"d": "800.00"}})
        self.assertEqual(share(s2=s2, f=ONE_HALF)["12"], {"d": D("400.00")})

    def test_section3_interest_and_line13c(self):
        # 13A: a 500, b 100, c 600 -> half 250, 50, 300. 13C: c 1,000 -> 500.
        s3 = sec3(**{"13A": {"a": "500", "b": "100", "c": "600"}, "13C": {"c": "1000"}})
        r = share(s3=s3, f=ONE_HALF)
        self.assertEqual(r["13A"], {"a": D("250.00"), "b": D("50.00"), "c": D("300.00")})
        self.assertEqual(r["13C"], {"c": D("500.00")})

    def test_section3_line14_copied_for_ten_percent_partner(self):
        # A partner of 10% or more takes the partnership's inside basis as stated (not multiplied).
        s3 = sec3(**{"14A": {"a": "900", "b": "100", "c": "1000"},
                     "14C": {"a": "100", "b": "0", "c": "0"},
                     "14E": {"a": "0", "b": "0", "c": "200"}})
        r = share(s3=s3, f=TEN_PERCENT)
        self.assertEqual(r["14A"], {"a": D("900.00"), "b": D("100.00"), "c": D("1000.00")})
        self.assertEqual(r["14C"], {"a": D("100.00"), "b": D("0.00"), "c": D("0.00")})
        # 14F = (14A + 14B) - (14C + 14D + 14E) per column: a 800, b 100, c 800.
        self.assertEqual(r["14F"], {"a": D("800.00"), "b": D("100.00"), "c": D("800.00")})

    def test_section3_line14_refused_below_ten_percent(self):
        with self.assertRaises(ValueError):
            share(s3=sec3(), f={"numerator": 1, "denominator": 20})

    def test_section3_line15_and_16_pro_rata_and_sic_kept(self):
        s3 = sec3(**{"15A": {"sic": "541", "a": "1000", "b": "200", "c": "1200"},
                     "16A": {"sic": "541", "amount": "400"}})
        r = share(s3=s3, f=ONE_HALF)
        self.assertEqual(r["15A"], {"sic": "541", "a": D("500.00"), "b": D("100.00"), "c": D("600.00")})
        self.assertEqual(r["16A"], {"sic": "541", "amount": D("200.00")})

    def test_domestic_corporation_only(self):
        with self.assertRaises(ValueError):
            share(kind="partnership")
        with self.assertRaises(ValueError):
            share(kind="s_corporation")

    def test_bad_share_refused(self):
        for bad in ({"numerator": 0, "denominator": 4}, {"numerator": 5, "denominator": 4},
                    {"numerator": 1, "denominator": 0}, {"numerator": 1.0, "denominator": 4}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                share(f=bad)

    def test_unreviewed_refused(self):
        with self.assertRaises(ValueError):
            part4_partner_share(partner_kind="domestic_corporation", share=ONE_HALF, section1=sec1(),
                                section2=sec2(), section3=sec3(), partner_qbai_specific="0", reviewed=False)

    def test_missing_section_refused(self):
        with self.assertRaises(ValueError):
            part4_partner_share(partner_kind="domestic_corporation", share=ONE_HALF, section1={"1": D("0")},
                                section2=sec2(), section3=sec3(), partner_qbai_specific="0", reviewed=True)


if __name__ == "__main__":
    unittest.main()
