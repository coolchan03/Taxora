"""Form 1120-H line 21 credit and line 22 recapture support (synthetic)."""
import unittest
from decimal import Decimal

from taxora.hoa_credit_support import line21_credit_support, line22_recapture_support


def credit(form, amount, sid):
    return {"form": form, "amount": amount, "source_id": sid, "reviewed": True}


def recap(kind, amount, form, sid):
    return {"kind": kind, "amount": amount, "support_form": form, "source_id": sid, "reviewed": True}


class Line21Tests(unittest.TestCase):
    def test_rows_tie_to_entered_total(self):
        r = line21_credit_support(entered_line21="350.00",
                                  rows=[credit("1118", "100", "ftc-1"), credit("3800", "250", "gbc-1")])
        self.assertEqual(r["line21"], Decimal("350.00"))
        self.assertEqual(r["attachments"], ("Form 1118", "Form 3800"))

    def test_zero_with_no_rows_and_mismatch(self):
        self.assertEqual(line21_credit_support(entered_line21="0", rows=[])["line21"], Decimal("0.00"))
        with self.assertRaisesRegex(ValueError, "not the entered"):
            line21_credit_support(entered_line21="10", rows=[credit("3800", "9", "g")])

    def test_investment_credit_unlisted_and_unreviewed_refused(self):
        with self.assertRaisesRegex(ValueError, "investment credit"):
            line21_credit_support(entered_line21="5", rows=[credit("3468", "5", "x")])
        with self.assertRaisesRegex(ValueError, "not listed"):
            line21_credit_support(entered_line21="5", rows=[credit("8834", "5", "x")])
        row = credit("3800", "5", "x")
        row["reviewed"] = False
        with self.assertRaisesRegex(ValueError, "reviewed"):
            line21_credit_support(entered_line21="5", rows=[row])
        with self.assertRaisesRegex(ValueError, "own source_id"):
            line21_credit_support(entered_line21="10", rows=[credit("3800", "5", "x"), credit("1118", "5", "x")])


class Line22Tests(unittest.TestCase):
    def test_notations_follow_the_instructions_wording(self):
        r = line22_recapture_support(entered_recapture="1500",
                                     rows=[recap("NMTC", "500", "8874", "n1"), recap("LIHTC", "1000", "8611", "l1")])
        self.assertEqual(r["notations"], ("LIHTC recapture 1000.00", "NMTC recapture 500.00"))
        self.assertEqual(r["attachments"], ("Form 8611", "Form 8874"))

    def test_qev_may_rest_on_a_regulations_statement(self):
        r = line22_recapture_support(entered_recapture="40",
                                     rows=[recap("QEV", "40", "Regulations section 1.30-1 statement", "q1")])
        self.assertEqual(r["notations"], ("QEV recapture 40.00",))
        self.assertEqual(r["attachments"], ("Regulations section 1.30-1 statement",))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "no printed label"):
            line22_recapture_support(entered_recapture="1", rows=[recap("excessive_payments", "1", "4255", "e")])
        with self.assertRaisesRegex(ValueError, "support must be"):
            line22_recapture_support(entered_recapture="1", rows=[recap("QEV", "1", "8611", "q")])
        with self.assertRaisesRegex(ValueError, "positive"):
            line22_recapture_support(entered_recapture="0", rows=[recap("QEV", "0", "4255", "q")])
        with self.assertRaisesRegex(ValueError, "not the entered"):
            line22_recapture_support(entered_recapture="2", rows=[recap("QEV", "1", "4255", "q")])
        with self.assertRaisesRegex(ValueError, "exactly"):
            line22_recapture_support(entered_recapture="1", rows=[{"kind": "QEV", "amount": "1"}])


if __name__ == "__main__":
    unittest.main()
