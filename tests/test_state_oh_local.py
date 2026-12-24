"""Ohio 2025 city returns. Each figure is worked by hand from the form lines; one worked return for each credit type."""
import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora import state_oh_local as m
from test_state_mo_schedules import keys


class OhioCities(unittest.TestCase):
    def refuse(self, function, base, *cases):
        for kw, words in cases:
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                keys(function, **{**base, **kw})

    def test_columbus_page_2(self):
        # Resident: 60,000 x 2.5% = 1,500 limit on 1,800 paid. Nonresident: 60,000 / 250 days = 240 a day, 50 days out = 12,000.
        self.assertEqual(keys(m.compute_columbus_page_2, line_b2="58000", line_b3="60000", line_o="1800")["b7"], 1500)
        r = keys(m.compute_columbus_page_2, line_b3="60000", line_o="1800", line_c6="10", line_c9="50", columbus_resident=False)
        self.assertEqual((r["b5"], r["b7"], r["c7"], r["c8"], r["c10"], r["c11"], r["c12"]), (60000, 0, 250, 240, 200, 12000, 48000))
        r = keys(m.compute_columbus_page_2, line_b3="60000", columbus_resident=False, intrastate_transportation_employee=True)
        self.assertEqual((r["c5b"], r["c12"]), (54000, 6000))
        self.refuse(m.compute_columbus_page_2, {}, (dict(line_c9="1"), "nonresidents"), (dict(line_c9="261", columbus_resident=False), "workdays"))

    def test_columbus(self):
        # 60,000 + (20,000 - 5,000 rental loss - 1,000 carryforward) = 74,000 x 2.5% = 1,850; credits 500 + 900 + 300 + 50.
        r = keys(m.compute_columbus_ir25, line_1="60000", line_5="500", line_6="900", line_9="40", line_d1="20000", line_d2="-5000", line_d6="1000",
                 line_d8="300", line_d12="80")
        self.assertEqual((r["2"], r["3"], r["4"], r["7"], r["8"], r["10"]), (14000, 74000, 1850, 350, 100, 60))
        r = keys(m.compute_columbus_ir25, line_1="10000", line_5="300", line_11a="20")
        self.assertEqual((r["8"], r["11"], r["11b"]), (-50, 50, 30))
        self.assertEqual(keys(m.compute_columbus_ir25, line_1="10000", line_5="241")["10"], 0)
        self.refuse(m.compute_columbus_ir25, {}, (dict(line_d3="1", columbus_resident=False), "residents"), (dict(line_d6="1"), "carryforward"),
                    (dict(line_1="1000", line_6="26"), "2.5 percent"), (dict(line_11a="1"), "overpayment"))

    def test_cincinnati(self):
        # Credit 1.8%: 50,000 x 1.8% = 900 of 1,250 withheld elsewhere. Business loss does not reduce wages.
        r = keys(m.compute_cincinnati, line_w1="50000", line_o1="1250", line_w2="10000", line_h2="180", line_b1a="-5000")
        self.assertEqual((r["1"], r["6"], r["7"], r["8"], r["9c"], r["10"], r["11"]), (60000, -5000, 60000, 1080, 900, 1080, 0))
        # Nonresident: 40% of 20,000 = 8,000 x 1.8% = 144.
        self.assertEqual(keys(m.compute_cincinnati, cincinnati_resident=False, line_b1a="20000", line_b1p="40")["11"], 144)
        self.refuse(m.compute_cincinnati, dict(cincinnati_resident=False), (dict(line_p="1"), "residents"), (dict(line_b1a="5"), "Schedule Y"),
                    (dict(line_4="1"), "line 4"), (dict(line_b5="1"), "carryforward"), (dict(line_14="1"), "overpayment"))

    def test_toledo(self):
        # 40,000 wages, 2,000 profit - 500 carried = 41,500 x 2.5% = 1,037.50; 600 (limit 750) + 250 home tax.
        r = keys(m.compute_toledo_resident, line_w1="30000", line_o1="600", line_w2="10000", line_h2="250", line_b1="2000", line_3="500", line_10a="100")
        self.assertEqual((r["5"], r["6"], r["7"], r["8"], r["11"], r["12"], r["15"]), (41500, D("1037.50"), 250, 600, 950, D("87.50"), D("87.50")))
        # 52,000 / 260 = 200 a day x 200 days in Toledo = 40,000: 1,000 tax, 1,300 withheld.
        r = keys(m.compute_toledo_nonresident, line_v6="52000", line_v8="60", line_7="1300", line_16="100")
        self.assertEqual((r["v7"], r["v9"], r["v10"], r["6"], r["15"], r["17"]), (200, 200, 40000, 1000, 300, 200))
        self.refuse(m.compute_toledo_resident, {}, (dict(line_3="1"), "carryforward"))
        self.refuse(m.compute_toledo_nonresident, {}, (dict(line_8="1"), "part-year"), (dict(line_b1p="101"), "0 to 100"), (dict(line_v6="1", line_v8="261"), "workdays"))

    def test_dayton(self):
        # 40,000 + 4,000 = 44,000 x 2.5% = 1,100; other city 800 allowed, business credit limited to 100.
        r = keys(m.compute_dayton, line_w1="40000", line_o1="800", line_e1="6000", line_e2="-2000", line_p="150", line_8="5")
        self.assertEqual((r["4"], r["5b"], r["5d"], r["7"], r["9"]), (1100, 800, 100, 200, 205))
        self.refuse(m.compute_dayton, {}, (dict(line_p="1", dayton_resident=False), "residents"), (dict(line_e7="1"), "carryforward"))

    def test_akron(self):
        # Gains 6,000 Akron and 4,000 in B; loss 1,000 in C and 1,000 carried: 60% / 40% of 2,000. B: 3,200 taxable, paid 100, 2.5% = 80, 2% = 64.
        r = keys(m.compute_akron, line_w1="30000", line_h1="750", line_r3a="6000", line_r3b="4000", line_r2b="2", line_r16b="100", line_r4c="-1000", line_r10a="1000")
        self.assertEqual((r["r11a"], r["r14a"], r["r15a"], r["r15b"], r["r17b"], r["r18b"], r["r19g"]), (60, 1200, 4800, 3200, 80, 64, 64))
        self.assertEqual((r["2"], r["4"], r["5"], r["6e"], r["10"]), (8000, 38000, 950, 814, 136))
        self.refuse(m.compute_akron, {}, (dict(line_r3b="1", akron_resident=False), "column A"), (dict(line_3="1"), "line 3"))

    def test_rita_table(self):
        data = json.loads((Path(m.__file__).parent.parent / "data" / "local-oh-rita-2025-rates.json").read_text("utf-8"))["rates"]
        self.assertEqual(len(data), 490)
        self.assertEqual((data["Bexley"], data["Bedford"]), (["2.5", "65.0", "2.5"], ["3.0", "100.0", "2.25"]))

    def test_rita_credit_factor(self):
        # Bexley 2.5%, 65% credit, 2.5% limit. 50,000 wages, 1,000 withheld at work: 1,250 - 650 = 600.
        r = keys(m.compute_rita37, residence_municipality="bexley", line_a1="50000", line_b1="1000", work_city_1="Aurora", line_13="100")
        self.assertEqual((r["3"], r["5b"], r["6"], r["9"], r["12"], r["16"]), (1250, 1000, 650, 600, 600, 500))
        # Credit limit: Bedford 3%, limit 2.25%: 40,000 x 2.25% = 900 of 1,000 withheld; 1,200 - 900.
        self.assertEqual(keys(m.compute_rita37, residence_municipality="Bedford", line_a1="40000", line_b1="1000", work_city_1="Cleveland")["12"], 300)
        # No credit city: Adelphi 1%.
        self.assertEqual(keys(m.compute_rita37, residence_municipality="Adelphi", line_a1="40000", line_b1="1000", work_city_1="Cleveland")["12"], 400)

    def test_rita_business(self):
        # Aurora (2%, 100%, 2%) resident: home profit 6,000, Avon Lake (1.5%) 4,000, no-tax loss 1,000. J29 = 9,000 -> 180.
        # Worksheet L: Avon Lake gain 4,000 - 40% of 1,000 = 3,600 x 1.5% = 54 credit. Avon Lake itself: 4,000 x 1.5% = 60.
        r = keys(m.compute_rita37, residence_municipality="Aurora", line_j23a="6000", line_j23b="-1000", location_3="Avon Lake", line_j27c="4000", line_20a="400")
        self.assertEqual((r["j29"], r["3"], r["k36"], r["6"], r["11"], r["12"], r["22"]), (9000, 180, 54, 54, 60, 186, 286))
        # Work wages without withholding: Avon Lake 10,000 x 1.5% = 150 is due there and credited at home (200 on 10,000).
        r = keys(m.compute_rita37, residence_municipality="Aurora", line_a1="10000", line_k1="10000", rita_work_city_without_withholding="Avon Lake")
        self.assertEqual((r["10"], r["6"], r["12"]), (150, 150, 200))
        self.assertEqual(keys(m.compute_rita37, line_j27c="4000", location_3="Avon Lake")["12"], 60)
        base = dict(residence_municipality="Aurora")
        self.refuse(m.compute_rita37, base, (dict(residence_municipality="Cleveland"), "not a RITA"), (dict(residence_municipality="Millville"), "07/01/2025"),
                    (dict(line_b1="1"), "name the work city"), (dict(line_j27c="5"), "name each work location"), (dict(line_j30c="5", line_j27c="1", location_3="Ada"), "line 30"),
                    (dict(pass_through_income_taxed_by_another_city=True), "Schedule P"), (dict(residence_municipality="", line_j23a="1"), "residence"))

    def test_cca_schedule_r(self):
        # Rows printed on the form, columns: no tax, .5, .75, 1, 1.1, 1.12, 1.2, 1.25, 1.4, 1.5, 1.6, 1.65, 1.75, 1.8, 2, 2.25, 2.4, 2.5.
        columns = "0 .5 .75 1 1.1 1.12 1.2 1.25 1.4 1.5 1.6 1.65 1.75 1.8 2 2.25 2.4 2.5".split()
        for city, row in (("Burton", "1 .75 .63 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50"),
                          ("Clayton", "1.5 1.25 1.13 1 .95 .94 .90 .88 .80 .75 .75 .75 .75 .75 .75 .75 .75 .75"),
                          ("Cleveland", "2.5 2 1.75 1.5 1.4 1.38 1.3 1.25 1.1 1 .90 .85 .75 .70 .50 .25 .10 0"),
                          ("Geneva-on-the-Lake", "1.5 1 .75 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50"),
                          ("Munroe Falls", "2.25 1.75 1.5 1.25 1.15 1.13 1.05 1 .85 .75 .65 .60 .50 .45 .25 0 0 0"),
                          ("New Paris", "1 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50 .50"),
                          ("South Russell", "1.25 .88 .69 .50 .43 .41 .35 .31 .31 .31 .31 .31 .31 .31 .31 .31 .31 .31"),
                          ("Paulding", " ".join(["1.05"] * 18))):
            for work, printed in zip(columns, row.split()):
                with self.subTest(city=city, work=work):
                    self.assertEqual(m._adjusted(city, D(work)), D(printed))
        self.assertEqual(len(m.CCA), 36)

    def test_cca(self):
        # Lives in Burton, works in Cleveland: 40,000 x 2.5% = 1,000, 900 withheld -> 100. Residence 40,000 x .50% = 200, plus 1,000 untaxed x 1% = 10.
        r = keys(m.compute_cca, residence_city="Burton", work_city_1="Cleveland", line_1a="40000", line_1c="900", line_14a="1000", line_14e="50")
        self.assertEqual((r["1h"], r["10h"], r["15a"], r["15b"], r["15h"], r["18"]), (100, 100, 41000, 210, 160, 260))
        # A city outside CCA: typed rate, nothing due here; Cleveland credit limited to 2.5%.
        r = keys(m.compute_cca, residence_city="Cleveland", work_city_1="Akron", line_1a="10000", line_1b="2", line_14c="80", line_16a="10")
        self.assertEqual((r["1h"], r["15b"], r["16"], r["16b"]), (0, 50, 30, 20))
        self.refuse(m.compute_cca, {}, (dict(residence_city="Akron"), "not a CCA"), (dict(line_1a="1"), "name work city"), (dict(line_14a="1"), "residence"),
                    (dict(work_city_1="Union", work_city_2="Union"), "only once"), (dict(business_losses_in_several_cities=True), "Worksheet"),
                    (dict(line_11a="1"), "overpayment"))


if __name__ == "__main__":
    unittest.main()
