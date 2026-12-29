"""Tests for the international niche 2025 Calculate adapters."""
from decimal import Decimal
import unittest

from taxora import form_screens
from taxora import niche_calcs_intl as nc
from taxora.print_from_calc import entry_values

ZERO_KINDS = {kind: "0.00" for kind in
              ("ordinary", "gain_28_rate", "unrecaptured_1250", "adjusted_net_capital_gain")}

FORM8804_Q = {
    "tax_year": 2025,
    "publicly_traded_partnership": False,
    "partners": [{
        "partner_id": "P1", "corporate": False,
        "ecti": {**ZERO_KINDS, "ordinary": "1000.00"},
        "state_local_reduction": dict(ZERO_KINDS),
        "certified_reduction": dict(ZERO_KINDS),
    }],
    "payments": {key: "0.00" for key in ("6a", "6b", "6c", "6d", "6e", "6f", "6g")},
    "schedule_a_penalty": "0.00",
    "allocated_to_partners": "0.00",
    "source_id": "TEST-8804",
    "reviewed": True,
}

FORM8804_SA_Q = {
    "tax_year": 2025, "tax_year_begins": "2025-01-01",
    "books_outside_us_and_puerto_rico": False,
    "line_1_form_8804_line_5f": "400.00", "prior_year": None,
    "line_43_installments": None, "payments": [], "later_quarter_rates": {},
    "source_id": "TEST-8804-SA", "reviewed": True,
}

PARTNERSHIP = {
    "name": "Partnership A", "ein": "12-3456789", "address": "1 Main St",
    "withholding_agent_name": "SAME", "withholding_agent_ein": None,
    "owns_partnership_interests": True,
}

PARTNER = {
    "partner_id": "P1", "name": "Foreign Partner", "us_identifying_number": "123-45-6789",
    "address": "1 Foreign Rd", "account_number": None, "partner_type": "Individual",
    "country_code": "CA", "ecti_exempt_in_part": False, "beneficiaries": None,
}

PROPOSED_ENTRIES = {
    "1040nr": ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1k", "2b", "3b", "4b", "5b",
               "7a", "8", "10", "12", "13a", "13c", "17", "19", "20", "23b", "23c", "25a",
               "25b", "25c", "25e", "25f", "25g", "26", "28", "29", "30", "31"),
    "1040nra": ("1a", "2", "3", "4", "6"),
    "1040nrn": (), "1040nro": (), "1040nrp": (), "8804": (), "8804sa": (),
    "8621": ("6a", "6b", "7a", "7b", "8b", "8c", "10a", "10b", "11", "13a", "13b", "14a",
             "15a", "15f"),
    "8840": (), "8843": (), "8854": ("25",),
    "5471": ("6a", "6b", "8a", "8b", "9", "20", "23a", "23b", "23c", "1", "2a", "2b", "8",
             "9a", "9b", "21", "23"),
    "8865": ("4", "6", "9", "20"),
    "1120f": (), "1120fsc": (),
    "1120icd": ("1", "2", "4", "6a", "6b"),
    "8288": ("6",), "8805": (),
}

PROPOSED_PAGES = {
    "1040nr": None, "1040nra": 1, "1040nrn": 1, "1040nro": None, "1040nrp": None,
    "8804": None, "8804sa": None, "8805": None, "8621": None, "8840": None, "8843": None,
    "8854": None, "5471": None, "8865": None, "1120f": 1, "1120fsc": 1, "1120icd": 1,
    "8288": None,
}


def form1040nr_entries():
    lines = {key: "0" for key in PROPOSED_ENTRIES["1040nr"]}
    lines["1a"] = "10000"
    return lines


