"""Form 1041 (2025) return set (taxora/form1041_return.py), hand-checked.

Sources: i1041--2025.pdf (Schedule B line 1; page 1 lines 17-30; Schedule G),
i1041sd--2025.pdf (Part V), i1041si--2025.pdf (line 1, line 54), i8960--2025.pdf
(estates and trusts, lines 18-21), i1041sk1--2025.pdf.
"""

import unittest
from decimal import Decimal as D

from taxora.form1041_chain import compute_page1, schedule_b_line1
from taxora.form1041_return import build

ZEROS = dict(business_income="0", rents_royalties="0", farm_income="0", ordinary_gain="0",
             other_income="0", interest_expense="0", charitable="0",
             attorney_accountant_fees="0", other_deductions="0", nol_deduction="0",
             estate_tax_deduction="0", qbi_deduction="0", inversion_gain="0",
             excess_inclusions="0", other_schedule_g_taxes="0")
PART2 = {"10": "8000", "11": "0", "13": "0", "14": "0", "15": "0", "16": "0", "17": "0",
         "18a": "0", "18b": "0", "18c": "0"}


def complex_trust():
    """Complex trust: interest 5,000, dividends 20,000 (12,000 qualified), long-term gain
    30,000 allocated to corpus, taxes 1,000, fiduciary fees 4,000, a 10,000 discretionary
    distribution, 8,000 estimated tax paid."""
    page1 = dict(ZEROS, entity_type="other_trust", interest="5000",
                 ordinary_dividends="20000", capital_gain="30000", taxes="1000",
                 fiduciary_fees="4000", qualified_dividends_beneficiaries="4800",
                 qualified_dividends_estate="7200",
                 schedule_b=dict(tax_exempt_interest="0", net_gain_schedule_d="0",
                                 schedule_a_line4="0", schedule_a_line5="0",
                                 page1_line4_gain="30000", accounting_income="20000",
                                 required_current="0", other_distributions="10000",
                                 tax_exempt_in_distributions="0"))
    return {
        "page1": page1,
        "schedule_d": {"long_rows": {"9": {"d": "50000", "e": "20000", "g": "0"}}},
        "schedule_i": {"capital_gain_rates": "from_part_v"},
        "schedule_g": {"part1": {"1b": "0", "1d": "0", "2a": "0", "2b": "0", "2c": "0",
                                 "2d": "0", "6a": "0", "6b": "0", "6c": "0", "7": "0",
                                 "8": "0"},
                       "part2": PART2},
        "form8960": {"nii": "50000", "deductions_18b": "10000", "agi": "39900"},
        "k1": {"classes": {"interest": "4000", "ordinary_dividends": "16000",
                           "qualified_dividends": "9600"},
               "beneficiaries": [{"name": "B", "required_current": "0",
                                  "other_amounts": "10000"}]},
    }


