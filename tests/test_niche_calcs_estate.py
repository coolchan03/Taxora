"""Adapters connecting estate, gift and fiduciary niche screens to their 2025 engines."""
import unittest
from decimal import Decimal as D

from taxora import form_screens, niche_calcs_estate as nc
from taxora.print_from_calc import entry_values

W0 = {s: {"dod": "0", "alt": "0"} for s in "ABCDEFGHI"}


def gross(**kw):
    items = {s: {"dod": []} for s in "ABCDEFGHI"}
    items.update(kw)
    return {"elected": False, "items": items, "schedule_w": W0, "joint_spouse": []}


def build706_answers():
    return dict(
        gross_estate=gross(A={"dod": ["20000000.00"]}),
        deductions={
            "j": {"funeral_items": ["300000.00"], "admin_items": [], "misc_items": []},
            "k": {"debt_items": ["150000.00"], "mortgage_items": ["50000.00"]},
            "l": {"loss_items": [], "admin_not_claims_items": []},
            "o": {"gift_items": []},
        },
        part5_items={"item10": "0", "item18": "500000.00", "item23": "0"},
        part2={"state_death_tax_deduction": "0", "adjusted_taxable_gifts": "0",
               "gift_tax_payable": "0", "adjustment_to_credit": "0",
               "line13_foreign_credit": "0", "line15": "0", "line16": "0",
               "line21": "500000.00"},
    )


def gsd_dist(value, ratio, item=1, **kw):
    base = {"trust_tin": "00-0000000", "item": item, "date": "2025-06-30",
            "value": value, "inclusion_ratio": ratio}
    base.update(kw)
    return base


def schedule_r_part(items=(), line3="0", line4="0", line7="0"):
    return {"items": list(items), "line3": line3, "line4": line4, "line7": line7}


def gift709(donee="Child", amount="1019000.00", **kw):
    base = {"donee": donee, "amount": amount, "interest": "present", "kind": "other"}
    base.update(kw)
    return base


def gift709na(donee, value, relation="other", present=True):
    return {"donee": donee, "value": value, "relation": relation, "present_interest": present}


def schedule_b_result():
    return {"7": D("40000.00"), "11": D("50000.00"), "15": D("30000.00")}


CLASSES = {"interest": "10000", "ordinary_dividends": "20000",
           "qualified_dividends": "15000", "tax_exempt": "10000"}


class ScreenInputTests(unittest.TestCase):
    def test_every_proposed_entry_line_exists_on_the_screen(self):
        for form, lines in nc.ENTRY_LINES.items():
            names = {field.line for section in form_screens.sections_for(form)
                     for field in section.fields}
            self.assertEqual(set(lines) - names, set(), form)

    def test_page_one_entry_lines_are_mapped_on_page_one(self):
        import json
        for form, lines in nc.ENTRY_LINES.items():
            if form in ("1041sd", "706sr1"):
                continue
            mapped = json.load(open(f"data/pdf_field_maps/{form}-2025.json"))["mapped"]
            for line in lines:
                self.assertIn(f"p1:{line}", mapped, (form, line))

    def test_r1_page_two_entry_lines_are_mapped_on_page_two(self):
        import json
        mapped = json.load(open("data/pdf_field_maps/706sr1-2025.json"))["mapped"]
        for line in nc.ENTRY_LINES["706sr1"]:
            self.assertIn(f"p2:{line}", mapped, line)

    def test_every_adapter_refuses_blank_and_non_mapping_answers(self):
        functions = {
            "706": nc.form706, "706gsd": nc.form706gsd, "706gsd1": nc.form706gsd1,
            "706gst": nc.form706gst, "706na": nc.form706na, "706sr": nc.form706sr,
            "706sr1": nc.form706sr1, "706sp": nc.form706sp, "706spc": nc.form706spc, "709": nc.form709,
            "709na": nc.form709na,
            "1041qft": nc.form1041qft, "1041sd": nc.form1041sd,
            "1041sk1": nc.form1041sk1, "1041t": nc.form1041t,
        }
        self.assertEqual(set(functions), set(nc.ENTRY_LINES))
        for form, function in functions.items():
            with self.subTest(form=form):
                with self.assertRaises(ValueError):
                    function({}, {})
                with self.assertRaises(ValueError):
                    function({}, ["not", "a", "mapping"])


