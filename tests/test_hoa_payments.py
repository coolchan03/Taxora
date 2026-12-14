"""Lines 21-25 support and arithmetic for Form 1120-H (2025). Synthetic amounts only."""
import unittest

from taxora.hoa_payments import credit_findings, recapture_findings, settle


class SettleTests(unittest.TestCase):
    def test_amount_owed_when_payments_fall_short(self):
        lines, findings = settle(line22="300.00", estimated="200.00")
        self.assertEqual(lines["line23g"], "200.00")
        self.assertEqual(lines["line24"], "100.00")
        self.assertEqual(lines["line25"], "0.00")
        self.assertEqual(findings, ())

    def test_overpayment_when_payments_exceed_tax(self):
        lines, _ = settle(line22="288.00", estimated="300.00")
        self.assertEqual(lines["line25"], "12.00")
        self.assertEqual(lines["line24"], "0.00")

    def test_backup_withholding_is_included_in_23g(self):
        lines, _ = settle(line22="100.00", estimated="200.00", backup="150.00")
        self.assertEqual(lines["line23g"], "350.00")
        self.assertEqual(lines["line25"], "250.00")

    def test_all_credits_and_payments_sum_for_23g(self):
        lines, findings = settle(line22="0.00", estimated="10.00", form2439="20.00",
                                 fuel4136="30.00", elective3800="40.00", backup="5.00",
                                 attachments={"Form 2439": "x", "Form 4136": "y", "Form 3800": "z"})
        self.assertEqual(lines["line23g"], "105.00")
        self.assertEqual(findings, ())

    def test_form_2439_credit_needs_its_form(self):
        _, findings = settle(line22="0.00", form2439="20.00")
        self.assertEqual([f.code for f in findings], ["ATTACHMENT_MISSING"])

    def test_form_4136_fuel_credit_needs_its_form(self):
        _, findings = settle(line22="0.00", fuel4136="5.00")
        self.assertEqual(findings[0].line, "line23e")

    def test_prior_credit_and_extension_payment(self):
        # references/federal/irs/2025/f1120h--2025.pdf lines 23a, 23c and 23g.
        lines, findings = settle(line22="10.00", line23a="10.00", line23c="1.00")
        self.assertFalse(findings)
        self.assertEqual(lines, {"line23g": "11.00", "line24": "0.00", "line25": "1.00"})

    def test_missing_amount_is_not_zero(self):
        with self.assertRaises(ValueError):
            settle(line22=None)

    def test_negative_payment_is_rejected(self):
        with self.assertRaises(ValueError):
            settle(line22="10.00", estimated="-1.00")


class RecaptureTests(unittest.TestCase):
    def test_printed_labels_are_accepted(self):
        for label in ("LIHTC", "QEV", "NMTC"):
            with self.subTest(label=label):
                self.assertEqual(recapture_findings(label, "25.00"), ())

    def test_other_labels_are_rejected(self):
        findings = recapture_findings("OTHER", "25.00")
        self.assertEqual(findings[0].code, "INVALID_RECAPTURE")

    def test_zero_recapture_is_rejected(self):
        self.assertEqual(recapture_findings("LIHTC", "0.00")[0].code, "INVALID_RECAPTURE")


class CreditTests(unittest.TestCase):
    def test_investment_credit_is_blocked_on_line_21(self):
        findings = credit_findings("100.00")
        self.assertEqual(findings[0].code, "INVESTMENT_CREDIT_NOT_ALLOWED")

    def test_no_investment_credit_is_clean(self):
        self.assertEqual(credit_findings("0.00"), ())


if __name__ == "__main__":
    unittest.main()
