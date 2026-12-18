"""Schedule K-2/K-3 Part I check boxes and attachments (2025)."""
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.k2k3 import part_i

OK = {"attached": True, "reviewed": True}


class PartITests(unittest.TestCase):
    def test_boxes_list_attachments_in_order(self):
        out = part_i("K-2", {"13": OK, "2": OK, "8": OK})
        self.assertEqual([r["box"] for r in out], ["2", "8", "13"])
        self.assertEqual(out[0]["attachment"], "partially completed Schedule I (Form 1118)")
        self.assertFalse(any(r["partner_share"] for r in out))

    def test_reserved_boxes_refused(self):
        for form, box in (("K-2", "7"), ("K-2", "12"), ("K-3", "7")):
            with self.assertRaisesRegex(WorkpaperError, "reserved"):
                part_i(form, {box: OK})

    def test_k3_box_12_and_partner_share(self):
        out = part_i("K-3", {"12": OK, "5": OK})
        self.assertEqual(out[0]["box"], "5")
        self.assertTrue(out[0]["partner_share"])
        self.assertEqual(out[1]["caption"], "Form 8865 information")

    def test_attachment_and_review_required(self):
        with self.assertRaises(WorkpaperError):
            part_i("K-2", {"1": {"attached": False, "reviewed": True}})
        with self.assertRaises(WorkpaperError):
            part_i("K-2", {"14": OK})


if __name__ == "__main__":
    unittest.main()