class ComplexTrust(unittest.TestCase):
    def test_schedule_a_worksheet_sets_page1_line13(self):
        q = complex_trust()
        q.pop("k1")
        q["schedule_a"] = {"entity_type": "complex_trust", "paid_or_set_aside": "4000",
                           "tax_exempt_income": "0", "gross_income": "55000"}
        q["page1"]["charitable"] = "0"
        r = build(q)
        direct = complex_trust()
        direct.pop("k1")
        direct["page1"]["charitable"] = "4000"
        d = build(direct)
        self.assertEqual(r["schedule_a"]["7"], D("4000.00"))
        self.assertEqual(r["schedule_a"]["page1_line13"], D("4000.00"))
        self.assertEqual(r["page1"]["16"], D("9000.00"))  # taxes 1,000 + fees 4,000 + charity 4,000
        self.assertEqual(r["page1"], d["page1"])
        both = complex_trust()
        both["page1"]["charitable"] = "4000"
        both["schedule_a"] = dict(q["schedule_a"])
        with self.assertRaisesRegex(ValueError, "schedule_a"):
            build(both)

    def _schedule_a_q(self):
        q = complex_trust()
        q.pop("k1")
        q["page1"]["charitable"] = "0"
        q["schedule_a"] = {"entity_type": "other_trust", "paid_or_set_aside": "11000",
                           "corpus_gains_to_charity": "1000", "tax_exempt_income": "5500",
                           "gross_income": "55000"}
        return q

    def test_schedule_b_lines_two_four_five_from_schedule_a(self):
        q = self._schedule_a_q()
        q["schedule_b_from_schedule_a"] = {
            "line2": {"tax_exempt_interest_received": "3000", "section_212_allocable": "100",
                      "interest_expense_allocable": "100"},
            "line4": {"section_1202_allocable": "100"},
            "line5": {"charity_gain_in_accounting_income": "4000",
                      "dni_income_items": "40000", "section_1202_allocable": "50"},
        }
        r = build(q)
        sa = r["schedule_a"]
        # Line 2: 11,000 x 5,500 / 55,000 = 1,100; line 5 = 9,900 + 1,000 = 10,900; line 7 10,900.
        self.assertEqual((sa["2"], sa["5"], sa["7"]),
                         (D("1100.00"), D("10900.00"), D("10900.00")))
        # Page 1 line 16 = taxes 1,000 + fees 4,000 + charity 10,900.
        self.assertEqual(r["page1"]["16"], D("15900.00"))
        sb = r["page1"]["schedule_b"]
        support = r["schedule_b_from_schedule_a"]
        # Line 2: 3,000 - (1,100 + 100 + 100) = 1,700.
        self.assertEqual(support["line2"], {"field": "tax_exempt_interest", "value": D("1700.00")})
        # Line 4: 1,000 - 100 = 900. Line 5: 11,000 x 4,000 / 40,000 = 1,100 - 50 = 1,050.
        self.assertEqual(support["line4"], {"field": "schedule_a_line4", "value": D("900.00")})
        self.assertEqual(support["line5"], {"field": "schedule_a_line5", "value": D("1050.00")})
        # Page 1 line 17 39,100 + 1,700 + 900 + 1,050 - 30,000 corpus gain = 12,750 DNI.
        self.assertEqual((sb["1"], sb["7"], sb["15"]),
                         (D("39100.00"), D("12750.00"), D("10000.00")))
        # The caller's nested schedule_b dict is not changed.
        self.assertEqual(q["page1"]["schedule_b"]["tax_exempt_interest"], "0")

    def test_schedule_b_line5_instrument_path_in_build(self):
        q = self._schedule_a_q()
        q["schedule_b_from_schedule_a"] = {
            "line5": {"instrument_amount": "1200", "section_1202_allocable": "100"}}
        r = build(q)
        self.assertEqual(r["schedule_b_from_schedule_a"],
                         {"line5": {"field": "schedule_a_line5", "value": D("1100.00")}})
        # DNI = 39,100 + 0 line 2 + 0 line 4 + 1,100 line 5 - 30,000 corpus gain = 10,200.
        self.assertEqual(r["page1"]["schedule_b"]["7"], D("10200.00"))

    def test_schedule_b_worksheet_conflicts_and_unknowns(self):
        for target, cfg in (("schedule_a_line4", {"line4": {}}),
                            ("schedule_a_line5", {"line5": {"instrument_amount": "0"}}),
                            ("tax_exempt_interest", {"line2": {"tax_exempt_interest_received": "5000"}})):
            q = self._schedule_a_q()
            q["page1"]["schedule_b"][target] = "500"
            q["schedule_b_from_schedule_a"] = cfg
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "both directly"):
                build(q)
        q = complex_trust()
        q.pop("k1")
        q["schedule_b_from_schedule_a"] = {"line4": {}}
        with self.assertRaisesRegex(ValueError, r"needs q\['schedule_a'\]"):
            build(q)
        q = self._schedule_a_q()
        q["schedule_b_from_schedule_a"] = {"line9": {}}
        with self.assertRaisesRegex(ValueError, "Unknown schedule_b_from_schedule_a"):
            build(q)
        q = self._schedule_a_q()
        q["schedule_b_from_schedule_a"] = {"line4": {"extra": "1"}}
        with self.assertRaisesRegex(ValueError, "Unknown schedule_b_from_schedule_a.line4"):
            build(q)
        q = self._schedule_a_q()
        q["page1"].pop("schedule_b")
        q["schedule_b_from_schedule_a"] = {"line4": {}}
        with self.assertRaisesRegex(ValueError, r"needs page1\['schedule_b'\]"):
            build(q)
        q = self._schedule_a_q()
        q["schedule_b_from_schedule_a"] = {"line5": {"instrument_amount": "1", "dni_income_items": "1"}}
        with self.assertRaisesRegex(ValueError, "not both"):
            build(q)
        q = self._schedule_a_q()
        q["schedule_b_from_schedule_a"] = {"line5": {"charity_gain_in_accounting_income": "1"}}
        with self.assertRaisesRegex(ValueError, "needs instrument_amount"):
            build(q)
        q = self._schedule_a_q()
        q["schedule_b_from_schedule_a"] = {"line2": {}}
        with self.assertRaisesRegex(ValueError, "needs tax_exempt_interest_received"):
            build(q)

    def test_return_set(self):
        r = build(complex_trust())
        p = r["page1"]
        # Line 9 = 5,000 + 20,000 + 30,000; line 16 = 1,000 + 4,000.
        self.assertEqual((p["9"], p["16"], p["17"]), (D("55000.00"), D("5000.00"),
                                                    D("50000.00")))
        # Schedule B: line 1 50,000, line 6 -30,000, DNI 20,000; line 15 = 10,000.
        sb = p["schedule_b"]
        self.assertEqual((sb["1"], sb["6"], sb["7"], sb["15"]),
                         (D("50000.00"), D("-30000.00"), D("20000.00"), D("10000.00")))
        # Line 23 = 50,000 - 10,000 - 100.
        self.assertEqual(p["23"], D("39900.00"))
        # Part V: 0% on 550, 15% on 12,650 (1,897.50), 20% on 24,000 (4,800),
        # rate schedule on 2,700 (270): 6,967.50, less than 12,749.50 on 39,900.
        self.assertEqual(p["schedule_g_1a_method"], "Schedule D Part V")
        g = r["schedule_g"]
        self.assertEqual(g["1a"], D("6967.50"))
        # Schedule I: line 1 = page 1 line 17; deduction 10,000; line 27 40,000;
        # exemption 30,700 (no phase-out); line 49 9,300; at capital gain rates the
        # tentative tax is below line 53 (6,967.50), so line 54 and Schedule G 1c are 0.
        si = r["schedule_i"]
        self.assertEqual((si["part_i"]["1"], si["24"], si["27"], si["49"], si["54"]),
                         (D("50000.00"), D("10000.00"), D("40000.00"), D("9300.00"),
                          D("0.00")))
        # Part IV: 0% on 3,250 - 2,700 = 550, 15% on 8,750 = 1,312.50 (line 50).
        self.assertEqual(si["50"], D("1312.50"))
        self.assertEqual(g["1c"], D("0.00"))
        # Form 8960: 18c 40,000; 19c 39,900 - 15,650 = 24,250; 3.8% = 921.50.
        self.assertEqual(g["5"], D("921.50"))
        self.assertEqual(g["9"], D("7889.00"))
        self.assertEqual((p["24"], p["26"], p["28"], p["29"], p["30b"]),
                         (D("7889.00"), D("8000.00"), D("0.00"), D("111.00"), D("111.00")))
        k = r["k1"]["k1"][0]
        self.assertEqual((k["1"], k["2a"], k["2b"]),
                         (D("2000.00"), D("8000.00"), D("4800.00")))

    def test_line_2b1_must_match_k1_box_2b(self):
        q = complex_trust()
        q["page1"] = dict(q["page1"], qualified_dividends_beneficiaries="5000",
                          qualified_dividends_estate="7000")
        with self.assertRaisesRegex(ValueError, "box 2b"):
            build(q)

    def test_k1_tier1_must_match_schedule_b_line9(self):
        q = complex_trust()
        q["k1"] = dict(q["k1"], beneficiaries=[{"name": "B", "required_current": "10000",
                                                "other_amounts": "0"}])
        with self.assertRaisesRegex(ValueError, "line 9"):
            build(q)

    def test_gain_rates_need_part_iv_inputs(self):
        q = complex_trust()
        q["schedule_i"] = {}
        with self.assertRaisesRegex(ValueError, "Part IV"):
            build(q)

    def test_carried_lines_are_not_entered(self):
        for bad in ({"schedule_g": {"part1": {"1c": "5"}, "part2": PART2}},
                    {"schedule_i": {"part_i": {"line1": "1"}}},
                    {"schedule_i": {"part_ii": {"page1_line4": "1"}}},
                    {"bogus": 1}):
            q = complex_trust()
            q.update(bad)
            with self.assertRaises(ValueError):
                build(q)