def successful_cases():
    return {
        "1040nr": nc.form1040nr(form1040nr_entries(), {
            "filing_status": "single",
            "eci_split": {"taxable_interest": "0", "ordinary_dividends": "0", "ira_taxable": "0",
                          "pensions_taxable": "0", "capital_gain": "0",
                          "schedule1_line8": "0"},
        }),
        "1040nra": nc.form1040nra({"1a": "1000", "2": "100", "3": "50", "4": "25", "6": "10"}, {
            "filing_status": "single", "line11b": "50000",
            "other_items": [["State income tax", "20"]],
        }),
        "1040nrn": nc.form1040nrn({}, {"rows": {"4": {"a": "1000"}}}),
        "1040nro": nc.form1040nro({}, {
            "answers": {"A": "NRA", "B": "2025", "E": "No treaty claim", "C": False, "D1": False,
                        "D2": False, "F": False, "I": False, "J": False, "K": False, "L2": False,
                        "L3": False},
            "stays": "canada", "days_present": {"2023": 0, "2024": 0, "2025": 200},
            "treaty_rows": [],
        }),
        "1040nrp": nc.form1040nrp({}, {
            "part1_rows": [{"a": "Partnership A", "b": "1 Main St", "c": "12-3456789",
                            "d1": "10", "e": "01/01/2024", "f": "06/01/2025"}],
            "part2_interests": [{"1": "100", "2": "50", "4": "0", "6": "0", "7": "0"}],
        }),
        "8804": nc.form8804({}, {"request": FORM8804_Q}),
        "8804sa": nc.form8804sa({}, {"request": FORM8804_SA_Q}),
        "8805": nc.form8805({}, {"request": FORM8804_Q, "partnership": PARTNERSHIP,
                                 "partners": [PARTNER]}),
        "8621": nc.form8621({"6a": "1000", "7a": "500", "8b": "100"}, {}),
        "8840": nc.form8840({}, {
            "days_2025": 180, "days_2024": 30, "days_2023": 0,
            "green_card_or_application": False, "foreign_tax_home": True,
            "closer_connection_reviewed": True,
        }),
        "8843": nc.form8843({}, {
            "category": "student", "days_2025": 300, "excluded_days": 300, "exempt_years_prior": 1,
        }),
        "8854": nc.form8854({}, {
            "expatriation_date": "2025-06-01", "net_tax_5_years": ["0", "0", "0", "0", "0"],
            "net_worth": "1500000", "certifies_compliance": True,
        }),
        "5471": nc.form5471({"1a": "1000", "11": "200"}, {"method": "schedule_c"}),
        "8865": nc.form8865({"1a": "1000"}, {"method": "schedule_b"}),
        "1120f": nc.form1120f({}, {"trade_or_business": False, "payments": {"5b": "500.00"}}),
        "1120fsc": nc.form1120fsc({}, {
            "column_a": {"1": "1000"}, "column_b": {}, "c_corporation_share": "0",
            "nonforeign": {}, "payments": {}, "total_tax": "0",
        }),
        "1120icd": nc.form1120icd({"1": "1000", "2": "200", "4": "100", "6a": "50", "6b": "10"}, {}),
        "8288": nc.form8288({"6": "400000"}, {
            "kind": "1445a", "transfer_date": "2025-06-02", "residence_by_individuals": True,
        }),
    }


