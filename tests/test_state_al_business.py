"""Hand-worked cases for Alabama Forms 20C, 20S, 65, CPT and PPT (synthetic amounts)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_al_business import compute_al20c, compute_al20s, compute_al65, compute_al_cpt, compute_al_ppt

get = lambda r, *k: [r[x] for x in k]
FORMS = (compute_al20c, compute_al20s, compute_al65, compute_al_cpt, compute_al_ppt)
SALES = {"1": {"al": "300000", "everywhere": "900000"}, "3": {"al": "0", "everywhere": "100000"}}                 # 30%


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in FORMS:
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_20c(self):
        r = compute_al20c(lines_20c={"1": "480000", "2": "20000", "20b": "2000", "21c": "10"}, schedule_a={"1": "10000", "13": "30000"}, sales=SALES, federal_tax={"6": "100800"},
                          nonbusiness=[{"item": "rent", "a": "20000", "b": "8000", "c": "2000", "d": "1000"}], losses=[{"loss_year_end": "12/31/2020", "loss": "9000", "used_prior": "1000", "used_now": "5000"}],
                          credits={"C": {"allowable": "1000"}, "M": {"available": "2000", "allowable": "1500"}}, prior_credits=[{"credit": "Coal", "amount": "900", "used_before": "300"}], reviewed=True)
        # 480,000 + 20,000 - 20,000 = 480,000; less nonbusiness 18,000 = 462,000 x 30% = 138,600 + 7,000 = 145,600; 100,800 x (145,600 / 510,000 = .285490) = 28,777
        self.assertEqual(get(r, "4", "5", "8", "10", "11a", "12", "14"), [D(v) for v in (480000, -18000, 138600, 145600, 28777, 116823, 111823)])
        # 111,823 x 6.5% = 7,268.50 -> 7,268 or 7,269; credits 1,000 + 1,500 + 600
        self.assertEqual(get(r, "15", "18", "19", "22"), [D(v) for v in (7268, 3100, 4168, 2178)])
        self.assertEqual(get(r["schedule_bc"], "m_8", "r1_9", "e3"), [D(500), D(4168), D(3100)])
        self.assertEqual(r["schedule_b"]["r1_5"], 3000)

    def test_20c_refundable_and_add_back(self):
        r = compute_al20c(lines_20c={"1": "100000"}, credits={"N": {"allowable": "10000"}, "O": {"allowable": "500"}}, railroad_certificate=True, reviewed=True,
                          related_members=[{"name": "Synthetic Co", "2": "4000", "3": "6000", "5b": "10000", "5c": "40", "6": "3000", "12": "1000"}])
        # 40% of 10,000 is exempt: total payments 9,000, exempt 4,000 less 400
        self.assertEqual(get(r["schedule_ab"], "11_1", "12a_1", "12b_1", "14", "15"), [D(v) for v in (4000, 400, 600, 9000, 3600)])
        self.assertEqual(get(r, "4", "15", "18", "20f", "22"), [D(v) for v in (105400, 6851, 6851, 3649, -3649)])

    def test_20c_percentage_of_sales(self):
        r = compute_al20c(sales={"1": {"al": "80000", "everywhere": "500000"}}, percentage_of_sales=True, reviewed=True)
        self.assertEqual(get(r, "15", "22"), [D(200), D(200)])
        self.assertNotIn("8", r)

    def test_20c_acquired_loss_and_consolidated_tax(self):
        r = compute_al20c(lines_20c={"1": "50000"}, federal_tax={"1": "50000", "2": "200000", "4": "42000", "11": "500"}, reviewed=True,
                          losses=[{"loss_year_end": "06/30/2019", "loss": "700", "used_now": "700", "acquired_from": "Synthetic Target", "acquired_fein": "00-0000000"}])
        self.assertEqual(get(r["schedule_e"], "3", "5", "10", "12"), [D(25), D(10500), D(10500), D(10000)])
        self.assertEqual(get(r["schedule_b1"], "r1_a", "r1_d"), ["Synthetic Target", D(700)])
        self.assertEqual(r["15"], 2555)                                                         # 39,300 x 6.5% = 2,554.50

    def test_20s(self):
        r = compute_al20s(lines_20s={"1a": "500000", "2": "200000", "7": "100000", "30": "1000", "32": "900", "35a": "700"}, schedule_a_20s={"1": "5000", "8": "1000"}, sales=SALES,
                          nonbusiness_ordinary=[{"a": "4000", "b": "3000"}], nonbusiness_separate=[{"b": "50", "d": "20"}], schedule_k={"4": "1000", "7a": "500", "7c": "100", "19": "2000"},
                          schedule_pc={"1": "2000", "o2": "600", "3g": "400"}, reviewed=True)
        self.assertEqual(get(r, "22", "24", "26", "28", "31"), [D(v) for v in (200000, 204000, 200000, 60000, 62000)])
        self.assertEqual(get(r["schedule_pc"], "4", "6", "8", "9"), [D(400), D(200), D(200), D(1400)])
        self.assertEqual(get(r, "34", "35e", "37"), [D(500), D(900), D(-400)])
        self.assertEqual(get(r["schedule_k"], "1_c", "4_c", "7d_c", "10_c", "17_c", "21_c"), [D(v) for v in (62000, 300, 120, 50, 20, 1400)])

    def test_65(self):
        r = compute_al65(lines_65={"1a": "100000", "4": "-5000", "10": "40000", "16a": "3000", "16b": "1000"}, schedule_a_65={"4": "2000"}, schedule_k_65={"4": "40000", "3a": "10", "3b": "4"},
                         schedule_pc={"1": "900", "p1": "300"}, reviewed=True)
        self.assertEqual(get(r, "8", "22", "23", "32", "34"), [D(v) for v in (95000, 42000, 53000, 55000, 300)])
        self.assertEqual(get(r["schedule_k"], "3c_a", "4_c", "21_c"), [D(6), D(40000), D(600)])

    def test_privilege_tax(self):
        r = compute_al_cpt(net_worth_cpt={"1": "1200000"}, exclusions_cpt={"2": "200000", "17a": "250000"}, payments={"6": "2000"}, reviewed=True)       # the instructions' example: $1,250
        self.assertEqual(get(r, "5", "12"), [D(1250), D(750)])
        self.assertEqual(compute_al_cpt(net_worth_cpt={"1": "20000000"}, exclusions_cpt={"17a": "2500000"}, reviewed=True)["5"], 15000)
        self.assertEqual(compute_al_cpt(entity="insurance_company", net_worth_cpt={"1": "20000000"}, exclusions_cpt={"17a": "2500000"}, reviewed=True)["5"], 35000)
        r = compute_al_ppt(net_worth_ppt={"1": "100000", "2": "700000"}, exclusions_ppt={"16a": "100000"}, apportionment_percent="62.5", reviewed=True)
        self.assertEqual(get(r["computation"], "8", "13", "15", "17"), [D(500000), D(30000), D(470000), D(470)])
        for income, rate in (("0", ".00025"), ("1", ".001"), ("199999", ".001"), ("200000", ".00125"), ("500000", ".0015"), ("2500000", ".00175")):
            self.assertEqual(compute_al_ppt(exclusions_ppt={"16a": income}, reviewed=True)["computation"]["16b"], D(rate))
        r = compute_al_ppt(part="limited_liability_entity", family_entity=True, net_worth_ppt={"6": "9000000"}, exclusions_ppt={"16a": "1"}, reviewed=True)
        self.assertEqual((r["5"], r["filing_required"]), (D(500), True))
        self.assertFalse(compute_al_ppt(net_worth_ppt={"1": "100000"}, exclusions_ppt={"16a": "1"}, reviewed=True)["filing_required"])

    def test_refusals(self):
        for f in FORMS:
            with self.assertRaises(ValueError):
                f()
        for f, bad in ((compute_al20c, dict(lines_20c={"3": "1"})), (compute_al20c, dict(schedule_a={"6a": "1", "6b": "2"})), (compute_al20c, dict(schedule_a={"6a": "1"}, related_members=[{"2": "1"}])),
                       (compute_al20c, dict(losses=[{"loss_year_end": "12/31/2020", "loss": "5", "used_now": "5"}])), (compute_al20c, dict(losses=[{"loss_year_end": "12/31/2009"}])),
                       (compute_al20c, dict(lines_20c={"21a": "1"})), (compute_al20c, dict(nonbusiness=[{"a": "1"}])), (compute_al20c, dict(credits={"M": {"allowable": "1", "available": "1"}})),
                       (compute_al20c, dict(credits={"A": {"available": "1"}})), (compute_al20c, dict(credits={"Z": {}})), (compute_al20c, dict(lines_20c={"16": "1"})),
                       (compute_al20c, dict(percentage_of_sales=True, sales={"1": {"al": "100001", "everywhere": "200000"}})), (compute_al20c, dict(federal_tax={"1": "1", "6": "1"})),
                       (compute_al20s, dict(lines_20s={"36a": "1"})), (compute_al20s, dict(schedule_pc={"1": "5", "3a": "5"})), (compute_al20s, dict(sales={"1": {"al": "2", "everywhere": "1"}})),
                       (compute_al65, dict(schedule_pc={"3a": "1"})), (compute_al65, dict(lines_65={"16b": "1"})), (compute_al_cpt, dict(exclusions_cpt={"3": "1"})), (compute_al_cpt, dict(entity="x")),
                       (compute_al_cpt, dict(apportionment_percent="101")), (compute_al_ppt, dict(net_worth_ppt={"6": "1"})), (compute_al_ppt, dict(family_entity=True))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{**dict(reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
