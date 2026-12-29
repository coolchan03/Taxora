"""New York City 2025 business taxes: UBT NYC-202S, NYC-202 and NYC-204 and BCT short form NYC-2S.

Hand-worked checks come from the printed 2025 instructions pinned in data/ny-2025-sources-sha256.json:
the business tax credit example ($3,900 tax -> $2,925 credit, $975 UBT), the exemption proration
examples (9 months = $3,750.03; 263 days = $3,603.10), the 4% UBT rate and the Schedule E BCT rates
and fixed dollar minimum table.
"""
import hashlib
import io
import json
import os
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states
from taxora.reference_files import reference_path
from taxora.state_ny_business import compute_nyc_2, compute_nyc_2s, compute_nyc_202, compute_nyc_202s, compute_nyc_204

ROOT = Path(__file__).resolve().parents[1]
REFS = reference_path("state-local", "US-NY", "2025")
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})


class NycBusinessCalculations(unittest.TestCase):
    def test_202s_printed_credit_example(self):
        # line 1 112,500 -> allowance 10,000 -> line 3 102,500 -> exemption 5,000 -> line 5 97,500
        # tax 4% = 3,900 -> credit 3,900 x (5,400 - 3,900) / 2,000 = 2,925 -> UBT 975 (instructions example).
        r = compute_nyc_202s(net_profit="112500", gross_receipts="112500", reviewed=True)
        self.assertEqual([r[k] for k in ("1", "2", "3", "4", "5", "6", "7", "8")],
                         [Decimal(x) for x in ("112500.00", "10000.00", "102500.00", "5000.00", "97500.00", "3900.00", "2925.00", "975.00")])

    def test_202s_credit_boundaries_and_schedule_b(self):
        # 77,500 income -> line 2 10,000 -> line 5 62,500 -> tax 2,500: credit equals the tax, no UBT.
        low = compute_nyc_202s(net_profit="77500", gross_receipts="77500", reviewed=True)
        self.assertEqual((low["5"], low["6"], low["7"], low["8"]), (Decimal("62500.00"), Decimal("2500.00"), Decimal("2500.00"), Decimal("0.00")))
        # 150,000 income -> line 5 135,000 -> tax 5,400: no credit.
        high = compute_nyc_202s(net_profit="150000", gross_receipts="150000", reviewed=True)
        self.assertEqual((high["6"], high["7"], high["8"]), (Decimal("5400.00"), Decimal("0.00"), Decimal("5400.00")))
        # Schedule B: 50,000 profit + 2,000 other + 1,000 taxes = 53,000; contributions capped at 2,650.
        b = compute_nyc_202s(net_profit="50000", other_business_income="2000", taxes_paid_addback="1000",
                             charitable_contributions="2650", gross_receipts="52000", reviewed=True)
        self.assertEqual((b["b4"], b["b5"], b["b6"]), (Decimal("53000.00"), Decimal("2650.00"), Decimal("50350.00")))
        self.assertEqual(b["1"], Decimal("50350.00"))
        self.assertEqual(b["2"], Decimal("10000.00"))
        with self.assertRaisesRegex(ValueError, "5% of Schedule B line 4"):
            compute_nyc_202s(net_profit="50000", charitable_contributions="2651", gross_receipts="50000", reviewed=True)

    def test_202s_exemption_proration_examples(self):
        months = compute_nyc_202s(net_profit="60000", gross_receipts="60000", short_period_months=9, reviewed=True)
        days = compute_nyc_202s(net_profit="60000", gross_receipts="60000", short_period_days=263, reviewed=True)
        self.assertEqual(months["4"], Decimal("3750.03"))
        self.assertEqual(days["4"], Decimal("3603.10"))
        with self.assertRaisesRegex(ValueError, "not both"):
            compute_nyc_202s(net_profit="60000", gross_receipts="60000", short_period_months=9, short_period_days=263, reviewed=True)

    def test_202s_payments_overpayment_and_refund_split(self):
        r = compute_nyc_202s(net_profit="150000", gross_receipts="150000", estimated_payments="6000",
                             refund_requested="300", credited_to_next_year="300", reviewed=True)
        self.assertEqual((r["8"], r["9"], r["10"], r["11"], r["13a"], r["13b"], r["14"]),
                         tuple(Decimal(x) for x in ("5400.00", "6000.00", "0.00", "600.00", "300.00", "300.00", "0.00")))
        owed = compute_nyc_202s(net_profit="150000", gross_receipts="150000", estimated_payments="1000", interest="25", reviewed=True)
        self.assertEqual((owed["10"], owed["14"]), (Decimal("4400.00"), Decimal("4425.00")))
        with self.assertRaisesRegex(ValueError, "add up to the overpayment"):
            compute_nyc_202s(net_profit="150000", gross_receipts="150000", estimated_payments="6000",
                             refund_requested="100", credited_to_next_year="100", reviewed=True)

    def test_202s_refusals(self):
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_nyc_202s(net_profit="60000", gross_receipts="60000", reviewed=True)
        with ON:
            with self.assertRaisesRegex(ValueError, "must be reviewed"):
                compute_nyc_202s(net_profit="60000", gross_receipts="60000")
            with self.assertRaisesRegex(ValueError, "cannot be negative"):
                compute_nyc_202s(net_profit="60000", gross_receipts="-1", reviewed=True)
            with self.assertRaisesRegex(ValueError, "dollar amount"):
                compute_nyc_202s(net_profit="oops", gross_receipts="60000", reviewed=True)
            with self.assertRaisesRegex(ValueError, "whole number"):
                compute_nyc_202s(net_profit="60000", gross_receipts="60000", short_period_months=13, reviewed=True)

    def test_202_allowance_exemption_and_credit(self):
        r = compute_nyc_202(business_income="112500", gross_receipts="112500", reviewed=True)
        self.assertEqual(tuple(r[k] for k in ("13", "14", "15", "16", "17", "18", "19")),
                         tuple(Decimal(x) for x in ("10000.00", "102500.00", "5000.00", "97500.00", "3900.00", "2925.00", "975.00")))
        # The printed instructions' credit example: tax 3,900 -> credit 2,925 -> UBT 975.
        # Schedule C allocation: 200,000 income, 20,000 NYC real property, 50% allocation.
        a = compute_nyc_202(business_income="200000", nyc_real_property_income="20000",
                            business_allocation_percent="50", gross_receipts="200000", reviewed=True)
        self.assertEqual((a["4"], a["5"], a["6"], a["10"], a["13"]),
                         tuple(Decimal(x) for x in ("180000.00", "90000.00", "20000.00", "110000.00", "10000.00")))
        # Investment income at 25% investment allocation.
        inv = compute_nyc_202(business_income="100000", investment_income="4000", investment_allocation_percent="25",
                              gross_receipts="100000", reviewed=True)
        self.assertEqual((inv["7"], inv["9"], inv["10"]), (Decimal("4000.00"), Decimal("1000.00"), Decimal("101000.00")))
        with self.assertRaisesRegex(ValueError, "more than 100"):
            compute_nyc_202(business_income="100000", gross_receipts="100000", business_allocation_percent="101", reviewed=True)

    def test_202_credits_and_balance(self):
        # income 300,000 -> allowance 10,000 -> line 16 285,000, tax 11,400, no credit, UBT 11,400.
        r = compute_nyc_202(business_income="300000", gross_receipts="300000", credit_reap="1000", credit_race="500",
                             estimated_payments="8000", underpayment_penalty="40", reviewed=True)
        self.assertEqual((r["16"], r["17"], r["18"], r["19"], r["20a"], r["21"], r["23"], r["24"]),
                         tuple(Decimal(x) for x in ("285000.00", "11400.00", "0.00", "11400.00", "1000.00", "9900.00", "1900.00", "0.00")))
        self.assertEqual((r["25c"], r["26"], r["29"]), (Decimal("40.00"), Decimal("40.00"), Decimal("1940.00")))
        with self.assertRaisesRegex(ValueError, "Credits exceed the tax"):
            compute_nyc_202(business_income="300000", gross_receipts="300000", credit_reap="20000", reviewed=True)
        self.assertEqual(r["20b"], Decimal("0.00"))

    def test_204_partner_allowance_and_credit_example(self):
        # line 16 97,500 -> tax 3,900; credit 2,925; UBT 975 (with no active partners so allowance is zero).
        r = compute_nyc_204(business_income="102500", active_partners=0, reviewed=True)
        self.assertEqual((r["13"], r["15"], r["16"], r["17"], r["18"], r["19"]),
                         tuple(Decimal(x) for x in ("0.00", "5000.00", "97500.00", "3900.00", "2925.00", "975.00")))
        # Two active partners: 20% of 300,000 = 60,000, limited to 10,000 per partner = 20,000.
        p = compute_nyc_204(business_income="300000", active_partners=2, reviewed=True)
        self.assertEqual((p["13"], p["14"], p["15"], p["16"], p["17"], p["19"]),
                         tuple(Decimal(x) for x in ("20000.00", "280000.00", "5000.00", "275000.00", "11000.00", "11000.00")))

    def test_204_allocation_credits_and_balance(self):
        a = compute_nyc_204(business_income="200000", nyc_real_property_income="20000", other_partnership_allocated="5000",
                            business_allocation_percent="50", investment_income="8000", other_partnership_investment="-1000",
                            investment_allocation_percent="25", active_partners=0, reviewed=True)
        self.assertEqual((a["4"], a["5"], a["6"], a["9"], a["10"]),
                         tuple(Decimal(x) for x in ("180000.00", "90000.00", "25000.00", "1000.00", "116000.00")))
        r = compute_nyc_204(business_income="300000", active_partners=1, ubt_paid_credit="1000", credit_lmreap="500",
                            estimated_payments="2000", interest="100", nyc_rent="24000", gross_receipts="300000",
                            total_assets="150000", reviewed=True)
        # 300,000 - 10,000 allowance - 5,000 exemption = 285,000; 4% = 11,400.
        self.assertEqual((r["13"], r["16"], r["17"], r["19"], r["21"], r["22c"], r["23"], r["25"], r["27a"], r["31"],
                          r["32"], r["33"], r["34"]),
                         tuple(Decimal(x) for x in ("10000.00", "285000.00", "11400.00", "11400.00", "10400.00", "500.00",
                                                    "9900.00", "7900.00", "100.00", "8000.00", "24000.00", "300000.00",
                                                    "150000.00")))
        # Net overpayment after charges.
        o = compute_nyc_204(business_income="140000", active_partners=0, ubt_paid_credit="0", estimated_payments="6000",
                            additional_charges="200", refund_requested="400", credited_to_next_year="0", reviewed=True)
        # 140,000 - 5,000 = 135,000; tax 5,400 -> credit 0, UBT 5,400; payments 6,000 -> overpayment 600; charges 200 -> net 400
        self.assertEqual((o["19"], o["24"], o["26"], o["28"], o["29"], o["30a"], o["31"]),
                         tuple(Decimal(x) for x in ("5400.00", "6000.00", "600.00", "200.00", "400.00", "400.00", "0.00")))

    def test_204_exemption_proration_and_refusals(self):
        m = compute_nyc_204(business_income="50000", active_partners=1, short_period_months=9, reviewed=True)
        d = compute_nyc_204(business_income="50000", active_partners=1, short_period_days=263, reviewed=True)
        self.assertEqual((m["15"], d["15"]), (Decimal("3750.03"), Decimal("3603.10")))
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_nyc_204(business_income="50000", reviewed=True)
        with ON:
            with self.assertRaisesRegex(ValueError, "active partners"):
                compute_nyc_204(business_income="50000", active_partners=100, reviewed=True)
            with self.assertRaisesRegex(ValueError, "Credits exceed the tax"):
                compute_nyc_204(business_income="300000", active_partners=1, credit_child_care="12000", reviewed=True)

    def test_2s_loss_refused_and_unused_exemption_is_not_a_loss(self):
        # 2025 NYC-2S instructions p. 9: a loss on Schedule B line 11 must use Form NYC-2.
        with ON:
            with self.assertRaisesRegex(ValueError, "must file Form NYC-2"):
                compute_nyc_2s(federal_taxable_income="-5000", gross_receipts="1000", reviewed=True)
            # Zero income with only the unused exemption/allowance is not a current-year loss.
            self.assertNotIn("nol_loss", compute_nyc_202s(net_profit="0", gross_receipts="0", reviewed=True))
            self.assertNotIn("nol_loss", compute_nyc_204(business_income="0", reviewed=True))
            loss = compute_nyc_204(business_income="-8000", reviewed=True)
            self.assertEqual(loss["nol_loss"], Decimal("8000.00"))

    def test_2s_rates_and_minimum(self):
        # 100,000 business income: 6.500% small corporation rate -> 6,500; receipts 200,000 -> FDM 75; capital 0.
        r = compute_nyc_2s(federal_taxable_income="100000", gross_receipts="200000", reviewed=True)
        self.assertEqual((r["b11"], r["rate"], r["rate_line"], r["b13"], r["c10"], r["3"], r["4"]),
                         (Decimal("100000.00"), Decimal("6.500"), 1, Decimal("6500.00"), Decimal("0.00"), Decimal("75.00"), Decimal("6500.00")))
        # 1,250,000: 6.50 + 2.35 x 250,000/500,000 = 7.675%.
        mid = compute_nyc_2s(federal_taxable_income="1250000", gross_receipts="2000000", reviewed=True)
        self.assertEqual((mid["rate"], mid["rate_line"]), (Decimal("7.675"), 2))
        self.assertEqual(mid["b13"], Decimal("95937.50"))          # 1,250,000 x 7.675%
        top = compute_nyc_2s(federal_taxable_income="1500000", gross_receipts="2000000", reviewed=True)
        self.assertEqual((top["rate"], top["rate_line"]), (Decimal("8.850"), 3))
        # Qualified manufacturer: 4.425% under 10M; 4.425 + 4.425 x 5M/10M = 6.6375 -> 6.638%; 8.85% from 20M.
        q_low = compute_nyc_2s(federal_taxable_income="9000000", gross_receipts="9000000", qualified_manufacturing=True, reviewed=True)
        q_mid = compute_nyc_2s(federal_taxable_income="15000000", gross_receipts="15000000", qualified_manufacturing=True, reviewed=True)
        q_top = compute_nyc_2s(federal_taxable_income="20000000", gross_receipts="20000000", qualified_manufacturing=True, reviewed=True)
        self.assertEqual((q_low["rate"], q_low["rate_line"]), (Decimal("4.425"), 4))
        self.assertEqual((q_mid["rate"], q_mid["rate_line"]), (Decimal("6.638"), 5))
        self.assertEqual((q_top["rate"], q_top["rate_line"]), (Decimal("8.850"), 6))
        # Fixed dollar minimum table edges.
        cases = [("100000", "25.00"), ("100000.01", "75.00"), ("250000", "75.00"), ("250000.01", "175.00"),
                 ("500000", "175.00"), ("1000000", "500.00"), ("5000000", "1500.00"), ("25000000", "3500.00"),
                 ("50000000", "5000.00"), ("100000000", "10000.00"), ("250000000", "20000.00"),
                 ("500000000", "50000.00"), ("1000000000", "100000.00"), ("1000000000.01", "200000.00")]
        for receipts, minimum in cases:
            with self.subTest(receipts=receipts):
                got = compute_nyc_2s(federal_taxable_income="1", gross_receipts=receipts, reviewed=True)
                self.assertEqual(got["3"], Decimal(minimum))

    def test_2s_capital_base_schedule_b_and_short_period(self):
        # Average total assets 10,000,000, liabilities 2,000,000 -> net capital 8,000,000 -> 12,000 - 10,000 = 2,000.
        cap = compute_nyc_2s(federal_taxable_income="0", gross_receipts="10000",
                             total_assets_begin="8000000", total_assets_end="12000000",
                             total_liabilities_begin="1000000", total_liabilities_end="3000000", reviewed=True)
        self.assertEqual((cap["c1"], cap["c7"], cap["c8a"], cap["c10"], cap["2"]),
                         tuple(Decimal(x) for x in ("10000000.00", "8000000.00", "12000.00", "2000.00", "2000.00")))
        # FMV of real property replaces basis: assets 1,000,000, property basis 200,000, FMV 500,000 -> adjusted 1,300,000.
        prop = compute_nyc_2s(federal_taxable_income="0", gross_receipts="10000",
                              total_assets_begin="1000000", total_assets_end="1000000",
                              real_property_securities_begin="200000", real_property_securities_end="200000",
                              real_property_fmv_begin="500000", real_property_fmv_end="500000", reviewed=True)
        self.assertEqual((prop["c3"], prop["c5"], prop["c7"]),
                         tuple(Decimal(x) for x in ("800000.00", "1300000.00", "1300000.00")))
        # Cooperative housing capital at 0.04% and other capital at 0.15%.
        coop = compute_nyc_2s(federal_taxable_income="0", gross_receipts="10000",
                              total_assets_begin="3000000", total_assets_end="3000000", coop_capital="1000000", reviewed=True)
        self.assertEqual((coop["c7"], coop["c8a"], coop["c8b"], coop["c9"], coop["c10"]),
                         tuple(Decimal(x) for x in ("3000000.00", "3000.00", "400.00", "3400.00", "0.00")))
        # Schedule B additions and subtractions.
        b = compute_nyc_2s(federal_taxable_income="100000", tax_exempt_interest="1000", federal_income_taxes="2000",
                           state_business_taxes="500", nyc_taxes="300", depreciation_addback="200", tax_refunds="100",
                           depreciation_subtraction="50", gross_receipts="100000", reviewed=True)
        self.assertEqual((b["b7"], b["b10"], b["b11"]),
                         (Decimal("104000.00"), Decimal("150.00"), Decimal("103850.00")))
        # Short period: 6 months, receipts 100,000 annualized to 200,000 -> FDM 75 x 50% = 37.50; capital prorated.
        short = compute_nyc_2s(federal_taxable_income="0", gross_receipts="100000", short_period_months=6,
                               total_assets_begin="1000000", total_assets_end="1000000", reviewed=True)
        self.assertEqual((short["3"], short["c7"], short["c8a"]),
                         (Decimal("37.50"), Decimal("500000.00"), Decimal("750.00")))
        self.assertEqual(short["c10"], Decimal("0.00"))

    def test_2s_payments_overpayment_and_refusals(self):
        r = compute_nyc_2s(federal_taxable_income="100000", gross_receipts="200000", prepayments="7000",
                           interest="100", refund_requested="400", reviewed=True)
        self.assertEqual((r["4"], r["5"], r["7"], r["9"], r["10"], r["11a"], r["12"]),
                         tuple(Decimal(x) for x in ("6500.00", "7000.00", "500.00", "100.00", "400.00", "400.00", "0.00")))
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_nyc_2s(federal_taxable_income="100000", gross_receipts="200000", reviewed=True)
        with ON:
            with self.assertRaisesRegex(ValueError, "Financial corporations"):
                compute_nyc_2s(federal_taxable_income="100000", gross_receipts="200000", financial_corporation=True, reviewed=True)
            with self.assertRaisesRegex(ValueError, "whole number"):
                compute_nyc_2s(federal_taxable_income="100000", gross_receipts="200000", short_period_months=12, reviewed=True)
            with self.assertRaisesRegex(ValueError, "must be reviewed"):
                compute_nyc_2s(federal_taxable_income="100000", gross_receipts="200000")

    def test_2_schedule_h_rates_and_tax(self):
        # 100,000 at 100%: unallocated and allocated both under $1M -> 6.500% (Schedule H line 1).
        r = compute_nyc_2(federal_taxable_income="100000", gross_receipts="200000", reviewed=True)
        self.assertEqual((r["b30"], r["b32a"], r["b36"], r["b37"], r["b38"], r["rate_line"]),
                         (Decimal("100000.00"), Decimal("100000.00"), Decimal("100000.00"), Decimal("6.500"),
                          Decimal("6500.00"), 1))
        self.assertEqual((r["1"], r["2"], r["3"], r["4"], r["12"], r["14"], r["20"], r["24"]),
                         tuple(Decimal(x) for x in ("6500.00", "0.00", "75.00", "6500.00", "6500.00", "6500.00",
                                                    "6500.00", "0.00")))
        # 1,250,000 at 100%: unallocated < $2M and allocated in $1M-$1.5M -> line 5:
        # 6.50 + 2.35 x 250,000/500,000 = 7.675%; tax 1,250,000 x 7.675% = 95,937.50.
        mid = compute_nyc_2(federal_taxable_income="1250000", gross_receipts="2000000", reviewed=True)
        self.assertEqual((mid["b37"], mid["rate_line"], mid["b38"]),
                         (Decimal("7.675"), 5, Decimal("95937.50")))
        # 2,500,000 with 32% allocation: allocated 800,000 < $1M, unallocated $2M-$3M -> line 4:
        # 6.50 + 2.35 x 500,000/1,000,000 = 7.675%; tax 800,000 x 7.675% = 61,400.
        part = compute_nyc_2(federal_taxable_income="2500000", gross_receipts="10000000",
                             business_allocation_percent="32", nyc_receipts="3200000", reviewed=True)
        self.assertEqual((part["b32a"], part["b37"], part["rate_line"], part["b38"], part["3"]),
                         (Decimal("800000.00"), Decimal("7.675"), 4, Decimal("61400.00"), Decimal("1500.00")))
        # 2,500,000 with 48% allocation: allocated 1,200,000 -> line 6: max(7.675, 7.44) = 7.675%.
        both = compute_nyc_2(federal_taxable_income="2500000", gross_receipts="10000000",
                              business_allocation_percent="48", nyc_receipts="4800000", reviewed=True)
        self.assertEqual((both["b32a"], both["b37"], both["rate_line"], both["b38"]),
                         (Decimal("1200000.00"), Decimal("7.675"), 6, Decimal("92100.00")))
        # 1,800,000 with 60% allocation: allocated 1,080,000 -> line 5: 6.50 + 2.35 x 80,000/500,000 = 6.876%.
        fifth = compute_nyc_2(federal_taxable_income="1800000", gross_receipts="2000000",
                              business_allocation_percent="60", nyc_receipts="1200000", reviewed=True)
        self.assertEqual((fifth["b32a"], fifth["b37"], fifth["rate_line"]),
                         (Decimal("1080000.00"), Decimal("6.876"), 5))
        # Upper limits: unallocated >= $3M -> line 2; allocated >= $1.5M -> line 3 (both 8.850%).
        top = compute_nyc_2(federal_taxable_income="3500000", gross_receipts="5000000",
                            business_allocation_percent="20", nyc_receipts="700000", reviewed=True)
        self.assertEqual((top["b32a"], top["b37"], top["rate_line"]),
                         (Decimal("700000.00"), Decimal("8.850"), 2))
        alloc_top = compute_nyc_2(federal_taxable_income="2200000", gross_receipts="3000000",
                                  business_allocation_percent="70", nyc_receipts="1540000", reviewed=True)
        self.assertEqual((alloc_top["b32a"], alloc_top["b37"], alloc_top["rate_line"]),
                         (Decimal("1540000.00"), Decimal("8.850"), 3))
        # Financial corporation: 9.000% (line 13).
        fin = compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000",
                            financial_corporation=True, reviewed=True)
        self.assertEqual((fin["b37"], fin["rate_line"], fin["b38"]),
                         (Decimal("9.000"), 13, Decimal("9000.00")))
        # Allocation percentage is rounded to 0.0001 of a percentage point (33.33335 -> 33.3334%).
        alloc = compute_nyc_2(federal_taxable_income="1000000", gross_receipts="3000000",
                              business_allocation_percent="33.33335", nyc_receipts="1000000", reviewed=True)
        self.assertEqual(alloc["b32a"], Decimal("333334.00"))

    def test_2_qualified_manufacturing_rates(self):
        low = compute_nyc_2(federal_taxable_income="9000000", gross_receipts="9000000",
                            qualified_manufacturing=True, reviewed=True)
        self.assertEqual((low["b37"], low["rate_line"]), (Decimal("4.425"), 7))
        # 15M at 100%: allocated 15M in [10M, 20M), unallocated < 20M -> line 11:
        # 4.425 + 4.425 x 5M/10M = 6.6375 -> 6.638%.
        mid = compute_nyc_2(federal_taxable_income="15000000", gross_receipts="15000000",
                            qualified_manufacturing=True, reviewed=True)
        self.assertEqual((mid["b37"], mid["rate_line"]), (Decimal("6.638"), 11))
        # 25M with 24% allocation: allocated 6M < 10M, unallocated in [20M, 40M) -> line 10:
        # 4.425 + 4.425 x 5M/20M = 5.53125 -> 5.531%.
        u10 = compute_nyc_2(federal_taxable_income="25000000", gross_receipts="30000000",
                            business_allocation_percent="24", nyc_receipts="7200000",
                            qualified_manufacturing=True, reviewed=True)
        self.assertEqual((u10["b32a"], u10["b37"], u10["rate_line"]),
                         (Decimal("6000000.00"), Decimal("5.531"), 10))
        # 25M with 48% allocation: allocated 12M -> line 12: max(5.53125, 5.31) = 5.531%.
        b12 = compute_nyc_2(federal_taxable_income="25000000", gross_receipts="30000000",
                            business_allocation_percent="48", nyc_receipts="14400000",
                            qualified_manufacturing=True, reviewed=True)
        self.assertEqual((b12["b32a"], b12["b37"], b12["rate_line"]),
                         (Decimal("12000000.00"), Decimal("5.531"), 12))
        # 40M unallocated -> line 8; 25M at 80% (allocated 20M) -> line 9; both 8.850%.
        u8 = compute_nyc_2(federal_taxable_income="40000000", gross_receipts="50000000",
                            qualified_manufacturing=True, reviewed=True)
        self.assertEqual((u8["b37"], u8["rate_line"]), (Decimal("8.850"), 8))
        u9 = compute_nyc_2(federal_taxable_income="25000000", gross_receipts="30000000",
                           business_allocation_percent="80", nyc_receipts="24000000",
                           qualified_manufacturing=True, reviewed=True)
        self.assertEqual((u9["b32a"], u9["b37"], u9["rate_line"]),
                         (Decimal("20000000.00"), Decimal("8.850"), 9))

    def test_2_schedule_b_lines_and_overrides(self):
        r = compute_nyc_2(federal_taxable_income="100000", gross_receipts="200000",
                          b2_alien_dividends="1000", b4_dividends="2000", b6_federal_income_taxes="3000",
                          b7_nys_franchise_taxes="400", b8_nyc_taxes="300", b11_acrs_depreciation="200",
                          b14_other_additions="100", b16_pre_1966_gain="500", b17_tax_refunds="150",
                          b18_280c_wages="50", b19_pre_acrs_depreciation="75", b20_other_subtractions="25",
                          b23_qualified_banks="1200", b25_investment_income="4000", b27_excess_interest="500",
                          b29_investment_addback="300", b33_pnolc_subtraction="900", b35_nol_deduction="1000",
                          business_allocation_percent="50", nyc_receipts="100000", reviewed=True)
        self.assertEqual((r["b15"], r["b21"], r["b22"], r["b24"], r["b26"], r["b28"], r["b30"]),
                         tuple(Decimal(x) for x in ("107000.00", "800.00", "106200.00", "105000.00",
                                                    "101000.00", "101500.00", "101800.00")))
        self.assertEqual((r["b32a"], r["b34"], r["b36"], r["b37"], r["b38"]),
                         (Decimal("50900.00"), Decimal("50000.00"), Decimal("49000.00"), Decimal("6.500"),
                          Decimal("3185.00")))
        self.assertEqual((r["hca"], r["hd"], r["ha"], r["hb"]),
                         (Decimal("101800.00"), Decimal("50900.00"), Decimal("6.500"), 1))
        self.assertNotIn("b32b", r)
        self.assertNotIn("hcb", r)
        # Line 32b replaces 32a for line 34 and Schedule H line D: 2.5M at 32% = 800k; 32b = 1.5M -> 8.850% line 3.
        override = compute_nyc_2(federal_taxable_income="2500000", gross_receipts="10000000",
                                 business_allocation_percent="32", nyc_receipts="3200000",
                                 line_32b="1500000", reviewed=True)
        self.assertEqual((override["b32a"], override["b32b"], override["b34"], override["b36"],
                          override["b37"], override["rate_line"], override["b38"], override["hd"]),
                         (Decimal("800000.00"), Decimal("1500000.00"), Decimal("1500000.00"),
                          Decimal("1500000.00"), Decimal("8.850"), 3, Decimal("132750.00"), Decimal("1500000.00")))
        # Schedule H line Cb replaces line 30 for the rate only: line 30 2.5M -> Cb 1.8M;
        # allocated 1.2M < $2M unallocated limit -> line 5: 6.50 + 2.35 x 200,000/500,000 = 7.440%.
        cb = compute_nyc_2(federal_taxable_income="2500000", gross_receipts="10000000",
                           business_allocation_percent="48", nyc_receipts="4800000",
                           unallocated_income_override="1800000", reviewed=True)
        self.assertEqual((cb["b30"], cb["hca"], cb["hcb"], cb["hd"], cb["b37"], cb["rate_line"]),
                         (Decimal("2500000.00"), Decimal("2500000.00"), Decimal("1800000.00"),
                          Decimal("1200000.00"), Decimal("7.440"), 5))

    def test_2_capital_base_and_short_period(self):
        # Part 1: average assets 10M, real property/securities 1M, FMV 2M -> adjusted assets 11M;
        # liabilities 2M -> capital 9M; investment capital 1.5M -> business capital 7.5M; addback 500k -> line 11 8M.
        r = compute_nyc_2(federal_taxable_income="100000", gross_receipts="200000",
                          total_assets_begin="8000000", total_assets_end="12000000",
                          real_property_securities_begin="1000000", real_property_securities_end="1000000",
                          real_property_fmv_begin="2000000", real_property_fmv_end="2000000",
                          total_liabilities_begin="1000000", total_liabilities_end="3000000",
                          investment_capital="1500000", investment_capital_addback="500000",
                          general_business_capital="20000000", reviewed=True)
        self.assertEqual((r["k1"], r["k2"], r["k3"], r["k4"], r["k5"], r["k6"], r["k7"], r["k8"], r["k9"],
                          r["k10"], r["k11"]),
                         tuple(Decimal(x) for x in ("10000000.00", "1000000.00", "9000000.00", "2000000.00",
                                                    "11000000.00", "2000000.00", "9000000.00", "1500000.00",
                                                    "7500000.00", "500000.00", "8000000.00")))
        # General business capital 20,000,000 x 0.15% = 30,000 - 10,000 = 20,000 (Schedule A line 2).
        self.assertEqual((r["c1a"], r["c1b"], r["c2a"], r["c2b"], r["c3a"], r["c3b"], r["c4"], r["c5"],
                          r["2"], r["4"]),
                         tuple(Decimal(x) for x in ("20000000.00", "30000.00", "0.00", "0.00", "0.00", "0.00",
                                                    "30000.00", "20000.00", "20000.00", "20000.00")))
        # Insurance and utility capital 4,000,000 x 0.075% = 3,000; income tax 6,500 is still the largest.
        ins = compute_nyc_2(federal_taxable_income="100000", gross_receipts="200000",
                            insurance_utility_capital="4000000", reviewed=True)
        self.assertEqual((ins["c2a"], ins["c2b"], ins["c4"], ins["c5"], ins["2"], ins["4"]),
                         tuple(Decimal(x) for x in ("4000000.00", "3000.00", "3000.00", "0.00", "0.00", "6500.00")))
        # $10,000,000 maximum tax on capital base (Schedule A line 2): 10,000,000,000 x 0.15% = 15,000,000 - 10,000.
        big = compute_nyc_2(federal_taxable_income="0", gross_receipts="10000",
                            general_business_capital="10000000000", reviewed=True)
        self.assertEqual((big["c1a"], big["c1b"], big["c5"], big["2"], big["4"]),
                         tuple(Decimal(x) for x in ("10000000000.00", "15000000.00", "14990000.00",
                                                    "10000000.00", "10000000.00")))
        # Negative general business capital enters zero on lines 1a and 1b.
        neg = compute_nyc_2(federal_taxable_income="0", gross_receipts="10000",
                            general_business_capital="-5000000", reviewed=True)
        self.assertEqual((neg["c1a"], neg["c1b"], neg["c5"]), (Decimal("0.00"), Decimal("0.00"), Decimal("0.00")))
        # Cooperative housing: line 3a = Part 1 line 11 x 50% x 0.04%; 6-month short period prorates
        # lines 1a, 2a and 3a by 6/12 and reduces the annualized fixed dollar minimum by 50%.
        co = compute_nyc_2(federal_taxable_income="0", gross_receipts="100000",
                           total_assets_begin="3000000", total_assets_end="3000000",
                           business_allocation_percent="50", nyc_receipts="100000",
                           cooperative_housing=True, short_period_months=6, reviewed=True)
        self.assertEqual((co["k11"], co["c1a"], co["c2a"], co["c3a"], co["c3b"], co["c4"], co["c5"],
                          co["3"]),
                         tuple(Decimal(x) for x in ("3000000.00", "0.00", "0.00", "750000.00", "300.00",
                                                    "300.00", "0.00", "37.50")))
        # 9-month short period: receipts 100,000 annualized to 133,333 -> 75 x 25% = 18.75;
        # capital 8,000,000 x 9/12 x 0.15% = 9,000 -> less the $10,000 exclusion is zero.
        nine = compute_nyc_2(federal_taxable_income="0", gross_receipts="100000", nyc_receipts="100000",
                              general_business_capital="8000000", short_period_months=9, reviewed=True)
        self.assertEqual((nine["3"], nine["c1a"], nine["c1b"], nine["c4"], nine["c5"]),
                         (Decimal("18.75"), Decimal("6000000.00"), Decimal("9000.00"), Decimal("9000.00"),
                          Decimal("0.00")))
        # REIT/RIC enter zero on Part 3 line 4 and Schedule A line 2.
        reit = compute_nyc_2(federal_taxable_income="0", gross_receipts="10000",
                             general_business_capital="8000000", reit_or_ric=True, reviewed=True)
        self.assertEqual((reit["c1b"], reit["c4"], reit["c5"], reit["2"]),
                         (Decimal("12000.00"), Decimal("0.00"), Decimal("0.00"), Decimal("0.00")))

    def test_2_credits_prepayments_and_remittance(self):
        r = compute_nyc_2(federal_taxable_income="300000", gross_receipts="300000",
                          first_installment="2000", nyc400_payment="3000", estimated_notice_1="1000",
                          estimated_notice_2="1000", extension_payment="500", prior_year_overpayment="500",
                          nyc_rent="24000", total_assets="150000", reviewed=True)
        self.assertEqual((r["b38"], r["4"], r["13"], r["14"], r["15"], r["20"], r["21"], r["23"], r["24"]),
                         tuple(Decimal(x) for x in ("19500.00", "19500.00", "8000.00", "11500.00", "0.00",
                                                    "11500.00", "24000.00", "300000.00", "150000.00")))
        c = compute_nyc_2(federal_taxable_income="300000", gross_receipts="300000", ubt_paid_credit="1000",
                          credit_reap="500", credit_lmreap="250", first_installment="20000", interest="100",
                          additional_charges="50", underpayment_penalty="25", refund_requested="1000",
                          credited_to_next_year="1075", reviewed=True)
        self.assertEqual((c["4"], c["6"], c["7"], c["9"], c["12"], c["14"], c["15"], c["17"], c["18"],
                          c["19a"], c["19b"], c["20"]),
                         tuple(Decimal(x) for x in ("19500.00", "18500.00", "500.00", "250.00", "17750.00",
                                                    "0.00", "2250.00", "175.00", "2075.00", "1000.00", "1075.00",
                                                    "0.00")))
        # Charges above the overpayment: line 15 250 less line 17 400 -> line 20 is the 150 excess.
        owed = compute_nyc_2(federal_taxable_income="300000", gross_receipts="300000",
                             first_installment="19750", interest="300", additional_charges="100", reviewed=True)
        self.assertEqual((owed["14"], owed["15"], owed["17"], owed["18"], owed["19a"], owed["20"]),
                         tuple(Decimal(x) for x in ("0.00", "250.00", "400.00", "0.00", "0.00", "150.00")))
        # Amended return uses line H only.
        amended = compute_nyc_2(federal_taxable_income="300000", gross_receipts="300000",
                                amended_return=True, amended_payments="5000", reviewed=True)
        self.assertEqual((amended["13"], amended["14"]), (Decimal("5000.00"), Decimal("14500.00")))

    def test_2_refusals_and_loss(self):
        loss = compute_nyc_2(federal_taxable_income="-50000", gross_receipts="10000", reviewed=True)
        self.assertEqual((loss["b36"], loss["b38"], loss["nol_loss"], loss["1"], loss["3"], loss["4"]),
                         (Decimal("-50000.00"), Decimal("0.00"), Decimal("50000.00"), Decimal("0.00"),
                          Decimal("25.00"), Decimal("25.00")))
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000", reviewed=True)
        with ON:
            with self.assertRaisesRegex(ValueError, "must be reviewed"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000")
            with self.assertRaisesRegex(ValueError, "more than 100"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000",
                              business_allocation_percent="100.0001", nyc_receipts="1", reviewed=True)
            with self.assertRaisesRegex(ValueError, "cannot be negative"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000",
                              business_allocation_percent="-1", reviewed=True)
            with self.assertRaisesRegex(ValueError, "percentage"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000",
                              business_allocation_percent="oops", reviewed=True)
            with self.assertRaisesRegex(ValueError, "Enter NYC receipts"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000",
                              business_allocation_percent="50", reviewed=True)
            with self.assertRaisesRegex(ValueError, "cannot be negative"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="-1", reviewed=True)
            with self.assertRaisesRegex(ValueError, "Credits exceed the tax"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000", credit_reap="7000", reviewed=True)
            with self.assertRaisesRegex(ValueError, "UBT paid credit exceeds"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000", ubt_paid_credit="7000", reviewed=True)
            with self.assertRaisesRegex(ValueError, "whole number"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000", short_period_months=12, reviewed=True)
            with self.assertRaisesRegex(ValueError, "Part 2"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000",
                              cooperative_housing=True, general_business_capital="1000000", reviewed=True)
            with self.assertRaisesRegex(ValueError, "line H only"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000",
                              amended_return=True, amended_payments="100", first_installment="50", reviewed=True)
            with self.assertRaisesRegex(ValueError, "amended returns only"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000",
                              amended_payments="100", reviewed=True)
            with self.assertRaisesRegex(ValueError, "add up to the overpayment"):
                compute_nyc_2(federal_taxable_income="300000", gross_receipts="300000", first_installment="20000",
                              refund_requested="100", credited_to_next_year="100", reviewed=True)
            with self.assertRaisesRegex(ValueError, "dollar amount"):
                compute_nyc_2(federal_taxable_income="100000", gross_receipts="100000", line_32b="oops", reviewed=True)

    def test_entry_screens_run_the_new_forms(self):
        with ON:
            self.assertIn("NY NYC-202S", entry_states.FORMS)
            self.assertIn("NY NYC-204", entry_states.FORMS)
            self.assertIn("NY NYC-2", entry_states.FORMS)
            result = entry_states.compute("NY NYC-202S", {"net_profit": "60000", "gross_receipts": "60000", "reviewed": "1"})
            self.assertEqual(result["16"] if "16" in result else result["6"], Decimal("1800.00"))
            fields = {f.name for f in entry_states.fields("NY NYC-2S")}
            self.assertIn("federal_taxable_income", fields)
            self.assertIn("qualified_manufacturing", fields)
            full = {f.name for f in entry_states.fields("NY NYC-2")}
            for name in ("federal_taxable_income", "business_allocation_percent", "cooperative_housing", "line_32b"):
                self.assertIn(name, full)
            two = entry_states.compute("NY NYC-2", {"federal_taxable_income": "100000", "gross_receipts": "200000",
                                                     "reviewed": "1"})
            self.assertEqual((two["4"], two["b37"]), (Decimal("6500.00"), Decimal("6.500")))
            with self.assertRaisesRegex(ValueError, "required"):
                entry_states.compute("NY NYC-202S", {"gross_receipts": "60000", "reviewed": "1"})


class NycBusinessPinsAndPrint(unittest.TestCase):
    FILES = ("nyc-202_2025.pdf", "nyc-202-instr_2025.pdf", "nyc-202s_2025.pdf", "nyc-202s-instr_2025.pdf",
             "nyc-204_2025.pdf", "nyc-204-instr_2025.pdf", "nyc-2_2025.pdf", "nyc-2-instr_2025.pdf",
             "nyc-2s_2025.pdf", "nyc-2s_instr_2025.pdf")
    KEYS = ("NY-NYC202S", "NY-NYC202", "NY-NYC204", "NY-NYC2", "NY-NYC2S")

    def _pins(self):
        data = json.loads((ROOT / "data" / "ny-2025-sources-sha256.json").read_text(encoding="utf-8"))
        return {row["file"]: row["sha256"] for row in data["files"]}

    def test_official_pdfs_match_the_pins(self):
        pins = self._pins()
        for name in self.FILES:
            self.assertIn(name, pins)
            path = REFS / name
            self.assertTrue(path.exists(), name)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), pins[name], name)

    def test_maps_are_pinned_and_printable(self):
        pins = set(self._pins().values())
        for key in self.KEYS:
            data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
            self.assertEqual(entry_states.FORMS[data["form"]].code, "NY")
            self.assertIn(data["sha256"], pins, key)
            self.assertTrue(data["lines"], key)
            boxes = [json.dumps(box) for box in data["lines"].values()]
            self.assertEqual(len(boxes), len(set(boxes)), f"{key}: two lines share a box")

    def test_rendered_forms_show_the_printed_amounts(self):
        pins = self._pins()
        files = []
        for name in ("nyc-202s_2025.pdf", "nyc-202_2025.pdf", "nyc-204_2025.pdf", "nyc-2_2025.pdf", "nyc-2s_2025.pdf"):
            path = REFS / name
            files.append(path)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), pins[name], name)
        with ON:
            cases = [
                ("NY NYC-202S", compute_nyc_202s(net_profit="112500", gross_receipts="112500", reviewed=True),
                 ("112500", "10000", "102500", "5000", "97500", "3900", "2925", "975")),
                ("NY NYC-202", compute_nyc_202(business_income="300000", credit_reap="1000", credit_race="500",
                                               estimated_payments="8000", gross_receipts="300000", reviewed=True),
                 ("300000", "10000", "290000", "5000", "285000", "11400", "11400", "1000", "500", "9900", "1900")),
                ("NY NYC-204", compute_nyc_204(business_income="300000", active_partners=2, ubt_paid_credit="1000",
                                               credit_lmreap="500", estimated_payments="2000", interest="100",
                                               gross_receipts="300000", total_assets="150000", reviewed=True),
                 ("300000", "20000", "280000", "5000", "275000", "11000", "1000", "500", "10000", "9500", "2000", "7500", "100", "7600")),
                ("NY NYC-2", compute_nyc_2(federal_taxable_income="2500000", gross_receipts="10000000",
                                           business_allocation_percent="48", nyc_receipts="4800000",
                                           general_business_capital="8000000", first_installment="1000",
                                           interest="100", reviewed=True),
                 ("92100", "1500", "91100", "91200", "3840000", "5760", "7.675", "1200000", "2500000")),
                ("NY NYC-2S", compute_nyc_2s(federal_taxable_income="100000", gross_receipts="200000",
                                             prepayments="7000", interest="100", reviewed=True),
                 ("6500", "7000", "500", "100", "400")),
            ]
            for key, result, wanted in cases:
                with self.subTest(key=key):
                    pdf, printed, missing = print_states.fill_set(key, files, result)
                    self.assertTrue(printed, key)
                    self.assertEqual(missing, [], key)
                    text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
                    self.assertIn("TAXORA REVIEW COPY", text)
                    for value in wanted:
                        self.assertIn(value, text, f"{key}: {value}")


if __name__ == "__main__":
    unittest.main()
