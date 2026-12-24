"""Hand-checked tests for Illinois 2025 Form IL-1041 (taxora/state_il_1041.py).

Sources (data/il-2025-sources-sha256.json): il-1041.pdf and il-1041-instr.pdf (line 31 $1,000 standard exemption and
the $250,000 limit, line 34 1.5%, line 42 4.95%).
"""
import unittest

from taxora import release_scope
from decimal import Decimal as D

from taxora.state_il_1041 import compute_il1041


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IL1041Tests(unittest.TestCase):
    def test_resident_trust(self):
        # 11 = 50,000 + 100 exemption + 2,000 municipal interest = 52,100; 25 = 3,000 Treasury interest;
        # 26 = 49,100; 33 = 49,100 - 1,000 = 48,100; 34 = 721.50 -> 722; 42 = 2,380.95 -> 2,381;
        # 54 = 3,103; 3,000 paid -> 103 due.
        r = compute_il1041(federal_taxable_income="50000", additions={"4": "100", "6": (0, 2000)},
                           subtractions={"15": (500, 3000)}, lines={"55b": "3000"}, reviewed=True)
        self.assertEqual((r["11"], r["25"], r["26"], r["33"], r["34"], r["42"], r["54"], r["61"], r["15a"]),
                         (52100, 3000, 49100, 48100, 722, 2381, 3103, 103, 500))

    def test_estate_over_agi_limit(self):
        # AGI over $250,000: no standard exemption. 33 = 300,600; 42 = 14,879.70 -> 14,880; no replacement tax.
        r = compute_il1041(entity="estate", federal_taxable_income="300000", additions={"4": "600"},
                           agi_67e="310000", lines={"55b": "15000"}, reviewed=True)
        self.assertEqual((r["31"], r["33"], r["40"], r["42"], r["54"], r["57"], r["59"]),
                         (0, 300600, 0, 14880, 14880, 120, 120))

    def test_nonresident_and_loss(self):
        # Schedule NR line 51 20,000, line 54 400 -> 33 = 19,600; 34 = 294; 42 = 970.20 -> 970.
        r = compute_il1041(residency="nonresident", schedule_nr={"51": "20000", "54": "400"}, reviewed=True)
        self.assertEqual((r["27"], r["31"], r["33"], r["34"], r["42"]), (20000, 400, 19600, 294, 970))
        # A loss of 5,000 reduced by a 2,000 discharge of indebtedness adjustment: 29 = -3,000, no NLD, no tax.
        r = compute_il1041(federal_taxable_income="-5000", lines={"28": "2000", "30": "700"}, reviewed=True)
        self.assertEqual((r["29"], r["30"], r["33"], r["54"]), (-3000, 0, 0, 0))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(short_year=True), dict(residency="nonresident"),
                   dict(lines={"28": "5"}), dict(entity="estate", lines={"35": "5"}),
                   dict(lines={"58": "1"}), dict(additions={"6": (0, "-1")}), dict(additions={"11": "1"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_il1041(**dict(dict(federal_taxable_income="1000", reviewed=True), **kw))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleNRTests(unittest.TestCase):
    def test_nonresident_trust_with_schedule_nr(self):
        # Federal: interest 10,000 (nonbusiness, not Illinois), business income 30,000 (inside and outside Illinois),
        # rents 12,000 on Illinois real estate; fiduciary fees 2,000; exemption 100; no distributions.
        # Step 6: 400,000 / 1,000,000 = 0.400000; business 30,000 x 0.4 = 12,000. Column C: 12,000 + 12,000 - 2,000
        # fees = 22,000; less the 100 exemption: 26c = 21,900 = 27 = 37 = 51.
        # Form IL-1041 line 26 = 50,000 - 2,000 - 100 + 100 (exemption added back) = 50,000 (base income).
        # 53 = 21,900 / 50,000 = 0.438000; 54 = 438. 33 = 21,900 - 438 = 21,462; 34 = 321.93 -> 322;
        # 42 = 1,062.37 -> 1,062.
        detail = {"column_a": {"1": "10000", "3": "30000", "5": "12000", "15": "2000"},
                  "column_b": {"1": "10000", "3": "30000", "5": "12000", "15": "2000"},
                  "column_c": {"5": "12000"}, "apportionable": {"3": "30000"}, "sales": ("1000000", "400000"),
                  "line24b": "100"}
        r = compute_il1041(residency="nonresident", federal_taxable_income="49900", additions={"4": "100"},
                           schedule_nr={"detail": detail}, reviewed=True)
        self.assertEqual((r["NRS6_3"], r["NR3c"], r["NR20c"], r["NR26b"], r["NR26c"], r["26"], r["NR53"], r["31"],
                          r["33"], r["34"], r["42"]),
                         (D("0.400000"), 12000, 22000, 49900, 21900, 50000, D("0.438000"), 438, 21462, 322, 1062))

    def test_schedule_nr_refusals(self):
        with self.assertRaises(ValueError):  # apportioned income without a sales factor
            compute_il1041(residency="nonresident", federal_taxable_income="100", reviewed=True,
                           schedule_nr={"detail": {"column_a": {"3": "100"}, "column_b": {"3": "100"},
                                                   "apportionable": {"3": "100"}}})