class ScheduleBLine1(unittest.TestCase):
    def test_general_rule(self):
        self.assertEqual(schedule_b_line1(line17="21049", line4="7000",
                                          entity_type="other_trust"), D("21049.00"))

    def test_both_losses_take_the_smaller_loss(self):
        self.assertEqual(schedule_b_line1(line17="-5000", line4="-3000",
                                          entity_type="other_trust"), D("-3000.00"))
        self.assertEqual(schedule_b_line1(line17="-2000", line4="-3000",
                                          entity_type="other_trust"), D("-2000.00"))

    def test_line17_loss_with_line4_gain_or_zero_is_zero(self):
        for line4 in ("0", "4000"):
            self.assertEqual(schedule_b_line1(line17="-5000", line4=line4,
                                              entity_type="other_trust"), D("0.00"))

    def test_simple_trust_corpus_dividends(self):
        self.assertEqual(schedule_b_line1(line17="15000", line4="0",
                                          entity_type="simple_trust",
                                          ordinary_dividends="5000",
                                          corpus_dividends="2000"), D("13000.00"))
        with self.assertRaisesRegex(ValueError, "simple trust only"):
            schedule_b_line1(line17="15000", line4="0", entity_type="other_trust",
                             ordinary_dividends="5000", corpus_dividends="2000")
        with self.assertRaisesRegex(ValueError, "line 2a"):
            schedule_b_line1(line17="15000", line4="0", entity_type="simple_trust",
                             ordinary_dividends="1000", corpus_dividends="2000")

    def test_simple_trust_through_page1(self):
        # Interest 10,000 + dividends 5,000 (2,000 extraordinary, to corpus): line 17 15,000,
        # Schedule B line 1 13,000 = DNI = line 15; line 23 = 15,000 - 13,000 - 300 = 1,700;
        # tax 10% = 170.
        p = compute_page1(**dict(
            ZEROS, entity_type="simple_trust", interest="10000", ordinary_dividends="5000",
            capital_gain="0", taxes="0", fiduciary_fees="0",
            qualified_dividends_beneficiaries="0", qualified_dividends_estate="0",
            schedule_b=dict(corpus_dividends="2000", tax_exempt_interest="0",
                            net_gain_schedule_d="0", schedule_a_line4="0",
                            schedule_a_line5="0", page1_line4_gain="0",
                            accounting_income="13000", required_current="13000",
                            other_distributions="0", tax_exempt_in_distributions="0")))
        self.assertEqual((p["schedule_b"]["1"], p["18"], p["23"], p["24"]),
                         (D("13000.00"), D("13000.00"), D("1700.00"), D("170.00")))

    def test_entered_line1_must_agree(self):
        with self.assertRaisesRegex(ValueError, "Schedule B line 1 must be"):
            compute_page1(**dict(
                ZEROS, entity_type="other_trust", interest="10000", ordinary_dividends="0",
                capital_gain="0", taxes="0", fiduciary_fees="0",
                qualified_dividends_beneficiaries="0", qualified_dividends_estate="0",
                schedule_b=dict(adjusted_total_income="9000", tax_exempt_interest="0",
                                net_gain_schedule_d="0", schedule_a_line4="0",
                                schedule_a_line5="0", page1_line4_gain="0",
                                accounting_income="10000", required_current="0",
                                other_distributions="0", tax_exempt_in_distributions="0")))


