"""Form 4562 Part V listed property in the Form 1065 depreciation path (synthetic, hand-checked).

The van (100,000 at 60% business use, placed in service 2025) gives Part V line 28 7,320.00
(tests/test_form4562_part_v.py), which is Form 4562 line 21 and part of line 22 = page 1 line 16a."""
import unittest

from taxora.form1065_return import build
from taxora.individual_payroll import WorkpaperError
from test_form1065_return import return_input

VAN = dict(description="Van", placed_in_service="2025-03-01", business_investment_pct="60",
           qualified_business_pct="60", cost="100000", passenger_automobile=True, recovery_years=5,
           convention="half_year", section_179="0", special_allowance=None)


class Form1065(unittest.TestCase):
    def test_line_21_reaches_line_16a(self):
        from tests.test_hoa_4562 import inventory
        q = return_input()
        # 552.00 from the equipment inventory plus 7,320.00 = 7,872.00; line 21 other deductions drop 7,320.
        q["page1"].update(depreciation_16a="7872.00", other_deductions="22128.00")
        q["other_deductions"][1]["amount"] = "10128.00"
        q["depreciation"] = {"form4562_required": True,
                             "form4562": dict(inventory(), listed_property={"placed_2025": [VAN]})}
        out = build(q)
        self.assertIn("line 21, listed property from Part V line 28: 7320.00", out["text"])
        self.assertIn("line 22, total depreciation: 7872.00", out["text"])
        q["page1"].update(depreciation_16a="552.00", other_deductions="29448.00")
        q["other_deductions"][1]["amount"] = "17448.00"
        with self.assertRaisesRegex(WorkpaperError, "16a"):
            build(q)


if __name__ == "__main__":
    unittest.main()
