"""Form 6765 Section G computation (taxora/form6765_section_g.py), synthetic fixtures only.

Expected values are worked out by hand from the pinned i6765--2025 rules:
  Component A: 50=100000 51=20000 52=5000 -> 53=125000; supplies 10000; contract 20000 'other' at 65% = 13000; total 148000.
  Component B: 50=60000 -> 60000; contract 10000 'energy' at 100% = 10000; total 70000.
  Component C: 50=30000 52=4000 -> 34000; supplies 1000; computers 2000 (net confirmed); contract 8000 'consortium' at 75% = 6000; total 43000.
  Component D: 50=1000 -> total 1000.
  Components total 262000. Basic research 5000 with base period 10000 -> line 46 = 5000; line 48 = 267000.
  80% of 267000 = 213600. A (148000) then B (cum 218000) reach it; C and D go to the aggregate row.
  Line 42 = 220000, 43 = 11000, 44 = 2000, 45 = 29000, 46 = 5000, 47 = 34000, 48 = 267000.
"""
import unittest
from decimal import Decimal as D

from taxora import field_map_generated as g
from taxora.form6765_section_g import credit_with_section_g, section_g


def comp_a(**kw):
    c = dict(ein="12-3456789", pba="541700", name="Widget Design", type="Product",
             wages_research="100000", wages_supervision="20000", wages_support="5000", supplies="10000",
             contract=[{"amount": "20000", "payee": "other"}])
    c.update(kw)
    return c


def comp_b():
    return dict(ein="123456789", pba="541700", name="Process Line", type="Process", wages_research="60000",
                contract=[{"amount": "10000", "payee": "energy"}])


def comp_c():
    return dict(ein="98-7654321", pba="541710", name="Software Module", type="All Others", software="A",
                wages_research="30000", wages_support="4000", supplies="1000", computers="2000",
                computers_net_confirmed=True, contract=[{"amount": "8000", "payee": "consortium"}])


def comp_d():
    return dict(ein="987654321", pba="541710", name="Minor", type="Product", wages_research="1000")


def synthetic_set():
    return [comp_a(), comp_b(), comp_c(), comp_d()]


class SectionGComputationTests(unittest.TestCase):
    def test_lines_42_to_48_and_80_percent_split(self):
        sg = section_g(components=synthetic_set(), basic_research_payments="5000", base_period_amount="10000", reviewed=True)
        L = sg["lines"]
        self.assertEqual(L["42"], D("220000.00"))
        self.assertEqual(L["43"], D("11000.00"))
        self.assertEqual(L["44"], D("2000.00"))
        self.assertEqual(L["45"], D("29000.00"))
        self.assertEqual(L["46"], D("5000.00"))
        self.assertEqual(L["47"], D("34000.00"))
        self.assertEqual(L["48"], D("267000.00"))
        self.assertEqual(sg["selected"], ["Widget Design", "Process Line"])
        self.assertEqual(sg["coverage"], D("81.65"))
        self.assertFalse(sg["attachment_sheet_required"])
        self.assertEqual(sg["excluded_zero_qre"], [])

    def test_aggregate_row_and_column_53(self):
        sg = section_g(components=synthetic_set(), basic_research_payments="5000", base_period_amount="10000", reviewed=True)
        rows = sg["rows"]
        self.assertEqual([r["name"] for r in rows], ["Widget Design", "Process Line", "Aggregate Business Components"])
        agg = rows[2]
        self.assertTrue(agg["aggregate"])
        self.assertIsNone(agg["ein"])
        self.assertEqual((agg["c50"], agg["c51"], agg["c52"], agg["c53"]), (D("31000.00"), D("0.00"), D("4000.00"), D("35000.00")))
        self.assertEqual((agg["c54"], agg["c55"], agg["c56"]), (D("1000.00"), D("2000.00"), D("6000.00")))
        self.assertEqual(rows[0]["c53"], D("125000.00"))
        self.assertEqual(rows[0]["c56"], D("13000.00"))
        self.assertEqual(rows[1]["c56"], D("10000.00"))

    def test_print_values_on_official_pages(self):
        sg = section_g(components=synthetic_set(), basic_research_payments="5000", base_period_amount="10000", reviewed=True)
        v = sg["print_values"]
        self.assertEqual(v[(3, "49a.r1")], "12-3456789")
        self.assertEqual(v[(3, "49a.r2")], "12-3456789")
        self.assertEqual(v[(3, "49d.r1")], "Product")
        self.assertNotIn((3, "49e.r2"), v)
        self.assertEqual(v[(3, "49c.r3")], "Aggregate Business Components")
        self.assertNotIn((3, "49a.r3"), v)
        self.assertEqual(v[(4, "53.r1")], "125000.00")
        self.assertEqual(v[(4, "56.r1")], "13000.00")
        self.assertEqual(v[(4, "53.total")], "220000.00")
        self.assertNotIn((4, "53.att"), v)
        self.assertEqual(v[(2, "42")], "220000.00")
        self.assertEqual(v[(2, "48")], "267000.00")

    def test_every_print_key_has_an_official_field(self):
        sg = section_g(components=synthetic_set(), basic_research_payments="5000", base_period_amount="10000", reviewed=True)
        for (page, line) in sg["print_values"]:
            g.field_for("6765", 2025, page, line)

    def test_attachment_rows_past_fifteen(self):
        comps = [dict(ein="123456789", pba="541700", name=f"BC{n:02d}", type="Process", wages_research="100")
                 for n in range(1, 21)]
        sg = section_g(components=comps, reviewed=True)
        self.assertEqual(len(sg["selected"]), 16)
        self.assertEqual(sg["lines"]["48"], D("2000.00"))
        self.assertTrue(sg["attachment_sheet_required"])
        v = sg["print_values"]
        self.assertEqual(v[(4, "50.total")], "1500.00")
        self.assertEqual(v[(4, "50.att")], "500.00")
        self.assertNotIn((4, "50.r16"), v)

    def test_top_fifty_limit_refuses(self):
        comps = [dict(ein="123456789", pba="541700", name=f"BC{n:02d}", type="Process", wages_research="100")
                 for n in range(1, 81)]
        with self.assertRaisesRegex(ValueError, "50 business components"):
            section_g(components=comps, reviewed=True)


