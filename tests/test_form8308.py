"""Form 8308 Part IV and dates (synthetic)."""
import datetime
import unittest

from taxora.form8308 import form8308
from taxora.individual_payroll import WorkpaperError

D = datetime.date


def part_iv(a751="14000.00", c751="7000.00", coll=("0", "0"), u=("0", "0")):
    return {"section_751": {"a": a751, "c": c751}, "collectibles": {"a": coll[0], "c": coll[1]},
            "unrecaptured_1250": {"a": u[0], "c": u[1]}}


class Form8308(unittest.TestCase):
    def test_dates_and_box_20(self):
        r = form8308(partner_id="B", exchange_date=D(2025, 9, 30), notice_date=D(2025, 10, 20),
                     part_iv=part_iv(u=("4000.00", "2000.00")), percentage_transferred="50")
        self.assertEqual(r["transferor_notice_due"], "2025-10-30")
        self.assertEqual(r["furnish_parts_i_iii_by"], "2026-02-02")  # Jan 31, 2026 is a Saturday
        self.assertEqual(r["k1_box_20"], [{"code": "AB", "amount": "7000.00"}, {"code": "AD", "amount": "2000.00"}])
        self.assertEqual(r["attach_to_form_1065_for_year_including"], "2025-12-31")
        r = form8308(partner_id="B", exchange_date=D(2025, 12, 28), notice_date=D(2026, 1, 20),
                     part_iv=part_iv(), units_transferred=10)
        self.assertEqual(r["transferor_notice_due"], "2026-01-15")
        self.assertEqual(r["furnish_parts_i_iii_by"], "2026-02-19")
        self.assertTrue(r["review"])

    def test_refusals(self):
        bad = (dict(part_iv=part_iv(c751="15000.00")), dict(part_iv=part_iv(c751="-1.00")),
               dict(part_iv=part_iv(coll=("-1.00", "0"))), dict(part_iv=part_iv(a751="0", c751="0")),
               dict(part_iv=part_iv(), units_transferred=3), dict(part_iv=part_iv(), percentage_transferred="101"),
               dict(part_iv=part_iv(), notice_date=D(2025, 1, 1)))
        for kw in bad:
            args = dict(partner_id="B", exchange_date=D(2025, 9, 30), notice_date=D(2025, 10, 1),
                        percentage_transferred="50")
            args.update(kw)
            with self.assertRaises(WorkpaperError):
                form8308(**args)


if __name__ == "__main__":
    unittest.main()
