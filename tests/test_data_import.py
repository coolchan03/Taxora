"""Synthetic tests for document CSV/JSON import mapping and evidence."""
import unittest

from taxora.data_import import (
    DataImportError, import_1099_div_csv, import_1099_div_json, import_1099_int_csv,
    import_1099_int_json, import_trial_balance_csv, import_w2_csv, import_w2_json,
)
from taxora.import_validation import validate_import_proposal

TAXPAYER = "client-synthetic-0001"
YEAR = 2025

W2 = (
    "document_id,taxpayer_id,tax_year,box,amount,page,description\n"
    "doc-w2-1,client-synthetic-0001,2025,1,80000.00,1,Employer A wages\n"
    "doc-w2-2,client-synthetic-0001,2025,1,40000.00,,Employer B wages\n"
    "doc-w2-1,client-synthetic-0001,2025,2,5000.00,1,Federal withholding\n"
)

INT = (
    "document_id,taxpayer_id,tax_year,box,amount\n"
    "doc-int-1,client-synthetic-0001,2025,1,125.50\n"
    "doc-int-1,client-synthetic-0001,2025,3,25.25\n"
)

DIV = (
    "document_id,taxpayer_id,tax_year,box,amount\n"
    "doc-div-1,client-synthetic-0001,2025,1a,300.00\n"
    "doc-div-1,client-synthetic-0001,2025,1b,200.00\n"
)

TB = (
    "account_id,account_name,debit,credit,tax_form,tax_field,normal_balance,page\n"
    "cash,Cash,1000.10,0,,,,2\n"
    "interest,Interest Income,0,1000.10,1120-H,interest,credit,2\n"
)


def approve(result):
    return {"approved_by": "reviewer-001", "content_digest": result["content_digest"]}


def check(result):
    return validate_import_proposal(result, expected_company_id=TAXPAYER,
                                    expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR,
                                    evidence=result["evidence"], approval=approve(result))


class DocumentCsvTests(unittest.TestCase):
    def test_w2_csv_aggregates_boxes_and_feeds_review_gate(self):
        result = import_w2_csv(W2, expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR)
        inputs = {(i["form"], i["field"]): i for i in result["proposed_inputs"]}
        self.assertEqual(inputs[("W-2", "box1")]["value"], "120000.00")
        self.assertEqual(len(inputs[("W-2", "box1")]["source_split_ids"]), 2)
        self.assertEqual(inputs[("W-2", "box2")]["value"], "5000.00")
        self.assertEqual(inputs[("W-2", "box1")]["components"][0]["page"], 1)
        self.assertIsNone(inputs[("W-2", "box1")]["components"][1]["page"])
        self.assertEqual(result["documents"], ["doc-w2-1", "doc-w2-2"])
        self.assertFalse(result["posted"])
        report = check(result)
        self.assertTrue(report["postable"], [d.message for d in report["blockers"]])
        self.assertEqual(report["blockers"], [])
        self.assertFalse(report["posted"])

    def test_1099_int_and_div_csv(self):
        interest = import_1099_int_csv(INT, expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR)
        fields = {(i["form"], i["field"]): i["value"] for i in interest["proposed_inputs"]}
        self.assertEqual(fields, {("1099-INT", "box1"): "125.50", ("1099-INT", "box3"): "25.25"})
        dividends = import_1099_div_csv(DIV, expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR)
        fields = {(i["form"], i["field"]): i["value"] for i in dividends["proposed_inputs"]}
        self.assertEqual(fields, {("1099-DIV", "box1a"): "300.00", ("1099-DIV", "box1b"): "200.00"})
        self.assertTrue(check(interest)["postable"])
        self.assertTrue(check(dividends)["postable"])

    def test_json_documents_parse_like_csv(self):
        payload = {"document_id": "doc-w2-json", "taxpayer_id": TAXPAYER, "tax_year": YEAR,
                   "rows": [{"box": "1", "amount": "500.00", "page": 1},
                            {"box": "12a", "amount": "100.00"}]}
        result = import_w2_json(payload, expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR)
        inputs = {(i["form"], i["field"]): i["value"] for i in result["proposed_inputs"]}
        self.assertEqual(inputs[("W-2", "box1")], "500.00")
        self.assertEqual(inputs[("W-2", "box12A")], "100.00")
        self.assertTrue(check(result)["postable"])
        div = import_1099_div_json([{"document_id": "doc-div-json", "taxpayer_id": TAXPAYER,
                                     "tax_year": YEAR, "rows": [{"box": "2a", "amount": "75.00"}]}],
                                   expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR)
        self.assertEqual(div["proposed_inputs"][0]["field"], "box2a")

    def test_csv_refusals(self):
        cases = [
            W2.replace("box,amount", "box,value", 1),                         # missing column
            W2.replace(",description", ",notes", 1),                           # unknown column
            "document_id,taxpayer_id,tax_year,box,amount,amount\n" + W2.split("\n", 1)[1],  # duplicate
            W2.replace("80000.00", "-1.00", 1),                                # negative
            W2.replace("80000.00", "80000.005", 1),                            # non-cent
            W2.replace("80000.00", "80000", 1).replace("40000.00", "40000.005", 1),
            W2.replace("2025,1,80000.00", "2024,1,80000.00", 1),               # wrong year
            W2.replace("client-synthetic-0001,2025,1,80000.00", "other,2025,1,80000.00", 1),
            W2.replace("box,amount", "box,amount,extra", 1).replace(",description", "", 1),
            W2.replace("2025,1,80000.00", "2025,1,", 1),                       # empty amount
        ]
        for index, text in enumerate(cases):
            with self.subTest(case=index), self.assertRaises(DataImportError):
                import_w2_csv(text, expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR)
        for bad in ("", "   ", "a,b\n1,2\n"):
            with self.assertRaises(DataImportError):
                import_1099_int_csv(bad, expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR)

    def test_json_refusals(self):
        good = {"document_id": "doc-w2-json", "taxpayer_id": TAXPAYER, "tax_year": YEAR,
                "rows": [{"box": "1", "amount": "500.00"}]}
        bad = [
            "{", {"document_id": "d", "taxpayer_id": TAXPAYER, "tax_year": YEAR},
            dict(good, rows=[{"box": "1", "amount": 500.0}]),
            dict(good, rows=[]),
            dict(good, extra="x"),
            dict(good, rows=[{"box": "1", "amount": "5.005"}]),
        ]
        for index, payload in enumerate(bad):
            with self.subTest(case=index), self.assertRaises(DataImportError):
                import_w2_json(payload, expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR)