class Form706AdapterTests(unittest.TestCase):
    def test_return_flattens_part2_and_maps_page_lines(self):
        result = nc.form706({}, build706_answers())
        self.assertEqual(result["22"], D("1704000.00"))
        values, _ = entry_values("706", result, page=1)
        self.assertEqual(values["706:p1:1"], "20000000.00")
        self.assertEqual(values["706:p1:12"], "2204000.00")

    def test_missing_nested_part_refuses(self):
        answers = build706_answers()
        del answers["deductions"]
        with self.assertRaises(ValueError):
            nc.form706({}, answers)


class Form706GSDAdapterTests(unittest.TestCase):
    ANSWERS = {"distributions": [gsd_dist("10000", "0.250", 1),
                                 gsd_dist("20000", "0.330", 2),
                                 gsd_dist("30000", "0.500", 3)],
               "expenses": "200"}

    def test_distributions_and_screen_line_8(self):
        result = nc.form706gsd({"8": "10000"}, self.ANSWERS)
        self.assertEqual(result["4"], D("80.33"))
        self.assertEqual(result["7"], D("9607.87"))
        self.assertEqual(result["10a"], D("392.13"))
        values, _ = entry_values("706gsd", result, page=1)
        self.assertEqual(values["706gsd:p1:7"], "9607.87")

    def test_answer_payment_still_used_when_screen_blank(self):
        result = nc.form706gsd({}, {**self.ANSWERS, "payment_7004": "10000"})
        self.assertEqual(result["10a"], D("392.13"))


class Form706GSD1AdapterTests(unittest.TestCase):
    def test_notification_lists_items(self):
        items = [{"description": "Synthetic cash", "date": "2025-03-01",
                  "value": "10000.00", "inclusion_ratio": "0.250"}]
        result = nc.form706gsd1({}, {"items": items})
        self.assertEqual(result["total_tentative_transfer"], D("2500.00"))

    def test_answer_flags_must_be_yes_or_no(self):
        items = [{"description": "Synthetic cash", "date": "2025-03-01",
                  "value": "10000.00", "inclusion_ratio": "0.250"}]
        with self.assertRaises(ValueError):
            nc.form706gsd1({}, {"items": items, "nonexplicit_trust": "maybe"})


class Form706GSTAdapterTests(unittest.TestCase):
    ANSWERS = {
        "termination_date": "2025-06-30",
        "value_items": [{"description": "Trust A securities", "value": "1000000.00"},
                        {"description": "Trust A real estate", "value": "500000.00"}],
        "general_expenses": [{"description": "Trustee fee", "amount": "30000.00"}],
        "specific_expenses": [{"description": "Termination appraisal", "amount": "5000.00"}],
        "allocation_percent": "50", "inclusion_ratio": "0.250",
    }

    def test_schedule_a_lines_and_screen_payment(self):
        result = nc.form706gst({"8": "100000"}, self.ANSWERS)
        self.assertEqual(result["part4_line28"], D("148000.00"))
        self.assertEqual(result["lines"]["6a.1"], D("148000.00"))
        self.assertEqual(result["lines"]["9"], D("48000.00"))
        values, _ = entry_values("706gst", result, page=1)
        self.assertEqual(values["706gst:p1:6a.1"], "148000.00")
        self.assertEqual(values["706gst:p1:9"], "48000.00")

    def test_missing_termination_date_refuses(self):
        answers = dict(self.ANSWERS)
        del answers["termination_date"]
        with self.assertRaises(ValueError):
            nc.form706gst({}, answers)


