import unittest
from decimal import Decimal as D

from taxora.form5695_residential_energy import clean_energy, home_improvement

OK = dict(main_home=True, original_user=True, five_year_use=True)


class Form5695Tests(unittest.TestCase):
    def test_clean_energy_credit_and_carryforward(self):
        r = clean_energy(solar_electric="20000", geothermal="10000", limit_line14="7000")
        self.assertEqual(r["line6b"], D("9000.00"))
        self.assertEqual(r["line15"], D("7000.00"))
        self.assertEqual(r["line16"], D("2000.00"))

    def test_fuel_cell_limited_by_capacity(self):
        r = clean_energy(fuel_cell_main_home=True, fuel_cell_costs="10000", fuel_cell_kw="2", limit_line14="99999")
        self.assertEqual(r["line9"], D("3000.00"))
        self.assertEqual(r["line10"], D("2000.00"))
        self.assertEqual(r["line11"], D("2000.00"))
        r = clean_energy(fuel_cell_main_home=True, fuel_cell_costs="10000", fuel_cell_kw="0.4", limit_line14="99999")
        self.assertEqual(r["line11"], D("0.00"))

    def test_battery_needs_3kwh(self):
        with self.assertRaises(ValueError):
            clean_energy(battery_costs="1000", battery_kwh_at_least_3=False, limit_line14="1")

    def test_improvement_caps(self):
        r = home_improvement(**OK, insulation="10000", door_most_expensive="2000", doors_other="3000",
                             windows="5000", central_ac="4000", gas_water_heaters="4000", furnaces="500",
                             audit_cost="1000", limit_line31="9999")
        self.assertEqual(r["line18b"], D("1200.00"))
        self.assertEqual(r["line19h"], D("500.00"))
        self.assertEqual(r["line20d"], D("600.00"))
        self.assertEqual(r["line22d"], D("600.00"))
        self.assertEqual(r["line24d"], D("150.00"))
        self.assertEqual(r["line26c"], D("150.00"))
        self.assertEqual(r["line23d"], D("600.00"))
        self.assertEqual(r["line27"], D("3800.00"))
        self.assertEqual(r["line28"], D("1200.00"))

    def test_heat_pump_separate_cap_and_liability_limit(self):
        r = home_improvement(**OK, insulation="1000", heat_pumps_and_biomass="10000", limit_line31="1800")
        self.assertEqual(r["line28"], D("300.00"))
        self.assertEqual(r["line29h"], D("2000.00"))
        self.assertEqual(r["line30"], D("2300.00"))
        self.assertEqual(r["line32"], D("1800.00"))

    def test_refusals(self):
        with self.assertRaises(ValueError):
            home_improvement(main_home=False, original_user=True, five_year_use=True, insulation="100", limit_line31="1")
        with self.assertRaises(ValueError):
            home_improvement(**OK, insulation="100")
        with self.assertRaises(ValueError):
            home_improvement(**OK, insulation="100", limit_line31="1", condominium=True)
        with self.assertRaises(ValueError):
            home_improvement(**OK, enabling_cost="100", limit_line31="1")
        with self.assertRaises(ValueError):
            clean_energy(solar_electric="-1", limit_line14="1")


if __name__ == "__main__":
    unittest.main()