class EsbtTrustReturn(unittest.TestCase):
    def test_esbt_niit_and_schedule_g_line5(self):
        import copy
        q = complex_trust()
        q.pop("form8960")
        q["form8960_esbt"] = dict(non_s_line8="50000", s_portion_nii="5000",
                                  deductions_line11="0", non_s_agi="39900",
                                  s_portion_net_income="10000", deductions_18b="10000",
                                  reviewed=True)
        r = build(q)
        g = r["schedule_g"]
        # 18a = 55,000; 18c = 45,000; 19a = 49,900; 19c = 34,250; 3.8% = 1,301.50.
        self.assertEqual((g["form8960"]["18a"], g["form8960"]["18c"],
                          g["form8960"]["19a"], g["form8960"]["19c"]),
                         (D("55000.00"), D("45000.00"), D("49900.00"), D("34250.00")))
        self.assertEqual((g["5"], g["1a"], r["page1"]["24"]),
                         (D("1301.50"), D("6967.50"), D("8269.00")))
        with self.assertRaisesRegex(ValueError, "not both"):
            q2 = copy.deepcopy(q)
            q2["form8960"] = {"nii": "50000", "deductions_18b": "10000", "agi": "39900"}
            build(q2)


    def test_coded_boxes_attach_to_k1_and_need_activity_statement(self):
        q = complex_trust()
        rows = [{"activity": "Rental 1", "code": "A", "beneficiary": "B", "amount": "100.00"}]
        q["k1"]["coded_boxes"] = {
            "totals": {"9": {"A": "100.00"}, "12": {"B": "0.00"}, "14": {"A": "50.00"}},
            "by_beneficiary": {"9": {"A": {"B": "100.00"}}, "12": {"B": {"B": "0.00"}},
                               "14": {"A": {"B": "50.00"}}},
            "box9_activity_statement": rows,
            "reviewed": True,
        }
        r = build(q)
        k = r["k1"]["k1"][0]
        self.assertEqual(k["coded"]["9"]["A"], D("100.00"))
        self.assertEqual(k["coded"]["12"]["B"], D("0.00"))
        self.assertEqual(k["coded"]["14"]["A"], D("50.00"))
        q = complex_trust()
        q["k1"]["coded_boxes"] = dict(
            totals={"9": {"A": "100.00"}}, by_beneficiary={"9": {"A": {"B": "100.00"}}},
            reviewed=True)
        with self.assertRaisesRegex(ValueError, "activity statement"):
            build(q)

    def test_coded_boxes_must_match_k1_beneficiaries_and_review(self):
        q = complex_trust()
        q["k1"]["coded_boxes"] = {
            "totals": {"14": {"A": "5.00"}}, "by_beneficiary": {"14": {"A": {"Other": "5.00"}}},
            "reviewed": True}
        with self.assertRaisesRegex(ValueError, "same beneficiaries as the K-1s"):
            build(q)
        q = complex_trust()
        q["k1"]["coded_boxes"] = {
            "totals": {"14": {"A": "5.00"}}, "by_beneficiary": {"14": {"A": {"B": "5.00"}}}}
        with self.assertRaisesRegex(ValueError, "reviewed"):
            build(q)

    def test_direct_boxes_attach_to_k1_and_tie_box_13a(self):
        q = complex_trust()
        rows = [{"activity": "Rental 1", "code": "A", "beneficiary": "B", "amount": "100.00"}]
        q["k1"]["direct_boxes"] = {
            "box10_total": "0.00", "box10_by_beneficiary": {"B": "0.00"},
            "final_year": False, "reviewed": True,
            "coded_totals": {"9": {"A": "100.00"}, "13": {"A": "0.00"}},
            "coded_by_beneficiary": {"9": {"A": {"B": "100.00"}}, "13": {"A": {"B": "0.00"}}},
            "box9_activity_statement": rows,
        }
        r = build(q)
        k = r["k1"]["k1"][0]
        self.assertEqual(k["9"], D("100.00"))          # sum of box 9 code detail
        self.assertEqual(k["10"], D("0.00"))
        self.assertEqual(k["13A"], D("0.00"))
        self.assertEqual(k["coded"]["9"]["A"], D("100.00"))

    def test_direct_box_13a_must_match_entered_estimated_credit(self):
        q = complex_trust()
        q["k1"]["beneficiaries"][0]["estimated_tax_credit"] = "5.00"
        q["k1"]["direct_boxes"] = {
            "box9_total": "0.00", "box9_by_beneficiary": {"B": "0.00"},
            "box10_total": "0.00", "box10_by_beneficiary": {"B": "0.00"},
            "final_year": False, "reviewed": True,
            "coded_totals": {"13": {"A": "0.00"}},
            "coded_by_beneficiary": {"13": {"A": {"B": "0.00"}}},
        }
        with self.assertRaisesRegex(ValueError, "differs"):
            build(q)

    def test_coded_and_direct_boxes_cannot_be_combined(self):
        q = complex_trust()
        q["k1"]["coded_boxes"] = {"totals": {}, "by_beneficiary": {}, "reviewed": True}
        q["k1"]["direct_boxes"] = {}
        with self.assertRaisesRegex(ValueError, "not both"):
            build(q)

