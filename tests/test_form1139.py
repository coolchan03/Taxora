"""Form 1139 (Rev. December 2025) Computation of Decrease in Tax (taxora/form1139.py). Synthetic values,
worked by hand from f1139--2025.pdf and i1139--2025.pdf lines 11-28."""
import unittest
from decimal import Decimal as D

from taxora.form1139 import form1139


def year(ended, ti, *, cgni="0", nol_ded="0", pre="0", credit="0", available="0", after_21="0"):
    ti, nol_ded, credit = D(ti), D(nol_ded), D(credit)
    tax = ((ti - nol_ded) * D("0.21")).quantize(D("0.01"))
    before = {"11": ti, "12": 0, "13": ti, "14": nol_ded, "15": ti - nol_ded, "16": tax, "17": 0, "18": 0,
              "19": tax, "20": credit, "21": 0, "22": credit, "23": tax - credit, "24": 0, "25": 0,
              "26": tax - credit}
    return {"year_ended": ended, "begins_after_2020": True, "before": {k: str(v) for k, v in before.items()},
            "after": {"17": "0", "18": "0", "21": after_21, "24": "0", "25": "0"}, "capital_gain_net_income": cgni,
            "pre2018_nol_deduction": pre, "section250_deduction": "0", "line16_other": "0",
            "gbc_available": available}


class Form1139Tests(unittest.TestCase):
    def test_net_capital_loss_three_years(self):
        # 150,000 of 2025 capital loss: 2022 takes 40,000 (its capital gain net income): tax 105,000 -> 96,600;
        # 2023 takes the other 110,000: 63,000 -> 39,900; 2024 nothing. Decrease 8,400 + 23,100 = 31,500.
        r = form1139(capital_loss_carryback="150000", reviewed=True,
                     years=[year("12/31/2022", "500000", cgni="40000"), year("12/31/2023", "300000", cgni="200000"),
                            year("12/31/2024", "100000")])
        self.assertEqual([c["28"] for c in r["columns"]], [D("8400.00"), D("23100.00"), D("0.00")])
        self.assertEqual((r["decrease_in_tax"], r["capital_loss_left"]), (D("31500.00"), D("0.00")))

    def test_farming_nol_80_percent_limit(self):
        # 300,000 farming loss: 2023 takes 80% of 200,000 = 160,000 (tax 42,000 -> 8,400); 2024 already
        # deducts 20,000 of post-2017 NOLs, so 80% of 100,000 leaves 60,000 (16,800 -> 4,200). 80,000 is left.
        r = form1139(nol_carryback="300000", nol_kind="farming", reviewed=True,
                     years=[year("12/31/2023", "200000"), year("12/31/2024", "100000", nol_ded="20000")])
        self.assertEqual([(c["nol_used"], c["after"]["15"], c["28"]) for c in r["columns"]],
                         [(D("160000.00"), D("40000.00"), D("33600.00")),
                          (D("60000.00"), D("20000.00"), D("12600.00"))])
        self.assertEqual(r["nol_left"], D("80000.00"))
        # A non-life insurance company's NOL isn't held to 80%: 2023 takes all 200,000.
        r = form1139(nol_carryback="300000", nol_kind="insurance", reviewed=True, years=[year("12/31/2023", "200000")])
        self.assertEqual(r["columns"][0]["after"]["15"], D("0.00"))

    def test_nol_and_capital_loss_together(self):
        # 50,000 capital loss and a 100,000 farming NOL: 2022 (3rd preceding) takes the capital loss only
        # (21,000 -> 10,500); the NOL starts in 2023 (80% of 100,000: 21,000 -> 4,200) and the last 20,000
        # goes to 2024 (21,000 -> 16,800). Decrease 10,500 + 16,800 + 4,200 = 31,500.
        r = form1139(nol_carryback="100000", nol_kind="farming", capital_loss_carryback="50000", reviewed=True,
                     years=[year("12/31/2022", "100000", cgni="50000"), year("12/31/2023", "100000"),
                            year("12/31/2024", "100000")])
        self.assertEqual([(c["capital_loss_used"], c["nol_used"], c["28"]) for c in r["columns"]],
                         [(D("50000.00"), D("0.00"), D("10500.00")), (D("0.00"), D("80000.00"), D("16800.00")),
                          (D("0.00"), D("20000.00"), D("4200.00"))])

    def test_line16_other_tax_stays(self):
        # Section 1291 deferred tax of 1,000 on line 16 stays in both columns; no loss used, no decrease.
        y = year("12/31/2024", "100000")
        y["before"].update({"16": "22000", "19": "22000", "23": "22000", "26": "22000"})
        y["line16_other"] = "1000"
        r = form1139(capital_loss_carryback="10000", reviewed=True, years=[y])
        self.assertEqual((r["columns"][0]["after"]["16"], r["decrease_in_tax"]), (D("22000.00"), D("0.00")))

    def test_general_business_credit_one_year(self):
        # 2024 tax 210,000; credit limit 210,000 - 25% x 185,000 = 163,750. It used 100,000; a 50,000 credit
        # carried back fits, so line 26 falls from 110,000 to 60,000.
        r = form1139(gbc_carryback="50000", reviewed=True,
                     years=[year("12/31/2024", "1000000", credit="100000", available="100000")])
        c = r["columns"][0]
        self.assertEqual((c["after"]["20"], c["28"], r["gbc_left"]), (D("150000.00"), D("50000.00"), D("0.00")))

    def test_refusals(self):
        for kw in ({"gbc_carryback": "1", "years": [year("12/31/2023", "1"), year("12/31/2024", "1")]},
                   {"nol_carryback": "1", "years": [year("12/31/2024", "1")]},  # no nol_kind
                   {"capital_loss_carryback": "1", "years": [year("12/31/2017", "1")]},
                   {"capital_loss_carryback": "1", "years": [year("6/30/2018", "1")]},  # blended rates
                   {"capital_loss_carryback": "1", "gbc_carryback": "1",
                    "years": [year("12/31/2023", "1"), year("12/31/2024", "1")]}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                form1139(reviewed=True, **kw)
        low = year("12/31/2024", "1000000", credit="100000", available="150000")  # 150,000 fits the limit
        with self.assertRaises(ValueError):
            form1139(gbc_carryback="1", years=[low], reviewed=True)
        bad = year("12/31/2024", "1000")
        bad["before"]["26"] = "1"
        with self.assertRaises(ValueError):
            form1139(capital_loss_carryback="1", years=[bad], reviewed=True)


if __name__ == "__main__":
    unittest.main()
