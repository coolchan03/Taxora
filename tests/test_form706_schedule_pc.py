"""Schedule PC (Form 706) protective claim for refund record: validation only, no tax.

Sources: f706spc--2025.pdf; i706--2025.pdf pages 55-56. Synthetic values.
"""
import unittest

from taxora.form706_schedule_pc import schedule_pc


def identity(**kw):
    base = {"decedent_name": "Synthetic Decedent", "decedent_ssn": "000-00-0000",
            "fiduciary_name": "Synthetic Fiduciary", "date_of_death": "2025-03-01",
            "address": "1 Test Street", "telephone": "555-0100",
            "number_of_claims": 1, "same_fiduciary": True, "prior_filed": False}
    base.update(kw)
    return base


def claim(**kw):
    base = {"schedule": "K", "schedule_line": "1", "item_number": "1",
            "identification": "Synthetic pending claim", "prior_deducted": "0.00",
            "present_deduction": "0.00"}
    base.update(kw)
    return base


def protective(**kw):
    args = {"identity": identity(), "claim_type": "protective",
            "amount_in_contest": "250000.00", "claims": [claim()], "reviewed": True}
    args.update(kw)
    return schedule_pc(**args)


def partial(**kw):
    args = {"identity": identity(), "claim_type": "partial",
            "prior_filing_date": "2025-06-01", "claim_amount": "150000.00",
            "claims": [claim(present_deduction="150000.00", ancillary_status="estimated",
                             ancillary_amount="1000.00", refund_amount="54000.00")],
            "reviewed": True}
    args.update(kw)
    return schedule_pc(**args)


class SchedulePCTests(unittest.TestCase):
    def test_protective_claim_records_fields_and_computes_no_tax(self):
        r = protective()
        self.assertEqual(r["claim_line"], "9a")
        self.assertEqual(r["lines"], {"7": 1})
        self.assertFalse(r["tax_computed"])
        self.assertEqual(r["part2"]["amount_in_contest"], "250000.00")
        self.assertIsNone(r["part2"]["claims"][0]["refund_amount"])
        self.assertNotIn("tax", r["part2"])
        self.assertNotIn("refund_total", r)

    def test_partial_claim_requires_date_and_refund_columns(self):
        r = partial()
        self.assertEqual(r["claim_line"], "10a")
        row = r["part2"]["claims"][0]
        self.assertEqual((row["ancillary_status"], row["ancillary_amount"], row["refund_amount"]),
                         ("estimated", "1000.00", "54000.00"))
        self.assertEqual(r["part2"]["prior_filing_date"], "2025-06-01")

    def test_final_claim(self):
        r = partial(claim_type="final")
        self.assertEqual(r["claim_line"], "11a")
        self.assertIsNotNone(r["part2"]["claim_amount"])

    def test_other_filings_required_for_more_than_one_claim_or_prior_filing(self):
        other = [{"date_of_death": "2025-03-01", "irs_office": "Kansas City",
                  "date_filed": "2025-05-01", "kind": "protective", "amount_in_contest": "100.00"}]
        r = protective(identity=identity(number_of_claims=2), other_filings=other)
        self.assertEqual(len(r["part3"]["other_filings"]), 1)
        with self.assertRaisesRegex(ValueError, "Part III line 13 is required"):
            protective(identity=identity(number_of_claims=2))
        with self.assertRaisesRegex(ValueError, "Part III line 13 is required"):
            protective(identity=identity(prior_filed=True))
        self.assertEqual(len(protective(other_filings=other)["part3"]["other_filings"]), 1)

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "claim_type"):
            protective(claim_type="initial")
        with self.assertRaisesRegex(ValueError, "amount in contest"):
            protective(amount_in_contest=None)
        with self.assertRaisesRegex(ValueError, "columns \\(g\\) and \\(h\\)"):
            protective(claims=[claim(refund_amount="100.00")])
        with self.assertRaisesRegex(ValueError, "prior protective claim filing date"):
            partial(prior_filing_date=None)
        with self.assertRaisesRegex(ValueError, "amount presently claimed"):
            partial(claim_amount=None)
        with self.assertRaisesRegex(ValueError, "amount in contest belongs"):
            partial(amount_in_contest="1.00")
        with self.assertRaisesRegex(ValueError, "column \\(h\\)"):
            partial(claims=[claim(present_deduction="150000.00", ancillary_status="paid",
                                  ancillary_amount="0.00")])
        with self.assertRaisesRegex(ValueError, "ancillary status"):
            partial(claims=[claim(ancillary_status="maybe", ancillary_amount="1.00",
                                  refund_amount="1.00")])
        with self.assertRaisesRegex(ValueError, "without a status"):
            partial(claims=[claim(ancillary_amount="1.00", refund_amount="1.00")])
        with self.assertRaisesRegex(ValueError, "at least one claim"):
            protective(claims=[])
        with self.assertRaisesRegex(ValueError, "nine-digit"):
            protective(identity=identity(decedent_ssn="123"))
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            protective(identity=identity(date_of_death="03/01/2025"))
        with self.assertRaisesRegex(ValueError, "whole number of 1 or more"):
            protective(identity=identity(number_of_claims=0))
        with self.assertRaisesRegex(ValueError, "can't be negative"):
            protective(amount_in_contest="-1.00")
        with self.assertRaisesRegex(ValueError, "kind must be"):
            protective(identity=identity(prior_filed=True),
                       other_filings=[{"date_of_death": "2025-03-01", "irs_office": "X",
                                       "date_filed": "2025-05-01", "kind": "other",
                                       "amount_in_contest": "1.00"}])
        with self.assertRaises(ValueError):
            protective(claims=[claim(schedule=None)])
        with self.assertRaises(ValueError):
            protective(reviewed=False)


if __name__ == "__main__":
    unittest.main()