class ScheduleAMinimalTrust(unittest.TestCase):
    """Hand-checked: 4,000 set aside, 1,000 of 10,000 interest tax-exempt (400 of line 2).

    Schedule A line 7 = 3,600 -> page 1 line 13. Line 17 = 10,000 - 3,600 = 6,400; line 21
    exemption 100; line 23 = 6,300; tax = 315 + 24% x (6,300 - 3,150) = 1,071 (2025 rate
    schedule). Form 8960 line 18b carries the charitable deduction (3,600), so line 19a = 6,400
    is under the $15,650 threshold and NIIT is 0. Estimated tax 8,000 -> overpayment 6,929.
    """

    def test_line7_reaches_page1_and_tax(self):
        z = dict(ZEROS)
        z.pop("charitable")
        page1 = dict(z, entity_type="other_trust", interest="10000", ordinary_dividends="0",
                     capital_gain="0", taxes="0", fiduciary_fees="0",
                     qualified_dividends_beneficiaries="0", qualified_dividends_estate="0",
                     no_distributions=True)
        r = build({
            "page1": page1,
            "schedule_a": dict(entity_type="other_trust", paid_or_set_aside="4000",
                               tax_exempt_income="1000", gross_income="10000"),
            "form8960": {"nii": "10000", "deductions_18b": "3600", "agi": "6400"},
            "schedule_g": {"part1": {"1b": "0", "1d": "0", "2a": "0", "2b": "0", "2c": "0",
                                     "2d": "0", "6a": "0", "6b": "0", "6c": "0", "7": "0",
                                     "8": "0"}, "part2": PART2},
        })
        self.assertEqual(r["schedule_a"]["7"], D("3600.00"))
        p = r["page1"]
        self.assertEqual((p["17"], p["21"], p["23"], p["24"], p["29"]),
                         (D("6400.00"), D("100.00"), D("6300.00"), D("1071.00"), D("6929.00")))
        self.assertEqual(r["schedule_g"]["form8960"]["19c"], D("0.00"))