class Form706NAAdapterTests(unittest.TestCase):
    def test_tax_and_credit_lines(self):
        result = nc.form706na({}, {"date_of_death": "2025-03-01", "us_gross_estate": "500000",
                                   "outside_gross_estate": "1500000", "expenses": "100000"})
        self.assertEqual(result["part4"]["10"], D("475000.00"))
        self.assertEqual(result["8"], D("134300.00"))
        values, _ = entry_values("706na", result, page=1)
        self.assertEqual(values["706na:p1:8"], "134300.00")

    def test_screen_gifts_and_part2_credit_override(self):
        result = nc.form706na({"2": "10000", "9": "0"}, {
            "date_of_death": "2025-03-01", "us_gross_estate": "60000"})
        self.assertEqual(result["2"], D("10000.00"))
        self.assertEqual(result["3"], D("70000.00"))  # 60,000 - 0 + 10,000


class Form706SRAdapterTests(unittest.TestCase):
    def test_schedule_r_lines(self):
        answers = {
            "line1": "13990000.00", "line2": "0", "line3": "0", "line6": "0",
            "part2": schedule_r_part(["1000000.00"], "40000.00", "10000.00", "400000.00"),
            "part3": schedule_r_part(["700000.00"], "100000.00", "0", "600000.00"),
            "trust_allocations": ["2000000.00"],
        }
        result = nc.form706sr({}, answers)
        self.assertEqual(result["part2"]["9"], D("157142.86"))
        self.assertEqual(result["lines"]["11"], D("10990000.00"))
        values, _ = entry_values("706sr", result, page=1)
        self.assertEqual(values["706sr:p1:11"], "10990000.00")

    def test_screen_line_1_overrides(self):
        answers = {
            "line2": "0", "line3": "0", "line6": "0",
            "part2": schedule_r_part(), "part3": schedule_r_part(),
            "trust_allocations": [],
        }
        result = nc.form706sr({"1": "1000000.00"}, answers)
        self.assertEqual(result["part1"]["8"], D("1000000.00"))


class JsonAnswerTests(unittest.TestCase):
    def test_nested_answers_accept_json_text(self):
        import json
        gifts = json.dumps([gift709()])
        result = nc.form709({}, {"gifts": gifts})
        self.assertEqual(result["1"], D("1000000.00"))
        with self.assertRaises(ValueError):
            nc.form709({}, {"gifts": '{"donee": "A"}'})
        with self.assertRaises(ValueError):
            nc.form706na({}, {"date_of_death": "2025-03-01", "us_gross_estate": "1",
                              "part2": "[1, 2]"})


class Form706SR1AdapterTests(unittest.TestCase):
    def test_screen_lines_and_items_answer(self):
        result = nc.form706sr1({"3": "25000.00", "5": "0", "7": "100000.00"},
                               {"items": ["1000000.00"]})
        self.assertEqual((result["4"], result["6"], result["8"], result["9"]),
                         (D("1025000.00"), D("1025000.00"), D("925000.00"), D("264285.71")))
        values, _ = entry_values("706sr1", result, page=2)
        self.assertEqual(values["706sr1:p2:9"], "264285.71")

    def test_answers_override_blank_screen_lines_and_flags(self):
        result = nc.form706sr1({}, {"items": ["1000.00"], "line7": "400.00",
                                     "property_bears_tax": "no"})
        self.assertEqual(result["9"], D("240.00"))
        self.assertFalse(result["property_bears_tax"])

    def test_missing_items_refuses(self):
        with self.assertRaises(ValueError):
            nc.form706sr1({"3": "100"}, {})
        with self.assertRaises(ValueError):
            nc.form706sr1({}, {"items": []})


class Form706SPCAdapterTests(unittest.TestCase):
    ANSWERS = {
        "identity": {"decedent_name": "Synthetic Decedent", "decedent_ssn": "000-00-0000",
                     "fiduciary_name": "Synthetic Fiduciary", "date_of_death": "2025-03-01",
                     "number_of_claims": 1},
        "claim_type": "protective", "amount_in_contest": "250000.00",
        "claims": [{"schedule": "K", "schedule_line": "1", "item_number": "1",
                    "identification": "Synthetic pending claim"}],
    }

    def test_protective_claim_record_from_answers(self):
        result = nc.form706spc({}, self.ANSWERS)
        self.assertFalse(result["tax_computed"])
        self.assertEqual(result["claim_line"], "9a")
        self.assertEqual(result["lines"], {"7": 1})
        self.assertEqual(result["part1"]["number_of_claims"], 1)

    def test_blank_answers_refuse(self):
        with self.assertRaises(ValueError):
            nc.form706spc({}, {"claim_type": "protective"})


