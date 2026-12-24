"""Hand-checked tests for California 2025 Schedule P (540NR) (taxora/state_ca_540nr_p.py).

Sources (data/ca-2025-sources-sha256.json): 2025-540nr-p.pdf and its instructions.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_ca_540nr_p import compute_540nr_p


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Schedule540NRPTests(unittest.TestCase):
    def test_part_year_itemizer(self):
        # Part I: property taxes 15,000 + ISO 300,000 = 315,000; taxable income 400,000 -> 21 = 715,000.
        # Exemption 92,749 - 25% x (715,000 - 347,808) = 92,749 - 91,798 = 951; 23 = 714,049; 24 = 49,983.43 -> 49,983.
        # Part II: California AGI 200,000 + ISO 100,000 = 300,000 (32). Itemized 60,000 less 15,000 = 45,000 (35);
        # 37 = 760,000; 38 = 0.3947; 39 = 17,761.50 -> 17,762; 40 = 282,238. 42 = 49,983 / 715,000 = 0.0699;
        # 43 = 19,728.44 -> 19,728; regular tax 15,000 -> AMT 4,728.
        r = compute_540nr_p(filing_status="single", itemized=True, part1={"3": "15000", "10": "300000", "15": "400000"},
                            part2={"25": "200000", "29": "100000", "33": "60000", "44": "15000"}, reviewed=True)
        self.assertEqual((r["21"], r["22"], r["24"], r["32"], r["35"], r["38"], r["39"], r["40"], r["42"], r["43"],
                          r["45"]),
                         (715000, 951, 49983, 300000, 45000, D("0.3947"), 17762, 282238, D("0.0699"), 19728, 4728))

    def test_standard_deduction_no_amt(self):
        # 21 = 5,540 + 60,000 = 65,540 < exemption 92,749: no tentative tax, lines 24 and 43 zero.
        r = compute_540nr_p(filing_status="single", part1={"1": "5540", "15": "60000"}, part2={"25": "30000"},
                            reviewed=True)
        self.assertEqual((r["21"], r["23"], r["24"], r["40"], r["43"], r["45"]), (65540, 0, 0, 30000, 0, 0))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(child_under_24=True), dict(part1={"3": "1"}),
                   dict(itemized=True, part1={"1": "1"}), dict(part2={"40": "1"}), dict(filing_status="x")):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_540nr_p(**dict(dict(filing_status="single", reviewed=True), **kw))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Wired540NRTests(unittest.TestCase):
    def test_form_540nr_line_71(self):
        from taxora.state_ca_540nr import compute_540nr
        # Single, federal AGI 500,000 (CA 200,000), standard deduction 5,706 -> line 19 = 494,294. ISO 300,000 in Part I
        # (100,000 of it California): 21 = 5,706 + 300,000 + 494,294 = 800,000; the exemption is phased out; 24 = 56,000;
        # 32 = 300,000 = 40; 42 = 0.0700; 43 = 21,000; line 71 = 43 - Form 540NR line 37.
        r = compute_540nr(filing_status="single", federal_agi="500000", ca_agi="200000",
                          amt_schedule={"part1": {"10": "300000"}, "part2": {"29": "100000"}}, reviewed=True)
        s = r["schedule_p_540nr"]
        self.assertEqual((s["1"], s["15"], s["21"], s["24"], s["40"], s["42"], s["43"]),
                         (5706, 494294, 800000, 56000, 300000, D("0.0700"), 21000))
        self.assertEqual((s["44"], r["71"]), (r["37"], max(D(21000) - r["37"], D(0))))
        with self.assertRaises(ValueError):
            compute_540nr(filing_status="single", federal_agi="1", ca_agi="1", amt="5", amt_schedule={}, reviewed=True)