class Form1041TFeed(unittest.TestCase):
    def _q(self):
        q = complex_trust()
        # 13,000 of DNI 20,000 is now distributed, so box 2b is 9,600 x 13/20 = 6,240.
        q["page1"].update(qualified_dividends_beneficiaries="6240", qualified_dividends_estate="5760")
        q["form1041t"] = {"allocated_total": "3000", "reviewed": True, "beneficiaries": [
            {"name": "B", "tin": "900-00-0001", "individual": True, "amount": "3000"}]}
        return q

    def test_allocation_flows_to_schedules_and_k1(self):
        q = self._q()
        out = build(q)
        self.assertEqual(out["schedule_g"]["11"], D("3000.00"))
        self.assertEqual(out["schedule_g"]["12"], D("5000.00"))  # 8,000 - 3,000
        self.assertEqual(out["page1"]["schedule_b"]["11"], D("13000.00"))  # 10,000 + 3,000
        self.assertEqual(out["k1"]["k1"][0]["13A"], D("3000.00"))
        self.assertEqual(out["k1"]["k1"][0]["tier2"], D("13000.00"))
        self.assertEqual(q["page1"]["schedule_b"]["other_distributions"], "10000")  # not mutated

    def test_refusals(self):
        entered = self._q()
        entered["schedule_g"]["part2"] = dict(PART2, **{"11": "3000"})
        unknown = self._q()
        unknown["form1041t"]["beneficiaries"][0]["name"] = "C"
        estate = self._q()
        estate["page1"]["entity_type"] = "decedent_estate"
        for q in (entered, unknown, estate):
            with self.assertRaises(ValueError):
                build(q)


