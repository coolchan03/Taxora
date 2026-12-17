"""references/federal/irs/2025/f3800--2025.pdf pp. 1–4 and i3800--2025.pdf pp. 6–10."""
from io import BytesIO
from decimal import Decimal
import unittest
from pypdf import PdfReader

from taxora.hoa_3800 import compute, figure_credit_use
from taxora.hoa_pdf import review_pdf, review_text
from tests.test_hoa_pdf import credit_sample, sample


def row(line, amount, applied):
    return dict(line=line, amount=str(amount), applied=str(applied), reviewed=True)


def election_sample():
    data = sample()
    data["inputs"].update(tax_credits="240", elective_payment="160", estimated_payments="0")
    data["credit_rows"] = [dict(form="3800", amount="240", source_id="GBC", reviewed=True)]
    data["form_3800"] = [dict(row("4a", 400, 240), registration="TEST12345678")]
    data["overpayment"] = dict(credit="0", refund="160")
    return data


class BusinessCreditTests(unittest.TestCase):
    def test_form8810_current_passive_credit_flows_to_part_i_and_part_iii(self):
        passive = dict(line="1e", amount="0", applied="150", reviewed=True,
                       passive="200", passive_allowed="150", passive_report_line="3")
        pages, _, unused = compute([passive], "30000", 0, 150)
        self.assertEqual((pages[0][5], pages[0][6], pages[0][9]),
                         (Decimal("200.00"), Decimal("150.00"), Decimal("150.00")))
        self.assertEqual((pages[2][44], pages[2][47], pages[2][49], unused),
                         (Decimal("200.00"), Decimal("150.00"), Decimal("150.00"), Decimal("0.00")))

    def test_form8810_passive_credits_route_to_part_ii_lines24_and33(self):
        zone = dict(line="3", amount="0", applied="60", reviewed=True,
                    passive="90", passive_allowed="60", passive_report_line="24")
        pages, _, _ = compute([zone], "30000", 0, 60)
        self.assertEqual((pages[1][6], pages[1][7], pages[1][8]),
                         (Decimal("90.00"), Decimal("60.00"), Decimal("60.00")))
        self.assertEqual((pages[3][4], pages[3][7]),
                         (Decimal("90.00"), Decimal("60.00")))

        specified = dict(line="4b", amount="0", applied="60", reviewed=True,
                         passive="90", passive_allowed="60", passive_report_line="33")
        pages, _, _ = compute([specified], "30000", 0, 60)
        self.assertEqual((pages[1][15], pages[1][16]),
                         (Decimal("90.00"), Decimal("60.00")))
        self.assertEqual((pages[3][24], pages[3][27]),
                         (Decimal("90.00"), Decimal("60.00")))

    def test_incomplete_history_blocks_export(self):
        from taxora.hoa_3800 import history_statements
        prior = dict(line="1e", year=2023, amount="50", reviewed=True)
        for history in ("100 2023=50", "100 2023=50 2024=1", "100 2023=50 2023=0 2024=0",
                        "100 2021=50 2023=0 2024=0"):
            with self.subTest(history=history), self.assertRaises(ValueError):
                history_statements([dict(prior, history=history)])

    def test_final_year_and_multiple_part_vi_pages(self):
        # 2005 has its last carryforward year in 2025. 36 rows need a second Part VI.
        prior = [dict(line=line, year=year, amount="10", reviewed=True)
                 for year in range(2005, 2023) for line in ("1e", "1c")]
        pages, _, _ = compute([], "5", 0, 5, carryovers=prior)
        self.assertEqual((pages[6][160], pages[6][161], pages[6][162]), (5, 15, 340))
        self.assertEqual((pages[8][1], pages[8][7]), ("1c", 5))
        self.assertEqual((pages[9][0], pages[9][1][1], pages[9][1][2]), (9, "1e", 2022))

    def test_part_iv_and_vi_earliest_year_first(self):
        # f3800--2025.pdf pp. 1, 5, 7, 9. i3800--2025.pdf pp. 4, 11–13.
        # 240 tax uses 100 from 2022 and 140 from 2024. The remaining 60 carries.
        data = sample()
        data["inputs"].update(tax_credits="240", estimated_payments="0")
        data["credit_rows"] = [dict(form="3800", amount="240", source_id="GBC", reviewed=True)]
        data["carryovers_3800"] = [dict(line="1e", year=y, amount=str(v), reviewed=True)
                                   for y, v in [(2024, 200), (2022, 100)]]
        self.assertFalse(review_text(**data)["ready_for_review"])
        data["carryovers_3800"][0]["history"] = "300 2023=50 2024=50"
        data["carryovers_3800"][1]["history"] = "150 2022=20 2023=30 2024=0"
        text = review_text(**data)["text"]
        self.assertIn("Original credit 300.00", text)
        self.assertIn("remaining for 2026 60.00", text)
        pdf = PdfReader(BytesIO(review_pdf(**data)))
        self.assertIn("Balance entering 2025: 100.00", pdf.pages[-2].extract_text())
        fields = {key.split(".")[-1]: value.get("/V") for key, value in pdf.get_fields().items()
                  if key.startswith("Form3800.")}
        for key, value in {"f1_7":"300.00", "f1_9":"300.00", "f2_21":"240.00",
                           "f5_37":"2", "f5_38":"2024", "f5_45":"60.00",
                           "f7_160":"240.00", "f7_162":"60.00", "f9_2":"2022",
                           "f9_7":"100.00", "f9_16":"140.00", "f9_18":"60.00"}.items():
            self.assertEqual(fields[key + "[0]"], value)

    def test_prior_credits_by_class(self):
        # 40 ordinary + 25 zone + 100 specified limits 2025 specified use to 75.
        prior = [dict(line=k, year=2023, amount=str(v), reviewed=True)
                 for k, v in [("1e", 40), ("3", 25), ("4b", 100)]]
        pages, _, unused = compute([row("4b", 90, 75)], "240", 0, 240, carryovers=prior)
        self.assertEqual((pages[0][7], pages[1][5], pages[1][17]), (40, 25, 100))
        self.assertEqual((pages[6][142], pages[6][151], pages[6][160], unused), (100, 40, 165, 15))
        with self.assertRaisesRegex(ValueError, "line 5 applied"):
            compute([row("4b", 90, 90)], "240", 0, 240, carryovers=prior)
        for invalid in (prior * 2, [dict(prior[0], year=2004)], [dict(prior[0], reviewed=False)]):
            with self.assertRaises(ValueError):
                compute([], "240", 0, 0, carryovers=invalid)

    def test_column_i_and_line_21_figured_by_class_after_carryforwards(self):
        # Same case as above with column (i) left out: carryforwards use 40, 25 and 100 of each
        # class limit; the 2025 line 4b credit gets the 75 left in the specified class (line 37),
        # so line 21 = 240 and 15 is unused (i3800--2025.pdf Credit Ordering Rule).
        prior = [dict(line=k, year=2023, amount=str(v), reviewed=True)
                 for k, v in [("1e", 40), ("3", 25), ("4b", 100)]]
        bare = [dict(line="4b", amount="90", reviewed=True)]
        out = figure_credit_use(bare, "240", 0, carryovers=prior)
        self.assertEqual((out["rows"][0]["applied"], out["line21"], out["unused_2025_credit"]),
                         ("75.00", Decimal("240.00"), Decimal("15.00")))
        compute(out["rows"], "240", 0, out["line21"], carryovers=prior)  # reconciles as reviewed

    def test_current_credits_used_in_the_listed_order(self):
        # Tax 150 (under $25,000, so line 13 = 0): line 17 = 150. The research credit (1c) comes
        # before the disabled access credit (1e) in the order list: 1c 100, then 1e 50; 50 unused.
        bare = [dict(line="1e", amount="100", reviewed=True), dict(line="1c", amount="100", reviewed=True)]
        out = figure_credit_use(bare, "150", 0)
        self.assertEqual([r["applied"] for r in out["rows"]], ["50.00", "100.00"])
        self.assertEqual((out["line21"], out["unused_2025_credit"]), (Decimal("150.00"), Decimal("50.00")))
        for invalid in ([row("1c", 100, 0)], [dict(line="4a", amount="10", reviewed=True,
                                                   registration="TEST12345678")]):
            with self.assertRaises(ValueError):
                figure_credit_use(invalid, "150", 0)

    def test_pass_through_carryovers_print_year_ein_and_passive_columns(self):
        # Hand case: $40+$60 nonpassive, $100 passive before/after; oldest $50 applied.
        prior = [
            dict(line="1e", year=2023, amount="40", pass_through_ein="11-1111111", reviewed=True),
            dict(line="1e", year=2024, amount="60", pass_through_ein="22-2222222", reviewed=True),
        ]
        # Current Form 3800 limit allows the carryover before current credits are considered.
        pages, _, _ = compute([], "1000", 0, 100, carryovers=prior)
        self.assertEqual((pages[4][37], pages[4][38], pages[4][42], pages[4][43]),
                         (2, 2024, Decimal("100.00"), Decimal("100.00")))
        self.assertEqual((pages[8][1], pages[8][2], pages[8][3], pages[8][6], pages[8][7]),
                         ("1e", 2023, "11-1111111", Decimal("40.00"), Decimal("40.00")))
        self.assertEqual((pages[8][10], pages[8][11], pages[8][12], pages[8][15], pages[8][16]),
                         ("1e", 2024, "22-2222222", Decimal("60.00"), Decimal("60.00")))
        from taxora.form3800_part3_carryforward import part_iv_detail
        summary = part_iv_detail([
            dict(line="1e", origin_year=2023, nonpassive="40", passive_before="0", passive_after="0",
                 applied="40", adjusted="0", pass_through_ein="11-1111111"),
            dict(line="1e", origin_year=2024, nonpassive="60", passive_before="0", passive_after="0",
                 applied="60", adjusted="0", pass_through_ein="22-2222222"),
        ], tax_year=2025)
        self.assertEqual(summary["lines"]["1e"]["c"], ["22-2222222"])

    def test_single_vintage_prints_current_year_passive_before_after_and_source_ein(self):
        from taxora.hoa_3800 import _carry_pages, _carryovers
        from taxora.form3800_part3_carryforward import part_iv_detail
        rows = [dict(line="1e", year=2024, amount="0", reviewed=True,
                     pass_through_ein="12-3456789", passive_before="80", passive_after="60")]
        items, _ = _carryovers(rows)
        pages, unused = _carry_pages(items, {"2": Decimal("30"), "3": Decimal(0), "5": Decimal(0)})
        self.assertEqual(unused, [])
        self.assertEqual((pages[0][40], pages[0][41], pages[0][42], pages[0][43], pages[0][44], pages[0][45]),
                         (Decimal("80.00"), Decimal("60.00"), Decimal("0.00"), Decimal("30.00"),
                          Decimal("0.00"), Decimal("30.00")))
        self.assertEqual(pages[0][39], "12-3456789")

    def test_passive_vintages_combine_for_part_iv_without_losing_history_rows(self):
        from taxora.hoa_3800 import combine_passive_carryovers
        rows = [
            dict(line="1e", year=2024, amount="0", passive_before="30", passive_after="10",
                 history="40 2024=10", reviewed=True),
            dict(line="1e", year=2024, amount="0", passive_before="20", passive_after="5",
                 history="25 2024=5", reviewed=True),
        ]
        combined = combine_passive_carryovers(rows)
        self.assertEqual(len(combined), 1)
        self.assertEqual((combined[0]["passive_before"], combined[0]["passive_after"]), ("50.00", "15.00"))
        self.assertEqual(combined[0]["part_vi_item_count"], 2)
        self.assertNotIn("history", combined[0])

    def test_multiple_facilities_and_continuation(self):
        # references/federal/irs/2025/f3800--2025.pdf pp. 4, 8 and i3800--2025.pdf pp. 9, 12.
        # 16 facilities x 25 = 400. Applied 16 x 15 = 240, leaving 160.
        data = election_sample()
        data["form_3800"] = [dict(row("4a", 25, 15), registration=f"TEST{i:08d}")
                             for i in range(16, 0, -1)]
        reader = PdfReader(BytesIO(review_pdf(**data)))
        values = {(k.split(".")[0], k.split(".")[-1]): v.get("/V") for k, v in reader.get_fields().items()}
        for key, expected in ((11, "16"), (12, "TEST00000016"), (18, "400.00"),
                              (19, "240.00"), (20, "160.00")):
            self.assertEqual(values["Form3800", f"f4_{key}[0]"], expected)
        for n in range(16):
            prefix = "Form3800" if n < 15 else "Form3800PartV2"
            upper, lower = 10 * (n % 15), 150 + 8 * (n % 15)
            for key, expected in ((upper + 1, "4a"), (upper + 2, f"TEST{16-n:08d}"),
                                  (upper + 9, "25.00"), (lower + 3, "25.00"),
                                  (lower + 6, "15.00"), (lower + 7, "10.00")):
                self.assertEqual(values[prefix, f"f8_{key}[0]"], expected)

    def test_facility_overclaim_cannot_hide_in_aggregate(self):
        rows = [dict(row("1v", 100, 101), registration="TEST00000001"),
                dict(row("1v", 300, 139), registration="TEST00000002")]
        with self.assertRaisesRegex(ValueError, "facility"):
            compute(rows, "240", 0, 240, elective_payment="160")

    def test_election_pdf_and_refund(self):
        # references/federal/irs/2025/i3800--2025.pdf pp. 9–11, i1120h--2025.pdf p. 7.
        # $400 gross election - $240 against tax leaves $160 net, all refundable.
        data = election_sample()
        review = review_text(**data)
        self.assertIn("Attach Form 3468", str(review["open_items"]))
        self.assertNotIn("unused business credit", review["text"])
        self.assertEqual(review["lines"]["25"], "160.00")
        pdf = PdfReader(BytesIO(review_pdf(**data)))
        values = {(k.split(".")[0], k.split(".")[-1]): v.get("/V") for k, v in pdf.get_fields().items()}
        for field in (44, 45, 47, 49):
            self.assertEqual(values["topmostSubform[0]", f"f1_{field}[0]"], "160.00")
        self.assertEqual(values["Form3800", "f4_12[0]"], "TEST12345678")
        for field, amount in ((18, 400), (19, 240), (20, 160), (168, 400), (169, 240), (170, 160)):
            self.assertEqual(values["Form3800", f"f4_{field}[0]"], f"{amount}.00")
        data["inputs"]["elective_payment"] = "400"
        with self.assertRaisesRegex(ValueError, "23f"):
            review_pdf(**data)

    def test_election_registration_and_allocation(self):
        for line in ("1d", "1v", "4a"):
            item = dict(row(line, 400, 0), registration="TEST12345678")
            pages, forms, unused = compute([item], "0", 0, 0, elective_payment="400")
            self.assertEqual((forms, unused, pages[3][170]), (["Form 3468"], 0, 400))
            for bad in ("", "123", "TEST1234567!", "1234567890123"):
                with self.assertRaisesRegex(ValueError, "registration"):
                    compute([dict(item, registration=bad)], "0", 0, 0)
        with self.assertRaisesRegex(ValueError, "registration"):
            compute([item, dict(item, line="1v")], "0", 0, 0)
        with self.assertRaisesRegex(ValueError, "aggregate"):
            compute([dict(item, applied="100"), row("4b", 100, 0)], "100", 0, 100,
                    elective_payment="300")

    def test_limit_and_class_order(self):
        # 31000 - 1000 FTC = 30000. 25% of 5000 = 1250. 28750 available.
        rows = [row("1e", 28000, 28000), row("3", 500, 500), row("4b", 800, 250)]
        pages, forms, unused = compute(rows, "31000", 1000, 28750)
        self.assertEqual((pages[0][18], pages[1][9], pages[1][20]), ("1250.00", "500.00", "250.00"))
        self.assertEqual(unused, 550)
        self.assertEqual(forms, ["Form 5884", "Form 8826", "Form 8844"])
        rows[1]["applied"] = "400"
        rows[2]["applied"] = "350"
        with self.assertRaisesRegex(ValueError, "line 3 applied"):
            compute(rows, "31000", 1000, 28750)

    def test_attachment(self):
        data = credit_sample()
        data["form_3800"] = [row("1e", 12, 12), row("4b", 8, 8)]
        # Line 20 tax 240 less FTC 10 leaves 230, allowing the full 12 + 8.
        review = review_text(**data)
        self.assertNotIn("Attach Form 3800", str(review["open_items"]))
        self.assertIn("Attach Form 8826", str(review["open_items"]))
        self.assertFalse(review["ready_for_review"])
        reader = PdfReader(BytesIO(review_pdf(**data)))
        self.assertEqual(len(reader.pages), 11)
        fields = {k.split(".")[-1]: v.get("/V") for k, v in reader.get_fields().items()
                  if k.startswith("Form3800.")}
        for name, amount in {"f1_16":230, "f1_22":12, "f2_21":20, "f3_45":12,
                             "f4_25":8, "f4_169":20}.items():
            self.assertEqual(fields[name + "[0]"], f"{amount}.00")

    def test_invalid_detail(self):
        item = row("1e", 20, 20)
        for rows in ([item, item], [dict(item, reviewed=False)], [dict(item, line="1a")],
                     [row("1e", 21, 21)], [row("1e", 20, 22)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                compute(rows, "240", 10, 20)
