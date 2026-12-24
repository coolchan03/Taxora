"""Partnership QBAI (Treas. Reg. 1.250(b)-2(g)(8) Examples 1-3, $x read as dollars)."""
import unittest
from decimal import Decimal

from taxora.individual_payroll import WorkpaperError
from taxora.partnership_qbai import partner_qbai


def full(avg):
    return [{"basis": avg, "short_days": None}] * 4


def asset(name, avg, dep, cap, pdep, pcap, ddep, dcap, s743=None):
    return {"property": name, "quarters": full(avg), "depreciation": dep, "capitalized_in_income": cap,
            "partner": {"depreciation": pdep, "capitalized_in_income": pcap, "dei_depreciation": ddep,
                        "dei_capitalized": dcap, "section_743b": s743}}


EX1 = [asset("A", "100.00", "10.00", "0.00", "8.00", "0.00", "8.00", "0.00"),
       asset("B", "500.00", "5.00", "0.00", "1.00", "0.00", "1.00", "0.00")]


class Examples(unittest.TestCase):
    def test_example_1_sole_use(self):
        r = partner_qbai(EX1)
        self.assertEqual(r["total"], Decimal("180.00"))
        self.assertEqual([x["use"] for x in r["assets"]], ["sole", "sole"])

    def test_example_2_dual_use(self):
        # Asset D: all capitalized; PRS totals 40 in income (10 A + 30 B), DC 20 of which 5 in DEI.
        # Asset E: 20 deducted, 30 capitalized in income; DC 10 deducted (8 DEI) and 15 capitalized (12 DEI).
        r = partner_qbai([asset("C", "100.00", "10.00", "0.00", "5.00", "0.00", "3.00", "0.00"),
                          asset("D", "500.00", "0.00", "40.00", "0.00", "20.00", "0.00", "5.00"),
                          asset("E", "600.00", "20.00", "30.00", "10.00", "15.00", "8.00", "12.00")])
        self.assertEqual([x["partner_adjusted_basis"] for x in r["assets"]], [30, 62.5, 240])
        self.assertEqual(r["total"], Decimal("332.50"))
        self.assertEqual(r["review"], [])

    def test_example_3_section_743b(self):
        ex3 = [dict(EX1[0], partner=dict(EX1[0]["partner"], section_743b=full("40.00"))),
               dict(EX1[1], partner=dict(EX1[1]["partner"], section_743b=full("-20.00")))]
        self.assertEqual(partner_qbai(ex3)["total"], Decimal("200.00"))

    def test_short_year_and_rounding(self):
        # Two full quarters (400 and 200) and a 30-day short quarter (365): 150 + 30 = 180.
        a = asset("S", "0.00", "9.00", "0.00", "3.00", "0.00", "3.00", "0.00")
        a["quarters"] = [{"basis": "400.00", "short_days": None}, {"basis": "200.00", "short_days": None},
                         {"basis": "365.00", "short_days": 30}]
        r = partner_qbai([a])
        self.assertEqual(r["total"], Decimal("60.00"))          # one third of 180
        a["quarters"][2]["basis"] = "100.00"                     # 150 + 8.219... gives a rounded total
        self.assertEqual(partner_qbai([a])["total"], Decimal("52.74"))
        self.assertTrue(partner_qbai([a])["review"])

    def test_refusals(self):
        for bad in ([], [dict(EX1[0], depreciation="0.00", capitalized_in_income="0.00")],
                    [dict(EX1[0], partner=dict(EX1[0]["partner"], dei_depreciation="9.00"))],
                    [EX1[0], EX1[0]], [dict(EX1[0], quarters=full("100.00") + full("1.00"))]):
            with self.assertRaises(WorkpaperError):
                partner_qbai(bad)


if __name__ == "__main__":
    unittest.main()