if __name__ == "__main__":
    unittest.main()


class CurrentYearNol(unittest.TestCase):
    """Page 1 line 23 loss and Form 172 Part I for this year's NOL (i1041 2025 Line 23; f172
    Part I lines 1-24). Hand check: other trust with interest 2,000, a 20,000 trade loss,
    fiduciary fees 3,000, a 5,000 long-term capital loss (page 1 line 4 limited to 3,000), no
    distributions. Line 9 -21,000, line 16 3,000, line 17 -24,000, exemption 100, line 23
    -24,100. Form 172: line 1 -24,000; nonbusiness capital loss 5,000 (line 4 5,000); fees
    3,000 against interest 2,000 (line 9 1,000); line 16 5,000, line 19 3,000, line 20 2,000,
    line 22 3,000; line 24 = -24,000 + 1,000 + 3,000 = -20,000, an NOL of 20,000."""

    def q(self):
        page1 = dict(ZEROS, entity_type="other_trust", interest="2000",
                     ordinary_dividends="0", business_income="-20000", capital_gain="-3000",
                     taxes="0", fiduciary_fees="3000", qualified_dividends_beneficiaries="0",
                     qualified_dividends_estate="0", no_distributions=True)
        return {"page1": page1,
                "schedule_d": {"long_rows": {"9": {"d": "5000", "e": "10000", "g": "0"}}},
                "schedule_g": {"part1": {"1b": "0", "5": "0", "1d": "0", "2a": "0", "2b": "0", "2c": "0",
                                         "2d": "0", "6a": "0", "6b": "0", "6c": "0", "7": "0",
                                         "8": "0"},
                               "part2": dict(PART2, **{"10": "0"})}}

    def test_loss_and_nol(self):
        q = self.q()
        q["form172_part1"] = {"nonbusiness_capital_losses": "5000",
                              "nonbusiness_deductions": "3000", "nonbusiness_income": "2000"}
        r = build(q)
        p = r["page1"]
        self.assertEqual((p["17"], p["23_before_floor"], p["23_printed"], p["23"], p["24"]),
                         (D("-24000.00"), D("-24100.00"), D("-24100.00"), D("0.00"), D("0.00")))
        n = r["current_year_nol"]
        self.assertEqual((n["1"], n["9"], n["18"], n["19"], n["20"], n["22"], n["24"], n["nol"]),
                         (D("-24000.00"), D("1000.00"), D("5000.00"), D("3000"), D("2000.00"),
                          D("3000.00"), D("-20000.00"), D("20000.00")))
        self.assertFalse(r["current_year_nol_needs_form172_part1"])

    def test_loss_without_split_is_flagged(self):
        r = build(self.q())
        self.assertIsNone(r["current_year_nol"])
        self.assertTrue(r["current_year_nol_needs_form172_part1"])

    def test_unknown_input_refused(self):
        q = self.q()
        q["form172_part1"] = {"taxable_income": "1"}
        with self.assertRaisesRegex(ValueError, "Unknown Form 172"):
            build(q)

    def test_gain_year_has_no_nol(self):
        q = complex_trust()
        q["form172_part1"] = {}
        r = build(q)
        self.assertEqual(r["page1"]["23_printed"], r["page1"]["23"])
        self.assertEqual(r["current_year_nol"]["nol"], D("0"))
        self.assertFalse(r["current_year_nol_needs_form172_part1"])


