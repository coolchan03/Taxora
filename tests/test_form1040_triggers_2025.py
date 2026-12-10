"""Line-trigger rules for the 12 drafted attachments, one test per rule. Each rule is the printed
caption that names the attachment (f1040s1/s2/s3/sc/sd--2025.pdf). Caller-declared attachments
(Schedule J, Form 4562, Form 8582) have no printed trigger line and are tested as such."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import taxora.form1040_print as p


def named(values):
    return set(p.required_attachments(values))


class PrintedTriggerRules(unittest.TestCase):
    def test_schedule_f_from_schedule1_line6(self):
        self.assertIn("Schedule F", named({"schedule1.6": "1000.00"}))
        self.assertNotIn("Schedule F", named({"schedule1.6": "0.00"}))

    def test_schedule_h_from_schedule2_line9(self):
        self.assertIn("Schedule H", named({"schedule2.9": "250.00"}))
        self.assertNotIn("Schedule H", named({"schedule2.9": "0.00"}))

    def test_form_8959_from_schedule2_line11(self):
        self.assertIn("Form 8959", named({"schedule2.11": "450.00"}))
        self.assertNotIn("Form 8959", named({"schedule2.11": "0.00"}))

    def test_form_8962_from_schedule3_line9(self):
        self.assertIn("Form 8962", named({"schedule3.9": "200.00"}))
        self.assertNotIn("Form 8962", named({"schedule3.9": "0.00"}))

    def test_form_2441_from_schedule3_line2(self):
        self.assertIn("Form 2441", named({"schedule3.2": "600.00"}))
        self.assertNotIn("Form 2441", named({"schedule3.2": "0.00"}))

    def test_schedule_r_from_schedule3_line6d(self):
        self.assertIn("Schedule R", named({"schedule3.6d": "100.00"}))
        self.assertNotIn("Schedule R", named({"schedule3.6d": "0.00"}))

    def test_form_4797_from_schedule1_line4(self):
        self.assertIn("Form 4797", named({"schedule1.4": "300.00"}))
        self.assertNotIn("Form 4797", named({"schedule1.4": "0.00"}))

    def test_form_8889_from_schedule1_line13(self):
        self.assertIn("Form 8889", named({"schedule1.13": "4300.00"}))
        self.assertNotIn("Form 8889", named({"schedule1.13": "0.00"}))

    def test_form_8889_from_schedule1_line8f(self):
        self.assertIn("Form 8889", named({"schedule1.8f": "500.00"}))

    def test_form_8829_from_schedule_c_line30(self):
        self.assertIn("Form 8829", named({"schedulec.30": "1200.00"}))
        self.assertNotIn("Form 8829", named({"schedulec.30": "0.00"}))


class CallerDeclaredAttachments(unittest.TestCase):
    def test_no_printed_trigger_for_schedule_j_4562_8582(self):
        for name in p.CALLER_DECLARED_ATTACHMENTS:
            with self.subTest(name=name):
                self.assertNotIn(name, p.ATTACHMENT_TRIGGERS)

    def test_caller_declared_forms_named_only_when_asked(self):
        self.assertNotIn("Form 8582", named({}))
        self.assertIn("Form 8582", p.required_attachments({}, extra=("Form 8582",)))


if __name__ == "__main__":
    unittest.main()