class TrialBalanceImportTests(unittest.TestCase):
    def test_balanced_trial_balance_maps_and_feeds_review_gate(self):
        result = import_trial_balance_csv(TB, document_id="doc-tb-1", taxpayer_id=TAXPAYER,
                                          expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR)
        self.assertTrue(result["balanced"])
        self.assertEqual((result["debits"], result["credits"]), ("1000.10", "1000.10"))
        inputs = {(i["form"], i["field"]): i for i in result["proposed_inputs"]}
        self.assertEqual(inputs[("1120-H", "interest")]["value"], "1000.10")
        self.assertEqual(inputs[("trial_balance", "cash")]["value"], "1000.10")
        self.assertEqual(inputs[("1120-H", "interest")]["account_ids"], ["interest"])
        self.assertTrue(check(result)["postable"])

    def test_unmapped_account_uses_account_id(self):
        text = ("account_id,account_name,debit,credit\n"
                "cash,Cash,100.00,0\n"
                "equity,Equity,0,100.00\n")
        result = import_trial_balance_csv(text, document_id="doc-tb-2", taxpayer_id=TAXPAYER,
                                          expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR)
        fields = {(i["form"], i["field"]): i["value"] for i in result["proposed_inputs"]}
        self.assertEqual(fields, {("trial_balance", "cash"): "100.00",
                                  ("trial_balance", "equity"): "-100.00"})

    def test_trial_balance_refusals(self):
        base = ("account_id,account_name,debit,credit\n"
                "cash,Cash,100.00,0\n"
                "equity,Equity,0,100.00\n")
        cases = [
            base.replace("0,100.00\n", "0,90.00\n"),                         # unbalanced
            base.replace("100.00,0", "100.00,5.00", 1),                      # both sides
            base.replace("100.00,0", "-100.00,0", 1),                        # negative
            base.replace("100.00,0", "100.005,0", 1),                        # non-cent
            base.replace("equity,Equity", "cash,Equity", 1),                 # duplicate account
            base.replace("account_name", "account_label", 1),                # unknown column
            base.replace("debit,credit", "debit,credit,page,extra", 1),      # extra header
            "account_id,account_name,debit,credit,tax_form,tax_field,normal_balance\ncash,Cash,1,0,1120,line,\n",
            # mapped row needs an explicit normal balance
            "account_id,account_name,debit,credit,tax_form,tax_field\ncash,Cash,1,0,1120,line\n",
        ]
        for index, text in enumerate(cases):
            with self.subTest(case=index), self.assertRaises(DataImportError):
                import_trial_balance_csv(text, document_id="doc-tb-1", taxpayer_id=TAXPAYER,
                                         expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR)
        with self.assertRaises(DataImportError):
            import_trial_balance_csv(base, document_id="doc-tb-1", taxpayer_id="other",
                                     expected_taxpayer_id=TAXPAYER, expected_tax_year=YEAR)


if __name__ == "__main__":
    unittest.main()
