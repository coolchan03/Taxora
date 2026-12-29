"""New Jersey 2025 partnership returns and missing schedules: NJ-1065, NJK-1, NJ-CBT-1065, NJ-BUS-1, NJ-BUS-2, NJ-COJ, NJ-DOP, NJ-HCC, NJ-2210.

Every figure is worked by hand from the pinned official 2025 forms and instructions (nj.gov):
NJ-1065 instructions pages 7-16, Schedule NJK-1, NJ-CBT-1065, 2025 Schedule NJ-BUS-1/BUS-2/NJ-COJ/NJ-DOP and the
NJ-1040 booklet pages 12-41 (Worksheet L and NJ-2210 instructions).
"""
import io
import json
import os
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states, release_scope
from taxora import state_nj_1065 as p1065
from taxora import state_nj_schedules as sch
from taxora.reference_files import reference_path

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
REF = reference_path("state-local", "US-NJ", "2025")

INCOME = {"1": "200000", "4": "30000", "5": "10000"}
PARTNERS = [{"code": "RI", "profit_share": "50", "loss_share": "50", "guaranteed_payments": "15000"},
            {"code": "NR", "profit_share": "30", "loss_share": "30", "guaranteed_payments": "9000", "pension": "2000", "k401": "1000"},
            {"code": "FC", "profit_share": "20", "loss_share": "20", "guaranteed_payments": "6000"}]