class NicheIntlCalcTests(unittest.TestCase):
    def test_proposed_entry_lines_exist_on_screens(self):
        for form, lines in PROPOSED_ENTRIES.items():
            names = {field.line for section in form_screens.sections_for(form)
                     for field in section.fields}
            self.assertEqual(set(lines) - names, set(), form)

    def test_blank_inputs_refuse(self):
        adapters = ("form1040nr", "form1040nra", "form1040nrn", "form1040nro", "form1040nrp",
                    "form8804", "form8804sa", "form8805", "form8621", "form8840", "form8843",
                    "form8854", "form5471", "form8865", "form1120f", "form1120fsc", "form1120icd",
                    "form8288")
        for name in adapters:
            with self.subTest(adapter=name):
                with self.assertRaises(ValueError) as caught:
                    getattr(nc, name)({}, {})
                self.assertTrue(str(caught.exception))

    def test_1040nr_return_and_schedules(self):
        cases = successful_cases()
        result = cases["1040nr"]
        self.assertEqual(result["1z"], Decimal("10000.00"))
        self.assertEqual(result["11b"], Decimal("10000.00"))
        self.assertEqual(result["15"], Decimal("10000.00"))
        self.assertEqual(result["16"], Decimal("1003.00"))
        self.assertEqual(cases["1040nra"]["8"], Decimal("1205.00"))
        self.assertEqual(cases["1040nrn"]["lines"]["15"], Decimal("100.00"))
        self.assertEqual(cases["1040nro"]["G"], "canada")
        self.assertEqual(cases["1040nro"]["H"], {2023: 0, 2024: 0, 2025: 200})
        self.assertEqual(cases["1040nrp"]["part1_number_of_transfers"], 1)
        self.assertEqual(cases["1040nrp"]["part2"]["part1_total_proceeds"], Decimal("100.00"))

    def test_8804_family(self):
        cases = successful_cases()
        self.assertEqual(cases["8804"]["lines"]["4e"], "1000.00")
        self.assertEqual(cases["8804"]["lines"]["5b"], "370.00")
        self.assertEqual(cases["8804"]["lines"]["10"], "370.00")
        self.assertEqual(cases["8804sa"]["must_attach"], False)
        self.assertEqual(cases["8804sa"]["lines"], {"1": "400.00", "65": "0.00"})
        statement = cases["8805"]["forms"][0]
        self.assertEqual(statement["lines"]["9"], "1000.00")
        self.assertEqual(statement["lines"]["10"], "370.00")

    def test_8804sa_annualized_path(self):
        kinds = ("corporate", "non_corporate_other", "rate_28_gain", "unrecaptured_1250_gain",
                 "adjusted_net_capital_gain")
        zeros = {kind: "0" for kind in kinds}
        period = {"ecti": {**zeros, "non_corporate_other": "1000"},
                  "state_and_local_reductions": zeros, "form_8804c_reductions": zeros}
        request = {
            "tax_year": 2025, "annualization_option": "standard", "form_8842_filed": False,
            "line_1_form_8804_line_5f": "100000.00", "periods": [period] * 4,
            "no_extraordinary_items_or_481a_adjustments": True, "source_id": "TEST-AN",
            "reviewed": True,
        }
        result = nc.form8804sa({}, {"request": request, "annualized": True})
        self.assertEqual(len(result["columns"]), 4)
        self.assertEqual(result["columns"][0]["36"], "370.00")
        self.assertNotIn("line_43", result)
        self.assertEqual(result["line_43_amounts"], ["370.00", "370.00", "0.00", "0.00"])

    def test_8621_modes(self):
        self.assertEqual(nc.form8621({"6a": "1000", "7a": "500", "8b": "100"}, {})["lines"]["8e"],
                         Decimal("1400.00"))
        self.assertEqual(nc.form8621({"10a": "1200", "10b": "1000", "11": "0"}, {})["lines"]["10c"],
                         Decimal("200.00"))
        result = nc.form8621({}, {
            "method": "section_1291", "holding_start": "2024-01-01", "event_date": "2025-12-31",
            "first_pfic_year": 2024, "distributions": "1000", "prior_distributions": ["0"],
            "interest": {"2024": "10.00"},
        })
        self.assertEqual(result["lines"]["16e"], Decimal("185.25"))
        self.assertEqual(result["lines"]["16f"], Decimal("10.00"))

    def test_8840_8843_8854(self):
        cases = successful_cases()
        self.assertTrue(cases["8840"]["file_form_8840"])
        self.assertTrue(cases["8840"]["closer_connection_exception"])
        self.assertEqual(cases["8843"]["4b"], 300)
        self.assertEqual(cases["8843"]["countable_days_2025"], 0)
        self.assertFalse(cases["8854"]["covered_expatriate"])

    def test_5471_8865(self):
        categories = nc.form5471({}, {
            "held_after": "60", "held_before": "60", "acquired_alone": "0",
            "control_percent": "60",
        })
        self.assertEqual(categories["categories"], ["4"])
        result = nc.form5471({"1a": "1000", "11": "200"}, {"method": "schedule_c"})
        self.assertEqual(result["schedule_c"]["lines"]["10"], Decimal("1000.00"))
        self.assertEqual(result["schedule_c"]["lines"]["19"], Decimal("800.00"))
        balanced = {key: "0" for key in nc._5471_F_KEYS}
        balanced["1"] = "100"
        balanced["21"] = "100"
        result = nc.form5471({}, {"method": "schedule_f", "entries": balanced})
        self.assertEqual(result["schedule_f"]["lines"]["14"], Decimal("100.00"))
        self.assertEqual(result["schedule_f"]["lines"]["24"], Decimal("100.00"))
        categories = nc.form8865({}, {
            "method": "categories", "interest": "60", "us_ten_percent_total": "60",
            "interest_after_contribution": "60", "value_contributed_12_months": "0",
            "direct_before": "60", "direct_after": "60",
        })
        self.assertEqual(categories["categories"], [1])
        result = nc.form8865({"1a": "1000"}, {"method": "schedule_b"})
        self.assertEqual(result["lines"]["22"], Decimal("1000.00"))
        result = nc.form8865({}, {"method": "schedules_m", "m1": {"1": "100"}, "m2": {"1": "50"}})
        self.assertEqual(result["m1"]["9"], Decimal("100.00"))
        result = nc.form8865({}, {"method": "schedule_n",
                                  "columns": {"a": {"1": "100", "10": "50"}}})
        self.assertEqual(result["columns"]["a"]["9"], Decimal("100.00"))

    def test_1120f_fsc_icd(self):
        cases = successful_cases()
        self.assertEqual(cases["1120f"]["page1"]["8a"], Decimal("500.00"))
        self.assertEqual(cases["1120fsc"]["columns"]["a"]["10"], Decimal("695.65"))
        self.assertEqual(cases["1120icd"]["lines"]["7"], Decimal("640.00"))
        excess = nc.form1120icd({}, {
            "method": "excess_receipts", "export_receipts": "12000000", "days_in_year": 365,
            "income_attributable": "100",
        })
        self.assertEqual(excess["part_ii"]["5"], Decimal("10000000.00"))
        deemed = nc.form1120icd({}, {
            "method": "deemed_distributions", "entries": {"1": "1000"},
            "taxable_income_line7": "500", "excess_income": "100",
            "c_corporation_percent": "50",
        })
        self.assertIn("schedule_j", deemed)
        self.assertEqual(deemed["lines"], {})

    def test_8288(self):
        result = nc.form8288({"6": "400000"}, {
            "kind": "1445a", "transfer_date": "2025-06-02", "residence_by_individuals": True,
        })
        self.assertEqual(result["rate"], Decimal("0.10"))
        self.assertEqual(result["tax"], Decimal("40000.00"))
        self.assertEqual(result["lines"]["6"], "400000.00")
        self.assertEqual(result["lines"]["7a"], "40000.00")
        self.assertEqual(result["lines"]["8"], "40000.00")
        exempt = nc.form8288({"6": "250000"}, {
            "kind": "1445a", "transfer_date": "2025-06-02", "residence_by_individuals": True,
        })
        self.assertEqual(exempt["line"], "exempt")
        self.assertEqual(exempt["lines"], {})

    def test_results_are_safe_for_print_mapping(self):
        for form, result in successful_cases().items():
            with self.subTest(form=form):
                entry_values(form, result, page=PROPOSED_PAGES[form])


if __name__ == "__main__":
    unittest.main()