class TierOneWithCharityOnTheReturn(unittest.TestCase):
    """26 CFR 1.662(b)-2 Example 1 as a whole return: 40,000 taxable interest, 10,000 tax-exempt, 50,000 paid to
    charity (Schedule A line 2 = 10,000, line 7 = 40,000), 30,000 required to A and 10,000 to B."""

    def q(self):
        q = {"page1": dict(ZEROS, entity_type="other_trust", interest="40000", ordinary_dividends="0", capital_gain="0",
                   taxes="0", fiduciary_fees="0", qualified_dividends_beneficiaries="0", qualified_dividends_estate="0",
                   schedule_b=dict(tax_exempt_interest="0", net_gain_schedule_d="0", schedule_a_line4="0", schedule_a_line5="0",
                                   page1_line4_gain="0", accounting_income="50000", required_current="30000",
                                   other_distributions="10000", tax_exempt_in_distributions="0")),
           "schedule_a": {"entity_type": "other_trust", "paid_or_set_aside": "50000", "tax_exempt_income": "10000",
                          "gross_income": "50000"},
           "schedule_b_from_schedule_a": {"line2": {"tax_exempt_interest_received": "10000", "section_212_allocable": "0",
                                                    "interest_expense_allocable": "0"}},
           "schedule_g": {"part1": {"1b": "0", "1d": "0", "2a": "0", "2b": "0", "2c": "0", "2d": "0", "6a": "0", "6b": "0",
                                    "5": "0", "6c": "0", "7": "0", "8": "0"}, "part2": dict(PART2, **{"10": "0"})},
           "k1": {"classes_before_charity": {"interest": "40000", "tax_exempt": "10000"}, "trust_income": "50000",
                  "beneficiaries": [{"name": "A", "required_current": "30000", "other_amounts": "0"},
                                    {"name": "B", "required_current": "0", "other_amounts": "10000"}]}}
        return q

    def test_regulation_example(self):
        r = build(self.q())
        sb, (a, b) = r["page1"]["schedule_b"], r["k1"]["k1"]
        # DNI with the charitable deduction is 0 (Schedule B line 15 is 0); tier 1 uses DNI without it (50,000),
        # with 20,000 (50,000 income less 30,000 required) of the charity spread over the classes.
        self.assertEqual((sb["7"], sb["15"], r["schedule_a"]["7"]), (D("0.00"), D("0.00"), D("40000.00")))
        self.assertEqual((a["1"], a["14A"], b["1"], b["14A"]), (D("24000.00"), D("6000.00"), D("0.00"), D("0.00")))

    def test_refusals(self):
        both = self.q()
        both["k1"]["classes"] = {"interest": "0"}
        with self.assertRaises(ValueError):
            build(both)
        within = self.q()
        within["page1"]["schedule_b"]["required_current"] = "0"
        within["page1"]["schedule_b"]["other_distributions"] = "40000"
        within["k1"]["beneficiaries"] = [{"name": "A", "required_current": "0", "other_amounts": "30000"},
                                         {"name": "B", "required_current": "0", "other_amounts": "10000"}]
        with self.assertRaises(ValueError):
            build(within)