BASE_1065 = dict(income=INCOME, additions={"13a": "3000"}, subtractions={"15b": "2000", "15d": "5000"},
                 receipts={"1": "100000", "2": "50000", "7": "300000"}, partners=PARTNERS, reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                p1065.compute_nj_1065(**BASE_1065)
            with self.assertRaisesRegex(ValueError, "not active"):
                sch.compute_nj_bus1(reviewed=True)
            with self.assertRaisesRegex(ValueError, "not active"):
                sch.compute_nj_2210(filing_status="single", reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NewJerseySourcesTests(unittest.TestCase):
    def test_new_pins_are_official_2025_editions(self):
        pins = {row["file"]: row for row in json.loads((ROOT / "data" / "nj-2025-sources-sha256.json").read_text())["files"]}
        for name in ("nj1065-2025.pdf", "nj1065i-2025.pdf", "njk1-2025.pdf", "cbt1065-2025.pdf", "cbt1065i-2025.pdf",
                     "schedule-a-2025.pdf", "resbus1-2025.pdf", "resbus2-2025.pdf", "schedulenjcoj-2025.pdf",
                     "schedulenjdop-wcc-2025.pdf", "schedule-njhcc-2025.pdf", "2210-2025.pdf"):
            self.assertIn(name, pins)
            self.assertTrue(pins[name]["url"].startswith("https://www.nj.gov/treasury/taxation/pdf/"), name)
            self.assertEqual(pins[name]["bytes"], len((REF / name).read_bytes()) if (REF / name).exists() else pins[name]["bytes"])

    def test_maps_cover_the_new_forms(self):
        pins = {row["sha256"] for row in json.loads((ROOT / "data" / "nj-2025-sources-sha256.json").read_text())["files"]}
        expected = {"NJ-1065": 54, "NJ-NJK1": 15, "NJ-CBT1065": 14, "NJ-BUS1": 24, "NJ-BUS2": 16, "NJ-COJ": 16,
                    "NJ-DOP": 9, "NJ-2210": 57}
        for key, count in expected.items():
            data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
            self.assertIn(data["sha256"], pins, key)
            self.assertEqual(len(data["lines"]), count, key)
            self.assertEqual(len({json.dumps(box) for box in data["lines"].values()}), count, key)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NewJersey1065Tests(unittest.TestCase):
    def test_hand_worked_return_partners_and_filing_fee(self):
        # 200,000 + 30,000 + 10,000 = 240,000; + 3,000 additions = 243,000; - (30,000 + 2,000 + 5,000) = 206,000.
        # NJ-NR-A: 150,000 / 300,000 = 0.500000; 19b = 103,000; 22a = 206,000, 22b = 103,000.
        # 23a = 30,000; pension 2,000; 23c = 28,000; 23cB = 14,000.
        # Partners: RI 50% (net guaranteed 15,000); NR 30% (1a 61,800, net guaranteed 7,000, 401(k) 1,000);
        # FC 20% (1a 41,200, net guaranteed 6,000).
        # NR: 4b = 30,900 + 3,500 - 500 = 33,900; x 6.37% = 2,159.43 -> 2,159. FC: 4b = 23,600; x 9% = 2,124.
        # Filing fee: 3 owners; RI 150 + 2 nonresident without nexus x 150 x 0.500000 = 150 -> 300; installment 150;
        # 300 + 150 - 0 = 450 balance due.
        r = p1065.compute_nj_1065(**BASE_1065)
        self.assertEqual([r[k] for k in ("12", "13d", "14", "15a", "15g", "16", "19a", "19b", "22a", "22b", "23a", "23b", "23c", "23cb")],
                         [D(240000), D(3000), D(243000), D(30000), D(37000), D(206000), D(206000), D(103000), D(206000), D(103000),
                          D(30000), D(2000), D(28000), D(14000)])
        self.assertEqual(r["19b_factor"], D("0.500000"))
        self.assertEqual((r["25"], r["26"]), (2159, 2124))
        ri, nr, fc = r["partners"]
        self.assertEqual([ri[k] for k in ("1a", "1b", "2a", "2b", "4a", "4b", "h", "i", "j")],
                         [D(103000), D(51500), D(15000), D(7500), D(118000), D(59000), D(0), D(0), D(0)])
        self.assertEqual([nr[k] for k in ("1a", "1b", "2a", "2b", "3a", "3b", "4a", "4b", "5a", "c", "d", "g", "h", "i", "j", "pt1", "pt2", "pt4")],
                         [D(61800), D(30900), D(7000), D(3500), D(1000), D(500), D(67800), D(33900), D(2000),
                          D(67800), D(33900), D(2000), D(33900), D(2159), D(0), D(2159), D(0), D(0)])
        self.assertEqual([fc[k] for k in ("1a", "4a", "4b", "h", "i", "j")], [D(41200), D(47200), D(23600), D(23600), D(0), D(2124)])
        self.assertEqual([r[k] for k in ("fee1a", "fee1b", "fee1c", "fee1d", "fee2", "fee3", "fee4", "fee5", "fee6", "fee7")],
                         [150, 0, 150, 300, 150, 0, 0, 0, 450, 0])

    def test_final_return_and_exempt_nonresident_tax(self):
        r = p1065.compute_nj_1065(**{**BASE_1065, "final_return": True})
        self.assertEqual((r["fee2"], r["fee6"]), (0, 300))
        r = p1065.compute_nj_1065(**{**BASE_1065, "qualified_investment_partnership": True})
        self.assertEqual((r["25"], r["26"], r["partners"][1]["h"]), (0, 0, 0))
        r = p1065.compute_nj_1065(**{**BASE_1065, "hedge_fund": True})
        self.assertEqual((r["25"], r["26"]), (0, 2124))          # the corporate partner is still taxed

    def test_refusals(self):
        bad = [dict(reviewed=False), dict(partners=[]), dict(allocation_factor="0.5"),
               dict(partners=[{"code": "XX", "profit_share": "50", "guaranteed_payments": "15000"}] + PARTNERS[1:]),
               dict(partners=[{"code": "RI", "profit_share": "50", "guaranteed_payments": "14000"}] + PARTNERS[1:]),
               dict(receipts={"1": "400000", "7": "300000"}),
               dict(receipts={"1": "0", "7": "0"}),
               dict(ptet_allocated_to_partners=False, partners=[{**PARTNERS[0], "ptet_share": "100"}] + PARTNERS[1:]),
               dict(investment_club_exempt=True),
               dict(ptet_credit_to_filing_fee="10", partners=[{**PARTNERS[0], "guaranteed_payments": "15000"},
                                                               {**PARTNERS[1], "guaranteed_payments": "15000", "pension": "0"}]),
               dict(receipts={"1": "-1"}),
               dict(partners=[{"code": "NR", "profit_share": "40", "guaranteed_payments": "5000", "pension": "6000"}, *PARTNERS[1:]])]
        for kw in bad:
            with self.subTest(kw=list(kw)), self.assertRaises(ValueError):
                p1065.compute_nj_1065(**{**BASE_1065, **kw})

    def test_income_line_4_omitted_and_column_k_partner_types(self):
        # No guaranteed payments: income line 4 may be left out and counts as zero.
        r = p1065.compute_nj_1065(income={"1": "100000"}, allocation_factor="0.5",
                                  partners=[{"code": "RI", "profit_share": "100"}], reviewed=True)
        self.assertEqual((r("4"), r["22a"], r["22b"]), (0, D(100000), D(50000)))
        # Column K requires every partner to be an individual, trust or estate.
        with self.assertRaisesRegex(ValueError, "column K"):
            p1065.compute_nj_1065(income={"1": "100000"}, allocation_factor="0.5", ptet_allocated_to_partners=True,
                                  partners=[{"code": "RI", "profit_share": "50", "ptet_share": "100"},
                                            {"code": "FC", "profit_share": "50"}], reviewed=True)

    def test_njk1_standalone(self):
        # 100,000 x 40% = 40,000; 50,000 x 40% = 20,000; net guaranteed 8,000 x 0.6 = 4,800;
        # 401(k) 2,000 x 0.6 = 1,200; 4a = 46,000, 4b = 23,600; + liquidation 6,000 = 29,600 x 6.37% = 1,885.52 -> 1,886.
        r = p1065.compute_njk1(code="NR", profit_share="40", loss_share="40", partnership_income_total="100000",
                               partnership_income_nj="50000", net_guaranteed_payments="8000", k401="2000",
                               liquidation_gain_total="6000", liquidation_gain_nj="6000", allocation_factor="0.6", reviewed=True)
        self.assertEqual([r[k] for k in ("1a", "1b", "2a", "2b", "3a", "3b", "4a", "4b", "6a", "6b", "h", "pt1")],
                         [D(40000), D(20000), D(8000), D(4800), D(2000), D(1200), D(46000), D(23600), D(6000), D(6000), D(29600), 1886])
        r = p1065.compute_njk1(code="NR", profit_share="40", loss_share="25", partnership_income_total="-100000",
                               partnership_income_nj="-50000", allocation_factor="0.6", reviewed=True)
        self.assertEqual([r[k] for k in ("1a", "1b", "4a", "4b", "h", "pt1")], [D(-25000), D(-12500), D(-25000), D(-12500), 0, 0])
        # Opposite signs: column A income uses the profit share (60%), column B loss uses the loss share (40%).
        mixed = p1065.compute_njk1(code="NR", profit_share="60", loss_share="40", partnership_income_total="1000",
                                   partnership_income_nj="-1000", allocation_factor="1", reviewed=True)
        self.assertEqual((mixed["1a"], mixed["1b"]), (D(600), D(-400)))
        # PI is a valid 2025 partner code (part-year resident individual) and is allowed in Column K.
        pi = p1065.compute_njk1(code="PI", profit_share="40", allocation_factor="0.6", reviewed=True)
        self.assertEqual(pi["code"], "PI")
        r = p1065.compute_nj_1065(**{**BASE_1065, "partners": [{"code": "PI", "profit_share": "50", "guaranteed_payments": "15000"}] + PARTNERS[1:]})
        self.assertEqual(r["partners"][0]["h"], 0)
        for kw in (dict(reviewed=False), dict(code="XX"), dict(allocation_factor="1.5"),
                   dict(net_guaranteed_payments="-1"), dict(profit_share="101")):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                p1065.compute_njk1(**{"code": "NR", "profit_share": "40", "allocation_factor": "0.6", "reviewed": True, **kw})

    def test_cbt1065(self):
        r = p1065.compute_cbt1065(total_income="150000", noncorporate_partner_tax="4000", corporate_partner_tax="3000",
                                  cbt160p_interest="100", ptet_credit="500", tiered_tax_paid="200", estimated_payments="1000",
                                  extension_payment="300", reviewed=True)
        self.assertEqual([r[k] for k in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14")],
                         [150000, 4000, 3000, 7000, 100, 7100, 500, 200, 1000, 300, 5100, 0, 0, 0])
        r = p1065.compute_cbt1065(noncorporate_partner_tax="1000", ptet_credit="500", estimated_payments="800",
                                  credit_to_2026="100", reviewed=True)
        self.assertEqual([r[k] for k in ("6", "11", "12", "13", "14")], [1000, 0, 300, 100, 200])
        for kw in (dict(reviewed=False), dict(noncorporate_partner_tax="-1"), dict(noncorporate_partner_tax="100", credit_to_2026="101")):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                p1065.compute_cbt1065(**kw)

    def test_entry_screen_passes_partner_boxes(self):
        with ON:
            values = {"income.1": "100000", "income.4": "20000", "allocation_factor": "1", "reviewed": "1",
                      "partners.1.code": "RI", "partners.1.profit_share": "50", "partners.1.guaranteed_payments": "10000",
                      "partners.2.code": "NR", "partners.2.profit_share": "50", "partners.2.guaranteed_payments": "10000"}
            r = entry_states.compute("NJ NJ-1065", values)
            self.assertEqual((r["22a"], r["25"], r["partners"][1]["i"]), (100000, 3822, 3822))
            fields = {f.name: f for f in entry_states.fields("NJ NJ-1065")}
            self.assertIn("partners", fields)
            self.assertTrue(fields["partners"].table.boxes)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NewJerseySchedulesTests(unittest.TestCase):
    def test_bus1(self):
        r = sch.compute_nj_bus1(businesses=[{"name": "Shop", "profit": "20000"}],
                                partnerships=[{"name": "P", "income": "5000", "ptet": "300"}],
                                s_corps=[{"name": "S", "income": "-2000", "ptet": "50"}],
                                rents=[{"kind": "1", "income": "3000"}], reviewed=True)
        self.assertEqual([r[k] for k in ("p1_4", "p2_4", "p2_5", "p3_4", "p3_5", "p4_4")],
                         [D(20000), D(5000), D(300), D(-2000), D(50), D(3000)])
        self.assertEqual([r[k] for k in ("nj1040_18", "nj1040_21", "nj1040_22", "nj1040_23", "nj1040_63")],
                         [D(20000), D(5000), D(0), D(3000), D(350)])
        for kw in (dict(reviewed=False), dict(businesses=[{"profit": "1"}] * 4), dict(businesses=[{"profit": "1", "x": "2"}]),
                   dict(rents=[{"kind": "5", "income": "1"}]), dict(rents=[{"kind": "", "income": "1"}])):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                sch.compute_nj_bus1(**kw)

    def test_bus2(self):
        r = sch.compute_nj_bus2(business_regular="18000", business_alternative="20000", partnership_regular="5000",
                                partnership_alternative="5000", s_corp_regular="0", s_corp_alternative="-2000",
                                rents_regular="3000", rents_alternative="3000", loss_carryforward="1000", reviewed=True)
        self.assertEqual([r[k] for k in ("6a", "6b", "7", "8", "9", "10", "11", "12")],
                         [D(26000), D(25000), D(26000), D(25000), D(1000), D("0.50"), D(500), D(0)])
        r = sch.compute_nj_bus2(business_alternative="-5000", reviewed=True)
        self.assertEqual([r[k] for k in ("6b", "8", "9", "11", "12")], [D(-5000), D(0), D(0), D(0), D(5000)])
        for kw in (dict(reviewed=False), dict(business_regular="-1"), dict(business_alternative="x")):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                sch.compute_nj_bus2(**kw)

    def test_coj(self):
        # Single, 100,000 NJ income, 80,000 taxable, 20,000 taxed by both -> 20.0000000%.
        # Tax on 80,000: 80,025 x 5.525%? No: single schedule over 75,000 -> 80,025 x 6.37% - 2,126.25 = 2,971.34 -> 2,971.
        # Credit B = 2,971 x 0.2 = 594.20 -> 594. Column A with a 5,000 deduction: 75,025 x 6.37% - 2,126.25 = 2,652.84 -> 2,653;
        # credit A = 2,653 x 0.2 = 530.60 -> 531.
        r = sch.compute_nj_coj(filing_status="single", income_taxed_by_both="20000", nj_income="100000", taxable_income="80000",
                               property_tax_benefit=True, worksheet_h_line_1="5000", property_tax_deduction="5000",
                               other_jurisdiction_tax_paid="1500", reviewed=True)
        self.assertEqual([r[k] for k in ("1", "2", "box5a", "4a", "4b", "5a_col", "6a", "6b", "7a", "7b", "8a", "8b", "box9a", "9a", "9b")],
                         [D(20000), D(100000), D(5000), D(80000), D(80000), D(5000), D(75000), D(80000),
                          D(2653), D(2971), D(531), D(594), D(1500), D(531), D(594)])
        self.assertEqual(r["3"], D("20.0000000"))
        r = sch.compute_nj_coj(filing_status="single", income_taxed_by_both="20000", nj_income="100000", taxable_income="80000",
                               other_jurisdiction_tax_paid="100", reviewed=True)
        self.assertEqual((r["9b"], "5a_col" in r, "9a" in r), (100, False, False))
        for kw in (dict(reviewed=False), dict(filing_status="x"), dict(income_taxed_by_both="100001"),
                   dict(property_tax_benefit=False, worksheet_h_line_1="1"), dict(taxable_income="-1")):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                sch.compute_nj_coj(**{"filing_status": "single", "nj_income": "100000", "income_taxed_by_both": "1", "reviewed": True, **kw})

    def test_dop(self):
        r = sch.compute_nj_dop(transactions=[{"gross_sales_price": "10000", "basis_and_expense": "7000"},
                                             {"gross_sales_price": "5000", "basis_and_expense": "6000"}],
                               capital_gain_distributions="500", other_net_gains="-200", reviewed=True)
        self.assertEqual([r[k] for k in ("1_1", "1_2", "1", "2", "3", "4")], [D(3000), D(-1000), D(2000), D(500), D(-200), D(2300)])
        r = sch.compute_nj_dop(transactions=[{"gross_sales_price": "1000", "basis_and_expense": "5000"}], reviewed=True)
        self.assertEqual((r["1"], r["4"]), (D(-4000), D(0)))
        for kw in (dict(reviewed=False), dict(transactions=[{"gross_sales_price": "1", "basis_and_expense": "1"}] * 7),
                   dict(capital_gain_distributions="-1")):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                sch.compute_nj_dop(**kw)

    def test_hcc(self):
        # Single, 60,000 income: (60,000 - 10,000) x 2.5% = 1,250. No coverage: flat 695 vs 1,250 -> 1,250 (cap 4,908).
        r = sch.compute_nj_hcc(filing_status="single", line_27_total_income="60000",
                               members=[{"adult": "1", "months_covered": "0"}], reviewed=True)
        self.assertEqual([r[k] for k in ("p1_4", "p1_5", "p1_6", "p1_7", "2_3", "2_4", "2_6", "2_8", "payment")],
                         [D("60000.00"), D("10000.00"), D("50000.00"), D("1250.00"), D("695.00"), D("695.00"), D("1250.00"), D("1250.00"), 1250])
        self.assertEqual(r["part"], "II")
        # MFJ 80,000, two adults and one child: 1,500 income amount. 6 uncovered adult months x 57.92 = 347.52;
        # 6 of 36 household months uncovered -> 1,500 x 6/36 = 250; greater is 347.52; payment 348.
        r = sch.compute_nj_hcc(filing_status="mfj", line_27_total_income="80000",
                               members=[{"adult": 1, "months_covered": 12}, {"adult": 1, "months_covered": 6},
                                        {"adult": 0, "months_covered": 12}], reviewed=True)
        self.assertEqual([r[k] for k in ("p1_7", "3_1c", "3_1d", "3_3", "3_4", "3_8", "3_9", "3_10", "3_11", "3_13", "payment")],
                         [D("1500.00"), D("6.00"), D("347.52"), D("347.52"), D("347.52"), D("6.00"), D("16.67"),
                          D("250.00"), D("347.52"), D("347.52"), 348])
        self.assertEqual(r["part"], "III")
        # Cap: single, 300,000 -> 7,250 income amount, capped at 4,908.
        r = sch.compute_nj_hcc(filing_status="single", line_27_total_income="300000",
                               members=[{"adult": 1, "months_covered": 0}], reviewed=True)
        self.assertEqual((r["2_6"], r["2_7"], r["2_8"], r["payment"]), (D("7250.00"), D("4908"), D("4908.00"), 4908))
        # Full coverage, enrollment waiver, and income at or below the threshold: no payment.
        for kw in (dict(line_29_income="5000"),
                   dict(members=[{"adult": 1, "months_covered": 12}]),
                   dict(enrolled_get_covered=True)):
            r = sch.compute_nj_hcc(**{"filing_status": "single", "line_27_total_income": "60000",
                                      "members": [{"adult": 1, "months_covered": 0}], "reviewed": True, **kw})
            self.assertEqual(r["payment"], 0, kw)
        # Part-year: 6 resident months, single 60,000 -> line 7 = 1,250 x 6/12 = 625; line 3 695 x 6/12 = 347.50;
        # greater of 347.50 and 625 = 625.
        r = sch.compute_nj_hcc(filing_status="single", line_27_total_income="60000", months_nj_resident=6,
                               members=[{"adult": 1, "months_covered": 0}], reviewed=True)
        self.assertEqual([r[k] for k in ("p1_7", "2_3", "2_8", "payment")], [D("625.00"), D("347.50"), D("625.00"), 625])
        # Part-year Part III (booklet p. 41): lines 1a, 2a and 6 use the 6 resident months instead of 12.
        # One adult covered 2 of 6 resident months: 4 x 57.92 = 231.68; 4 of 6 household months uncovered ->
        # 625 x 4/6 = 416.67; greater is 416.67 -> payment 417.
        r = sch.compute_nj_hcc(filing_status="single", line_27_total_income="60000", months_nj_resident=6,
                               members=[{"adult": 1, "months_covered": 2}], reviewed=True)
        self.assertEqual([r[k] for k in ("3_1a", "3_1b", "3_1c", "3_1d", "3_6", "3_7", "3_8", "3_9", "3_10", "3_13", "payment")],
                         [D(6), D(2), D(4), D("231.68"), D(6), D(2), D(4), D("66.67"), D("416.67"), D("416.67"), 417])
        for kw in (dict(reviewed=False), dict(filing_status="x"), dict(members=[]),
                   dict(members=[{"adult": "maybe", "months_covered": 0}]),
                   dict(members=[{"adult": 1, "months_covered": 13}]),
                   dict(months_nj_resident=6, members=[{"adult": 1, "months_covered": 7}])):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                sch.compute_nj_hcc(**{"filing_status": "single", "line_27_total_income": "60000",
                                      "members": [{"adult": 1, "months_covered": 0}], "reviewed": True, **kw})

    def test_2210_interest_and_exceptions(self):
        # Tax 20,000; withholding 10,000 (2,500 a quarter); prior tax 18,000.
        # 4a = 16,000, 4b = 18,000, 5 = 4,000; line 6 = 2,500 / 3,500 / 3,500 / 3,500.
        # Underpayments 1,500 / 2,000 / 2,500 / 3,000. Option 1: 1,500 x .018 + 2,000 x .027 + 2,500 x .036 + 3,000 x .025
        # = 27 + 54 + 90 + 75 = 246. Exception 1: 4,500 / 9,000 / 13,500 / 18,000; line 14 = 2,500 / 6,000 / 9,500 / 13,000,
        # so no exception applies.
        r = sch.compute_nj_2210(filing_status="single", tax="20000", withholding="10000", prior_year_tax="18000",
                                estimated_payments=["0", "1000", "1000", "1000"], reviewed=True)
        self.assertEqual([r[k] for k in ("1", "2", "3", "4a", "4b", "5")], [D(20000), D(10000), D(10000), D(16000), D(18000), D(4000)])
        self.assertEqual([r["6" + c] for c in "abcd"], [D(2500), D(3500), D(3500), D(3500)])
        self.assertEqual([r["12" + c] for c in "abcd"], [D(1500), D(2000), D(2500), D(3000)])
        self.assertEqual([r["14" + c] for c in "abcd"], [D(2500), D(6000), D(9500), D(13000)])
        self.assertEqual([r["15" + c] for c in "abcd"], [D(4500), D(9000), D(13500), D(18000)])
        self.assertEqual((r["19"], r["exceptions_met"]), (D(246), [False, False, False, False]))
        # Exception 3: annualized income 20,000 / 40,000 / 60,000 x 4 / 2.4 / 1.5 = 80,000 / 96,000 / 90,000.
        # 2025 single tax: 80,000 -> 2,971; 96,000 -> 3,991; 90,000 -> 3,608. 20/40/60% = 594 / 1,596 / 2,165,
        # all no more than line 14; only the January column is charged: 3,000 x .025 = 75.
        r = sch.compute_nj_2210(filing_status="single", tax="20000", withholding="10000",
                                estimated_payments=["0", "1000", "1000", "1000"],
                                annualized_income=["20000", "40000", "60000"], reviewed=True)
        self.assertEqual([r["17" + c] for c in "abc"], [D(594), D(1596), D(2165)])
        self.assertEqual((r["19"], r["exceptions_met"]), (D(75), [True, True, True, False]))
        # Exception 2: 2024 gross income 100,000, no exemptions or COJ credit -> tax 4,244; 25/50/75/100% =
        # 1,061 / 2,122 / 3,183 / 4,244, all no more than line 14 -> no interest.
        r = sch.compute_nj_2210(filing_status="single", tax="20000", withholding="10000",
                                estimated_payments=["0", "1000", "1000", "1000"], prior_year_gross_income="100000", reviewed=True)
        self.assertEqual([r["16" + c] for c in "abcd"], [D(1061), D(2122), D(3183), D(4244)])
        self.assertEqual((r["19"], r["exceptions_met"]), (D(0), [True, True, True, True]))
        # Exception 4: taxable income for the 3, 5 and 8-month periods 25,000 / 40,000 / 60,000. 2025 single tax:
        # 25,025 x 1.75% - 70 = 367.94 -> 368; 40,025 x 5.525% - 1,492.50 = 718.88 -> 719;
        # 60,025 x 5.525% - 1,492.50 = 1,823.88 -> 1,824. 90% = 331 / 647 / 1,642, all no more than line 14 ->
        # only the January column carries interest (75).
        r = sch.compute_nj_2210(filing_status="single", tax="20000", withholding="10000",
                                estimated_payments=["0", "1000", "1000", "1000"],
                                period_taxable_income=["25000", "40000", "60000"], reviewed=True)
        self.assertEqual([r["18" + c] for c in "abc"], [D(331), D(647), D(1642)])
        self.assertEqual((r["19"], r["exceptions_met"]), (D(75), [True, True, True, False]))
        # Farmer: 2/3 of 30,000 = 20,000, / 4 = 5,000; withholding 4,800 / 4 = 1,200 a quarter, so each column is
        # 3,800 short. Option 1: 3,800 x .018 = 68.4 -> 68; 7,600 x .027 = 205.2 -> 205; 11,400 x .036 = 410.4 -> 410;
        # 15,200 x .025 = 380; total 1,063.
        r = sch.compute_nj_2210(filing_status="single", tax="30000", withholding="4800", farmer=True, reviewed=True)
        self.assertEqual((r["4a"], r["5"], r["19"]), (D(20000), D(5000), D(1063)))
        # Under $400: 500 - 200 = 300.
        r = sch.compute_nj_2210(filing_status="single", tax="500", withholding="200", reviewed=True)
        self.assertEqual((r["3"], r["19"], r["complete"]), (D(300), D(0), False))
        self.assertNotIn("4a", r)
        for kw in (dict(reviewed=False), dict(filing_status="x"), dict(late_payments=True),
                   dict(estimated_payments=["1", "2", "3"]), dict(tax="-1"), dict(annualized_income=["1", "2", "3"], annualized_coj_credit=["1"])):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                sch.compute_nj_2210(**{"filing_status": "single", "tax": "20000", "reviewed": True, **kw})

    def test_entry_screen_bus2(self):
        with ON:
            r = entry_states.compute("NJ Schedule NJ-BUS-2", {"business_regular": "18000", "business_alternative": "20000",
                                                     "partnership_regular": "5000", "partnership_alternative": "5000",
                                                     "s_corp_alternative": "-2000", "rents_regular": "3000",
                                                     "rents_alternative": "3000", "loss_carryforward": "1000", "reviewed": "1"})
            self.assertEqual((r["6a"], r["6b"], r["11"]), (26000, 25000, 500))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NewJerseyPrintTests(unittest.TestCase):
    FILES = ("nj1065-2025.pdf", "njk1-2025.pdf", "cbt1065-2025.pdf", "resbus1-2025.pdf", "resbus2-2025.pdf",
             "schedulenjcoj-2025.pdf", "schedulenjdop-wcc-2025.pdf", "2210-2025.pdf")

    def setUp(self):
        self.files = [REF / name for name in self.FILES]
        if not all(path.exists() for path in self.files):
            self.skipTest("official New Jersey PDFs are not in this checkout (references/ is gitignored)")

    def _fill(self, form, result, *values):
        with ON:
            pdf, printed, missing = print_states.fill_set(form, self.files, result)
        self.assertEqual(missing, [], form)
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text, form)
        compact = "".join(text.split())
        for value in values:
            self.assertIn(value.replace(" ", ""), compact, (form, value))
        return printed

    def test_nj1065_prints(self):
        r = p1065.compute_nj_1065(**BASE_1065)
        printed = self._fill("NJ NJ-1065", r, "200000", "103000", "206000", "0.500000", "2159", "2124", "450")
        for key in ("19a", "19b", "19b_factor", "22a", "22b", "25", "26", "fee1a", "fee1c", "fee1d", "fee2", "fee6"):
            self.assertIn(key, printed["nj1065-2025.pdf"])

    def test_njk1_and_cbt1065_print(self):
        k = p1065.compute_njk1(code="NR", profit_share="40", loss_share="40", partnership_income_total="100000",
                               partnership_income_nj="50000", net_guaranteed_payments="8000", k401="2000",
                               liquidation_gain_total="6000", liquidation_gain_nj="6000", allocation_factor="0.6", reviewed=True)
        self._fill("NJ Schedule NJK-1", k, "40000", "23600", "6000", "1886")
        c = p1065.compute_cbt1065(total_income="150000", noncorporate_partner_tax="4000", corporate_partner_tax="3000",
                                  cbt160p_interest="100", ptet_credit="500", tiered_tax_paid="200", estimated_payments="1000",
                                  extension_payment="300", reviewed=True)
        self._fill("NJ NJ-CBT-1065", c, "150000", "7100", "5100")

    def test_schedules_print(self):
        b1 = sch.compute_nj_bus1(businesses=[{"name": "Shop", "profit": "20000"}],
                                 partnerships=[{"name": "P", "income": "5000", "ptet": "300"}],
                                 s_corps=[{"name": "S", "income": "-2000", "ptet": "50"}],
                                 rents=[{"kind": "1", "income": "3000"}], reviewed=True)
        self._fill("NJ Schedule NJ-BUS-1", b1, "20000", "5000", "300", "3000", "50")
        b2 = sch.compute_nj_bus2(business_regular="18000", business_alternative="20000", partnership_regular="5000",
                                 partnership_alternative="5000", s_corp_alternative="-2000", rents_regular="3000",
                                 rents_alternative="3000", loss_carryforward="1000", reviewed=True)
        self._fill("NJ Schedule NJ-BUS-2", b2, "26000", "25000", "500")
        coj = sch.compute_nj_coj(filing_status="single", income_taxed_by_both="20000", nj_income="100000", taxable_income="80000",
                                 property_tax_benefit=True, worksheet_h_line_1="5000", property_tax_deduction="5000",
                                 other_jurisdiction_tax_paid="1500", reviewed=True)
        self._fill("NJ Schedule NJ-COJ", coj, "20.0000000", "2653", "2971", "531", "594")
        dop = sch.compute_nj_dop(transactions=[{"gross_sales_price": "10000", "basis_and_expense": "7000"},
                                               {"gross_sales_price": "5000", "basis_and_expense": "6000"}],
                                 capital_gain_distributions="500", other_net_gains="-200", reviewed=True)
        self._fill("NJ Schedule NJ-DOP", dop, "3000", "2300", "500")
        c22 = sch.compute_nj_2210(filing_status="single", tax="20000", withholding="10000", prior_year_tax="18000",
                                  estimated_payments=["0", "1000", "1000", "1000"], reviewed=True)
        self._fill("NJ NJ-2210", c22, "16000", "18000", "13000", "246")


if __name__ == "__main__":
    unittest.main()