class Form709AdapterTests(unittest.TestCase):
    def test_gift_return_lines(self):
        result = nc.form709({}, {"gifts": [gift709()]})
        self.assertEqual(result["4"], D("345800.00"))
        self.assertEqual(result["19"], D("0.00"))
        values, _ = entry_values("709", result, page=1)
        self.assertEqual(values["709:p1:1"], "1000000.00")

    def test_tax_year_2024_is_passed_to_the_engine(self):
        self.assertEqual(nc.form709({}, {"gifts": [gift709()], "tax_year": "2024"})["tax_year"], 2024)
        with self.assertRaisesRegex(ValueError, "2024 and 2025"):
            nc.form709({}, {"gifts": [gift709()], "tax_year": "2023"})

    def test_screen_prior_credit_and_prepaid_override(self):
        result = nc.form709({"8": "1000000.00", "18": "1000.00"},
                            {"gifts": [gift709()]})
        self.assertEqual(result["1"], D("1000000.00"))
        self.assertEqual(result["8"], D("1000000.00"))
        self.assertEqual(result["18"], D("1000.00"))


class Form709NAAdapterTests(unittest.TestCase):
    def test_gift_tax_lines(self):
        result = nc.form709na({}, {"gifts": [
            gift709na("A", "119000"), gift709na("S", "200000", "noncitizen_spouse")]})
        self.assertEqual(result["schedule_a_part4"]["2"], D("209000.00"))
        self.assertEqual(result["12"], D("26800.00"))
        values, _ = entry_values("709na", result, page=1)
        self.assertEqual(values["709na:p1:12"], "26800.00")
        with self.assertRaises(ValueError):
            nc.form709na({}, {"gifts": []})

    def test_tax_year_2024_is_passed_to_the_engine(self):
        gift = [gift709na("A", "100000")]
        self.assertEqual(nc.form709na({}, {"gifts": gift, "tax_year": "2024"})["tax_year"], 2024)
        self.assertEqual(nc.form709na({}, {"gifts": gift})["tax_year"], 2025)
        with self.assertRaisesRegex(ValueError, "2024 and 2025"):
            nc.form709na({}, {"gifts": gift, "tax_year": "2023"})


class Form1041QFTAdapterTests(unittest.TestCase):
    def test_single_trust_from_screen_values(self):
        result = nc.form1041qft({"1a": "4000", "4": "1000", "7": "500",
                                 "15": "0", "17": "700", "18": "0"}, 
                                {"credited_to_next_year": "11"})
        self.assertEqual(result["lines"]["11"], D("4500.00"))
        self.assertEqual(result["lines"]["12"], D("639.00"))
        self.assertEqual(result["lines"]["20"], D("61.00"))
        self.assertEqual(result["lines"]["21b"], D("50.00"))
        values, _ = entry_values("1041qft", result, page=1)
        self.assertEqual(values["1041qft:p1:12"], "639.00")

    def test_composite_trusts_from_answers(self):
        result = nc.form1041qft({}, {"trusts": [{"1a": "3000"}, {"1a": "3000"}, {"6": "100"}],
                                     "niit": "5"})
        self.assertEqual(result["lines"]["11"], D("5900.00"))
        self.assertEqual(result["lines"]["12"], D("600.00"))
        self.assertEqual(result["lines"]["16"], D("605.00"))

    def test_only_credit_without_trust_refuses(self):
        with self.assertRaises(ValueError):
            nc.form1041qft({"17": "100"}, {})


