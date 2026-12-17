"""2025 Schedule D Tax Worksheet, hand-checked line by line.

Source: 2025 Instructions for Schedule D (Form 1040), pages 15-16 (i1040sd--2025.pdf,
sha256 650643a6...). Tax on lines 44 and 46 is the 2025 Tax Computation Worksheet
(i1040gi--2025.pdf): single 24% bracket minus $7,153.00, 35% minus $30,452.75, 37% minus $42,979.75.
"""
import unittest

from taxora.individual_payroll import WorkpaperError, cents
from taxora.individual_regular_tax import ordinary_tax, preferential_tax
from taxora.schedule_d_tax_worksheet import schedule_d_tax


def ws(t, q, d15, d16, d18, d19, s="single", **kw):
    return schedule_d_tax(cents(t), cents(q), cents(d15), cents(d16), cents(d18), cents(d19), s,
                          **{k: cents(v) for k, v in kw.items()})


class Worksheet(unittest.TestCase):
    def test_24_percent_bracket(self):
        # 1 150,000; 6 5,000; 9 40,000; 10 45,000; 11 18,000; 13 27,000; 14 123,000; 16 48,350;
        # 17 48,350; 18 105,000; 20 123,000; 21 123,000; 22 0; 23 27,000; 30 27,000; 31 4,050.00;
        # 32 = 23, so 33 0; 35 8,000; 38 18,000; 39 0; 41 150,000; 42 0.
        # 44 tax on 123,000 = 29,520 - 7,153 = 22,367.00; 45 26,417.00; 46 36,000 - 7,153 = 28,847.00.
        tax, w = ws("150000", "5000", "40000", "40000", "10000", "8000")
        l = w["line_candidates"]
        self.assertEqual((l["13"], l["14"], l["21"], l["30"], l["31"]),
                         ("27000.00", "123000.00", "123000.00", "27000.00", "4050.00"))
        self.assertEqual((l["44"], l["45"], l["46"]), ("22367.00", "26417.00", "28847.00"))
        self.assertEqual(tax, cents("26417"))
        self.assertEqual((l["33"], l["42"]), ("0.00", "0.00"))

    def test_every_rate_used(self):
        # 1 700,000; 9 200,000; 10 200,000; 11 80,000; 13 120,000; 14 580,000; 18 500,000;
        # 20 197,300; 21 500,000; 22 0; 27 533,400; 29 33,400; 30 33,400 (15% 5,010.00);
        # 33 86,600 (20% 17,320.00); 35 30,000; 38 0; 39 30,000 (25% 7,500.00);
        # 41 650,000; 42 50,000 (28% 14,000.00); 44 tax on 500,000 = 175,000 - 30,452.75 = 144,547.25;
        # 45 188,377.25; 46 tax on 700,000 = 259,000 - 42,979.75 = 216,020.25.
        tax, w = ws("700000", "0", "200000", "200000", "50000", "30000")
        l = w["line_candidates"]
        self.assertEqual((l["31"], l["34"], l["40"], l["43"]), ("5010.00", "17320.00", "7500.00", "14000.00"))
        self.assertEqual((l["44"], l["45"], l["46"], l["47"]),
                         ("144547.25", "188377.25", "216020.25", "188377.25"))
        self.assertEqual(w["rate_buckets"]["twenty_eight"], "50000.00")
        self.assertEqual(tax, cents("188377.25"))

    def test_all_at_zero_rate_skips_23_to_43(self):
        # MFJ taxable 60,000 with 20,000 of 28% gain: 1 = 16 = 60,000, so lines 23-43 are skipped.
        # 13 = 20,000 - 20,000 = 0; 14 60,000; 17 60,000; 22 0; 21 = max(40,000, 60,000) = 60,000.
        # 44 = Tax Table on 60,000 MFJ; 45 = 44; 47 = 45.
        tax, w = ws("60000", "0", "20000", "20000", "20000", "0", "mfj")
        self.assertEqual(w["skipped_lines"], [str(k) for k in range(23, 44)])
        self.assertEqual(w["line_candidates"]["45"], w["line_candidates"]["44"])
        self.assertEqual(tax, cents(w["line_candidates"]["46"]))

    def test_unrecaptured_1250_gain_taxed_at_ordinary_rate_below_25(self):
        # 1 90,000; 6 2,000; 9 30,000; 10 32,000; 11 5,000; 13 27,000; 14 63,000; 18 58,000;
        # 21 63,000; 30 27,000 (15% 4,050.00); 33 0; 35 5,000; 36 95,000; 38 5,000; 39 0.
        # The 5,000 of line 19 gain is taxed in line 44 at 22%, not 15%, so the tax is the
        # QDCGT result plus 7% of 5,000 = 350.00.
        tax, w = ws("90000", "2000", "30000", "30000", "0", "5000")
        l = w["line_candidates"]
        self.assertEqual((l["21"], l["30"], l["38"], l["39"]), ("63000.00", "27000.00", "5000.00", "0.00"))
        self.assertEqual(tax, cents("4050") + ordinary_tax(cents("63000"), "single")[0])
        other, _ = preferential_tax(cents("90000"), cents("2000"), cents("30000"), "single")
        self.assertEqual(tax - other, cents("350"))

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):
            ws("90000", "2000", "30000", "30000", "0", "0")          # QDCGT applies instead
        with self.assertRaises(WorkpaperError):
            ws("0", "0", "30000", "30000", "1000", "0")              # line 15 zero
        with self.assertRaises(WorkpaperError):
            ws("90000", "0", "-5000", "30000", "1000", "0")          # line 15 a loss, no dividends
        with self.assertRaises(WorkpaperError):
            ws("90000", "0", "30000", "30000", "20000", "20000")     # 18 + 19 more than 16
        with self.assertRaises(WorkpaperError):
            schedule_d_tax(1, 0, 1, 1, 1, 0, "single", form_2555=True)

    def test_form_4952_election_only(self):
        # Form 4952 line 4g 3,000 and 4e 5,000 with no Schedule D: 5 = 0, 6 = qualified dividends
        # 4,000, 8 = 3,000, 9 = 0, 10 = 4,000; at 50,000 single the 4,000 is taxed at 15%.
        tax, w = ws("50000", "4000", "0", "0", "0", "0", f4952_4g="3000", f4952_4e="5000")
        l = w["line_candidates"]
        self.assertEqual((l["5"], l["6"], l["8"], l["10"]), ("0.00", "4000.00", "3000.00", "4000.00"))
        other, _ = preferential_tax(cents("50000"), cents("4000"), 0, "single")
        self.assertEqual(tax, other)


if __name__ == "__main__":
    unittest.main()