class SectionGRefusalTests(unittest.TestCase):
    def check(self, comps, match=None, **kw):
        with self.assertRaises(ValueError) as ctx:
            section_g(components=comps, reviewed=kw.pop("reviewed", True), **kw)
        if match:
            self.assertIn(match, str(ctx.exception))

    def test_scope_refusals(self):
        self.check(synthetic_set(), "controlled groups", controlled_group=True)
        self.check(synthetic_set(), "amended return", amended_return=True)
        self.check(synthetic_set(), "ASC 730", asc730_directive=True)
        self.check(synthetic_set(), "reviewed", reviewed=False)
        self.check([], "at least one")

    def test_component_field_refusals(self):
        self.check([comp_a(ein="12345")], "9-digit EIN")
        self.check([comp_a(pba="")], "principal business activity")
        self.check([comp_a(type="Other")], "49(d)")
        self.check([comp_a(software="E")], "49(e)")
        self.check([comp_a(name="")], "49(c)")
        self.check([comp_a(), comp_a(ein="11-1111111")], "used twice")
        self.check([comp_a(computers="500")], "right to use")

    def test_contract_refusals(self):
        self.check([comp_a(contract=[{"amount": "100", "payee": "bank"}])], "payee")
        self.check([comp_a(contract=[{"amount": "100", "payee": "other", "basic_research_included": True}])],
                   "basic research")

    def test_no_qres_refuses(self):
        self.check([dict(ein="123456789", pba="541700", name="Zero", type="Product")], "no business component has QREs")

    def test_negative_amount_refuses(self):
        self.check([comp_a(supplies="-1")], "cannot be negative")

    def test_credit_with_section_g_regular_and_asc(self):
        out = credit_with_section_g(method="regular", components=synthetic_set(), basic_research_payments="5000",
                                    base_period_amount="10000", reviewed=True,
                                    fixed_base_percentage="0.05", average_gross_receipts="1000000")
        c = out["credit"]
        self.assertEqual(c["line48"], D("267000.00"))
        self.assertEqual(c["line4"], D("0.00"))
        self.assertEqual(c["line8"], D("50000.00"))
        self.assertEqual(c["line11"], D("133500.00"))
        self.assertEqual(c["line13"], D("26700.00"))
        out = credit_with_section_g(method="asc", components=synthetic_set(), basic_research_payments="5000",
                                    base_period_amount="10000", reviewed=True, prior_three_year_qres="600000")
        c = out["credit"]
        self.assertEqual(c["line22"], D("100000.00"))
        self.assertEqual(c["line23"], D("167000.00"))
        self.assertEqual(c["line24"], D("23380.00"))
        self.assertEqual(c["line26"], D("23380.00"))
        out = credit_with_section_g(method="asc", components=synthetic_set(), basic_research_payments="5000",
                                    base_period_amount="10000", reviewed=True, prior_three_year_qres="600000",
                                    elect_280c=True)
        self.assertEqual(out["credit"]["line26"], D("18470.20"))

    def test_credit_refuses_qres_argument(self):
        with self.assertRaisesRegex(ValueError, "from Section G"):
            credit_with_section_g(method="asc", components=synthetic_set(), reviewed=True, qres="1")


if __name__ == "__main__":
    unittest.main()