class Form1041SDAdapterTests(unittest.TestCase):
    def test_parts_i_to_iv_from_screen_lines(self):
        result = nc.form1041sd({"4": "1000", "5": "-200", "11": "3000"}, {})
        self.assertEqual(result["7"], D("800.00"))
        self.assertEqual(result["16"], D("3000.00"))
        values, _ = entry_values("1041sd", result)
        self.assertEqual(values["1041sd:p1:7"], "800.00")
        self.assertEqual(values["1041sd:p1:16"], "3000.00")

    def test_rows_and_part_v_from_answers(self):
        result = nc.form1041sd({}, {
            "short_rows": {"1a": {"d": "10000", "e": "12000"}},
            "long_rows": {"8a": {"d": "50000", "e": "30000"}},
            "long_amounts": {"13": "1500"}, "long_carryover": "2000",
            "beneficiaries_18a": "5000",
            "part_v": {"taxable_income": "20000", "sd_18a_col2": "14500",
                       "sd_19_col2": "12500", "qualified_dividends": "0"},
        })
        self.assertEqual(result["16"], D("19500.00"))
        self.assertEqual(result["45"], D("3439.00"))
        values, _ = entry_values("1041sd", result)
        self.assertEqual(values["1041sd:p1:16"], "19500.00")
        self.assertEqual(values["1041sd:p2:45"], "3439.00")

    def test_carryover_uses_result(self):
        result = nc.form1041sd({"5": "-1200"}, {"carryover": {
            "line23_before_floor": "1000", "exemption": "100"}})
        self.assertEqual(result["capital_loss_carryover"]["9"], D("0.00"))


class Form1041SK1AdapterTests(unittest.TestCase):
    def test_shares_from_schedule_b_result(self):
        result = nc.form1041sk1({}, {
            "schedule_b_result": schedule_b_result(), "classes": CLASSES,
            "beneficiaries": [
                {"name": "A", "required_current": "20000", "other_amounts": "0"},
                {"name": "B", "required_current": "10000", "other_amounts": "0"},
                {"name": "C", "required_current": "0", "other_amounts": "20000"}],
        })
        self.assertEqual(len(result["k1"]), 3)
        self.assertEqual(result["k1"][0]["1"], D("5000.00"))
        self.assertEqual(result["taxable_total"], D("30000.00"))

    def test_schedule_b_kwargs_and_line12(self):
        result = nc.form1041sk1({}, {
            "schedule_b": {
                "adjusted_total_income": "30000", "tax_exempt_interest": "10000",
                "net_gain_schedule_d": "0", "schedule_a_line4": "0",
                "schedule_a_line5": "0", "page1_line4_gain": "0",
                "accounting_income": "50000", "required_current": "12000",
                "other_distributions": "0", "tax_exempt_in_distributions": "3000"},
            "classes": CLASSES,
            "beneficiaries": [{"name": "A", "required_current": "12000", "other_amounts": "0"}],
            "line12": {"line2": "10000", "line7": "40000", "line11": "12000"},
        })
        self.assertEqual(result["k1"][0]["1"], D("3000.00"))
        self.assertEqual(result["line12"], D("3000.00"))


class Form1041TAdapterTests(unittest.TestCase):
    answers = {"estimated_payments_made": "1500", "beneficiaries": [
        {"name": "A", "tin": "11-1111111", "individual": True, "amount": "600"},
        {"name": "B", "tin": "22-2222222", "individual": False, "amount": "400"}]}

    def test_screen_line_1_and_allocations(self):
        result = nc.form1041t({"1": "1000"}, self.answers)
        self.assertEqual(result["4"], D("1000.00"))
        self.assertEqual(result["3"], D("0.00"))
        self.assertEqual(result["k1_box_13_code_a"], {"11-1111111": D("600.00"),
                                                      "22-2222222": D("400.00")})
        values, _ = entry_values("1041t", result, page=1)
        self.assertEqual(values["1041t:p1:4"], "1000.00")

    def test_answer_allocated_total_used_when_line_blank(self):
        result = nc.form1041t({}, {**self.answers, "allocated_total": "1000"})
        self.assertEqual(result["1"], D("1000.00"))


if __name__ == "__main__":
    unittest.main()
